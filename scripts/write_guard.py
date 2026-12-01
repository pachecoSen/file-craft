"""PreToolUse(Write|Edit): Unicode, anti-AI prose and size-by-purpose checks. Never edits files."""
from pathlib import Path

import prose_rules
import unicode_rules
from common import (file_kind, glob_match, has_ignore_marker, is_i18n, load_json, load_state,
                    log_event, mode_for, save_state)


def purpose(path):
    cfg = load_json("budgets.json")
    if glob_match(path, cfg["exempt"]):
        return None
    for p in cfg["purposes"]:
        if glob_match(path, p["match"]):
            return p
    return None


def count_lines(text, kind):
    lines = text.splitlines()
    return sum(1 for ln in lines if ln.strip()) if kind == "code" else len(lines)


def _new_content(path, ti):
    """(before, after) full-file text for Write or Edit."""
    try:
        before = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        before = ""
    if "content" in ti:
        return before, ti.get("content") or ""
    old, new = ti.get("old_string") or "", ti.get("new_string") or ""
    if old and old in before:
        after = before.replace(old, new) if ti.get("replace_all") else before.replace(old, new, 1)
    else:
        after = before + new
    return before, after


def _size_check(data, path, kind, before, after, is_edit, record=True):
    p = purpose(path)
    if not p:
        return None
    pkind = p.get("kind", "prose" if kind == "prose" else "code")
    cfg = load_json("budgets.json")
    n_before, n_after, budget = count_lines(before, pkind), count_lines(after, pkind), p["lines"]
    if is_edit:
        crossed = n_before <= budget < n_after
        jumped = n_after - n_before > cfg["edit_growth_limit"] and n_after > budget
        if not (crossed or jumped):
            return None
    elif n_after <= budget:
        return None
    unit = "non-blank lines" if pkind == "code" else "lines"
    head = f"size budget: {Path(path).name} would be {n_after} {unit}; budget for '{p['id']}' is {budget}."
    if pkind == "code":
        state = load_state(data.get("session_id") or "")
        pending = state.setdefault("size_override", [])
        if not record:
            return head
        if path in pending:
            log_event("write", "size_override", "allow", path, word_count=n_after)
            return None
        pending.append(path)
        save_state(data.get("session_id") or "", state)
        return (head + " Split it into focused modules. If one file is genuinely right, state a one-line "
                "justification in your reply and retry the same call once.")
    return (head + " Pause and ask the user before writing: propose a concrete split (which sections move to "
            "which files), include a short text they can share with a colleague and one example. Do not trim "
            "required content to fit.")


def run(data):
    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ""
    if not path:
        return 0, "", None
    cwd = data.get("cwd")
    is_edit = "content" not in ti
    new_text = ti.get("new_string", "") if is_edit else ti.get("content", "")
    kind = file_kind(path)
    marker = has_ignore_marker(new_text) or (is_edit and _file_has_marker(path))
    blocks, shadows = [], []

    def route(module, rule, items):
        mode = mode_for(module, cwd)
        for line, rid, pattern, fix in items:
            log_event("write", rid, mode, path, line, pattern)
        if items and mode != "off":
            (blocks if mode == "block" else shadows).append((rule, items))

    u_mode_kind = "other" if marker else kind
    findings = unicode_rules.scan(new_text, u_mode_kind, i18n=is_i18n(path))
    security = [f for f in findings if f[1] in unicode_rules.SECURITY_RULES]
    route("unicode", "unicode", findings if not marker else security)
    if kind == "prose" and not marker:
        route("prose", "anti-AI prose", prose_rules.scan(new_text, path))
    before, after = _new_content(path, ti)
    size_mode = mode_for("size", cwd)
    size_msg = None
    if size_mode != "off":
        size_msg = _size_check(data, path, kind, before, after, is_edit, record=size_mode == "block")
    if size_msg:
        if size_mode == "block":
            blocks.append(("size", [(None, "size_budget", "", size_msg)]))
        else:
            log_event("write", "size_budget_shadow", "shadow", path, word_count=count_lines(after, kind))
    if not blocks:
        return 0, "", None
    return 2, _format(path, blocks), None


def _file_has_marker(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            return has_ignore_marker("".join(fh.readline() for _ in range(5)))
    except OSError:
        return False


def _format(path, blocks):
    out = [f"file-craft blocked this write to {Path(path).name}. Fix and retry:"]
    for rule, items in blocks:
        for line, rid, pattern, fix in items[:25]:
            where = f"L{line}: " if line else ""
            label = pattern if rid == "anti_ai" else f"{rid} ({pattern})" if pattern else rid
            out.append(f"- [{rule}] {where}{label} -> {fix}")
        if len(items) > 25:
            out.append(f"- [{rule}] ... {len(items) - 25} more")
    out.append("Line numbers refer to the text you sent (new_string for Edit). "
               "Opt-out for a whole file: put 'file-craft: ignore' in its first 5 lines (security checks still run).")
    return "\n".join(out)

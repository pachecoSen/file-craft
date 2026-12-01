"""PreToolUse(Read): block whole reads of large or minified files and hand back an outline."""
import os
from pathlib import Path

import outline
from common import file_kind, load_state, log_event, mode_for, save_state

SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".pdf", ".ipynb", ".heic"}
INSTRUCTION_NAMES = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", "SKILL.md", "MEMORY.md"}
MINIFIED_LINE = 2000
DEFAULT = (300, 30_000)
INSTRUCTION = (600, 50_000)
AGENT_LIMITS = {"file-scout": (600, 60_000), "prose-editor": (2000, 100_000)}
HINT_READS, HINT_LINES = 4, 800


def _limits(path, agent_type):
    if agent_type in AGENT_LIMITS:
        return AGENT_LIMITS[agent_type]
    p = Path(path)
    norm = "/" + str(p).replace(os.sep, "/")
    if p.name in INSTRUCTION_NAMES or (p.suffix == ".md" and ("/rules/" in norm or "/references/" in norm)):
        return INSTRUCTION
    return DEFAULT


def _block_message(path, n_lines, n_bytes, max_lines, max_bytes, text, reason):
    head = (f"file-craft read guard: {reason} ({n_lines} lines, {n_bytes // 1024} KB; "
            f"limit {max_lines} lines / {max_bytes // 1024} KB per read).")
    if reason.startswith("minified"):
        return head + ("\nDo not Read this file. Use Grep with a pattern, `jq` for JSON, or a short script "
                       "that prints only the fields you need.")
    items = outline.build(path, text)
    parts = [head]
    if items:
        parts.append("Outline:\n" + "\n".join(items))
    if file_kind(path) == "code":
        parts.append("For code, codebase-memory (search_graph / get_code_snippet) gives symbols without reading.")
    parts.append(f"Next: Grep for what you need, then Read(file_path, offset=<line>, limit<={max_lines}). "
                 "If you need 3+ sections of a file over 1,000 lines without editing it, delegate to the "
                 "file-scout agent.")
    return "\n".join(parts)


def run(data):
    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ""
    cwd = data.get("cwd")
    mode = mode_for("read", cwd)
    if mode == "off" or not path or Path(path).suffix.lower() in SKIP_EXT or ti.get("pages"):
        return 0, "", None
    try:
        raw = Path(path).read_bytes()
    except OSError:
        return 0, "", None  # let Read report its own error
    if b"\x00" in raw[:8192]:
        return 0, "", None
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    agent_type = (data.get("agent_type") or "").rsplit(":", 1)[-1]  # plugin agents arrive as "file-craft:file-scout"
    max_lines, max_bytes = _limits(path, agent_type)
    limit, offset = ti.get("limit"), ti.get("offset")
    full = (limit is None and not offset) or bool(ti.get("allow_large"))
    start = max(1, int(offset or 1))
    if full:
        window, start = lines, 1
    else:
        # offset without limit reads to the end of the file: judge it by what it actually returns
        window = lines[start - 1:] if limit is None else lines[start - 1:start - 1 + int(limit)]
        limit = len(window) if limit is None else limit
    reason = None
    if any(len(ln) > MINIFIED_LINE for ln in window):
        reason = f"minified or very long lines (>{MINIFIED_LINE} chars)"
    elif full and (len(lines) > max_lines or len(raw) > max_bytes):
        reason = "whole-file read of a large file"
    elif not full and (int(limit) > max_lines or len("\n".join(window).encode()) > max_bytes):
        reason = "requested range is too large"
    if reason:
        rule = "read_minified" if reason.startswith("minified") else "read_too_large"
        log_event("read", rule, mode, path, start, pattern=agent_type, word_count=len(lines))
        if mode == "block":
            return 2, _block_message(path, len(lines), len(raw), max_lines, max_bytes, text, reason), None
        return 0, "", None
    return 0, "", _delegation_hint(data, path, len(window))


def _delegation_hint(data, path, n_read):
    if data.get("agent_type"):
        return None
    sid = data.get("session_id") or ""
    state = load_state(sid)
    reads = state.setdefault("reads", {})
    entry = reads.setdefault(path, {"count": 0, "lines": 0, "hinted": False})
    entry["count"] += 1
    entry["lines"] += n_read
    hint = None
    if not entry["hinted"] and (entry["count"] >= HINT_READS or entry["lines"] > HINT_LINES):
        entry["hinted"] = True
        hint = (f"file-craft: {entry['count']} reads / {entry['lines']} lines of {Path(path).name} so far. "
                "If you are still exploring rather than editing, delegate further reading to the file-scout agent.")
    save_state(sid, state)
    return hint

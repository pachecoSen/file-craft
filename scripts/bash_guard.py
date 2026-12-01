"""PreToolUse(Bash): lint commit messages and PR titles/bodies before they are created."""
import re
import shlex

import prose_rules
import unicode_rules
from common import load_json, log_event, mode_for

HEREDOC_RE = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?\n(.*?)\n\s*\1\b", re.S)
TRAILER_RE = re.compile(r"^(Co-Authored-By|Signed-off-by|Refs|Verified-by|Reviewed-by):", re.I)


def _resolve(value):
    """Turn "$(cat <<'EOF' ... EOF)" into its body; otherwise return the literal value."""
    m = HEREDOC_RE.search(value)
    return m.group(2) if m else value


def extract(command):
    """Return list of (kind, text) with kind in commit|pr_title|pr_body."""
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        return []
    found, i = [], 0
    while i < len(tokens):
        t = tokens[i]
        if t == "git" and "commit" in tokens[i + 1:i + 4]:
            msgs, j = [], i + 1
            while j < len(tokens) and tokens[j] not in ("&&", ";", "||", "|"):
                tok = tokens[j]
                if tok in ("-m", "--message") and j + 1 < len(tokens):
                    msgs.append(_resolve(tokens[j + 1]))
                    j += 1
                elif tok.startswith("--message="):
                    msgs.append(_resolve(tok.split("=", 1)[1]))
                elif tok.startswith("-m") and len(tok) > 2 and not tok.startswith("--"):
                    msgs.append(_resolve(tok[2:]))
                j += 1
            if msgs:
                found.append(("commit", "\n\n".join(msgs)))
            i = j
            continue
        if t == "gh" and tokens[i + 1:i + 3] in (["pr", "create"], ["pr", "edit"]):
            j = i + 3
            while j < len(tokens) and tokens[j] not in ("&&", ";", "||", "|"):
                tok = tokens[j]
                for flag, kind in (("--title", "pr_title"), ("-t", "pr_title"), ("--body", "pr_body"), ("-b", "pr_body")):
                    if tok == flag and j + 1 < len(tokens):
                        found.append((kind, _resolve(tokens[j + 1])))
                    elif tok.startswith(flag + "=") and flag.startswith("--"):
                        found.append((kind, _resolve(tok.split("=", 1)[1])))
                j += 1
            i = j
            continue
        i += 1
    return found


def _lint(kind, text, cfg):
    body_lines = [ln for ln in text.splitlines() if not TRAILER_RE.match(ln.strip())]
    clean = "\n".join(body_lines).strip()
    size, items = [], []
    if kind == "commit":
        subject = clean.splitlines()[0] if clean else ""
        rest = clean.splitlines()[1:]
        if len(subject) > cfg["commit_subject_chars"]:
            size.append((1, "commit_subject_length", f"{len(subject)} chars",
                         f"keep the subject <= {cfg['commit_subject_chars']} chars (50 recommended)"))
        if len(rest) > cfg["commit_body_lines"] + 1:
            size.append((2, "commit_body_length", f"{len(rest)} lines", f"keep the body <= {cfg['commit_body_lines']} lines"))
    if kind == "pr_body" and len(clean.splitlines()) > cfg["pr_body_lines"]:
        size.append((1, "pr_body_length", f"{len(clean.splitlines())} lines", f"keep the PR body <= {cfg['pr_body_lines']} lines"))
    uni = unicode_rules.scan(clean, "prose")
    items = prose_rules.scan(clean)
    return uni, items, size


def run(data):
    command = (data.get("tool_input") or {}).get("command") or ""
    if "commit" not in command and "gh pr" not in command:
        return 0, "", None
    cwd = data.get("cwd")
    cfg = load_json("budgets.json")
    lines = []
    for kind, text in extract(command):
        uni, prose, size = _lint(kind, text, cfg)
        for module, items in (("unicode", uni), ("prose", prose), ("size", size)):
            mode = mode_for(module, cwd)
            for line, rid, pattern, fix in items:
                log_event("bash", rid, mode, kind, line, pattern)
            if mode == "block":
                lines += [f"- [{kind}] L{line}: {pattern if rid == 'anti_ai' else rid + ' (' + pattern + ')'} -> {fix}"
                          for line, rid, pattern, fix in items]
    if not lines:
        return 0, "", None
    return 2, "file-craft blocked this commit/PR text. Rewrite it and retry:\n" + "\n".join(lines[:25]), None

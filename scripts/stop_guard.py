"""Stop: lint the last assistant reply. Regex always; Haiku only for long prose; fail-open."""
import json
import re
import subprocess

import prose_rules
import unicode_rules
from common import load_state, log_event, mode_for, save_state

MAX_BLOCKS_PER_TURN = 2
HAIKU_MIN_WORDS = 150
HAIKU_TIMEOUT = 8
JUDGE_PROMPT = """You review one chat reply written by an AI coding assistant for signs of machine-written prose.
Terse, telegraphic, list-heavy or blunt style is intended and correct: never fail a reply for being short,
dry or lacking transitions. Fail it only for these patterns, when clearly present:
forced_triad (habitual groups of three adjectives/items), moral_gerund (sentences ending in ", fostering/ensuring/
fomentando/garantizando ..."), colon_reveal ("The result: X." "El problema: Y." used for drama), uniform_rhythm
(most sentences the same length across several paragraphs), hedging (no clear stance when a recommendation was due),
anglicism (Spanish calques such as "tiene sentido" repeated, "en este sentido", heavy passive voice).
Do not quote the reply, names, values or code in your answer.
Answer with JSON only: {"verdict": "pass" | "fail", "issues": ["<pattern id>", ...]}

Reply to review:
"""


def judge(text):
    """Return list of issue ids, [] for pass, or None on any failure (fail-open)."""
    cmd = ["claude", "-p", "--model", "haiku", "--settings", '{"disableAllHooks": true}']
    try:
        res = subprocess.run(cmd, input=JUDGE_PROMPT + text, capture_output=True, text=True, timeout=HAIKU_TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"\{.*\}", res.stdout or "", re.S)
    if res.returncode != 0 or not m:
        return None
    try:
        out = json.loads(m.group(0))
    except ValueError:
        return None
    if out.get("verdict") == "fail":
        return [str(x)[:40] for x in out.get("issues", [])] or ["unspecified"]
    return []


def run(data):
    cwd = data.get("cwd")
    mode = mode_for("chat", cwd)
    msg = data.get("last_assistant_message") or ""
    if mode == "off" or not msg.strip():
        return 0, "", None
    sid = data.get("session_id") or ""
    state = load_state(sid)
    turn = state.setdefault("stop", {"blocks": 0, "haiku_used": False})
    if not data.get("stop_hook_active"):
        turn.update(blocks=0, haiku_used=False)
    if turn["blocks"] >= MAX_BLOCKS_PER_TURN:
        save_state(sid, state)
        return 0, "", None
    findings = [f for f in unicode_rules.scan(prose_rules.strip_code(msg), "other")]
    findings += prose_rules.scan(msg)
    words = prose_rules.word_count(msg)
    for line, rid, pattern, _ in findings:
        log_event("stop", rid, mode, "chat", line, pattern, words)
    reason = None
    if findings:
        reason = "\n".join(f"- L{line}: {pattern if rid == 'anti_ai' else rid + ' (' + pattern + ')'} -> {fix}"
                           for line, rid, pattern, fix in findings[:15])
    elif words > HAIKU_MIN_WORDS and not turn["haiku_used"]:
        issues = judge(msg)
        if issues is None:
            log_event("stop", "haiku_error", mode, "chat", word_count=words)
        elif issues:
            turn["haiku_used"] = True
            for issue in issues:
                log_event("stop", "haiku", mode, "chat", pattern=issue, word_count=words)
            reason = "- style review flagged: " + ", ".join(issues)
    if reason and mode == "block":
        turn["blocks"] += 1
        save_state(sid, state)
        return 2, ("file-craft: rewrite your last reply without these AI-writing patterns, keeping every fact "
                   "and code block unchanged:\n" + reason), None
    save_state(sid, state)
    return 0, "", None

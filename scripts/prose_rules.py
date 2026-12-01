"""Anti-AI prose lint. Findings are (line, rule_id, pattern_id, fix)."""
import re

from common import load_json

FENCE_RE = re.compile(r"^([ \t]*)(```|~~~).*?^\1\2[^\n]*$", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
BULLET_TERM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\*\*[^*\n]{1,60}(?::\*\*|\*\*\s*:)")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27bf\u2b50\u2705]")
HEADING_RE = re.compile(r"^\s*#{1,6}\s")
LEAD_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(?:\*\*)?")  # emoji right after the bullet marker
NARRATIVE_RE = re.compile(r"<!--\s*allow-em-dash\s*-->|^prose-style:\s*narrative", re.M)

FIXES = {
    "em_dash": "use a period, comma or parentheses; split long sentences",
    "negative_parallelism_es": "state the point directly, drop the 'no es solo X' setup",
    "negative_parallelism_en": "state the point directly, drop the 'not just X' setup",
    "opening_flattery": "start with the answer",
    "chatbot_closer": "end on the last useful fact",
    "empty_announcer": "delete the announcer and say the thing",
    "summary_closer": "delete the summary closer; end on the last concrete point",
    "inflated_phrase": "replace with a concrete fact or number",
    "spanish_register": "use neutral Latin American Spanish (t\u00fa, archivo, computadora)",
    "inflated_word": "replace inflated words with concrete ones",
    "bullet_term_spam": "turn the '- **Term:** text' list into plain sentences or a table",
    "decorative_emoji": "remove decorative emoji from headings and list items",
}


def strip_code(text):
    """Blank out code but keep line numbers stable."""
    text = FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    return INLINE_CODE_RE.sub("``", text)


def word_count(text):
    return len(re.findall(r"\w+", strip_code(text)))


def _line_of(text, pos):
    return text.count("\n", 0, pos) + 1


_COMPILED = None


def _patterns():
    global _COMPILED
    if _COMPILED is None:
        cfg = load_json("patterns.json")
        _COMPILED = cfg, [(p, re.compile(p["re"], re.I | re.M)) for p in cfg["strict"]], \
            [(p, re.compile(p["re"], re.I)) for p in cfg["dense"]]
    return _COMPILED


def scan(text, path="", allow_em_dash=False):
    """Return findings for prose. `allow_em_dash` covers narrative paths and markers."""
    cfg, strict, dense = _patterns()
    clean = strip_code(text)
    allow_em_dash = allow_em_dash or bool(NARRATIVE_RE.search(clean)) or bool(
        re.search(r"(^|/)(narrative|fiction)/", str(path)))
    findings = []
    for pat, rx in strict:
        if pat["id"] == "em_dash" and allow_em_dash:
            continue
        target = clean[:400] if pat.get("scope") == "opening" else clean
        for m in rx.finditer(target):
            findings.append((_line_of(clean, m.start()), "anti_ai", pat["id"], FIXES.get(pat["id"], "rewrite")))
    for pat, rx in dense:
        hits = list(rx.finditer(clean))
        if len(hits) >= cfg.get("dense_threshold", 2):
            words = sorted({h.group(0).lower() for h in hits})
            findings.append((_line_of(clean, hits[0].start()), "anti_ai", pat["id"],
                             FIXES[pat["id"]] + f" ({', '.join(words)})"))
    findings.extend(_structure(clean))
    return findings


def _structure(clean):
    findings, run, run_start = [], 0, 0
    for n, ln in enumerate(clean.splitlines(), 1):
        if BULLET_TERM_RE.match(ln):
            run += 1
            run_start = run_start or n
            if run == 3:
                findings.append((run_start, "anti_ai", "bullet_term_spam", FIXES["bullet_term_spam"]))
        else:
            run, run_start = 0, 0
        lead = LEAD_ITEM_RE.match(ln)
        if (HEADING_RE.match(ln) and EMOJI_RE.search(ln)) or (lead and EMOJI_RE.match(ln, lead.end())):
            findings.append((n, "anti_ai", "decorative_emoji", FIXES["decorative_emoji"]))
    return findings

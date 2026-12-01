"""Unicode checks. Findings are (line, rule_id, codepoint, fix); nothing is ever rewritten here."""
import re
import unicodedata

CANDIDATE_RE = re.compile(r"[^\t\n\r\x20-\x7e]")

BIDI = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A)) | {0x200E, 0x200F, 0x061C}
INVISIBLE = {0x200B: "delete it", 0x2060: "delete it", 0x180E: "delete it", 0x034F: "delete it"}
SPACES = set(range(0x2000, 0x200B)) | {0x00A0, 0x202F, 0x205F, 0x3000, 0x1680}
CODE_ONLY = {
    0x00AD: "delete the soft hyphen",
    0x2028: "use a normal newline",
    0x2029: "use a normal newline",
    0x201C: 'use " (or escape it inside strings)',
    0x201D: 'use " (or escape it inside strings)',
    0x2018: "use ' (or escape it inside strings)",
    0x2019: "use ' (or escape it inside strings)",
    0x2014: "use - or rewrite the sentence",
    0x2013: "use -",
}
ZWJ, VS16, VS15, TAG_CANCEL, BLACK_FLAG = 0x200D, 0xFE0F, 0xFE0E, 0xE007F, 0x1F3F4


def _is_pictographic(cp):
    # shortcut: approximate Extended_Pictographic with the main emoji blocks; upgrade if a real emoji is flagged
    return (0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF or 0x2300 <= cp <= 0x23FF
            or 0x2B00 <= cp <= 0x2BFF or cp in (0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D))


def _is_emoji_part(cp):
    return _is_pictographic(cp) or 0x1F3FB <= cp <= 0x1F3FF or cp in (VS16, 0x20E3)


def _cp_name(cp):
    return f"U+{cp:04X} {unicodedata.name(chr(cp), 'UNNAMED')}"


def scan(text, kind, i18n=False):
    """kind: 'code' | 'prose' | 'other'. i18n relaxes style rules but never security ones."""
    findings = []
    line, last = 1, 0
    in_tag_flag = False
    for m in CANDIDATE_RE.finditer(text):  # plain ASCII text never enters the loop body
        i = m.start()
        line += text.count("\n", last, i)
        last = i
        cp = ord(text[i])
        prev = ord(text[i - 1]) if i else None
        nxt = ord(text[i + 1]) if i + 1 < len(text) else None
        if cp in BIDI:
            if not i18n or cp in range(0x202A, 0x202F) or cp in range(0x2066, 0x206A):
                findings.append((line, "bidi_control", _cp_name(cp), "delete it (Trojan Source, CVE-2021-42574)"))
            continue
        if 0xE0000 <= cp <= 0xE007F:
            if prev == BLACK_FLAG or in_tag_flag:  # subdivision flags such as England use tag sequences
                in_tag_flag = cp != TAG_CANCEL
                continue
            findings.append((line, "unicode_tag", _cp_name(cp), "delete it (invisible prompt injection)"))
            continue
        in_tag_flag = False
        if 0xE0100 <= cp <= 0xE01EF:
            findings.append((line, "variation_selector_supplement", _cp_name(cp), "delete it (hidden payload)"))
            continue
        if (cp < 0x20 and cp not in (0x09, 0x0A, 0x0D)) or cp == 0x7F:
            findings.append((line, "ascii_control", _cp_name(cp), "delete it"))
            continue
        if cp == 0xFEFF and i > 0:
            findings.append((line, "bom_mid_file", _cp_name(cp), "delete it"))
            continue
        if cp in INVISIBLE:
            findings.append((line, "invisible_char", _cp_name(cp), INVISIBLE[cp]))
            continue
        if cp == ZWJ:
            if not (prev is not None and nxt is not None and _is_emoji_part(prev) and _is_pictographic(nxt)) and not i18n:
                findings.append((line, "lone_zwj", _cp_name(cp), "delete it (only valid inside emoji sequences)"))
            continue
        if cp in (VS16, VS15):
            if prev is None or not (_is_pictographic(prev) or unicodedata.category(chr(prev)) == "So"
                                    or chr(prev) in "0123456789#*"):
                findings.append((line, "lone_variation_selector", _cp_name(cp), "delete it"))
            continue
        if i18n:
            continue
        if kind == "code" and cp in SPACES:
            findings.append((line, "exotic_space", _cp_name(cp), "use a normal space"))
        elif kind == "code" and cp in CODE_ONLY:
            findings.append((line, "code_typography", _cp_name(cp), CODE_ONLY[cp]))
        elif kind == "prose" and cp in (0x00AD, 0x2028, 0x2029):
            findings.append((line, "prose_invisible", _cp_name(cp), CODE_ONLY[cp]))
        elif kind == "prose" and cp in SPACES and cp != 0x00A0 and cp != 0x202F:
            findings.append((line, "exotic_space", _cp_name(cp), "use a normal space"))
    findings.extend(_nfc(text))
    return findings


def _nfc(text):
    if unicodedata.is_normalized("NFC", text):
        return []
    for n, ln in enumerate(text.splitlines(), 1):
        if not unicodedata.is_normalized("NFC", ln):
            return [(n, "not_nfc", "decomposed characters", "write accents as single precomposed characters (NFC)")]
    return [(1, "not_nfc", "decomposed characters", "normalize to NFC")]


SECURITY_RULES = {"bidi_control", "unicode_tag", "variation_selector_supplement", "ascii_control"}

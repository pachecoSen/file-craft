"""SessionStart: inject the always-on core rule (startup, resume, clear, compact, fork)."""
from common import ROOT, skipped_modules

RULE = ROOT / "rules" / "file-craft-core.md"


def run(data):
    if set(skipped_modules(data.get("cwd"))) >= {"read", "unicode", "size", "prose", "chat"}:
        return 0, "", None
    try:
        return 0, "", RULE.read_text(encoding="utf-8")
    except OSError:
        return 0, "", None

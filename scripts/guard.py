#!/usr/bin/env python3
"""file-craft hook entry point: guard.py read|write|bash|stop < hook-input.json

Exit 2 blocks with the stderr message. Any internal error fails open (exit 0) and is logged.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

EVENTS = {"read": "PreToolUse", "write": "PreToolUse", "bash": "PreToolUse", "stop": "Stop",
          "session": "SessionStart"}


def main(argv, stdin):
    sub = argv[1] if len(argv) > 1 else ""
    if sub not in EVENTS:
        print(f"usage: guard.py {{{'|'.join(EVENTS)}}}", file=sys.stderr)
        return 0
    try:
        data = json.loads(stdin or "{}")
        module = __import__(f"{sub}_guard")
        code, message, context = module.run(data)
    except Exception as exc:  # fail-open: a broken guard must never stop work
        try:
            from common import log_event
            log_event(sub, "internal_error", "allow", pattern=type(exc).__name__)
        except Exception:
            pass
        return 0
    if code == 2:
        print(message, file=sys.stderr)
        return 2
    if context:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": EVENTS[sub], "additionalContext": context}}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv, sys.stdin.read()))

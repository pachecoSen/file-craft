import json

from tests.helpers import GuardCase


class Session(GuardCase):
    def test_injects_core_rule_for_every_source(self):
        for source in ("startup", "resume", "clear", "compact", "fork"):
            code, _, out = self.call("session", {"source": source, "hook_event_name": "SessionStart"})
            self.assertEqual(code, 0)
            ctx = json.loads(out)["hookSpecificOutput"]
            self.assertEqual(ctx["hookEventName"], "SessionStart")
            self.assertIn("file-craft core rules", ctx["additionalContext"])
            self.assertLess(len(ctx["additionalContext"]), 2000)

    def test_kill_switch_all_silences_rule(self):
        (self.dir / ".file-craft-off").write_text("all")
        self.assertEqual(self.call("session", {"source": "startup"})[2], "")

    def test_partial_kill_switch_keeps_rule(self):
        (self.dir / ".file-craft-off").write_text("chat")
        self.assertIn("file-craft", self.call("session", {"source": "startup"})[2])

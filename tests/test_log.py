from tests.helpers import GuardCase  # noqa: I001  (puts scripts/ on sys.path first)
import json
import os
import stat
import time

from common import log_event


class Log(GuardCase):
    def test_no_free_text_and_0600(self):
        p = self.write_file("app.log", "secret sk-abcdef123456\n" * 2000)
        self.call("read", {"tool_input": {"file_path": p}})
        lp = self.dir / "log.jsonl"
        self.assertNotIn("sk-abc", lp.read_text())
        self.assertEqual(stat.S_IMODE(lp.stat().st_mode), 0o600)

    def test_snippet_opt_in_masks_secrets(self):
        os.environ["FILE_CRAFT_LOG_SNIPPET"] = "1"
        log_event("write", "r", "block", "a.md", 1, "p", snippet="token sk-abcdef123456 x")
        log_event("write", "r", "block", ".env", 1, "p", snippet="token sk-abcdef123456 x")
        rows = [json.loads(x) for x in (self.dir / "log.jsonl").read_text().splitlines()]
        self.assertIn("[masked]", rows[0]["snippet"])
        self.assertNotIn("snippet", rows[1])

    def test_rotation_drops_old_entries(self):
        lp = self.dir / "log.jsonl"
        old = json.dumps({"ts": int(time.time()) - 30 * 86400, "pad": "x" * 500})
        lp.write_text((old + "\n") * 2100)
        log_event("read", "fresh", "block")
        self.assertEqual([json.loads(x)["rule_id"] for x in lp.read_text().splitlines()], ["fresh"])

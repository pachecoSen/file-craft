"""Test isolation: temp log/state dirs, explicit modes, no kill-switch leakage."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import guard  # noqa: E402


class GuardCase(unittest.TestCase):
    modes = {"read": "block", "unicode": "block", "size": "block", "prose": "block", "chat": "block"}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.env = dict(os.environ)
        os.environ["FILE_CRAFT_LOG"] = str(self.dir / "log.jsonl")
        os.environ["FILE_CRAFT_STATE"] = str(self.dir / "state")
        os.environ.pop("FILE_CRAFT_SKIP", None)
        for k, v in self.modes.items():
            os.environ[f"FILE_CRAFT_MODE_{k.upper()}"] = v
        (self.dir / ".git").mkdir()  # stop kill-switch lookup at the temp dir

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.env)
        self.tmp.cleanup()

    def call(self, sub, payload):
        payload.setdefault("cwd", str(self.dir))
        payload.setdefault("session_id", "test")
        import io
        import contextlib
        err, out = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            code = guard.main(["guard.py", sub], json.dumps(payload))
        return code, err.getvalue(), out.getvalue()

    def write_file(self, name, text):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return str(p)

    def log_rules(self):
        lp = self.dir / "log.jsonl"
        if not lp.exists():
            return []
        return [json.loads(x)["rule_id"] for x in lp.read_text().splitlines()]

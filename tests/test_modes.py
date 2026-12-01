import os

from tests.helpers import GuardCase


class Modes(GuardCase):
    def big_read(self):
        p = self.write_file("app.log", "x\n" * 2000)
        return self.call("read", {"tool_input": {"file_path": p}})[0]

    def em_dash_write(self):
        return self.call("write", {"tool_input": {"file_path": str(self.dir / "n.md"), "content": "a \u2014 b\n"}})[0]

    def test_empty_marker_keeps_read_and_unicode(self):
        (self.dir / ".file-craft-off").write_text("")
        self.assertEqual(self.big_read(), 2)
        self.assertEqual(self.em_dash_write(), 0)

    def test_marker_modules(self):
        (self.dir / ".file-craft-off").write_text("read")
        self.assertEqual(self.big_read(), 0)
        self.assertEqual(self.em_dash_write(), 2)

    def test_marker_all(self):
        (self.dir / ".file-craft-off").write_text("all")
        self.assertEqual(self.big_read(), 0)

    def test_env_skip(self):
        os.environ["FILE_CRAFT_SKIP"] = "prose"
        self.assertEqual(self.em_dash_write(), 0)

    def test_default_modes_file(self):
        for k in ("READ", "UNICODE", "SIZE", "PROSE", "CHAT"):
            os.environ.pop(f"FILE_CRAFT_MODE_{k}")
        from common import load_json
        self.assertEqual(load_json("modes.json"),
                         {"read": "block", "unicode": "block", "size": "shadow", "prose": "shadow", "chat": "shadow"})
        self.assertEqual(self.em_dash_write(), 0)  # prose is shadow by default

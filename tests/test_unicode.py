from tests.helpers import GuardCase


class UnicodeGuard(GuardCase):
    def w(self, name, content):
        return self.call("write", {"tool_input": {"file_path": str(self.dir / name), "content": content}})

    def test_nbsp_in_yaml_blocked_with_line(self):
        code, err, _ = self.w("config.yaml", "a: 1\nport:\u00a080\n")
        self.assertEqual(code, 2)
        self.assertIn("L2", err)
        self.assertIn("U+00A0", err)

    def test_bidi_blocked_everywhere(self):
        for name in ("a.py", "notes.md", "data.csv", "locales/fr.json"):
            self.assertEqual(self.w(name, "x = 1 \u202e evil\n")[0], 2, name)

    def test_unicode_tag_blocked(self):
        self.assertEqual(self.w("notes.md", "hello \U000E0041 world\n")[0], 2)

    def test_tag_flag_sequence_allowed(self):
        england = "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"
        self.assertEqual(self.w("notes.md", f"Flag {england} ok\n")[0], 0)

    def test_zwj_emoji_kept_lone_zwj_blocked(self):
        self.assertEqual(self.w("notes.md", "dev \U0001F468\u200d\U0001F4BB here\n")[0], 0)
        self.assertEqual(self.w("notes.md", "api\u200dKey\n")[0], 2)

    def test_zwsp_blocked(self):
        self.assertEqual(self.w("a.py", "api\u200bKey = 1\n")[0], 2)

    def test_smart_quotes_in_code_blocked(self):
        code, err, _ = self.w("a.py", 'print(\u201chola\u201d)\n')
        self.assertEqual(code, 2)
        self.assertIn("code_typography", err)

    def test_spanish_text_untouched(self):
        txt = "\u00bfQu\u00e9 tal? \u00a1Bien! Ma\u00f1ana, canci\u00f3n, \u00abcita\u00bb.\n"
        self.assertEqual(self.w("notes.md", txt)[0], 0)
        self.assertEqual(self.w("a.py", "# " + txt)[0], 0)

    def test_nfd_blocked(self):
        self.assertEqual(self.w("notes.md", "cancio\u0301n\n")[0], 2)

    def test_i18n_relaxed_but_bidi_override_still_blocked(self):
        self.assertEqual(self.w("locales/fr.json", '{"a": "Prix\u00a0: 5\u00a0\u20ac \u201cok\u201d"}\n')[0], 0)
        self.assertEqual(self.w("locales/fa.json", '{"a": "x\u200cy \u200f"}\n')[0], 0)
        self.assertEqual(self.w("locales/fa.json", '{"a": "\u202ex"}\n')[0], 2)

    def test_ignore_marker_keeps_security(self):
        self.assertEqual(self.w("a.py", "# file-craft: ignore\nx = \u201cy\u201d\n")[0], 0)
        self.assertEqual(self.w("a.py", "# file-craft: ignore\nx = 1 \u202e\n")[0], 2)

    def test_edit_checks_new_string_only(self):
        p = self.write_file("legacy.py", "x = \u201cold\u201d\n")
        ok = self.call("write", {"tool_input": {"file_path": p, "old_string": "x =", "new_string": "y ="}})
        self.assertEqual(ok[0], 0)

    def test_ascii_control_blocked(self):
        self.assertEqual(self.w("a.sh", "echo \x1b[31m\n")[0], 2)

import os

from tests.helpers import GuardCase


class Budget(GuardCase):
    def w(self, name, content):
        return self.call("write", {"tool_input": {"file_path": str(self.dir / name), "content": content}})

    def test_readme_over_budget_asks_user(self):
        code, err, _ = self.w("README.md", "Line.\n" * 260)
        self.assertEqual(code, 2)
        self.assertIn("Pause and ask the user", err)

    def test_readme_within_budget(self):
        self.assertEqual(self.w("README.md", "Line.\n" * 150)[0], 0)

    def test_prd_budget_400(self):
        self.assertEqual(self.w("docs/PRD.md", "Line.\n" * 390)[0], 0)
        self.assertEqual(self.w("docs/PRD.md", "Line.\n" * 410)[0], 2)

    def test_code_counts_non_blank_and_allows_one_justified_retry(self):
        src = "x = 1\n\n" * 320
        first = self.w("svc.py", src)
        self.assertEqual(first[0], 2)
        self.assertIn("justification", first[1])
        self.assertEqual(self.w("svc.py", src)[0], 0)
        self.assertIn("size_override", self.log_rules())

    def test_blank_lines_do_not_count_in_code(self):
        self.assertEqual(self.w("svc.py", "x = 1\n\n\n" * 250)[0], 0)

    def test_tests_get_600(self):
        self.assertEqual(self.w("tests/test_x.py", "x = 1\n" * 550)[0], 0)

    def test_exempt_paths(self):
        for name in ("package-lock.json", "openapi.yaml", "migrations/001.sql", "fixtures/big.json", "CHANGELOG.md"):
            self.assertEqual(self.w(name, "x = 1\n" * 2000)[0], 0, name)

    def test_edit_on_legacy_file_small_fix_passes(self):
        p = self.write_file("legacy.py", "x = 1\n" * 900)
        r = self.call("write", {"tool_input": {"file_path": p, "old_string": "x = 1\n", "new_string": "x = 2\n"}})
        self.assertEqual(r[0], 0)

    def test_edit_that_crosses_budget_blocked(self):
        p = self.write_file("README.md", "Intro.\n" * 190)
        r = self.call("write", {"tool_input": {"file_path": p, "old_string": "Intro.\n", "new_string": "More.\n" * 30}})
        self.assertEqual(r[0], 2)

    def test_edit_big_jump_on_legacy_blocked(self):
        p = self.write_file("legacy.py", "x = 1\n" * 900)
        r = self.call("write", {"tool_input": {"file_path": p, "old_string": "x = 1\n", "new_string": "y = 2\n" * 60}})
        self.assertEqual(r[0], 2)

    def test_shadow_size_does_not_block(self):
        os.environ["FILE_CRAFT_MODE_SIZE"] = "shadow"
        self.assertEqual(self.w("README.md", "Line.\n" * 260)[0], 0)
        self.assertIn("size_budget_shadow", self.log_rules())

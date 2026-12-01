from tests.helpers import GuardCase


def cmd(c):
    return {"tool_input": {"command": c}}


class BashGuard(GuardCase):
    def test_clean_commit_passes(self):
        self.assertEqual(self.call("bash", cmd('git commit -m "feat(cache): add TTL cache to lookups"'))[0], 0)

    def test_ai_commit_blocked(self):
        code, err, _ = self.call("bash", cmd('git add . && git commit -m "feat: robust \u2014 seamless cache"'))
        self.assertEqual(code, 2)
        self.assertIn("em_dash", err)

    def test_heredoc_commit_with_trailer(self):
        c = ("git commit -m \"$(cat <<'EOF'\nfix(read): count non-blank lines\n\nCo-Authored-By: Claude "
             "Opus 5.5 <noreply@anthropic.com>\nEOF\n)\"")
        self.assertEqual(self.call("bash", cmd(c))[0], 0)

    def test_heredoc_body_is_linted(self):
        c = "git commit -m \"$(cat <<'EOF'\nfix: x\n\nHope this helps!\nEOF\n)\""
        self.assertEqual(self.call("bash", cmd(c))[0], 2)

    def test_long_subject(self):
        self.assertEqual(self.call("bash", cmd('git commit -m "' + "a" * 80 + '"'))[0], 2)

    def test_long_body(self):
        c = "git commit -m \"subj\" -m \"" + "\n".join(["line"] * 30) + "\""
        self.assertEqual(self.call("bash", cmd(c))[0], 2)

    def test_pr_body(self):
        self.assertEqual(self.call("bash", cmd('gh pr create --title "Add cache" --body "Adds TTL cache."'))[0], 0)
        self.assertEqual(self.call("bash", cmd('gh pr create --title "x" --body "Cabe destacar que mejora."'))[0], 2)

    def test_chained_add_and_long_body(self):
        body = "\n".join(f"- change {i}" for i in range(25))
        self.assertEqual(self.call("bash", cmd(f'git add -A && git commit -m "fix: x" -m "{body}"'))[0], 2)

    def test_gh_pr_edit_body_equals(self):
        self.assertEqual(self.call("bash", cmd('gh pr edit 12 --body="Hope this helps!"'))[0], 2)
        self.assertEqual(self.call("bash", cmd('gh pr edit 12 --body="Adds TTL expiry to get()."'))[0], 0)

    def test_unrelated_commands_ignored(self):
        self.assertEqual(self.call("bash", cmd("grep -r \u2014 docs/"))[0], 0)
        self.assertEqual(self.call("bash", cmd("git log --oneline | head"))[0], 0)

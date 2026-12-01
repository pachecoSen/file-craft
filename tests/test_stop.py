from tests.helpers import GuardCase  # noqa: I001  (puts scripts/ on sys.path first)
from unittest import mock

import stop_guard


def stop(msg, active=False):
    return {"last_assistant_message": msg, "stop_hook_active": active}


LONG = "El cambio mueve la validaci\u00f3n al middleware y deja el handler m\u00e1s corto. " * 20


class StopGuard(GuardCase):
    def test_clean_short_reply_passes_without_haiku(self):
        with mock.patch.object(stop_guard, "judge") as j:
            self.assertEqual(self.call("stop", stop("Listo. El bug estaba en verify.go:88."))[0], 0)
            j.assert_not_called()

    def test_regex_blocks(self):
        code, err, _ = self.call("stop", stop("\u00a1Excelente pregunta! El bug est\u00e1 en L8."))
        self.assertEqual(code, 2)
        self.assertIn("opening_flattery", err)

    def test_code_blocks_ignored(self):
        msg = "Cambio aplicado:\n\n```python\nx = 'a \u2014 b'  # Hope this helps\n```\n"
        self.assertEqual(self.call("stop", stop(msg))[0], 0)

    def test_max_two_blocks_per_turn(self):
        bad = "Cabe destacar que funciona."
        self.assertEqual(self.call("stop", stop(bad))[0], 2)
        self.assertEqual(self.call("stop", stop(bad, True))[0], 2)
        self.assertEqual(self.call("stop", stop(bad, True))[0], 0)
        self.assertEqual(self.call("stop", stop(bad, False))[0], 2)  # new turn resets

    def test_haiku_only_for_long_prose_and_once(self):
        with mock.patch.object(stop_guard, "judge", return_value=["forced_triad"]) as j:
            self.assertEqual(self.call("stop", stop(LONG))[0], 2)
            self.assertEqual(self.call("stop", stop(LONG, True))[0], 0)
            self.assertEqual(j.call_count, 1)

    def test_haiku_failure_fails_open(self):
        with mock.patch.object(stop_guard, "judge", return_value=None):
            self.assertEqual(self.call("stop", stop(LONG))[0], 0)
        self.assertIn("haiku_error", self.log_rules())

    def test_judge_parses_cli_output(self):
        fake = mock.Mock(returncode=0, stdout='```json\n{"verdict": "fail", "issues": ["hedging"]}\n```')
        with mock.patch("subprocess.run", return_value=fake):
            self.assertEqual(stop_guard.judge("x"), ["hedging"])
        with mock.patch("subprocess.run", side_effect=OSError):
            self.assertIsNone(stop_guard.judge("x"))

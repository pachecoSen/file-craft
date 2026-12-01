from tests.helpers import GuardCase  # noqa: I001  (puts scripts/ on sys.path first)
from unittest import mock

import read_guard


class FailOpen(GuardCase):
    def test_exception_exits_zero_and_logs(self):
        with mock.patch.object(read_guard, "run", side_effect=RuntimeError("boom")):
            self.assertEqual(self.call("read", {"tool_input": {"file_path": "/x"}})[0], 0)
        self.assertIn("internal_error", self.log_rules())

    def test_bad_json_exits_zero(self):
        import guard
        self.assertEqual(guard.main(["guard.py", "read"], "not json"), 0)

    def test_missing_file_passes(self):
        self.assertEqual(self.call("read", {"tool_input": {"file_path": str(self.dir / "nope.txt")}})[0], 0)

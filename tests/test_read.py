from tests.helpers import GuardCase


class ReadGuard(GuardCase):
    def test_small_file_passes(self):
        p = self.write_file("small.py", "x = 1\n" * 50)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}})[0], 0)

    def test_big_log_whole_read_blocked_with_advice(self):
        p = self.write_file("app.log", "INFO line\n" * 2000)
        code, err, _ = self.call("read", {"tool_input": {"file_path": p}})
        self.assertEqual(code, 2)
        self.assertIn("2000 lines", err)
        self.assertIn("offset=", err)

    def test_python_outline_returned(self):
        src = "".join(f"def f{i}():\n    return {i}\n\n" for i in range(150))
        p = self.write_file("mod.py", src)
        code, err, _ = self.call("read", {"tool_input": {"file_path": p}})
        self.assertEqual(code, 2)
        self.assertIn("L1-2 function f0", err)

    def test_markdown_outline(self):
        p = self.write_file("doc.md", "# Title\n" + "text\n" * 200 + "## Setup\n" + "text\n" * 200)
        code, err, _ = self.call("read", {"tool_input": {"file_path": p}})
        self.assertEqual(code, 2)
        self.assertIn("L202 ## Setup", err)

    def test_ranged_read_passes(self):
        p = self.write_file("app.log", "INFO line\n" * 2000)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p, "offset": 400, "limit": 50}})[0], 0)

    def test_offset_without_limit_reads_tail_only(self):
        p = self.write_file("big.json", "{}\n" * 8000)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p, "offset": 7995}})[0], 0)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p, "offset": 10}})[0], 2)

    def test_range_too_big_blocked(self):
        p = self.write_file("app.log", "INFO line\n" * 2000)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p, "offset": 1, "limit": 500}})[0], 2)

    def test_allow_large_counts_as_full(self):
        p = self.write_file("app.log", "INFO line\n" * 2000)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p, "limit": 50, "allow_large": True}})[0], 2)

    def test_byte_threshold(self):
        p = self.write_file("wide.txt", ("x" * 199 + "\n") * 200)  # 200 lines, 40 KB
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}})[0], 2)

    def test_minified_blocked_even_ranged(self):
        p = self.write_file("data.min.json", '{"a":' + '"x",' * 3000 + '"z":1}')
        code, err, _ = self.call("read", {"tool_input": {"file_path": p, "offset": 1, "limit": 1}})
        self.assertEqual(code, 2)
        self.assertIn("jq", err)

    def test_instruction_file_exempt_to_600(self):
        p = self.write_file("skill/SKILL.md", "line\n" * 450)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}})[0], 0)

    def test_file_scout_gets_more_room(self):
        p = self.write_file("big.txt", "line\n" * 500)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}})[0], 2)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}, "agent_type": "file-scout"})[0], 0)

    def test_plugin_namespaced_agent_type(self):
        p = self.write_file("big.txt", "line\n" * 500)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}, "agent_type": "file-craft:file-scout"})[0], 0)

    def test_images_and_pdf_pass(self):
        p = self.write_file("doc.pdf", "x\n" * 5000)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}})[0], 0)

    def test_delegation_hint_after_four_reads(self):
        p = self.write_file("big.log", "line\n" * 3000)
        outs = [self.call("read", {"tool_input": {"file_path": p, "offset": i * 100 + 1, "limit": 100}})[2]
                for i in range(4)]
        self.assertEqual(outs[:3], ["", "", ""])
        self.assertIn("file-scout", outs[3])

    def test_shadow_mode_logs_without_blocking(self):
        import os
        os.environ["FILE_CRAFT_MODE_READ"] = "shadow"
        p = self.write_file("app.log", "INFO\n" * 2000)
        self.assertEqual(self.call("read", {"tool_input": {"file_path": p}})[0], 0)
        self.assertIn("read_too_large", self.log_rules())

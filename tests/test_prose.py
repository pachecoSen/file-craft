from tests.helpers import GuardCase


class ProseGuard(GuardCase):
    def w(self, name, content):
        return self.call("write", {"tool_input": {"file_path": str(self.dir / name), "content": content}})

    def blocked(self, text, name="notes.md"):
        return self.w(name, text)[0] == 2

    def test_clean_text_passes(self):
        self.assertFalse(self.blocked("# Setup\n\nRun `make build`. It writes the binary to `bin/`.\n"))

    def test_em_dash(self):
        self.assertTrue(self.blocked("Fast \u2014 and safe.\n"))

    def test_em_dash_allowed_in_narrative(self):
        self.assertFalse(self.blocked("\u2014Hola \u2014dijo.\n", "narrative/cap1.md"))
        self.assertFalse(self.blocked("<!-- allow-em-dash -->\n\u2014Hola.\n"))

    def test_em_dash_inside_code_ignored(self):
        self.assertFalse(self.blocked("Use `a \u2014 b` here.\n\n```\nx \u2014 y\n```\n"))

    def test_negative_parallelism(self):
        self.assertTrue(self.blocked("No es solo una herramienta, es un cambio total.\n"))
        self.assertTrue(self.blocked("It's not just a tool, it's a shift.\n"))

    def test_flattery_and_closers(self):
        self.assertTrue(self.blocked("\u00a1Excelente pregunta! El bug est\u00e1 en L8.\n"))
        self.assertTrue(self.blocked("Listo.\n\nEspero que esto te ayude.\n"))
        self.assertTrue(self.blocked("Done.\n\nHope this helps!\n"))

    def test_announcers_and_summary(self):
        self.assertTrue(self.blocked("Cabe destacar que el cache expira.\n"))
        self.assertTrue(self.blocked("Text.\n\nEn resumen, funciona.\n"))
        self.assertTrue(self.blocked("Let's delve into it.\n"))

    def test_dense_words_need_two_hits(self):
        self.assertFalse(self.blocked("El dise\u00f1o es robusto ante fallos de red.\n"))
        self.assertTrue(self.blocked("Un sistema robusto y un ecosistema amplio.\n"))

    def test_bullet_term_spam(self):
        spam = "- **Speed:** fast.\n- **Safety:** safe.\n- **Scale:** big.\n"
        self.assertTrue(self.blocked(spam))
        self.assertFalse(self.blocked("- **Speed:** fast.\n- **Safety:** safe.\n"))

    def test_decorative_emoji(self):
        self.assertTrue(self.blocked("## \U0001F680 Deploy\n"))
        self.assertTrue(self.blocked("- \U0001F680 Deploy fast\n"))
        self.assertTrue(self.blocked("- **\u2705 Done**\n"))

    def test_requested_emoji_mid_line_allowed(self):
        self.assertFalse(self.blocked("- Ana \U0001F469\u200d\U0001F4BB frontend\n"))

    def test_spanish_register(self):
        self.assertTrue(self.blocked("Abre el fichero de config.\n"))
        self.assertFalse(self.blocked("La ganancia neta subi\u00f3 y mi padre lo revis\u00f3 en el m\u00f3vil.\n"))

    def test_code_files_skip_prose_rules(self):
        self.assertEqual(self.w("a.py", "# Cabe destacar: robust robust\n")[0], 0)

    def test_marker_quoted_in_inline_code_does_not_count(self):
        self.assertTrue(self.blocked("Use `<!-- allow-em-dash -->` to opt out. Fast \u2014 safe.\n"))

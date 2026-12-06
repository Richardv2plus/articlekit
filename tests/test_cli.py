# -*- coding: utf-8 -*-
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from articlekit.cli import main  # noqa: E402


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.md = os.path.join(self.tmp, "a.md")
        open(self.md, "w", encoding="utf-8").write(
            "# 标题\n\n他说——不行；真的。\n\n余弦 0.777。\n"
        )

    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(list(argv))
        return code, buf.getvalue()

    def test_tone_text_output(self):
        code, out = self.run_cli("tone", self.md)
        self.assertEqual(code, 0)
        self.assertIn("em dash", out)

    def test_tone_json(self):
        code, out = self.run_cli("tone", self.md, "--json")
        self.assertEqual(code, 0)
        self.assertIn('"verdict"', out)

    def test_lint_returns_nonzero_on_error(self):
        code, out = self.run_cli("lint", self.md)
        self.assertEqual(code, 1)
        self.assertIn("em dash", out)

    def test_figdemo_writes_file(self):
        out_png = os.path.join(self.tmp, "demo.png")
        code, _ = self.run_cli("figdemo", out_png)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.getsize(out_png) > 3000)

    def test_init_creates_template(self):
        d = os.path.join(self.tmp, "proj")
        code, out = self.run_cli("init", d)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(os.path.join(d, "article.md")))
        self.assertTrue(os.path.isdir(os.path.join(d, "img")))


if __name__ == "__main__":
    unittest.main()

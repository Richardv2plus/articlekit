# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from articlekit.check import evidence_check, lint, render  # noqa: E402


def write(tmp, name, text):
    p = os.path.join(tmp, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(text)
    return p


class TestCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_clean_article_passes(self):
        p = write(self.tmp, "a.md", "# 标题\n\n一段话，含 0.777 这个数。\n")
        probs = [x for x in lint(p) if x.level == "error"]
        self.assertEqual(probs, [])

    def test_dash_and_semicolon_are_errors(self):
        p = write(self.tmp, "b.md", "# 标题\n\n他说——然后；走。\n")
        msgs = " ".join(x.message for x in lint(p) if x.level == "error")
        self.assertIn("em dash", msgs)
        self.assertIn("semicolon", msgs)

    def test_missing_image_is_error(self):
        p = write(self.tmp, "c.md", "# 标题\n\n![图注](img/none.png)\n")
        probs = lint(p)
        self.assertTrue(any(x.level == "error" and "does not exist" in x.message for x in probs))

    def test_image_without_alt_warns(self):
        img = os.path.join(self.tmp, "img")
        os.makedirs(img, exist_ok=True)
        from PIL import Image

        Image.new("RGB", (40, 30), (200, 200, 200)).save(os.path.join(img, "a.png"))
        p = write(self.tmp, "d.md", "# 标题\n\n![](img/a.png)\n")
        probs = lint(p)
        self.assertTrue(any("no alt text" in x.message for x in probs))

    def test_figure_numbering_gap(self):
        img = os.path.join(self.tmp, "img")
        os.makedirs(img, exist_ok=True)
        from PIL import Image

        Image.new("RGB", (40, 30), (200, 200, 200)).save(os.path.join(img, "a.png"))
        p = write(self.tmp, "e.md",
                  "# 标题\n\n![图 1：甲](img/a.png)\n\n*图 3：丙*\n")
        probs = lint(p)
        self.assertTrue(any("not consecutive" in x.message for x in probs))

    def test_table_column_mismatch(self):
        p = write(self.tmp, "f.md", "# 标题\n\n| a | b |\n|---|---|\n| 1 | 2 | 3 |\n")
        probs = lint(p)
        self.assertTrue(any("cells" in x.message for x in probs))

    def test_evidence_rounding_flagged(self):
        text = "# 标题\n\n余弦 0.777，脸 68 px。\n"
        probs = evidence_check(text, {"sim": 0.78, "px": 68})
        self.assertTrue(any("0.78" in x.message for x in probs))
        self.assertFalse(any("68" in x.message for x in probs))

    def test_render_empty(self):
        self.assertIn("clean", render([]))


if __name__ == "__main__":
    unittest.main()

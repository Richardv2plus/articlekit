# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from articlekit.aitone import analyze, hanzi_count, render  # noqa: E402


CLEAN = """ComfyUI 跑 124 帧花了 219 秒。

我把 strength 从 0.99 调到 1.0，亮度从 161.4 掉到 146.7。
"""

AIISH = """在这个 AI 飞速发展的时代，我们不得不重新思考。

这不是一次简单的调参，而是一次范式转移：模型开始理解控制信号。

关键问题：为什么小脸必崩？原因如下：检测器抓不准，对齐一错，放大后错位被同样放大。
"""


class TestAitone(unittest.TestCase):
    def test_hanzi_count(self):
        self.assertEqual(hanzi_count("abc 中文 123"), 2)
        self.assertEqual(hanzi_count(""), 0)

    def test_clean_text_has_no_a_level(self):
        rep = analyze(CLEAN)
        self.assertEqual(rep.by_level("A"), [])
        self.assertEqual(rep.verdict, "clean")

    def test_detects_a_level_patterns(self):
        rep = analyze(AIISH)
        names = {i.name for i in rep.by_level("A")}
        self.assertIn("empty opener", names)
        self.assertIn("reframe clause", names)
        self.assertIn("signpost colon", names)

    def test_density_per_k(self):
        text = "、".join(["甲"] * 50)
        rep = analyze(text)
        item = [i for i in rep.items if i.name == "enumeration comma"][0]
        self.assertEqual(item.count, 49)
        self.assertAlmostEqual(item.per_k, 49 * 1000 / 50, places=2)

    def test_dash_and_semicolon_counts(self):
        rep = analyze("他说——不。然后；又走。")
        names = {i.name: i.count for i in rep.items}
        self.assertEqual(names["em dash"], 1)
        self.assertEqual(names["semicolon"], 1)

    def test_render_contains_verdict(self):
        out = render(analyze(AIISH))
        self.assertIn("verdict", out)
        self.assertIn("mechanical", out)


if __name__ == "__main__":
    unittest.main()

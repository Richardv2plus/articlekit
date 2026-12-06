# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from articlekit.mdparse import images, inline, parse, plain  # noqa: E402

MD = """# 标题

第一段有 **粗体** 和 `代码`。

## 二、实验

![图注文字](img/a.png)

| 项目 | 值 |
|---|---|
| 帧数 | 124 |
| 步数 | 8 |

- 第一条
- 第二条

1. 先做这个
2. 再做那个

```bash
python run.py --seed 42
```

*图 1：斜体图注*
"""


class TestMdparse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.blocks = parse(MD, self.tmp)

    def test_heading_levels(self):
        heads = [b for b in self.blocks if b.type == "heading"]
        self.assertEqual([h.level for h in heads], [1, 2])
        self.assertEqual(heads[0].text, "标题")

    def test_inline_runs(self):
        runs = inline("有 **粗体** 和 `代码`")
        self.assertTrue(any(r.get("bold") for r in runs))
        self.assertTrue(any(r.get("code") for r in runs))

    def test_image_path_resolved_relative_to_base(self):
        imgs = images(self.blocks)
        self.assertEqual(len(imgs), 1)
        self.assertTrue(imgs[0].path.endswith(os.path.join("img", "a.png")))
        self.assertEqual(imgs[0].alt, "图注文字")

    def test_table_shape(self):
        t = [b for b in self.blocks if b.type == "table"][0]
        self.assertEqual(t.header, ["项目", "值"])
        self.assertEqual(t.rows, [["帧数", "124"], ["步数", "8"]])

    def test_lists(self):
        self.assertEqual(len([b for b in self.blocks if b.type == "bullet_list"][0].items), 2)
        self.assertEqual(len([b for b in self.blocks if b.type == "numbered_list"][0].items), 2)

    def test_code_block_text(self):
        code = [b for b in self.blocks if b.type == "code"][0]
        self.assertEqual(code.text, "python run.py --seed 42")

    def test_caption_line(self):
        caps = [b for b in self.blocks if b.type == "caption"]
        self.assertEqual(caps[0].text, "图 1：斜体图注")

    def test_plain_strips_markup(self):
        out = plain("## 标题\n**粗体** 和 `代码` ![图](a.png)")
        self.assertNotIn("**", out)
        self.assertNotIn("##", out)
        self.assertNotIn("a.png", out)
        self.assertIn("粗体", out)


if __name__ == "__main__":
    unittest.main()

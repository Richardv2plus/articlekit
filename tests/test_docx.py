# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

try:
    import docx  # noqa: F401

    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

from articlekit.docxbuild import from_markdown  # noqa: E402

MD = """# 验收实录：19 条只有 13 条过线

第一段有 **粗体** 和 `行内代码`。

## 一、数据

![图 1：柱状图](img/a.png)

| 项目 | 值 |
|---|---|
| 脸宽 | 68 px |
| 余弦 | 0.777 |

- 第一条
- 第二条

```bash
python run.py --seed 42
```

## 二、结论

收尾一段。
"""


@unittest.skipUnless(HAS_DOCX, "需要 python-docx")
class TestDocx(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        img_dir = os.path.join(self.tmp, "img")
        os.makedirs(img_dir, exist_ok=True)
        from PIL import Image

        Image.new("RGB", (320, 200), (240, 240, 240)).save(os.path.join(img_dir, "a.png"))
        self.md = os.path.join(self.tmp, "a.md")
        open(self.md, "w", encoding="utf-8").write(MD)
        self.out = os.path.join(self.tmp, "a.docx")

    def test_build_and_read_back(self):
        from docx import Document

        from_markdown(self.md, self.out)
        self.assertTrue(os.path.getsize(self.out) > 5000)
        doc = Document(self.out)
        texts = [p.text for p in doc.paragraphs]
        joined = "\n".join(texts)
        self.assertIn("验收实录", joined)
        self.assertIn("粗体", joined)
        self.assertIn("行内代码", joined)
        self.assertIn("python run.py --seed 42", joined)
        self.assertIn("图 1：柱状图", joined)
        self.assertEqual(len(doc.inline_shapes), 1)
        self.assertEqual(len(doc.tables), 1)
        self.assertEqual(doc.tables[0].rows[1].cells[1].text, "68 px")

    def test_bold_run_preserved(self):
        from docx import Document

        from_markdown(self.md, self.out)
        doc = Document(self.out)
        bold_texts = [r.text for p in doc.paragraphs for r in p.runs if r.bold]
        self.assertIn("粗体", bold_texts)

    def test_missing_image_renders_placeholder(self):
        from docx import Document

        md = os.path.join(self.tmp, "b.md")
        open(md, "w", encoding="utf-8").write("# 标题\n\n![图 1：缺](img/none.png)\n")
        out = os.path.join(self.tmp, "b.docx")
        from_markdown(md, out)
        doc = Document(out)
        self.assertTrue(any("missing image" in p.text for p in doc.paragraphs))


if __name__ == "__main__":
    unittest.main()

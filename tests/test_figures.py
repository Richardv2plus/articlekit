# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from articlekit.figures import RED, Canvas, font, linspace  # noqa: E402


class TestFigures(unittest.TestCase):
    def test_linspace_endpoints(self):
        xs = linspace(0, 10, 5)
        self.assertEqual(xs[0], 0)
        self.assertAlmostEqual(xs[-1], 10)
        self.assertEqual(linspace(3, 9, 1), [3])

    def test_font_loads(self):
        f = font(24)
        self.assertIsNotNone(f)

    def test_hline_lands_on_expected_pixel(self):
        c = Canvas(800, 600)
        ax = c.axes((0, 1), (0, 1), box=(100, 500, 700, 100))
        ax.hline(0.5, color=RED, label=None)
        expected_y = int(round(500 - (500 - 100) * 0.5))
        pixel = c.im.getpixel((400, expected_y))
        self.assertEqual(pixel, RED)

    def test_line_endpoints_drawn(self):
        c = Canvas(800, 600)
        ax = c.axes((0, 10), (0, 10), box=(100, 500, 700, 100))
        ax.line([(0, 0), (10, 10)], markers=False)
        self.assertNotEqual(c.im.getpixel((400, 300)), (252, 251, 248))

    def test_save_png(self):
        tmp = tempfile.mkdtemp()
        c = Canvas(600, 400, "标题")
        ax = c.axes((0, 1), (0, 1))
        ax.line([(0, 0), (1, 1)])
        path = os.path.join(tmp, "a.png")
        c.save(path)
        self.assertTrue(os.path.getsize(path) > 2000)

    def test_save_jpg(self):
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "a.jpg")
        Canvas(400, 300, "标题").save(path)
        self.assertTrue(path.endswith(".jpg") and os.path.getsize(path) > 1000)


if __name__ == "__main__":
    unittest.main()

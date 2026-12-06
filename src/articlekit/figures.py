# -*- coding: utf-8 -*-
"""Figures: hand-drawn axes on PIL, 2x output, CJK font picked automatically.

Why not matplotlib: CJK fonts, minus signs and export sizes all need
re-configuring every time, while article figures are only lines, bars,
dots and threshold lines. Here the pixel coordinates are computed directly.

    from articlekit.figures import Canvas
    c = Canvas(1800, 1000, "title states the conclusion", "subtitle explains axes")
    ax = c.axes((20, 75), (0.4, 0.9), xlabel="face width px", ylabel="cosine")
    ax.hline(0.8, label="pass line 0.8")
    ax.line([(22, 0.573), (68, 0.777)], label_points=True)
    c.save("out.png")
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

INK = (32, 32, 32)
GREY = (110, 110, 110)
GRID = (228, 228, 228)
RED = (223, 45, 45)
BLUE = (45, 120, 205)
ORANGE = (235, 140, 30)
GREEN = (60, 155, 90)

_FONT_CANDIDATES = [
    ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"),
    ("/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/PingFang.ttc"),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
     "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
     "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
]


@lru_cache(maxsize=32)
def font(size: int, bold: bool = False):
    for bold_path, regular_path in _FONT_CANDIDATES:
        path = bold_path if bold else regular_path
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


@dataclass
class Axes:
    canvas: "Canvas"
    box: tuple[int, int, int, int]      # x0, y0, x1, y1 in pixels, y0 at the bottom
    xlim: tuple[float, float]
    ylim: tuple[float, float]

    def _px(self, x: float) -> float:
        x0, _, x1, _ = self.box
        lo, hi = self.xlim
        return x0 + (x1 - x0) * (x - lo) / (hi - lo)

    def _py(self, y: float) -> float:
        _, y0, _, y1 = self.box
        lo, hi = self.ylim
        return y0 - (y0 - y1) * (y - lo) / (hi - lo)

    # --- axes ---
    def ticks(self, xticks=None, yticks=None, xfmt="%.2g", yfmt="%.2f", size=22):
        d = self.canvas.draw
        x0, y0, x1, _ = self.box
        if xticks:
            for v in xticks:
                X = self._px(v)
                d.line([(X, y0), (X, y0 + 10)], fill=INK, width=2)
                d.text((X - 14, y0 + 18), xfmt % v, font=self.canvas.font(size), fill=INK)
        if yticks:
            for v in yticks:
                Y = self._py(v)
                d.line([(x0 - 10, Y), (x0, Y)], fill=INK, width=2)
                d.text((x0 - 78, Y - 13), yfmt % v, font=self.canvas.font(size), fill=INK)

    def gridlines(self, xticks=None, yticks=None):
        d = self.canvas.draw
        x0, y0, x1, y1 = self.box
        for v in xticks or []:
            X = self._px(v)
            d.line([(X, y0), (X, y1)], fill=GRID, width=2)
        for v in yticks or []:
            Y = self._py(v)
            d.line([(x0, Y), (x1, Y)], fill=GRID, width=2)

    # --- data ---
    def line(self, points, color=BLUE, width=5, markers=True, label_points=False,
             labels=None, size=24):
        d = self.canvas.draw
        pts = [(self._px(x), self._py(y)) for x, y in points]
        if len(pts) > 1:
            d.line(pts, fill=color, width=width, joint="curve")
        if markers:
            for (X, Y) in pts:
                d.ellipse([X - 8, Y - 8, X + 8, Y + 8], fill=color, outline=INK)
        if label_points:
            for (x, y), (X, Y) in zip(points, pts):
                txt = labels.get(len(pts), None) if isinstance(labels, dict) else None
                txt = ("%.2f" % y) if txt is None else txt
                d.text((X - 16, Y - 44), txt, font=self.canvas.font(size, True), fill=INK)
        return pts

    def scatter(self, points, color=BLUE, radius=9, size=19, dx=13, dy=-11,
                names=None, colors=None, flip_after=None):
        """flip_after: past this x, draw the label to the left so it stays on canvas."""
        d = self.canvas.draw
        for i, (x, y) in enumerate(points):
            X, Y = self._px(x), self._py(y)
            fill = colors[i] if colors else color
            d.ellipse([X - radius, Y - radius, X + radius, Y + radius],
                      fill=fill, outline=INK)
            if names:
                label = names[i]
                if flip_after is not None and x >= flip_after:
                    tw = d.textlength(label, font=self.canvas.font(size))
                    d.text((X - dx - tw, Y + dy), label, font=self.canvas.font(size), fill=INK)
                else:
                    d.text((X + dx, Y + dy), label, font=self.canvas.font(size), fill=INK)

    def bars(self, xs, heights, colors=None, width_ratio=0.62, value_fmt="%.2f",
             label_size=19, names=None, extra_lines=None):
        d = self.canvas.draw
        x0, y0, x1, _ = self.box
        step = (x1 - x0) / max(1, len(xs))
        bw = step * width_ratio
        for i, h in enumerate(heights):
            X = x0 + step * i
            col = (colors[i] if colors else BLUE)
            d.rectangle([X + (step - bw) / 2, self._py(h), X + (step + bw) / 2, y0], fill=col)
            d.text((X + 6, self._py(h) - 26), value_fmt % h, font=self.canvas.font(label_size), fill=INK)
            if names:
                d.text((X + 4, y0 + 12), names[i], font=self.canvas.font(label_size), fill=INK)
            if extra_lines and extra_lines[i] is not None:
                frac = extra_lines[i]
                LX = X + step - 8
                d.line([(LX, y0), (LX, y0 - (y0 - self.box[3]) * frac)], fill=(140, 140, 140), width=4)

    def hline(self, y, color=RED, label=None, width=3, dash=False):
        d = self.canvas.draw
        x0, y0, x1, _ = self.box
        Y = self._py(y)
        if dash:
            for X in range(int(x0), int(x1), 18):
                d.line([(X, Y), (X + 9, Y)], fill=color, width=width)
        else:
            d.line([(x0, Y), (x1, Y)], fill=color, width=width)
        if label:
            d.text((x1 - 200, Y - 36), label, font=self.canvas.font(23, True), fill=color)

    def vline(self, x, color=INK, label=None, width=2):
        d = self.canvas.draw
        _, y0, _, y1 = self.box
        X = self._px(x)
        d.line([(X, y0), (X, y1)], fill=color, width=width)
        if label:
            d.text((X + 8, y1 + 6), label, font=self.canvas.font(21), fill=color)

    def text(self, x: float, y: float, s: str, color=INK, size=22, bold=False):
        self.canvas.draw.text((self._px(x), self._py(y)), s,
                              font=self.canvas.font(size, bold), fill=color)


class Canvas:
    def __init__(self, width=1800, height=1000, title=None, subtitle=None,
                 bg=(252, 251, 248)):
        self.im = Image.new("RGB", (width, height), bg)
        self.draw = ImageDraw.Draw(self.im)
        self.width, self.height = width, height
        self.font = font
        if title:
            self._fit_text(title, 110, 40, 42, True)
        if subtitle:
            self._fit_text(subtitle, 110, 100, 25, False, color=GREY)

    def _fit_text(self, s: str, x: int, y: int, size: int, bold: bool,
                  color=INK, min_size: int = 15) -> None:
        """Draw text, shrinking the font until it fits the canvas width."""
        limit = self.width - x - 40
        while size > min_size:
            f = font(size, bold)
            if self.draw.textlength(s, font=f) <= limit:
                break
            size -= 2
        self.draw.text((x, y), s, font=font(size, bold), fill=color)

    def axes(self, xlim, ylim, box=None, xlabel=None, ylabel=None) -> Axes:
        if box is None:
            box = (200, self.height - 150, self.width - 220, 200)
        x0, y0, x1, y1 = box
        self.draw.line([(x0, y0), (x1, y0)], fill=INK, width=3)
        self.draw.line([(x0, y0), (x0, y1)], fill=INK, width=3)
        if xlabel:
            self.draw.text((x1 - 40, y0 + 62), xlabel, font=font(26), fill=INK)
        if ylabel:
            self.draw.text((x0 - 88, y1 - 46), ylabel, font=font(26), fill=INK)
        return Axes(self, (x0, y0, x1, y1), xlim, ylim)

    def note(self, s: str, color=GREY, size=24):
        self._fit_text(s, 116, self.height - 88, size, False, color=color, min_size=16)

    def save(self, path: str, quality: int = 94) -> str:
        os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
        if path.lower().endswith((".jpg", ".jpeg")):
            self.im.save(path, quality=quality)
        else:
            self.im.save(path)
        return path


def linspace(lo: float, hi: float, n: int) -> list[float]:
    if n <= 1:
        return [lo]
    step = (hi - lo) / (n - 1)
    return [lo + step * i for i in range(n)]

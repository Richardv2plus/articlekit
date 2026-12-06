# -*- coding: utf-8 -*-
"""Pre-publish lint: images, captions, numbering, hard limits, numbers vs evidence."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

from .mdparse import parse, plain

DASH = re.compile(r"——|—")
SEMI = re.compile(r"；")
FIGREF = re.compile(r"(?:图|Figure|Fig\.)\s*(\d+)", re.I)
NUM = re.compile(r"-?\d+(?:\.\d+)?")


@dataclass
class Problem:
    level: str      # error / warn / info
    where: str
    message: str


def _walk_numbers(obj, path="") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += _walk_numbers(v, "%s.%s" % (path, k) if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += _walk_numbers(v, "%s[%d]" % (path, i))
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        out.append((path, str(obj)))
    return out


def lint(md_path: str, image_width_mm: float = 160.0) -> list[Problem]:
    with open(md_path, encoding="utf-8") as fh:
        text = fh.read()
    base = os.path.dirname(os.path.abspath(md_path))
    blocks = parse(text, base)
    probs: list[Problem] = []

    # 1 hard limits: em dash and semicolon
    if DASH.search(text):
        probs.append(Problem("error", "document", "found %d em dash(es), remove them all"
                             % len(DASH.findall(text))))
    if SEMI.search(text):
        probs.append(Problem("error", "document", "found %d semicolon(s), split into two sentences"
                             % len(SEMI.findall(text))))

    # 2 images: file exists, caption, numbering
    imgs = [b for b in blocks if b.type == "image"]
    if not imgs:
        probs.append(Problem("warn", "document", "no figures at all"))
    for b in imgs:
        if not os.path.exists(b.path):
            probs.append(Problem("error", b.path, "image file does not exist"))
        if not b.alt.strip():
            probs.append(Problem("warn", b.path, "no alt text, so the docx gets no caption"))

    refs = [int(n) for n in FIGREF.findall(plain(text))]
    if refs and sorted(set(refs)) != list(range(1, max(refs) + 1)):
        probs.append(Problem("warn", "captions", "figure numbers are not consecutive: %s" % sorted(set(refs))))
    if refs and len(imgs) != max(refs):
        probs.append(Problem("warn", "captions", "text references figure %d but only %d images exist"
                             % (max(refs), len(imgs))))

    # 3 table column counts
    for b in blocks:
        if b.type == "table":
            ncol = len(b.header)
            for i, row in enumerate(b.rows, 1):
                if len(row) != ncol:
                    probs.append(Problem("error", "table row %d" % i,
                                         "%d cells vs %d header cells" % (len(row), ncol)))
                    break

    # 4 title length and overlong paragraphs
    for b in blocks:
        if b.type == "heading" and b.level == 1 and len(b.text) > 42:
            probs.append(Problem("info", "title", "title is %d chars, wraps to three lines on mobile" % len(b.text)))
        if b.type == "paragraph":
            n = len(re.findall(r"[\u4e00-\u9fff]", b.text))
            if n > 220:
                probs.append(Problem("info", "paragraph", "one paragraph of %d hanzi, consider splitting" % n))

    # 5 image width vs text width
    if imgs:
        try:
            from PIL import Image

            w, h = Image.open(imgs[0].path).size
            if image_width_mm > 170:
                probs.append(Problem("info", "image", "%.0fmm wide exceeds the 170mm A4 text width" % image_width_mm))
            if h / w > 1.5:
                probs.append(Problem("info", os.path.basename(imgs[0].path),
                                     "portrait image, %.0fmm wide will overflow one page" % image_width_mm))
        except Exception:
            pass

    return probs


def evidence_check(text: str, evidence: dict, min_len: int = 2) -> list[Problem]:
    """Every number in the evidence file must appear verbatim in the text."""
    probs: list[Problem] = []
    body = plain(text)
    for path, value in _walk_numbers(evidence):
        if len(value.replace("-", "").replace(".", "")) < min_len:
            continue
        if value not in body:
            probs.append(Problem("warn", path, "evidence value %s is missing from the text (rounded or typo?)" % value))
    return probs


def render(probs: list[Problem]) -> str:
    if not probs:
        return "clean: no em dash, no semicolon, all images present, numbers consecutive, tables aligned."
    order = {"error": 0, "warn": 1, "info": 2}
    probs = sorted(probs, key=lambda p: order.get(p.level, 3))
    lines = []
    for p in probs:
        tag = {"error": "ERROR", "warn": "WARN", "info": "INFO"}[p.level]
        lines.append("[%s] %s: %s" % (tag, p.where, p.message))
    return "\n".join(lines)


def load_evidence(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)

# -*- coding: utf-8 -*-
"""交付前自查：图片、图注、编号、硬指标、数字与证据文件对齐。"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

from .mdparse import parse, plain

DASH = re.compile(r"——|—")
SEMI = re.compile(r"；")
FIGREF = re.compile(r"图\s*(\d+)")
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

    # 1 硬指标：破折号和分号
    if DASH.search(text):
        probs.append(Problem("error", "全文", "出现破折号 %d 处，中文技术文章里一律换掉"
                             % len(DASH.findall(text))))
    if SEMI.search(text):
        probs.append(Problem("error", "全文", "出现分号 %d 处，拆成两句或换成逗号"
                             % len(SEMI.findall(text))))

    # 2 图：文件存在、有图注、编号连续
    imgs = [b for b in blocks if b.type == "image"]
    if not imgs:
        probs.append(Problem("warn", "全文", "没有任何插图"))
    for b in imgs:
        if not os.path.exists(b.path):
            probs.append(Problem("error", b.path, "图片文件不存在"))
        if not b.alt.strip():
            probs.append(Problem("warn", b.path, "图片没有 alt，Word 里就没有图注"))

    refs = [int(n) for n in FIGREF.findall(plain(text))]
    if refs and sorted(set(refs)) != list(range(1, max(refs) + 1)):
        probs.append(Problem("warn", "图注", "图号不连续：%s" % sorted(set(refs))))
    if refs and len(imgs) != max(refs):
        probs.append(Problem("warn", "图注", "文中出现到图 %d，实际只有 %d 张插图"
                             % (max(refs), len(imgs))))

    # 3 表格每行列数
    for b in blocks:
        if b.type == "table":
            ncol = len(b.header)
            for i, row in enumerate(b.rows, 1):
                if len(row) != ncol:
                    probs.append(Problem("error", "表格第 %d 行" % i,
                                         "列数 %d 与表头 %d 不一致" % (len(row), ncol)))
                    break

    # 4 标题长度、超长段落
    for b in blocks:
        if b.type == "heading" and b.level == 1 and len(b.text) > 42:
            probs.append(Problem("info", "标题", "标题 %d 字，手机端会折成三行" % len(b.text)))
        if b.type == "paragraph":
            n = len(re.findall(r"[\u4e00-\u9fff]", b.text))
            if n > 220:
                probs.append(Problem("info", "段落", "一段 %d 汉字，建议拆成两段" % n))

    # 5 图片宽度会不会超出正文宽度
    if imgs:
        try:
            from PIL import Image

            w, h = Image.open(imgs[0].path).size
            if image_width_mm > 170:
                probs.append(Problem("info", "图片", "图宽 %.0fmm 超过 A4 正文宽 170mm" % image_width_mm))
            if h / w > 1.5:
                probs.append(Problem("info", os.path.basename(imgs[0].path),
                                     "竖图，按 %.0fmm 宽插入会超过一页高度" % image_width_mm))
        except Exception:
            pass

    return probs


def evidence_check(text: str, evidence: dict, min_len: int = 2) -> list[Problem]:
    """证据文件里的每个数字都必须能在正文里找到原样写法。"""
    probs: list[Problem] = []
    body = plain(text)
    for path, value in _walk_numbers(evidence):
        if len(value.replace("-", "").replace(".", "")) < min_len:
            continue
        if value not in body:
            probs.append(Problem("warn", path, "证据值 %s 没在正文出现（可能是四舍五入或写错）" % value))
    return probs


def render(probs: list[Problem]) -> str:
    if not probs:
        return "自查通过：破折号 0，分号 0，图片齐，图号连续，表格列数一致。"
    order = {"error": 0, "warn": 1, "info": 2}
    probs = sorted(probs, key=lambda p: order.get(p.level, 3))
    lines = []
    for p in probs:
        tag = {"error": "错误", "warn": "提醒", "info": "参考"}[p.level]
        lines.append("[%s] %s：%s" % (tag, p.where, p.message))
    return "\n".join(lines)


def load_evidence(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)

# -*- coding: utf-8 -*-
"""命令行入口：articlekit <command>"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

from . import __version__


def cmd_tone(args) -> int:
    from .aitone import analyze, render

    with open(args.path, encoding="utf-8") as fh:
        text = fh.read()
    rep = analyze(text)
    if args.json:
        print(json.dumps({
            "chars": rep.chars,
            "verdict": rep.verdict,
            "items": [
                {"level": i.level, "name": i.name, "count": i.count,
                 "per_k": i.per_k, "baseline": i.baseline}
                for i in rep.items
            ],
        }, ensure_ascii=False, indent=1))
    else:
        print(render(rep, max_hits=args.max_hits))
    return 0


def cmd_lint(args) -> int:
    from .check import evidence_check, lint, load_evidence, render

    probs = lint(args.path, image_width_mm=args.image_width)
    if args.evidence:
        with open(args.path, encoding="utf-8") as fh:
            text = fh.read()
        probs += evidence_check(text, load_evidence(args.evidence))
    print(render(probs))
    return 1 if any(p.level == "error" for p in probs) else 0


def cmd_docx(args) -> int:
    from .docxbuild import from_markdown

    out = from_markdown(args.md, args.out, image_width_mm=args.image_width,
                        page_numbers=not args.no_page_numbers)
    size = os.path.getsize(out) / 1024
    print("%s  %.0f KB" % (out, size))
    return 0


def cmd_init(args) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    tpl = os.path.join(here, "templates", "article.md")
    os.makedirs(os.path.join(args.dir, "img"), exist_ok=True)
    dst = os.path.join(args.dir, "article.md")
    if os.path.exists(dst) and not args.force:
        print("已存在 %s，加 --force 覆盖" % dst)
        return 1
    shutil.copyfile(tpl, dst)
    print(dst)
    return 0


def cmd_figdemo(args) -> int:
    from .figures import BLUE, GREEN, RED, Canvas

    c = Canvas(1600, 900, "图表风格演示", "折线 / 散点 / 阈值线 / 数值标注")
    ax = c.axes((0, 100), (0.4, 0.9), xlabel="横轴", ylabel="纵轴")
    ax.gridlines([0, 25, 50, 75, 100], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    ax.hline(0.8, color=RED, label="合格线 0.8")
    ax.ticks([0, 25, 50, 75, 100], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    pts = [(0, 0.45), (25, 0.58), (50, 0.66), (75, 0.72), (100, 0.79)]
    ax.line(pts, color=BLUE, label_points=True)
    ax.scatter([(20, 0.80), (60, 0.62)], color=GREEN, names=["A", "B"])
    c.note("散点是单条产物，折线是把目标缩到不同尺寸后的均值")
    print(c.save(args.out))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="articlekit", description="中文技术文章工具链")
    ap.add_argument("--version", action="version", version="articlekit " + __version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("tone", help="AI 味检测（只检测不改写）")
    p.add_argument("path")
    p.add_argument("--json", action="store_true")
    p.add_argument("--max-hits", type=int, default=4)
    p.set_defaults(func=cmd_tone)

    p = sub.add_parser("lint", help="交付前自查")
    p.add_argument("path")
    p.add_argument("--evidence", help="证据 JSON，逐个数字核对是否写进正文")
    p.add_argument("--image-width", type=float, default=160.0)
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("docx", help="Markdown 转 Word")
    p.add_argument("md")
    p.add_argument("out")
    p.add_argument("--image-width", type=float, default=160.0)
    p.add_argument("--no-page-numbers", action="store_true")
    p.set_defaults(func=cmd_docx)

    p = sub.add_parser("init", help="建一个文章目录")
    p.add_argument("dir")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("figdemo", help="出风格演示图，验证字体和依赖")
    p.add_argument("out")
    p.set_defaults(func=cmd_figdemo)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

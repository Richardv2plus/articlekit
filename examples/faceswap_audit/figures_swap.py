#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""案例：19 条换脸产物的验收图（只用 data/ 里的 JSON，不需要视频素材）。

    python examples/faceswap_audit/figures_swap.py            # 输出到 out/
    python examples/faceswap_audit/figures_swap.py out_dir

数据来源见 README，量测脚本是 measure_swap.py（需要 ffmpeg + insightface）。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))

from articlekit.figures import BLUE, GREEN, GREY, INK, ORANGE, RED, Canvas, linspace  # noqa: E402

DATA = os.path.join(HERE, "data")


def load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as fh:
        return json.load(fh)


def color_for(v: float):
    return GREEN if v >= 0.75 else (ORANGE if v >= 0.6 else RED)


def fig_bars(clips, out):
    keys = sorted([k for k in clips if k != "S1_full"]) + ["S1_full"]
    c = Canvas(1850, 900, "19 条逐条验收：13 条过 0.75，3 条连 0.3 都不到",
               "彩色柱＝与批次主脸的余弦中位；灰竖线＝人脸检出率")
    ax = c.axes((0, 1), (0, 1), box=(120, 750, 1700, 170))
    ax.gridlines([], [0.25, 0.5, 0.75, 1.0])
    ax.hline(0.75, color=RED, label="0.75 可用线")
    ax.ticks([], [0, 0.25, 0.5, 0.75, 1.0])
    vals = [clips[k]["cos_cons_med"] for k in keys]
    rates = [clips[k]["det_rate"] / 100.0 for k in keys]
    ax.bars(list(range(len(keys))), vals, colors=[color_for(v) for v in vals],
            names=[k.replace("S1_full", "full") for k in keys], extra_lines=rates)
    c.note("S03 检出率只有 7.7%，等于全片几乎没换")
    return c.save(out)


def fig_quadrant(clips, out):
    c = Canvas(1700, 1100, "覆盖率与相似度是两件事：S01 只换了 3 帧，那 3 帧全过线",
               "横轴＝人脸检出率，纵轴＝与批次主脸的余弦中位")
    ax = c.axes((0, 100), (0.1, 0.95), box=(170, 950, 1530, 180))
    ax.vline(70, color=(190, 190, 190))
    ax.hline(0.75, color=RED)
    ax.ticks([0, 25, 50, 75, 100], [0.2, 0.4, 0.6, 0.75, 0.9], xfmt="%.0f%%")
    # 只给"有问题"的点打标签，右上角那一簇用一句话交代，避免标签互相压住
    interesting = [(k, v) for k, v in clips.items()
                   if v["cos_cons_med"] < 0.75 or v["det_rate"] < 70]
    pts = [(v["det_rate"], v["cos_cons_med"]) for _, v in interesting]
    ax.scatter(pts, colors=[color_for(v["cos_cons_med"]) for _, v in interesting],
               names=[k.replace("S1_full", "full") for k, _ in interesting])
    rest = len(clips) - len(interesting)
    ax.text(6, 0.93, "其余 %d 条都落在右上角" % rest, color=GREY, size=21)
    return c.save(out)


def fig_pxcos(clips, out):
    c = Canvas(1750, 980, "脸宽与余弦相关 0.56：30px 以下三条全灭，35px 以上中位 0.88",
               "每点一条产物，横轴＝脸宽中位，纵轴＝与主脸余弦中位")
    ax = c.axes((0, 190), (0, 1), box=(190, 830, 1530, 180))
    ax.gridlines([40, 80, 120, 160], [0.2, 0.4, 0.6, 0.8])
    ax.hline(0.75, color=RED)
    ax.ticks([0, 40, 80, 120, 160], [0, 0.2, 0.4, 0.6, 0.75, 0.8, 1.0], xfmt="%.0f")
    pts = [(v["face_px"], v["cos_cons_med"]) for v in clips.values() if v["face_px"]]
    keep = [k for k, v in clips.items() if v["face_px"]]
    ax.scatter(pts, colors=[color_for(v["cos_cons_med"]) for v in clips.values() if v["face_px"]],
               names=[k.replace("S1_full", "full") for k in keep], flip_after=150)
    return c.save(out)


def fig_timeline(curve, out):
    vals = [r["cos"] for r in curve]
    c = Canvas(1800, 860, "S12 逐帧：13 个采样点全在 0.75 以上，波动 %.2f"
               % (max(vals) - min(vals)),
               "参照＝批次主脸，采样间隔 0.25 秒")
    ax = c.axes((0, max(r["t"] for r in curve)), (0.5, 1.0), box=(200, 720, 1580, 190))
    ax.gridlines([], [0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.hline(0.75, color=RED, label="0.75 可用线")
    ax.ticks([], [0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0])
    ax.line([(r["t"], r["cos"]) for r in curve], color=BLUE)
    c.note("最低 %.2f（%.2f 秒），最高 %.2f（%.2f 秒）"
           % (min(vals), curve[vals.index(min(vals))]["t"],
              max(vals), curve[vals.index(max(vals))]["t"]))
    return c.save(out)


def fig_curve(numbers, out):
    curve = numbers["curve"]
    c = Canvas(1800, 1020, "把同一张脸缩到七档：0.8 这条线一次都没摸到",
               "源脸固定 young_a（471px），只改目标脸在画面里的像素宽度")
    ax = c.axes((15, 75), (0.4, 0.9), box=(220, 870, 1540, 210))
    ax.gridlines([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    ax.hline(0.8, color=RED, label="常用合格线 0.8")
    ax.hline(0.75, color=ORANGE)
    ax.ticks([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9], xfmt="%.0f")
    ax.line([(c_["face_px"], c_["sim"]) for c_ in curve], color=BLUE, label_points=True)
    c.note("22px 只剩 0.573，44px 以上守在 0.72 以上")
    return c.save(out)


def fig_jitter(all_data, out):
    rows = [r for r in all_data["clips"]["S12"]["rows"] if "swap_cx" in r and "orig_cx" in r]
    jit = [abs(rows[i]["swap_cx"] - rows[i - 1]["swap_cx"]) for i in range(1, len(rows))]
    jit_o = [abs(rows[i]["orig_cx"] - rows[i - 1]["orig_cx"]) for i in range(1, len(rows))]
    mx = max(max(jit), max(jit_o)) * 1.12
    c = Canvas(1750, 820, "检测框每帧都在飘：中位 3.1px，第 8 个采样间隔一次跳了 %.0fpx" % max(jit),
               "纵轴＝相邻采样帧人脸框中心的横向位移（像素）")
    ax = c.axes((0, len(jit) - 1), (0, mx), box=(200, 680, 1530, 190))
    ax.gridlines([], [10, 20, 30, 40, 50, 60, 70, 80])
    ax.line([(i, v) for i, v in enumerate(jit_o)], color=GREY, width=3, markers=False)
    ax.line([(i, v) for i, v in enumerate(jit)], color=BLUE, width=4)
    ax.scatter([(jit.index(max(jit)), max(jit))], color=RED, radius=8, names=["峰值"])
    c.note("画面只有 384px 宽，89px 的偏移等于脸横跨了四分之一个画面")
    return c.save(out)


def main(argv):
    out_dir = argv[1] if len(argv) > 1 else os.path.join(HERE, "out")
    os.makedirs(out_dir, exist_ok=True)
    cons = load("swap_consensus.json")
    numbers = load("swap_numbers.json")
    all_data = load("swap_all.json")

    made = [
        fig_bars(cons["clips"], os.path.join(out_dir, "swap_bars.jpg")),
        fig_quadrant(cons["clips"], os.path.join(out_dir, "swap_quadrant.jpg")),
        fig_pxcos(cons["clips"], os.path.join(out_dir, "swap_pxcos.jpg")),
        fig_timeline(cons["s12_curve"], os.path.join(out_dir, "swap_timeline.jpg")),
        fig_curve(numbers, os.path.join(out_dir, "swap_curve.jpg")),
        fig_jitter(all_data, os.path.join(out_dir, "swap_jitter.jpg")),
    ]
    for p in made:
        print(p, os.path.getsize(p) // 1024, "KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

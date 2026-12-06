#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Case study figures: the 19-clip face-swap audit, drawn from data/ only.

    python examples/faceswap_audit/figures_swap.py            # writes to out/
    python examples/faceswap_audit/figures_swap.py out_dir

See README for provenance. Measuring is done by measure_swap.py (needs ffmpeg
and insightface); drawing needs neither.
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
    c = Canvas(1850, 900, "19 clips audited: 13 pass 0.75, three never reach 0.3",
               "bar = median cosine to the batch consensus face; grey line = detection rate")
    ax = c.axes((0, 1), (0, 1), box=(120, 750, 1700, 170))
    ax.gridlines([], [0.25, 0.5, 0.75, 1.0])
    ax.hline(0.75, color=RED, label="0.75 usable line")
    ax.ticks([], [0, 0.25, 0.5, 0.75, 1.0])
    vals = [clips[k]["cos_cons_med"] for k in keys]
    rates = [clips[k]["det_rate"] / 100.0 for k in keys]
    ax.bars(list(range(len(keys))), vals, colors=[color_for(v) for v in vals],
            names=[k.replace("S1_full", "full") for k in keys], extra_lines=rates)
    c.note("S03 detects a face in only 7.7% of frames: almost nothing was swapped")
    return c.save(out)


def fig_quadrant(clips, out):
    c = Canvas(1700, 1100, "Coverage and similarity are different: S01 swapped 3 frames, all 3 pass",
               "x = face detection rate, y = median cosine to the consensus face")
    ax = c.axes((0, 100), (0.1, 0.95), box=(170, 950, 1530, 180))
    ax.vline(70, color=(190, 190, 190))
    ax.hline(0.75, color=RED)
    ax.ticks([0, 25, 50, 75, 100], [0.2, 0.4, 0.6, 0.75, 0.9], xfmt="%.0f%%")
    # label only the problem points; the healthy cluster is summarised in one line
    interesting = [(k, v) for k, v in clips.items()
                   if v["cos_cons_med"] < 0.75 or v["det_rate"] < 70]
    pts = [(v["det_rate"], v["cos_cons_med"]) for _, v in interesting]
    ax.scatter(pts, colors=[color_for(v["cos_cons_med"]) for _, v in interesting],
               names=[k.replace("S1_full", "full") for k, _ in interesting])
    rest = len(clips) - len(interesting)
    ax.text(6, 0.93, "the other %d all sit in the top right" % rest, color=GREY, size=21)
    return c.save(out)


def fig_pxcos(clips, out):
    c = Canvas(1750, 980, "Face width correlates 0.56: all three clips under 30px fail, 35px+ median 0.88",
               "one dot per clip, x = median face width, y = median cosine to consensus")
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
    c = Canvas(1800, 860, "S12 frame by frame: all 13 samples above 0.75, spread %.2f"
               % (max(vals) - min(vals)),
               "reference = batch consensus face, sampled every 0.25 s")
    ax = c.axes((0, max(r["t"] for r in curve)), (0.5, 1.0), box=(200, 720, 1580, 190))
    ax.gridlines([], [0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax.hline(0.75, color=RED, label="0.75 usable line")
    ax.ticks([], [0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0])
    ax.line([(r["t"], r["cos"]) for r in curve], color=BLUE)
    c.note("min %.2f (%.2f s), max %.2f (%.2f s)"
           % (min(vals), curve[vals.index(min(vals))]["t"],
              max(vals), curve[vals.index(max(vals))]["t"]))
    return c.save(out)


def fig_curve(numbers, out):
    curve = numbers["curve"]
    c = Canvas(1800, 1020, "Same face scaled to seven sizes: the 0.8 line is never reached",
               "source fixed to young_a (471px), only the target face width changes")
    ax = c.axes((15, 75), (0.4, 0.9), box=(220, 870, 1540, 210))
    ax.gridlines([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    ax.hline(0.8, color=RED, label="usual pass line 0.8")
    ax.hline(0.75, color=ORANGE)
    ax.ticks([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9], xfmt="%.0f")
    ax.line([(c_["face_px"], c_["sim"]) for c_ in curve], color=BLUE, label_points=True)
    c.note("22px bottoms out at 0.573; 44px and above hold up at 0.72+")
    return c.save(out)


def fig_jitter(all_data, out):
    rows = [r for r in all_data["clips"]["S12"]["rows"] if "swap_cx" in r and "orig_cx" in r]
    jit = [abs(rows[i]["swap_cx"] - rows[i - 1]["swap_cx"]) for i in range(1, len(rows))]
    jit_o = [abs(rows[i]["orig_cx"] - rows[i - 1]["orig_cx"]) for i in range(1, len(rows))]
    mx = max(max(jit), max(jit_o)) * 1.12
    c = Canvas(1750, 820, "The box drifts every frame: median 3.1px, one %.0fpx jump at sample 8" % max(jit),
               "y = horizontal shift of the box centre between samples, in pixels")
    ax = c.axes((0, len(jit) - 1), (0, mx), box=(200, 680, 1530, 190))
    ax.gridlines([], [10, 20, 30, 40, 50, 60, 70, 80])
    ax.line([(i, v) for i, v in enumerate(jit_o)], color=GREY, width=3, markers=False)
    ax.line([(i, v) for i, v in enumerate(jit)], color=BLUE, width=4)
    ax.scatter([(jit.index(max(jit)), max(jit))], color=RED, radius=8, names=["peak"])
    c.note("the frame is 384px wide, so an 89px jump moves the face a quarter of the picture")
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

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""量测换脸产物：脸宽、与参考脸的余弦、检出率、检测框抖动，并自举"批次主脸"。

依赖（不装也能看示例图，只是不能重跑量测）：
    pip install opencv-python insightface onnxruntime
另外需要 ffmpeg 在 PATH 里。

用法：
    python measure_swap.py --swap-dir /path/to/swapped --orig-dir /path/to/original \
        --source /path/to/young_a.png --out data/

输出：
    <out>/swap_all.json        每个采样帧的原始量测
    <out>/swap_consensus.json  逐条聚合 + 批次主脸向量

为什么要自举主脸：换脸产物常常没记录源图。用全部产物的特征均值当主脸，
能同时发现"用了多张源"和"某几条根本没换"。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from insightface.app import FaceAnalysis


def build_app(det=640):
    app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
    app.prepare(ctx_id=-1, det_size=(det, det))
    return app


def biggest_face(app, img):
    faces = app.get(img)
    if not faces:
        return None
    return max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))


def grab(video: str, t: float):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", video, "-frames:v", "1",
         "-f", "image2pipe", "-vcodec", "png", "-"],
        capture_output=True,
    ).stdout
    if not raw:
        return None
    return cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)


def duration(video: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", video],
        capture_output=True, text=True,
    ).stdout.strip()
    return float(out) if out else 3.0


def measure(app, swap_dir, orig_dir, source_emb, step, max_clips=None):
    clips = sorted(f[:-4] for f in os.listdir(swap_dir) if f.lower().endswith(".mp4"))
    if max_clips:
        clips = clips[:max_clips]
    data = {"clips": {}}
    for clip in clips:
        swap_path = os.path.join(swap_dir, clip + ".mp4")
        orig_path = os.path.join(orig_dir, clip + ".mp4")
        t_end = duration(swap_path)
        rows = []
        t = 0.0
        while t < t_end:
            a = grab(swap_path, t)
            if a is None:
                break
            b = grab(orig_path, t) if os.path.exists(orig_path) else None
            rec = {"t": round(t, 2)}
            fa = biggest_face(app, a)
            if fa is not None:
                rec["swap_px"] = int(fa.bbox[2] - fa.bbox[0])
                rec["swap_cos"] = round(float(np.dot(fa.normed_embedding, source_emb)), 3) if source_emb is not None else None
                rec["swap_cx"] = round(float((fa.bbox[0] + fa.bbox[2]) / 2), 1)
            fb = biggest_face(app, b) if b is not None else None
            if fb is not None:
                rec["orig_px"] = int(fb.bbox[2] - fb.bbox[0])
                rec["orig_cx"] = round(float((fb.bbox[0] + fb.bbox[2]) / 2), 1)
            rows.append(rec)
            t += step
        det = [r for r in rows if "swap_px" in r]
        data["clips"][clip] = {"duration": round(t_end, 2), "rows": rows,
                               "det_rate": round(100.0 * len(det) / max(1, len(rows)), 1)}
        print("%-10s %.2fs 采样%3d 检出%3d  脸宽中位 %s"
              % (clip, t_end, len(rows), len(det),
                 int(np.median([r["swap_px"] for r in det])) if det else "-"), flush=True)
    return data


def consensus(app, swap_dir, all_data):
    """每条取三帧，聚出主脸，再逐条打分。"""
    embs, per_clip = [], {}
    for clip, info in all_data["clips"].items():
        rows = [r for r in info["rows"] if "swap_px" in r]
        if not rows:
            continue
        picks = [max(rows, key=lambda r: r["swap_px"]), rows[0], rows[-1]]
        got = []
        for p in picks:
            img = grab(os.path.join(swap_dir, clip + ".mp4"), p["t"])
            if img is None:
                continue
            f = biggest_face(app, img)
            if f is not None:
                got.append(f.normed_embedding)
        if got:
            per_clip[clip] = got
            embs.extend(got)
    if not embs:
        return None
    cons = np.mean(np.stack(embs), axis=0)
    cons /= np.linalg.norm(cons)

    out = {"vectors": len(embs), "consensus_emb": [round(float(x), 6) for x in cons], "clips": {}}
    for clip, got in per_clip.items():
        v = [float(np.dot(e, cons)) for e in got]
        info = all_data["clips"][clip]
        det = [r for r in info["rows"] if "swap_px" in r]
        out["clips"][clip] = {
            "det_rate": info["det_rate"],
            "face_px": round(float(np.median([r["swap_px"] for r in det])), 1) if det else None,
            "cos_cons_med": round(float(np.median(v)), 3),
        }
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="换脸产物量测")
    ap.add_argument("--swap-dir", required=True, help="换脸后的 mp4 目录")
    ap.add_argument("--orig-dir", help="换脸前的 mp4 目录，用来比帧差")
    ap.add_argument("--source", help="源人像，给了就额外算与它的余弦")
    ap.add_argument("--out", default="data", help="输出目录")
    ap.add_argument("--step", type=float, default=0.25, help="采样间隔秒")
    ap.add_argument("--max-clips", type=int, default=None)
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    app = build_app()
    source_emb = None
    if args.source:
        src = cv2.imread(args.source)
        if src is None:
            raise SystemExit("读不到源图：" + args.source)
        f = biggest_face(app, src)
        if f is None:
            raise SystemExit("源图里没有脸")
        source_emb = f.normed_embedding
        print("源图人脸 %d px" % (f.bbox[2] - f.bbox[0]))

    data = measure(app, args.swap_dir, args.orig_dir or args.swap_dir, source_emb,
                   args.step, args.max_clips)
    with open(os.path.join(args.out, "swap_all.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)

    cons = consensus(app, args.swap_dir, data)
    if cons:
        with open(os.path.join(args.out, "swap_consensus.json"), "w", encoding="utf-8") as fh:
            json.dump(cons, fh, ensure_ascii=False, indent=1)
        ok = sum(1 for v in cons["clips"].values() if v["cos_cons_med"] >= 0.75)
        print("主脸用 %d 个向量聚出；%d/%d 条过 0.75"
              % (cons["vectors"], ok, len(cons["clips"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Case study: auditing 19 face-swap clips

articlekit grew out of this project. On 20 November I rendered 19 face-swap clips; two weeks later I re-measured all of them. Three findings:

1. The source portrait was never recorded, so the whole batch was un-auditable
2. Bootstrapping a "batch consensus face" from the clips themselves showed 13 of them actually pass 0.75
3. Three clips score below 0.3, and one has a face detection rate of only 7.7%

## Figures only (no media needed)

```bash
python examples/faceswap_audit/figures_swap.py
```

Writes 6 figures to `examples/faceswap_audit/out/`, reading only the JSON in `data/`:

| Figure | Source |
|---|---|
| swap_bars.jpg | swap_consensus.json, 19 clips: cosine plus detection rate |
| swap_quadrant.jpg | same, coverage against similarity |
| swap_pxcos.jpg | same, face width against cosine |
| swap_timeline.jpg | same, S12 per-frame cosine |
| swap_curve.jpg | swap_numbers.json, seven face sizes |
| swap_jitter.jpg | swap_all.json, box centre jitter |

## Re-measuring (needs the media)

```bash
pip install opencv-python insightface onnxruntime
python examples/faceswap_audit/measure_swap.py \
    --swap-dir /path/to/swapped --orig-dir /path/to/original \
    --source /path/to/young_a.png --out examples/faceswap_audit/data
```

`measure_swap.py` measures face width, cosine and box centre per frame, then builds the consensus face from the mean embedding of every clip and scores each clip against it.

Output: `swap_all.json` (per frame) and `swap_consensus.json` (aggregates plus the consensus vector).

## What the data says

### 1 No recorded source, so no audit

The consensus face scores only **0.280** against `young_a.png`, the portrait used later. The batch was swapped with a different face.

The same batch scores 0.29 against young_a and 0.90 against its own consensus face. **The reference decides whether the verdict is "all garbage" or "thirteen pass".**

### 2 Three bands

| Band | Clips | Examples |
|---|---|---|
| ≥0.75 usable | 13 | S13 0.904, S12 0.901, S01 0.885 |
| 0.6 to 0.75 borderline | 1 | S08 0.647 |
| <0.6 unusable | 5 | S06 0.538, S07 0.477, S05 0.284, S03 0.143, S04 0.142 |

### 3 Coverage and similarity are different things

S01: detection rate 30%, cosine 0.885. Only 3 frames were swapped, all 3 pass.

S04: detection rate 92%, cosine 0.142. Every frame was swapped, none of them is the right face.

These two failures need completely different fixes; one score cannot separate them.

### 4 Face width correlates 0.56, it is not the deciding factor

- Three clips under 30px: 0.143 / 0.142 / 0.284, all fail
- Fifteen clips at 35px or more: median 0.875, but S07 (56px) scores 0.477 because its detection rate is 69%
- Counter-example: S08 at 18px still scores 0.647

What actually decides the score is face size **and** detection rate being sufficient at the same time.

### 5 Jitter

S12's box centre jitters by a median of 3.1px and jumps 88.9px at the 8th sample. The frame is only 384px wide, so 88.9px is a quarter of the picture.

### 6 0.8 is unreachable

Controlled run: source fixed, target face scaled from 68px down to 22px, cosine falls from 0.777 to 0.573, and all seven settings sit below 0.8.

inswapper works internally at 128px; upscaling before the swap only buys back half of the loss.

## Field reference

`swap_all.json`

```json
{"clips": {"S12": {"duration": 3.04, "det_rate": 100.0,
  "rows": [{"t": 0.0, "swap_px": 68, "swap_cos": 0.27, "swap_cx": 192.5,
            "orig_px": 68, "orig_cx": 190.0}]}}}
```

`swap_consensus.json`

```json
{"vectors": 57, "consensus_emb": [0.012, ...],
 "clips": {"S12": {"det_rate": 100.0, "face_px": 68.0, "cos_cons_med": 0.901}}}
```

# 案例：19 条换脸产物的验收

这套工具是从这个项目里长出来的。11 月 20 日跑了 19 条换脸视频，两周后全部回炉量了一遍，发现三件事：

1. 当时的源人像没有记录，导致整批产物无法验收
2. 用产物自举出"批次主脸"之后，13 条其实过了 0.75
3. 有 3 条连 0.3 都不到，另有一条检出率只有 7.7%

## 只跑图（不需要素材）

```bash
python examples/faceswap_audit/figures_swap.py
```

输出 6 张图到 `examples/faceswap_audit/out/`，只用 `data/` 下的 JSON：

| 图 | 数据来源 |
|---|---|
| swap_bars.jpg | swap_consensus.json，19 条余弦 + 检出率双柱 |
| swap_quadrant.jpg | 同上，覆盖率×相似度四象限 |
| swap_pxcos.jpg | 同上，脸宽 vs 余弦散点 |
| swap_timeline.jpg | 同上，S12 逐帧余弦 |
| swap_curve.jpg | swap_numbers.json，七档人脸尺寸衰减 |
| swap_jitter.jpg | swap_all.json，检测框抖动 |

## 重跑量测（需要素材）

```bash
pip install opencv-python insightface onnxruntime
python examples/faceswap_audit/measure_swap.py \
    --swap-dir /path/to/swapped --orig-dir /path/to/original \
    --source /path/to/young_a.png --out examples/faceswap_audit/data
```

`measure_swap.py` 做两件事：逐帧量脸宽、余弦、检测框中心；然后用全部产物的特征均值聚出主脸，再逐条打分。

数据落在 `swap_all.json`（逐帧）和 `swap_consensus.json`（聚合 + 主脸向量）。

## 数据里能读出来的结论

### 一、源图没记录，整批数字作废

主脸与后来常用的 `young_a.png` 余弦只有 **0.280**。这说明当时用的不是这张脸。

同一批产物，跟 young_a 比是 0.29，跟自己聚出来的主脸比是 0.90。**参照物是谁，决定了结论是"全废"还是"十三过"。**

### 二、逐条分数分三档

| 档位 | 条数 | 代表 |
|---|---|---|
| ≥0.75 可用 | 13 | S13 0.904、S12 0.901、S01 0.885 |
| 0.6~0.75 边缘 | 1 | S08 0.647 |
| <0.6 不能上片 | 5 | S06 0.538、S07 0.477、S05 0.284、S03 0.143、S04 0.142 |

### 三、覆盖率与相似度是两件事

S01 检出率 30%，余弦 0.885。只换了 3 帧，3 帧全过线。

S04 检出率 92%，余弦 0.142。每帧都换了，换出来的不是那张脸。

这两类失败要用完全不同的修法，一个分数分不开。

### 四、脸宽相关 0.56，不是决定因素

- 30px 以下三条：0.143 / 0.142 / 0.284，全灭
- 35px 以上 15 条：中位 0.875，但 S07（56px）只有 0.477，因为它的检出率只有 69%
- 反例：18px 的 S08 有 0.647

真正决定分数的是"脸够大"和"检出率够高"两个条件同时成立。

### 五、抖动

S12 的检测框中心抖动中位 3.1px，第 8 个采样间隔跳了 88.9px。画面只有 384px 宽，88.9px 等于脸横跨四分之一个画面。

### 六、0.8 达不到

受控实验：源脸固定，目标脸从 68px 缩到 22px，余弦从 0.777 掉到 0.573，七档全部在 0.8 以下。

inswapper 内部工作在 128px，放大贴回只能绕过一半。

## 字段说明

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

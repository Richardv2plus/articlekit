# Figure rules

A figure is evidence, not decoration. At minimum it answers: which number, compared against what, and what is the conclusion.

## 1 Title states the conclusion, subtitle states the axes

```
title:    the smaller the face, the less it looks like her: the 0.8 line was never reached
subtitle: source face fixed to young_a (471px), only the target face width changes
```

Put a real number and a judgement in the title. Never write "experimental results".

## 2 Label every point

Line charts print the value above each point, bar charts print it on top of each bar, scatter plots print the value or the name beside each dot.

The reader should never estimate a coordinate to find your result.

## 3 Threshold lines are mandatory

Draw the decision boundary (0.75, 0.8, 40px) as a clearly coloured horizontal or vertical line and label what it is.

A distribution without a threshold line makes the reader invent their own standard.

## 4 Boxes come from the detector, never from eyeballing

Face boxes, target boxes and red circles must use coordinates returned by the detector (`insightface` bbox, `cv2` contours).

One box that is visibly off makes the reader doubt every number in the piece.

## 5 Size

- Landscape: 1600 to 1900 px wide, inserted at 160mm
- Portrait: will exceed one page height, avoid it or crop to landscape
- Minimum text size 20 px at 2x, roughly 8pt once inserted
- Export jpg at quality 93 to 95

## 6 Palette

| Role | Colour | Value |
|---|---|---|
| Background | off-white | (252, 251, 248) |
| Text and axes | near black | (32, 32, 32) |
| Secondary text | grey | (110, 110, 110) |
| Primary data | blue | (45, 120, 205) |
| Threshold and failures | red | (223, 45, 45) |
| Middle band | orange | (235, 140, 30) |
| Passing | green | (60, 155, 90) |

Keep the meaning stable across one article: red always means a problem, green always means it passed.

## 7 CJK fonts

Lookup order: Microsoft YaHei (Windows), PingFang (macOS), Noto Sans CJK, WenQuanYi (Linux).

If none is found, PIL falls back to its default font and CJK glyphs turn into boxes. Run `articlekit figdemo out.png` first to verify.

## 8 Caption is a one-line conclusion

```
*Figure 4: one dot per clip, x is the median face width, y is the median cosine.*
```

Say what each dot and each line means. Never write "see figure 4".

## 9 Look at the numbers before drawing

A figure is a projection of the data. Beautiful charts of broken data are still wrong. The order is always: measure, write JSON, then draw.

`examples/faceswap_audit/` follows that order: `swap_all.json` (per-frame measurements), then `swap_consensus.json` (aggregates), then the figures.

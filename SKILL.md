---
name: articlekit
description: Turn real work into a publishable Chinese technical article: tone check, figures, Word export, pre-publish lint.
---

# articlekit

A four-step pipeline for writing a Chinese technical article, with a runnable check at every step.

## When to use

- The user wants to turn real work (experiment, debugging, tuning, backtest) into an article
- The draft is going to a blog, GitHub or a WeChat account and needs a Word copy
- The article "nobody reads" or "reads like AI wrote it" and you need to find out why

## Workflow

### 1 Gather the material

Do not write before reading the record. You need:

- Parameter tables, logs, verbatim error text
- Numbers you measured yourself, not copied from the notes
- The attempts that failed and why

Material lands in two files: `numbers.json` (evidence) and `img/` (figures).

### 2 Write the body

Follow `references/writing-rules.md`. The four that matter:

1. Numbers, paths and error text are copied verbatim
2. Failed experiments stay in, with symptom, parameters and cause
3. Paragraphs open with a fact, an action or a number
4. Structure follows the content, not "background, problem, solution, summary"

### 3 Draw the figures

Use `articlekit.figures`, following `references/figure-rules.md`:

```python
from articlekit.figures import Canvas, RED, BLUE
c = Canvas(1800, 1000, "title states the conclusion", "subtitle explains the axes")
ax = c.axes((0, 100), (0.4, 0.9), xlabel="x axis")
ax.hline(0.8, color=RED, label="pass line")
ax.line([(0, 0.45), (100, 0.79)], color=BLUE, label_points=True)
c.note("one line saying what this figure proves")
c.save("img/a.jpg")
```

Boxes must come from a detector, never from eyeballing. Threshold lines are mandatory.

### 4 Before publishing

```bash
articlekit tone article.md                            # must report zero A-level hits
articlekit lint article.md --evidence numbers.json    # must report zero errors
articlekit docx article.md article.docx
```

Ship only when all three pass. If `tone` reports A-level hits, fix those first; for B-level, compare the density against the baseline.

## Pass criteria

- `tone` A-level: 0
- em dash: 0
- semicolon: 0
- enumeration-comma density: ≤ 1.78 per 1000 hanzi
- `lint` errors: 0
- every figure: has a caption, numbered consecutively, fits the text width

## Common traps

| Trap | Consequence | Fix |
|---|---|---|
| Image path written relative to the wrong directory | A pile of `[missing image]` in Word | run `lint` first |
| Portrait figure inserted at 160mm | Taller than one page | crop to landscape or shrink to 100mm |
| Rounded numbers | Reader cannot reproduce | `--evidence` catches it |
| CJK font set on `name` only | Word falls back to SimSun | use `docxbuild`, do not hand-roll |
| Hand-drawn boxes | One bad box discredits every number | use detector bboxes |

## References

- `references/writing-rules.md` writing discipline
- `references/figure-rules.md` figure standards
- `references/docx-rules.md` Word layout contract
- `examples/faceswap_audit/` full case: 19 clips, 10 figures, reproducible

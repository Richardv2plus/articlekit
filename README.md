# articlekit

Turns "work I actually did" into a publishable technical article, and automates the parts of that process that can be automated.

Four commands, four problems:

| Command | What it does | Problem it solves |
|---|---|---|
| `articlekit tone` | Reports AI-tone hits in three levels: A / B / X | The draft reads like a machine wrote it |
| `articlekit lint` | Pre-publish lint: figures, captions, numbering, tables, numbers | You find a broken image or a wrong number after publishing |
| `articlekit docx` | Markdown to Word with a fixed layout contract | Re-tuning fonts and spacing by hand every time |
| `articlekit figdemo` | Renders a style demo figure | Confirms CJK fonts and dependencies are installed |

Figures use `articlekit.figures`: coordinates computed directly on PIL, CJK font picked automatically, no matplotlib.

![Example figure: cosine against face width](docs/example-figure.jpg)

*The figure above is real output from `examples/faceswap_audit/`, no retouching.*

```bash
pip install articlekit              # core only (Pillow)
pip install "articlekit[docx]"      # if you need Word export
```

## Quick start

```bash
articlekit init my-article          # creates article.md and img/
cd my-article
articlekit figdemo img/demo.png     # verify fonts first

# when the draft is done
articlekit tone article.md
articlekit lint article.md --evidence numbers.json
articlekit docx article.md article.docx
```

`tone` prints something like:

```
corpus: 2610 hanzi / 42 paragraphs
verdict: A-level hits found, fix those first

[A] mechanical: fixed phrases, fix on sight
  reframe clause: 1 hits, 0.38/1k
    -> state it directly: drop the "not A" frame, say B
      . L12  这不是一次简单的调参，而是一次范式转移
  signpost colon: 2 hits, 0.77/1k
    -> merge the two clauses, or drop the signpost
      . L18  关键问题：为什么小脸必崩
```

`lint` prints something like:

```
[ERROR] document: found 3 em dash(es), remove them all
[ERROR] img/a.png: image file does not exist
[WARN] captions: text references figure 7 but only 5 images exist
[WARN] sim: evidence value 0.78 is missing from the text (rounded or typo?)
```

## Why these four checks exist

Checking an article takes longer than writing it. Every check below comes from a real mistake on a 19-clip face-swap audit:

- The same batch scored 0.29 against one source portrait and 0.90 against another. **With no recorded reference, the entire batch of numbers is void.** Hence `--evidence`: every number must appear verbatim in the text.
- A figure looked fine until Word made it one page tall. So `lint` reads image dimensions and computes the aspect ratio.
- Captions and figure numbers drifted by one, so readers could not find the figure. So `lint` checks numbering continuity.
- Em dashes and semicolons are the two machine tells most easily missed. `tone` treats them as hard limits, not suggestions.

## Detection scope

`tone` is a **rule subset**, not a full statistical detector. Three levels:

- **A, mechanical**: fixed phrases. The "not A but B" reframe, signpost colons ("The key question:"), empty openers ("In an age of..."), four-item enumerations. Fix on sight.
- **B, density**: em dash, semicolon, enumeration comma, counted per 1000 hanzi and compared against a human baseline. Act only when above it.
- **X, count only**: constructions humans use more than models do (numbered headings, "which means" restatements, list preambles). Leave them alone.

Baselines per 1000 hanzi: enumeration comma 1.78, em dash 0.12, semicolon 0.35. They come from a 629-article comparison corpus; recalibrate them on your own corpus.

The full statistical detector (MTLD lexical diversity, sentence-length distribution, isomorphic-triple judgement) lives in a separate, much larger tool. It does not belong in this package.

## Figures

```python
from articlekit.figures import BLUE, RED, Canvas

c = Canvas(1800, 1000, "title states the conclusion", "subtitle explains the axes")
ax = c.axes((20, 70), (0.4, 0.9), xlabel="face width px")
ax.gridlines([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
ax.hline(0.8, color=RED, label="pass line 0.8")
ax.ticks([20, 30, 40, 50, 60, 70], [0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
ax.line([(22, 0.573), (30, 0.654), (68, 0.777)], color=BLUE, label_points=True)
c.note("22px bottoms out at 0.573")
c.save("out.png")
```

Why not matplotlib: article figures are only lines, bars, dots and threshold lines, yet CJK fonts, minus signs and export sizes need re-configuring every single time. Here you pass pixel coordinates, so a bug is a wrong coordinate, which is easy to find.

`Canvas` looks for Microsoft YaHei, PingFang, Noto CJK and WenQuanYi in that order, then falls back to the PIL default font (Latin renders fine, CJK becomes boxes, which is exactly why `figdemo` exists).

## Layout

```
src/articlekit/
  aitone.py     rule detection and the graded report
  mdparse.py    Markdown subset parser (images / tables / code / lists / captions)
  docxbuild.py  python-docx layout (A4, CJK body font, page numbers, header shading)
  figures.py    PIL figures (line / scatter / bars / threshold / labels)
  check.py      pre-publish lint and evidence number matching
  cli.py        the four subcommands
references/
  writing-rules.md  writing discipline
  figure-rules.md   figure standards
  docx-rules.md     Word layout contract
examples/faceswap_audit/
  a real 19-clip audit, with data and a reproducible figure script
tests/            36 cases covering parsing, detection, figure pixels, docx read-back
```

## The case study

`examples/faceswap_audit/` is where this tool came from: 19 clips, 225 sampled frames, one measured verdict.

```bash
python examples/faceswap_audit/figures_swap.py
```

Six figures from three JSON files, no video needed. Re-measuring needs `ffmpeg`, `opencv-python` and `insightface`; see that directory's README.

## Tests

```bash
python -m unittest discover -s tests -v
```

36 cases. The figure tests read pixels directly and assert the threshold line lands on the computed coordinate, which guards against a broken coordinate mapping. The docx tests reopen the generated file and check bold runs, inline shapes and table cell contents.

## License

MIT.

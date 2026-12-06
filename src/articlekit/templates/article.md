# Title: state the object, the version, and the number contrast

Open with the conclusion and the numbers. No background preamble.

## 1 What I did

Write the process as a timeline or as a numbered set of runs. Copy parameters, paths and error text verbatim.

| Item | Value |
|---|---|
| Hardware | exact model |
| Version | commit or version string |

## 2 What came out

![The alt text says what this figure proves](img/example.png)

*Figure 1: a whole line in italics also works as a caption.*

## 3 What failed

Failed runs go in too. Readers believe "this person actually did it", not "this person never made a mistake".

```
# a command the reader can re-run
python run.py --seed 42
```

## 4 What is still unsolved

Keep a section for the part you could not finish.

## Before publishing

```bash
articlekit tone article.md
articlekit lint article.md --evidence numbers.json
articlekit docx article.md article.docx
```

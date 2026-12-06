# Writing rules

Distilled from the rework history of four technical articles. Break any one of these and the reader stops believing you did the work.

## 1 Gather the material before writing

Three things must already be true:

- You read the process record (parameter tables, logs, verbatim errors)
- You re-ran the check yourself, so the numbers are measured, not copied
- You know which attempts failed and why

Never describe a run you did not do. Readers spot reconstructed detail immediately.

## 2 Copy numbers verbatim

- No rounding, no tidying. Write 0.777, not "close to 0.8".
- Paths, parameters and error text are quoted, not paraphrased.
- Always attach the unit. `strength 0.99 → 1.0 dropped brightness from 161.4 to 146.7`, never "brightness dropped noticeably".

`articlekit lint --evidence numbers.json` enforces this: every number in the evidence file must appear in the text in the same form.

## 3 Failed experiments stay in

Four kinds of failure, one section each, is worth far more than "we solved it".

A failure needs three things: the symptom (measurable), the parameters (as they were), and the cause (which step broke). If the cause is unclear, say so instead of inventing causality.

## 4 Start paragraphs with a fact, an action, or a number

| Do not write | Write |
|---|---|
| In today's fast-moving AI era | At 07:55 on 20 November I ran 19 clips |
| Everyone knows face swap quality depends on resolution | The 24px clip scored negative on all three versions |
| It is worth noting that the model is sensitive to parameters | 0.01 of strength moved brightness by 14.7 |

A paragraph that opens with a concept reads like an abstract. A paragraph that opens with a fact reads like a work log.

## 5 Structure follows the content

- Experiments run in order, one setting at a time
- Debugging runs as a timeline: at step N I found X
- Do not force "background, problem, solution, summary". Real work does not need that shell

Numbered section headings (1, 2, 3) are fine; measured human writing uses them more than models do.

## 6 Banned list

- Em dash: remove every one
- Semicolon: split into two sentences
- Four-item enumeration with commas: summarise, or break one item
- "First, second, finally" chains
- The "not A, but B" reframe
- Signpost colons such as "The key question:"

## 7 Pre-publish checklist

1. `articlekit tone` reports zero A-level hits
2. `articlekit lint` reports zero errors
3. Open the docx and eyeball image width and tables
4. Pick three numbers at random and check them against the source files
5. Ask yourself: is there any sentence with no evidence behind it

## 8 Length

Better long than empty. Parameters, numbers and failed attempts are exactly what makes the piece valuable. Deleting detail to make it "easier to read" deletes the credibility with it.

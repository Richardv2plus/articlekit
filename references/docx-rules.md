# Word layout contract

`articlekit docx` hard-codes the values below. Understand why before changing them.

## Page

| Item | Value |
|---|---|
| Paper | A4, 210 × 297 mm |
| Margins | 22 mm top and bottom, 20 mm left and right |
| Text width | 170 mm |
| Image width | 160 mm (10 mm of breathing room) |
| Footer | centred page number |

## Fonts

| Role | Font | Size |
|---|---|---|
| Body | Microsoft YaHei | 11 pt |
| H1 | Microsoft YaHei bold | 18 pt |
| H2 | Microsoft YaHei bold | 15 pt |
| H3 | Microsoft YaHei bold | 13 pt |
| Code | Consolas | 9 pt |
| Caption | Microsoft YaHei | 9 pt, colour 777777 |
| Table | Microsoft YaHei | 10 pt |

A CJK font must be set on `w:eastAsia` as well, otherwise Word falls back to SimSun. That is what `docxbuild._set_cjk()` does.

For English-only output, change `BODY_FONT` to a font you actually have installed; the layout values stay the same.

## Spacing

- Body 1.5 line spacing, 6 pt after
- Headings 14 pt before (H1/H2), 10 pt before (H3), 6 pt after
- Code blocks single spacing, 4 mm left indent, background F4F4F4
- Tables get a small gap before and after

## Images

- Centred, 160 mm wide
- Grey 9 pt caption directly below
- Caption text comes from the Markdown alt text
- A missing file inserts a red `[missing image] path` instead of silently skipping

## Tables

- `Table Grid` style
- Bold header on light grey EFEFEF
- Numeric columns are left-aligned for now; right-align them in Word if you need to

## Code blocks

A fenced block becomes one paragraph in Consolas at single spacing. Never add line numbers: readers copy these commands.

## Known limits

- No table of contents and no cross-references
- No merged cells in tables
- Images scale by width only, so portrait figures get very tall; `lint` warns about this

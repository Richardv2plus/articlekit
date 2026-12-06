# -*- coding: utf-8 -*-
"""A Markdown subset: the block types Chinese technical articles actually use.

Supports headings, paragraphs (with **bold** and `inline code`), images
(alt text becomes the caption), tables, bullet and numbered lists, fenced
code blocks, and a whole line in italics as a caption.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

IMG = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
SEP_CELL = re.compile(r":?-{2,}:?")
ORDERED = re.compile(r"^\d+\.\s")


@dataclass
class Block:
    type: str                      # heading / paragraph / code / image / table / bullet_list / numbered_list / caption
    text: str = ""
    level: int = 0
    runs: list[dict] = field(default_factory=list)
    items: list[str] = field(default_factory=list)
    header: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    path: str = ""
    alt: str = ""


def inline(text: str) -> list[dict]:
    """Split **bold** and `code` into runs."""
    parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text)
    runs: list[dict] = []
    for p in parts:
        if not p:
            continue
        if p.startswith("**") and p.endswith("**") and len(p) > 4:
            runs.append({"text": p[2:-2], "bold": True})
        elif p.startswith("`") and p.endswith("`") and len(p) > 2:
            runs.append({"text": p[1:-1], "code": True})
        else:
            runs.append({"text": p})
    return runs or [{"text": text}]


def _split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(text: str, base_dir: str = ".") -> list[Block]:
    lines = text.split("\n")
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue

        if s.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip())
                i += 1
            i += 1
            blocks.append(Block("code", text="\n".join(buf)))
            continue

        heading = False
        for prefix, level in (("# ", 1), ("## ", 2), ("### ", 3), ("#### ", 4)):
            if s.startswith(prefix):
                blocks.append(Block("heading", text=s[len(prefix):].strip(), level=level))
                heading = True
                break
        if heading:
            i += 1
            continue

        m = IMG.search(s)
        if m and s.startswith("!["):
            alt, path = m.group(1), m.group(2)
            if not os.path.isabs(path) and not path.startswith("http"):
                path = os.path.normpath(os.path.join(base_dir, path))
            blocks.append(Block("image", path=path, alt=alt))
            i += 1
            continue

        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = _split_row(lines[i])
                if not all(SEP_CELL.fullmatch(c or "-") for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                ncol = len(rows[0])
                body = [r + [""] * (ncol - len(r)) for r in rows[1:]]
                blocks.append(Block("table", header=rows[0], rows=body))
            continue

        if s.startswith("*") and s.endswith("*") and not s.startswith("**") and len(s) > 2:
            blocks.append(Block("caption", text=s.strip("*")))
            i += 1
            continue

        if s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(Block("bullet_list", items=items))
            continue

        if ORDERED.match(s):
            items = []
            while i < len(lines) and ORDERED.match(lines[i].strip()):
                items.append(ORDERED.sub("", lines[i].strip(), count=1))
                i += 1
            blocks.append(Block("numbered_list", items=items))
            continue

        blocks.append(Block("paragraph", runs=inline(s), text=s))
        i += 1
    return blocks


def images(blocks: list[Block]) -> list[Block]:
    return [b for b in blocks if b.type == "image"]


def plain(text: str) -> str:
    """Strip markdown markers for counting and linting."""
    t = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", text)
    t = re.sub(r"`{1,3}[^`]*`{1,3}", "", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"^\s*#{1,6}\s*", "", t, flags=re.M)
    return t

# -*- coding: utf-8 -*-
"""AI-tone detection: a rule subset that only reports, never rewrites.

Levels follow an empirical calibration:
    A  mechanical  fixed phrases, fix on sight
    B  density     per-1000-hanzi rates, act only above baseline
    X  count-only  humans use these more than models do, leave them

Reference densities come from a 629-article corpus (references/baselines.md).
The thresholds are empirical: recalibrate them on your own corpus.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

HAN = re.compile(r"[\u4e00-\u9fff]")
SENT = re.compile(r"[。！？!?\n]")

# Reference rate per 1000 hanzi. None means density is irrelevant.
BASELINES = {
    "enumeration comma": 1.78,
    "em dash": 0.12,
    "semicolon": 0.35,
}


@dataclass
class Hit:
    line: int
    text: str


@dataclass
class Item:
    level: str
    name: str
    count: int
    per_k: float
    baseline: float | None
    note: str
    hits: list[Hit] = field(default_factory=list)


@dataclass
class Report:
    chars: int
    paragraphs: int
    items: list[Item]

    def by_level(self, level: str) -> list[Item]:
        return [i for i in self.items if i.level == level]

    @property
    def verdict(self) -> str:
        a = sum(i.count for i in self.by_level("A"))
        b = [i for i in self.by_level("B") if i.baseline is None or i.per_k > i.baseline * 1.2]
        if a:
            return "A-level hits found, fix those first"
        if b:
            return "no A-level hits, B-level density is above baseline"
        return "clean"


def hanzi_count(text: str) -> int:
    return len(HAN.findall(text))


def _lines(text: str) -> Iterable[tuple[int, str]]:
    for n, line in enumerate(text.split("\n"), 1):
        yield n, line


def _collect(text: str, pattern: re.Pattern, limit: int = 6) -> list[Hit]:
    out = []
    for n, line in _lines(text):
        if pattern.search(line):
            out.append(Hit(n, line.strip()[:60]))
            if len(out) >= limit:
                break
    return out


def _count(text: str, pattern: re.Pattern) -> int:
    return len(pattern.findall(text))


# ---------------- A: fixed phrases ----------------

A_RULES = [
    ("reframe clause", re.compile(r"(?:不是|并非|不在于|与其说)[^，。！？\n]{1,24}[，]?(?:而是|而在于|不如说)"),
     "state it directly: drop the \"not A\" frame, say B"),
    ("signpost colon", re.compile(
        r"(?:一句话(?:总结|说|概括)|简单说|说白了|总结|小结|结论|核心(?:是|在于)?" 
        r"|关键(?:是|在于)?|重点(?:是)?|原因(?:如下|有|在于)?|问题(?:是|在于)?"
        r"|答案(?:是)?|本质(?:是|上)?|具体(?:来说|如下)?)\s*[：:]"),
     "merge the two clauses, or drop the signpost"),
    ("empty opener", re.compile(
        r"(?:在这个[^，。\n]{0,12}(?:时代|背景下)|随着[^，。\n]{0,12}(?:发展|普及|兴起)"
        r"|众所周知|毋庸置疑|不得不说|提起[^，。\n]{0,10}[，]大家)"),
     "open with a fact, a number, or an action"),
    ("parallel list", re.compile(
        r"[^，。；\n]{2,8}、[^，。；\n]{2,8}、[^，。；\n]{2,8}、[^，。；\n]{2,10}"),
     "four-item enumeration is the strongest machine tell: summarise it, or break one item"),
]

# ---------------- B: density ----------------

B_RULES = [
    ("em dash", re.compile(r"——|—")),
    ("semicolon", re.compile(r"；|;")),
    ("enumeration comma", re.compile(r"、")),
]

# ---------------- X: humans use these more, leave them ----------------

X_RULES = [
    ("numbered headings", re.compile(r"^#{1,4}\s*[一二三四五六七八九十]+、", re.M)),
    ("restatement", re.compile(r"(?:这意味着|也就是说|换句话说)")),
    ("list preamble", re.compile(r"(?:如下所示|以下几点|三个方面)")),
]


def analyze(text: str) -> Report:
    chars = hanzi_count(text)
    denom = chars or 1  # never divide by zero on an empty or Latin-only draft
    paras = len([p for p in text.split("\n\n") if p.strip()])
    per_k = lambda n: round(n * 1000.0 / denom, 3)

    items: list[Item] = []
    for name, pat, note in A_RULES:
        n = _count(text, pat)
        if n:
            items.append(Item("A", name, n, per_k(n), None, note, _collect(text, pat)))
    for name, pat in B_RULES:
        n = _count(text, pat)
        items.append(Item("B", name, n, per_k(n), BASELINES[name],
                          "human baseline %.2f/1k" % BASELINES[name],
                          _collect(text, pat, limit=4)))
    for name, pat in X_RULES:
        n = _count(text, pat)
        if n:
            items.append(Item("X", name, n, per_k(n), None, "humans use this more, keep it", []))
    return Report(chars, paras, items)


def render(rep: Report, max_hits: int = 4) -> str:
    out = ["AI-tone report (rule subset, detect only)", ""]
    out.append("corpus: %d hanzi / %d paragraphs" % (rep.chars, rep.paragraphs))
    out.append("verdict: %s" % rep.verdict)
    out.append("")

    titles = {
        "A": "[A] mechanical: fixed phrases, fix on sight",
        "B": "[B] density: act only above baseline",
        "X": "[X] count only: not a machine tell, do not change",
    }
    for level in ("A", "B", "X"):
        group = rep.by_level(level)
        if not group:
            continue
        out.append(titles[level])
        for it in group:
            flag = ""
            if it.baseline is not None:
                flag = " (baseline %.2f/1k)" % it.baseline
                if it.per_k <= it.baseline * 1.2:
                    flag += " ok"
                else:
                    flag += " high"
            out.append("  %s: %d hits, %.2f/1k%s" % (it.name, it.count, it.per_k, flag))
            out.append("    → %s" % it.note)
            for h in it.hits[:max_hits]:
                out.append("      · L%d  %s" % (h.line, h.text))
        out.append("")
    return "\n".join(out)

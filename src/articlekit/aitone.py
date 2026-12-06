# -*- coding: utf-8 -*-
"""AI 味检测：规则子集，只检测不改写。

分组沿用实测口径：
    A 机械改 —— 固定句式，命中即可删可换
    B 建议改 —— 密度类指标，攒够了才动，单次命中不改
    X 只计数 —— 实测人类比 AI 更爱用，看到不要改

人类参考密度来自 629 篇对照语料（见 references/baselines.md），
阈值是经验值，换语料后应重新标定。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

HAN = re.compile(r"[\u4e00-\u9fff]")
SENT = re.compile(r"[。！？!?\n]")

# 每千汉字的参考密度，None 表示不看密度只看命中
BASELINES = {
    "顿号": 1.78,
    "破折号": 0.12,
    "分号": 0.35,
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
            return "有 A 级命中，先改这几处"
        if b:
            return "无 A 级命中，B 级密度偏高，可选改"
        return "干净"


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


# ---------------- A 级：固定句式 ----------------

A_RULES = [
    ("翻案腔", re.compile(r"(?:不是|并非|不在于|与其说)[^，。！？\n]{1,24}[，]?(?:而是|而在于|不如说)"),
     "正面直陈：删掉「不是A」，直接给 B"),
    ("提示语冒号", re.compile(
        r"(?:一句话(?:总结|说|概括)|简单说|说白了|总结|小结|结论|核心(?:是|在于)?" 
        r"|关键(?:是|在于)?|重点(?:是)?|原因(?:如下|有|在于)?|问题(?:是|在于)?"
        r"|答案(?:是)?|本质(?:是|上)?|具体(?:来说|如下)?)\s*[：:]"),
     "把冒号前后的句子合并成一句，或删掉引导语"),
    ("空转开场", re.compile(
        r"(?:在这个[^，。\n]{0,12}(?:时代|背景下)|随着[^，。\n]{0,12}(?:发展|普及|兴起)"
        r"|众所周知|毋庸置疑|不得不说|提起[^，。\n]{0,10}[，]大家)"),
     "开场直接给事实、数字或动作"),
    ("排比三连", re.compile(
        r"[^，。；\n]{2,8}、[^，。；\n]{2,8}、[^，。；\n]{2,8}、[^，。；\n]{2,10}"),
     "四项顿号并列最容易露出机器味，能概括就概括，必须留就打破其中一项"),
]

# ---------------- B 级：密度 ----------------

B_RULES = [
    ("破折号", re.compile(r"——|—")),
    ("分号", re.compile(r"；|;")),
    ("顿号", re.compile(r"、")),
]

# ---------------- X：实测人类更爱用，不要改 ----------------

X_RULES = [
    ("序数词小标题", re.compile(r"^#{1,4}\s*[一二三四五六七八九十]+、", re.M)),
    ("概括句复述", re.compile(r"(?:这意味着|也就是说|换句话说)")),
    ("列表引导语", re.compile(r"(?:如下所示|以下几点|三个方面)")),
]


def analyze(text: str) -> Report:
    chars = max(1, hanzi_count(text))
    paras = len([p for p in text.split("\n\n") if p.strip()])
    per_k = lambda n: round(n * 1000.0 / chars, 3)

    items: list[Item] = []
    for name, pat, note in A_RULES:
        n = _count(text, pat)
        if n:
            items.append(Item("A", name, n, per_k(n), None, note, _collect(text, pat)))
    for name, pat in B_RULES:
        n = _count(text, pat)
        items.append(Item("B", name, n, per_k(n), BASELINES[name],
                          "人类参考密度 %.2f/千字" % BASELINES[name],
                          _collect(text, pat, limit=4)))
    for name, pat in X_RULES:
        n = _count(text, pat)
        if n:
            items.append(Item("X", name, n, per_k(n), None, "人类比 AI 更常用，不改", []))
    return Report(chars, paras, items)


def render(rep: Report, max_hits: int = 4) -> str:
    out = ["AI 味检测（规则子集，只检测不改写）", ""]
    out.append("语料：%d 汉字 / %d 段" % (rep.chars, rep.paragraphs))
    out.append("判定：%s" % rep.verdict)
    out.append("")

    titles = {
        "A": "[A] 机械改：固定句式，命中即改",
        "B": "[B] 建议改：密度类，攒够了才动",
        "X": "[X] 只计数：实测不是 AI 味，不要改",
    }
    for level in ("A", "B", "X"):
        group = rep.by_level(level)
        if not group:
            continue
        out.append(titles[level])
        for it in group:
            flag = ""
            if it.baseline is not None:
                flag = "（参考 %.2f/千字）" % it.baseline
                if it.per_k <= it.baseline * 1.2:
                    flag += " 达标"
                else:
                    flag += " 偏高"
            out.append("  %s：%d 处，%.2f/千字%s" % (it.name, it.count, it.per_k, flag))
            out.append("    → %s" % it.note)
            for h in it.hits[:max_hits]:
                out.append("      · L%d  %s" % (h.line, h.text))
        out.append("")
    return "\n".join(out)

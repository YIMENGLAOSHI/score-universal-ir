# -*- coding: utf-8 -*-
"""同类乐器合并谱表的**字面契约与规划器**（HANDOVER §8.3）。

为什么单独一个模块
------------------
「a2/a3 合一行」会被三处读到：行规划（总谱少几行）、渲染（双声部、符干
上/下）、行标签（"Fl. 2/3"）。若三处各写一套"谁跟谁合并"，就会出现
"行规划认 A、渲染认 B、标签认 C" 的三层不一致。所以规划器只在这里。

合并规则（全部显式，不做推断）
------------------------------
1. 只合并**对**（两个 part 一行，上声部符干朝上、下声部朝下）。三把及
   以上的连续段取**前两把合一、余下单行**（分奏 a2 的标准刻谱法）——
   落单者照旧独占一行，段内规划是确定性的。
2. 同一件乐器（`inst.key` 相同）、同族（`family`）、同谱表数（`staves==1`）、
   同谱号（`clef`）。
3. 序号都 ≥2 且**连续**（fl2+fl3 ✓；fl1+fl2 ✗ —— a1 按惯例独占一行；
   fl2+fl4 ✗ —— 序号断了必有人改过编制，宁可不合）。
4. 在谱面声部序列里**相邻**。

标签
----
由第一把的 `abbrev` 去掉尾部序号，再接 "2/3"：abbrev="Fl." → "Fl. 2/3"。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

# 一行谱表最多容纳的声部数（符干只有上下两个方向）
MAX_VOICES = 2

# 序号低于这个数的 part 不参与合并：a1 按惯例独占一行
MIN_INDEX = 2

_ID_TAIL = re.compile(r"(\d+)$")


def _split_id(pid: str) -> tuple[str, Optional[int]]:
    m = _ID_TAIL.search(pid)
    if not m:
        return pid, None
    return pid[: m.start()], int(m.group(1))


def _label_for(abbrev: str, idxs: Sequence[int]) -> str:
    """abbrev 去掉尾部序号 + "2/3"。 abbrev="Fl. 2" / "Fl." / "Fl" → "Fl. 2/3"。"""
    base = _split_id(abbrev.strip())[0].rstrip()
    if base and not base.endswith("."):
        base += "."
    return f"{base} " + "/".join(str(i) for i in idxs)


@dataclass
class MergeGroup:
    """一个谱表行：'pair' = 两个 part 合一行；'single' = 独占一行。"""

    kind: str                      # "pair" | "single"
    parts: List[Any]               # OPart（鸭子类型：id/inst/family/clef/staves/abbrev）
    label: str = ""
    reason: str = ""
    members: List[Dict[str, Any]] = field(default_factory=list)

    def detail(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "parts": [p.id for p in self.parts],
            "label": self.label,
            "reason": self.reason,
            "members": self.members,
        }


def plan_merges(parts: Sequence[Any]) -> List[MergeGroup]:
    """按谱面声部顺序输出合并规划。纯函数：不读渲染器，不做推断。"""
    groups: List[MergeGroup] = []
    i = 0
    n = len(parts)
    while i < n:
        p = parts[i]
        base_i, idx_i = _split_id(p.id)
        if i + 1 < n:
            q = parts[i + 1]
            base_j, idx_j = _split_id(q.id)
            same_inst = (
                getattr(p, "inst", None) is not None
                and getattr(q, "inst", None) is not None
                and p.inst.key == q.inst.key
            )
            mergeable = (
                same_inst
                and base_i == base_j
                and idx_i is not None and idx_j is not None
                and idx_i >= MIN_INDEX and idx_j == idx_i + 1
                and getattr(p, "staves", 1) == 1
                and getattr(q, "staves", 1) == 1
                and p.clef == q.clef
                and p.family == q.family
                and not getattr(p, "unpitched", False)
                and not getattr(q, "unpitched", False)
            )
            if mergeable:
                groups.append(MergeGroup(
                    kind="pair", parts=[p, q],
                    label=_label_for(q.abbrev, [idx_i, idx_j]),
                ))
                i += 2
                continue
        # 落单：说明为什么不合（审计与文档都要能读出原因）
        if getattr(p, "staves", 1) > 1:
            reason = "两行谱表乐器（如钢琴/竖琴）不参与合并"
        elif getattr(p, "inst", None) is None:
            reason = "乐器未解析"
        elif getattr(p, "unpitched", False):
            reason = "无音高打击乐不参与合并"
        else:
            reason = "不满足成对条件（序号/乐器/谱号/相邻性）"
        groups.append(MergeGroup(kind="single", parts=[p], reason=reason))
        i += 1
    return groups

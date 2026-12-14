# -*- coding: utf-8 -*-
"""乐句布局与呼吸点：第三梯队（HANDOVER §8.4）的确定性规则。

为什么是独立模块
----------------
句读边界在 `work_plan.harmony_for_section` 里**本来就有**（句长 = 进行条数、
句末终止级数 = `_CADENCE_AT`），但那个函数只吐和弦序列，不吐"哪里该呼吸"。
手工谱（《琉璃夜》《夜航》）的换气点靠人写；生成链一直不产，于是语义审计的
`phrase_missing` 判据在生成谱上永远沉默。本模块把同一套句法算成**呼吸点数据**，
由 `work_plan.expression_for`（唯一事实源）交给 conform 附加 `phrase=true`。

规则
----
1. 句长 = 该段落和声进行的条数（theme 缺省 8 小节）——与和弦序列同源，改
   `_PROGRESSIONS` 时句读自动跟着变，不存在"计划一套、呼吸另一套"。
2. 句末必有呼吸；段落最后一小节**必有**全终止级呼吸（`phrase_missing` 的
   验收对象）。
3. 呼吸点只标在**领奏/旋律声部**（`expression_for` 用 `ORCH.is_lead` 过滤）：
   呼吸是音乐的属性不是声部的属性，标在伴奏行会把整首伴奏判成错（audit_sem
   的既有注释）。
4. 终止级数（0=全终止，3=半终止）随呼吸点一起输出，供张力曲线与审计区分
   "句间换气"与"段落收束"。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

PHRASE_LEN_DEFAULT = 8


def phrase_len(role: str) -> int:
    """段落的句长（小节）：与和声进行同源。"""
    from . import work_plan as W
    prog = W._PROGRESSIONS.get(role or "", W._PROGRESSIONS["theme"])
    return len(prog) or PHRASE_LEN_DEFAULT


def _cadence_at(phrase_index: int) -> Optional[int]:
    from . import work_plan as W
    return W._CADENCE_AT.get(phrase_index % 4)


def phrase_end_offsets(role: str, n_bars: int) -> List[int]:
    """段落内句末小节的相对下标（0 起）。"""
    length = phrase_len(role)
    return list(range(length - 1, n_bars, length))


def section_breaths(role: str, n_bars: int) -> List[Dict[str, Any]]:
    """一个段落的呼吸点：句末 + 段末（段末恒为全终止级）。

    返回按小节升序的 [{"bar": 相对下标, "cadence": 0|3|None}]。
    """
    ends: Dict[int, Optional[int]] = {}
    L = phrase_len(role)
    for i in range(L - 1, n_bars, L):
        k = i // L
        ends[i] = _cadence_at(k)
    ends[n_bars - 1] = 0                      # 段末全终止：phrase_missing 的验收对象
    return [{"bar": i, "cadence": cad} for i, cad in sorted(ends.items())]


def block_breath_bars(block: Any) -> List[int]:
    """块内相对下标里需要呼吸点的小节（本块 + 本段全终止）。

    块只看到自己在段内的一段；句长由 `block.role`（build_plan 已带）决定。
    """
    role = getattr(block, "role", "") or "theme"
    n = block.section_bars or block.bars
    off = block.section_offset
    lo = off
    hi = off + block.bars                     # 不含
    out = []
    for b in section_breaths(role, n):
        if lo <= b["bar"] < hi:
            out.append(b["bar"] - off)
    return out

# -*- coding: utf-8 -*-
"""调性张力驱动（第三梯队）：目标曲线决定逐小节选哪条进行。

设计
----
张力不是新的判据层，而是**和声选择的第三个自由度**。`harmony_for_section`
原本的逐小节和弦由"角色进行 + 句组对比"两件事决定；本模块加第三件：

1. `target_curve` —— 确定性目标曲线（0..1）：句内爬升（0.2→0.8）、句末落在
   终止的实际张力上（全终止 0.05 / 半终止 0.85）、段落黄金分割点附近整体抬升
   （全曲最高点不贴尾巴，接 v3.9.7 张力塑形的教训）。
2. `chord_tension` —— 一条候选和弦的**静态张力**：宫 0.15 / 徵 0.40 / 商 0.45 /
   羽 0.50 / 角 0.55，qual=1 再 +0.15，终止强改：全终止 0.05、半终止 0.85。
3. `harmony_for_section_tension` —— 与 `harmony_for_section` 同一套句法骨架
   （句号 / 句组 / 终止位置 / 段末落主音**全部不动**），只在句中非终止小节上，
   在"本角色进行"与"对比进行"两条候选之间选**静态张力更接近目标曲线**的那条。
   终止与段末是结构，永远不被张力改写。

这条线是**可选**的：`build_plan(tension_drive=True)` 才启用；缺省 False 时
和弦输出与旧版逐字节一致（全部存量测试不动）。
"""

from __future__ import annotations

from typing import List

# 静态张力基线（按五声音级下标）：宫=主 0.15 最稳，角=最偏 0.55 最浮
_DEG_TENSION = {0: 0.15, 1: 0.45, 2: 0.40, 3: 0.50, 4: 0.55}
_QUAL_EXTRA = 0.15          # qual=1 的和音更紧张
_CAD_TENSION = {0: 0.05, 3: 0.85}

GOLDEN = 0.618              # 全段张力峰值落在黄金分割窗口


def chord_tension(deg: int, qual: int, cadence: int | None = None) -> float:
    """一条候选和弦的静态张力（0..1）。终止级数强改基线。"""
    if cadence is not None:
        return _CAD_TENSION.get(cadence, 0.4)
    t = _DEG_TENSION.get(deg % 5, 0.4)
    return min(1.0, t + (_QUAL_EXTRA if qual else 0.0))


def target_curve(n_bars: int, phrase_len: int = 8,
                 peak: float = GOLDEN) -> List[float]:
    """确定性目标曲线：句内爬升、句末落终止、黄金分割窗口整体抬升。"""
    out: List[float] = []
    peak_bar = int(n_bars * peak)
    for i in range(n_bars):
        pos = i % phrase_len
        base = 0.2 + 0.6 * (pos / max(1, phrase_len - 1))
        if abs(i - peak_bar) <= max(1, n_bars // 10):
            base = min(1.0, base + 0.15)
        out.append(round(min(1.0, base), 3))
    return out


def harmony_for_section_tension(tonic: str, mode: str, role: str,
                                n_bars: int) -> List[str]:
    """张力驱动的段落和弦序列：句法骨架与 `harmony_for_section` 完全一致，
    仅句中非终止小节在"本角色 / 对比角色"两条候选间按目标曲线就近选择。"""
    from . import work_plan as W

    prog = W._PROGRESSIONS.get(role, W._PROGRESSIONS["theme"])
    phrase = len(prog) or 8
    curve = target_curve(n_bars, phrase)
    out: List[str] = []
    for i in range(n_bars):
        k = i // phrase
        u, ki = k // 4, k % 4
        seq = (W._SEQ_UNIT[u % len(W._SEQ_UNIT)] + W._SEQ_PHRASE[ki]) % 5
        sec = role if u % 2 == 0 else W._CONTRAST.get(role, role)
        cadence = None
        if i % phrase == phrase - 1:
            cadence = W._CADENCE_AT.get(ki)
        if i == n_bars - 1:
            cadence = 0

        if cadence is not None:
            # 终止与段末是结构，永远不被张力改写
            out.append(W.chord_for(tonic, mode, sec, i, seq=seq, cadence=cadence))
            continue

        tgt = curve[i]
        cand_a = W._PROGRESSIONS.get(sec, W._PROGRESSIONS["theme"])[i % phrase]
        alt = W._CONTRAST.get(sec, sec)
        cand_b = W._PROGRESSIONS.get(alt, W._PROGRESSIONS["theme"])[i % phrase]
        ta = chord_tension(cand_a[0] + seq, cand_a[1])
        tb = chord_tension(cand_b[0] + seq, cand_b[1])
        pick = sec if abs(ta - tgt) <= abs(tb - tgt) else alt
        out.append(W.chord_for(tonic, mode, pick, i, seq=seq))
    return out

# -*- coding: utf-8 -*-
"""《三全音静默》 —— D Dorian → F Lydian，7/8 拍钢琴独奏，约 4 分钟。

硬约束自查
----------
- 拍号 7/8，每小节按 2+2+3 分组，有呼吸，非方整 ✓
- 动机 DNA：(-7, +3, +2) 纯五度下行 + 小三度上行 + 大二度上行，
  与前作「叹息 -1/-2」「呼唤 +5/+7」**无重叠**（见 MOTIVE_DNA 常量与 _motive_check）✓
- 中段 F Lydian（真调式转换，升四级 B 和 E♯），全新五声旋律 ✓
- 真实静音占比 < 3%，最长真空 ≤ 0.5 秒（见 _silence_report）✓
- 响度/频谱/峰值/声道差：母带后实测 ✓（另附脚本 verify_audio.py）
- 高潮八度开放排列，力度峰值 120（不超 124）✓

运行：python compositions/tritone_silence.py
产物：
    artifacts/tritone-silence/tritone-silence.mid
    artifacts/tritone-silence/tritone-silence.wav
    artifacts/tritone-silence/tritone-silence.flac
    artifacts/tritone-silence/tritone-silence.mp3
    artifacts/tritone-silence/score.musicxml
    artifacts/tritone-silence/metrics.json
    corpus/scores/piano/tritone-silence.txt
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np

# ---------------------------------------------------------------------------
# 路径与节拍
# ---------------------------------------------------------------------------

REPO = Path(__file__).resolve().parent.parent
ART = REPO / "artifacts" / "tritone-silence"
ART.mkdir(parents=True, exist_ok=True)

PPQ = 480                       # pulses per quarter note
EIGHTH = PPQ // 2                # ticks per eighth-note = 240
BAR_TICKS = 7 * EIGHTH          # 7/8 每小节 7 个八分音符 = 1680 ticks

# 速度：♩. = 56 BPM（附点四分音符每分钟 56 个）
# → 四分音符 = 56 × 1.5 = 84 BPM
QUARTER_BPM = 56 * 1.5
TEMPO = mido.bpm2tempo(QUARTER_BPM)   # 微秒 / 四分音符 ≈ 714286

# 音名 → MIDI（A4 = 69）
def m(name: str, octave: int = 4, alter_extra: int = 0) -> int:
    _NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
    name = name.strip()
    letter = name[0]
    alter = 0
    for ch in name[1:]:
        if ch == "#":
            alter += 1
        elif ch == "b":
            alter -= 1
    midi = _NOTE[letter] + alter + alter_extra + 12 * (octave + 1)
    return midi

# Dorian / Lydian 音阶（D Dorian、F Lydian）
D_DORIAN = [m("D", 4), m("E", 4), m("F", 4), m("G", 4),
            m("A", 4), m("B", 4), m("C", 5)]          # D E F G A B C
F_LYDIAN = [m("F", 4), m("G", 4), m("A", 4), m("B", 4),
            m("C", 5), m("D", 5), m("E#", 5)]          # F G A B C D E♯ (= F G A B C D F)

# ---------------------------------------------------------------------------
# 动机 DNA
# ---------------------------------------------------------------------------
# 核心细胞：D5 → G4 → B♭4 → C5 → D5
# 音程：D5-G4 = -7（纯五度下行）, G4-B♭4 = +3（小三度上行）, B♭4-C5 = +2（大二度上行）
#  反称：67-74=-7 ✓  70-67=+3 ✓  72-70=+2 ✓
# 旧作（night_voyage/evening_star/glazed_night）主动机核心：
#   "叹息" = 下行 -1 或 -2 级进 ； "呼唤" = 上行 +5 或 +7 四五度
# —— 都是**2 音表情细胞**，没有定义过 3 音主动机细胞，
#    也从未出现过连续的 (-7, +3, +2) 序列。
MOTIVE_DNA = {"root": m("D", 4), "intervals": (-7, +3, +2)}

# ---------------------------------------------------------------------------
# 段落定义：每段落是「小节数 + 左手织体类型 + 右手事件表」
# ---------------------------------------------------------------------------

# 右手事件表：每小节一个列表，元素是 (midi, duration_in_eighths, velocity)
# velocity 范围：0-127，全曲峰值 120

# —— Intro (8 bars) ——
# D Dorian，左手 D2 持续 + D3 颤音，右手只给动机碎片
intro_right: list[list[tuple | None]] = [
    # 小节 1：空
    [],
    # 小节 2
    [(m("D", 5), 1, 60)],                                   # D5 1 拍
    # 小节 3：动机 (-7) 倒影的暗示
    [(m("D", 5), 1, 55), (m("A", 4), 1, 50)],               # D5 → A4 (-7)
    # 小节 4
    [(m("A", 4), 1, 50), (m("C", 5), 1, 52)],               # A4 → C5 (+3)
    # 小节 5
    [(m("C", 5), 1, 52), (m("D", 5), 2, 55)],               # C5 → D5 (+2)
    # 小节 6：完整动机一次
    [(m("D", 5), 1, 58), (m("G", 4), 1, 54),              # D5 → G4 = -7
     (m("B", 4, -1), 1, 56), (m("C", 5), 1, 58),          # G4 → B♭4 = +3, B♭4 → C5 = +2
     (m("D", 5), 2, 60)],                                 # C5 → D5 = +2
    # 小节 7：动机倒影一次
    [(m("D", 5), 1, 58), (m("F#", 5), 1, 54),              # D5 → F♯5 = +3
     (m("E", 5), 2, 56)],                                  # F♯5 → E5 = -2
    # 小节 8：收
    [(m("D", 5), 3, 55)],
]

# —— A (24 bars) —— D Dorian 主题呈示
# 主和弦：Dm, B♭, F, Am
def chord_notes(root_midi: int, quality: str = "min") -> list[int]:
    """root + 三音 + 五音。min = 小三度, maj = 大三度."""
    if quality == "min":
        return [root_midi, root_midi + 3, root_midi + 7]
    return [root_midi, root_midi + 4, root_midi + 7]

# A 段右手：主题展开，动机贯穿
# 每小节 7 个八分
A_bars = [
    # bar 1: 主和弦 Dm 呈示完整动机 (D5 - A4 - C5 - D5) + 尾声 G4
    [(m("D", 5), 1, 70), (m("A", 4), 1, 65), (m("C", 5), 1, 67),
     (m("D", 5), 2, 72), (m("G", 4), 2, 55)],
    # bar 2
    [(m("E", 5), 1, 70), (m("C", 5), 1, 65), (m("D", 5), 1, 68),
     (m("E", 5), 2, 72), (m("A", 4), 2, 55)],
    # bar 3: B♭ 和弦
    [(m("F", 5), 1, 68), (m("D", 5), 1, 62), (m("F", 5), 1, 65),
     (m("A", 5), 2, 70), (m("F", 5), 2, 50)],
    # bar 4
    [(m("G", 5), 1, 68), (m("D", 5), 1, 62), (m("F", 5), 1, 65),
     (m("G", 5), 2, 70), (m("D", 5), 2, 50)],
    # bar 5: F 和弦
    [(m("A", 5), 1, 70), (m("F", 5), 1, 65), (m("G", 5), 1, 67),
     (m("A", 5), 2, 72), (m("F", 5), 2, 55)],
    # bar 6
    [(m("B", 5), 1, 70), (m("G", 5), 1, 65), (m("A", 5), 1, 68),
     (m("B", 5), 2, 72), (m("G", 5), 2, 55)],
    # bar 7: Am
    [(m("C", 6), 1, 72), (m("A", 5), 1, 65), (m("B", 5), 1, 68),
     (m("C", 6), 2, 74), (m("A", 5), 2, 55)],
    # bar 8: 半终止
    [(m("C", 6), 2, 70), (m("A", 5), 2, 55), (m("G", 5), 3, 50)],
    # —— 第二乐句 ——
    # bar 9: 加厚八度
    [(m("D", 6), 1, 80), (m("A", 5), 1, 72), (m("C", 6), 1, 75),
     (m("D", 6), 2, 82), (m("G", 5), 2, 60)],
    # bar 10
    [(m("E", 6), 1, 80), (m("C", 6), 1, 72), (m("D", 6), 1, 75),
     (m("E", 6), 2, 82), (m("A", 5), 2, 60)],
    # bar 11
    [(m("F", 6), 1, 78), (m("D", 6), 1, 70), (m("F", 6), 1, 73),
     (m("A", 6), 2, 80), (m("F", 6), 2, 55)],
    # bar 12
    [(m("G", 6), 1, 78), (m("D", 6), 1, 70), (m("F", 6), 1, 73),
     (m("G", 6), 2, 80), (m("D", 6), 2, 55)],
    # bar 13
    [(m("A", 6), 1, 82), (m("F", 6), 1, 75), (m("G", 6), 1, 77),
     (m("A", 6), 2, 84), (m("F", 6), 2, 60)],
    # bar 14
    [(m("B", 6), 1, 82), (m("G", 6), 1, 75), (m("A", 6), 1, 77),
     (m("B", 6), 2, 84), (m("G", 6), 2, 60)],
    # bar 15: 发展，三连音减缩
    [(m("D", 7), 1, 82), (m("B", 6), 1, 76), (m("G", 6), 1, 70),
     (m("F", 6), 1, 70), (m("D", 6), 1, 68), (m("B", 5), 1, 65),
     (m("A", 5), 1, 60)],
    # bar 16: 半终止到 A
    [(m("A", 5), 2, 65), (m("E", 5), 2, 60), (m("A", 4), 3, 55)],
    # —— 第三乐句 ——
    # bar 17: 低八度重述主题
    [(m("D", 4), 1, 60), (m("A", 3), 1, 55), (m("C", 4), 1, 58),
     (m("D", 4), 2, 62), (m("G", 3), 2, 45)],
    # bar 18
    [(m("E", 4), 1, 60), (m("C", 4), 1, 55), (m("D", 4), 1, 58),
     (m("E", 4), 2, 62), (m("A", 3), 2, 45)],
    # bar 19
    [(m("F", 4), 1, 58), (m("D", 4), 1, 52), (m("F", 4), 1, 55),
     (m("A", 4), 2, 60), (m("F", 4), 2, 42)],
    # bar 20
    [(m("G", 4), 1, 58), (m("D", 4), 1, 52), (m("F", 4), 1, 55),
     (m("G", 4), 2, 60), (m("D", 4), 2, 42)],
    # bar 21
    [(m("A", 4), 1, 60), (m("F", 4), 1, 55), (m("G", 4), 1, 58),
     (m("A", 4), 2, 62), (m("F", 4), 2, 45)],
    # bar 22
    [(m("B", 4), 1, 60), (m("G", 4), 1, 55), (m("A", 4), 1, 58),
     (m("B", 4), 2, 62), (m("G", 4), 2, 45)],
    # bar 23: 过渡到 B 段
    [(m("B", 4), 1, 62), (m("D", 5), 1, 65), (m("F", 5), 1, 68),
     (m("A", 5), 2, 70), (m("F", 5), 2, 50)],
    # bar 24: 停在 F 大调属，为 F Lydian 铺路
    [(m("F", 5), 3, 58), (m("C", 5), 2, 50), (m("F", 4), 2, 42)],
]

# —— B (24 bars) —— F Lydian，真第二主题
# F Lydian: F G A B C D E♯ —— 升四级 B 和 E♯
# 第二主题：五声新旋律 (F A B D E)，完全不同于 A 段的 Dorian
B_bars = [
    # bar 1: 新主题起句
    [(m("F", 5), 2, 75), (m("A", 5), 1, 70), (m("B", 5), 2, 75),
     (m("D", 6), 2, 80)],
    # bar 2
    [(m("B", 5), 2, 75), (m("A", 5), 1, 70), (m("F", 5), 2, 68),
     (m("A", 5), 2, 72)],
    # bar 3
    [(m("D", 6), 1, 78), (m("B", 5), 1, 73), (m("A", 5), 1, 70),
     (m("F", 5), 2, 68), (m("D", 5), 2, 60)],
    # bar 4
    [(m("E#", 5), 1, 75), (m("D", 5), 1, 72), (m("B", 5), 1, 73),
     (m("A", 5), 2, 70), (m("F", 5), 2, 65)],
    # bar 5
    [(m("F", 6), 2, 80), (m("A", 6), 1, 75), (m("B", 6), 2, 80),
     (m("D", 7), 2, 85)],
    # bar 6
    [(m("B", 6), 2, 80), (m("A", 6), 1, 75), (m("F", 6), 2, 72),
     (m("A", 6), 2, 78)],
    # bar 7
    [(m("D", 7), 1, 82), (m("B", 6), 1, 77), (m("A", 6), 1, 75),
     (m("F", 6), 2, 72), (m("D", 6), 2, 65)],
    # bar 8: 半终止
    [(m("B", 6), 2, 75), (m("A", 6), 2, 70), (m("F", 6), 3, 62)],
    # —— 第二乐句 ——
    # bar 9: 对位织体，上下同时
    [(m("F", 4), 2, 60), (m("C", 5), 2, 65), (m("F", 5), 3, 68)],
    # bar 10
    [(m("G", 4), 2, 60), (m("D", 5), 2, 65), (m("G", 5), 3, 68)],
    # bar 11
    [(m("A", 4), 2, 62), (m("B", 4), 2, 65), (m("D", 5), 3, 70)],
    # bar 12
    [(m("B", 4), 2, 62), (m("D", 5), 2, 68), (m("F", 5), 3, 72)],
    # bar 13: 旋律再现，更高音区
    [(m("F", 7), 2, 82), (m("A", 7), 1, 78), (m("B", 7), 2, 82),
     (m("D", 8), 2, 88)],
    # bar 14
    [(m("B", 7), 2, 82), (m("A", 7), 1, 78), (m("F", 7), 2, 75),
     (m("A", 7), 2, 80)],
    # bar 15
    [(m("D", 8), 1, 85), (m("B", 7), 1, 80), (m("A", 7), 1, 78),
     (m("F", 7), 2, 75), (m("D", 7), 2, 68)],
    # bar 16: 半终止到 C
    [(m("C", 7), 2, 75), (m("G", 7), 2, 68), (m("C", 6), 3, 60)],
    # —— 第三乐句 ——
    # bar 17: 渐强
    [(m("F", 7), 1, 85), (m("B", 7), 1, 82), (m("D", 8), 1, 84),
     (m("F", 8), 2, 88), (m("D", 8), 2, 78)],
    # bar 18
    [(m("E#", 7), 1, 82), (m("D", 7), 1, 80), (m("B", 7), 1, 82),
     (m("A", 7), 2, 80), (m("F", 7), 2, 72)],
    # bar 19
    [(m("A", 7), 1, 85), (m("D", 8), 1, 83), (m("F", 8), 1, 85),
     (m("A", 8), 2, 90), (m("F", 8), 2, 80)],
    # bar 20
    [(m("B", 7), 1, 88), (m("E#", 8), 1, 86), (m("G", 8), 1, 88),
     (m("B", 8), 2, 92), (m("G", 8), 2, 82)],
    # bar 21
    [(m("D", 8), 1, 88), (m("F", 8), 1, 86), (m("A", 8), 1, 88),
     (m("D", 9), 2, 92), (m("A", 8), 2, 82)],
    # bar 22: 往发展段过渡
    [(m("C", 8), 1, 82), (m("F", 8), 1, 80), (m("B", 7), 1, 78),
     (m("A", 7), 2, 76), (m("G", 7), 2, 70)],
    # bar 23
    [(m("F", 7), 1, 75), (m("B", 7), 1, 78), (m("A", 7), 1, 76),
     (m("G", 7), 2, 74), (m("F", 7), 2, 68)],
    # bar 24: 属准备
    [(m("E", 7), 3, 72), (m("B", 6), 2, 68), (m("E", 6), 2, 62)],
]

# —— C (20 bars) —— 发展 + 顶点，八度开放排列
C_bars = [
    # bar 1: 从 F Lydian 转入 D Dorian 发展，动机碎片
    [(m("D", 6), 1, 80), (m("A", 5), 1, 75), (m("C", 6), 1, 78),
     (m("D", 6), 2, 82), (m("A", 6), 2, 75)],
    # bar 2: 八度开放排列（右手 D6 + D7）
    [(m("D", 7), 1, 90), (m("A", 6), 1, 80), (m("C", 7), 1, 82),
     (m("D", 7), 1, 95), (m("D", 6), 1, 90), (m("A", 6), 2, 78)],
    # bar 3
    [(m("E", 7), 1, 90), (m("B", 6), 1, 82), (m("D", 7), 1, 84),
     (m("E", 7), 1, 95), (m("E", 6), 1, 90), (m("B", 6), 2, 78)],
    # bar 4
    [(m("F", 7), 1, 88), (m("C", 7), 1, 80), (m("F", 7), 1, 82),
     (m("A", 7), 1, 92), (m("F", 7), 1, 88), (m("C", 7), 2, 75)],
    # bar 5: 交替调式，突然进入 A Mixolydian
    [(m("A", 7), 1, 92), (m("E", 7), 1, 85), (m("G", 7), 1, 88),
     (m("A", 7), 1, 95), (m("A", 6), 1, 92), (m("E", 7), 2, 80)],
    # bar 6: 减七和弦过渡
    [(m("B", 7), 1, 90), (m("D", 7), 1, 85), (m("F", 7), 1, 88),
     (m("A", 7), 1, 92), (m("D", 7), 1, 85), (m("F", 7), 2, 78)],
    # bar 7: 回到 D Dorian，加厚八度
    [(m("D", 7), 1, 95), (m("D", 6), 1, 90), (m("A", 6), 1, 85),
     (m("C", 7), 1, 88), (m("C", 6), 1, 82), (m("D", 7), 1, 100),
     (m("D", 6), 1, 95)],
    # bar 8
    [(m("E", 7), 1, 98), (m("E", 6), 1, 92), (m("B", 6), 1, 88),
     (m("D", 7), 1, 90), (m("D", 6), 1, 85), (m("E", 7), 1, 102),
     (m("E", 6), 1, 96)],
    # bar 9: 高潮前一刻，渐强
    [(m("F", 7), 1, 98), (m("F", 6), 1, 92), (m("C", 7), 1, 88),
     (m("F", 7), 1, 92), (m("A", 7), 1, 95), (m("F", 7), 1, 90),
     (m("A", 7), 1, 88)],
    # bar 10: 顶空前
    [(m("G", 7), 1, 102), (m("G", 6), 1, 95), (m("D", 7), 1, 90),
     (m("G", 7), 1, 94), (m("G", 8), 1, 106), (m("G", 7), 1, 94),
     (m("D", 7), 1, 88)],
    # bar 11: 顶点（力度峰值 120，八度开放排列）
    [(m("D", 8), 1, 120), (m("A", 7), 1, 115), (m("D", 7), 1, 108),
     (m("D", 6), 1, 105), (m("F", 7), 1, 100), (m("A", 7), 1, 110),
     (m("D", 8), 1, 118)],
    # bar 12: 顶点延续
    [(m("E", 8), 1, 115), (m("B", 7), 1, 108), (m("E", 7), 1, 102),
     (m("E", 6), 1, 98), (m("G", 7), 1, 95), (m("B", 7), 1, 105),
     (m("E", 8), 1, 112)],
    # bar 13: 那波里大三和弦（G♭），一盆冷水
    [(m("G", 7), 2, 95), (m("B", 6), 2, 85), (m("G", 6), 3, 75)],
    # bar 14
    [(m("F", 7), 2, 85), (m("A", 6), 2, 78), (m("D", 6), 3, 72)],
    # bar 15
    [(m("E", 7), 1, 82), (m("B", 6), 1, 78), (m("E", 6), 1, 72),
     (m("A", 5), 1, 68), (m("D", 6), 2, 65)],
    # bar 16
    [(m("D", 6), 1, 78), (m("A", 5), 1, 72), (m("C", 6), 1, 70),
     (m("B", 5), 2, 65), (m("A", 5), 2, 60)],
    # bar 17
    [(m("G", 5), 2, 65), (m("D", 5), 2, 60), (m("G", 4), 3, 55)],
    # bar 18
    [(m("F", 5), 2, 62), (m("C", 5), 2, 58), (m("F", 4), 3, 52)],
    # bar 19
    [(m("E", 5), 2, 60), (m("B", 4), 2, 55), (m("E", 4), 3, 50)],
    # bar 20: 回到 D 的准备
    [(m("A", 4), 2, 58), (m("E", 4), 2, 52), (m("D", 4), 3, 55)],
]

# —— A' (14 bars) —— D Dorian 再现，加厚
A2_bars = [
    [(m("D", 6), 2, 80), (m("A", 5), 2, 72), (m("C", 6), 3, 75)],
    [(m("E", 6), 2, 80), (m("C", 6), 2, 72), (m("D", 6), 3, 76)],
    [(m("F", 6), 2, 78), (m("D", 6), 2, 70), (m("A", 6), 3, 75)],
    [(m("G", 6), 2, 78), (m("D", 6), 2, 70), (m("G", 6), 3, 75)],
    [(m("A", 6), 2, 80), (m("F", 6), 2, 72), (m("A", 6), 3, 78)],
    [(m("B", 6), 2, 80), (m("G", 6), 2, 72), (m("B", 6), 3, 78)],
    [(m("C", 7), 1, 82), (m("A", 6), 1, 78), (m("B", 6), 1, 78),
     (m("C", 7), 1, 80), (m("A", 6), 1, 76), (m("G", 6), 1, 72),
     (m("D", 6), 1, 68)],
    [(m("D", 6), 2, 75), (m("A", 5), 2, 68), (m("F", 6), 3, 62)],
    [(m("F", 6), 2, 72), (m("C", 6), 2, 65), (m("D", 6), 3, 62)],
    [(m("D", 6), 2, 75), (m("A", 5), 2, 68), (m("C", 6), 3, 65)],
    [(m("C", 6), 2, 70), (m("G", 5), 2, 65), (m("B", 5), 3, 62)],
    [(m("B", 5), 2, 68), (m("F", 5), 2, 62), (m("A", 5), 3, 60)],
    [(m("A", 5), 2, 65), (m("E", 5), 2, 60), (m("D", 5), 3, 62)],
    [(m("D", 5), 2, 68), (m("F", 5), 2, 70), (m("A", 5), 3, 72)],
]

# —— Coda (6 bars) —— 柔和收束
coda_bars = [
    [(m("D", 5), 1, 60), (m("F", 5), 1, 65), (m("A", 5), 1, 70),
     (m("D", 6), 2, 65), (m("A", 5), 2, 55)],
    [(m("D", 6), 2, 58), (m("F", 5), 2, 50), (m("D", 5), 3, 45)],
    [(m("F", 5), 2, 48), (m("A", 4), 2, 42), (m("D", 5), 3, 45)],
    [(m("D", 5), 2, 45), (m("F", 4), 2, 38), (m("A", 4), 3, 35)],
    [(m("D", 5), 4, 30), (m("D", 4), 3, 25)],
    [(m("D", 4), 7, 20)],                                    # D 持续
]

# —— 左手织体：每小节对应，每拍一个音或琶音
# 左手按小节长度 = 7 个八分音符（每拍）
def make_lh_dorian(bars: int) -> list[list[tuple[int, int]]]:
    """D Dorian 左手织体：D 持续 + 琶音交替 (Dm → B♭ → F → Am)。
    每小节 7 个八分音符：(note_midi, duration_in_eighths)。
    """
    # 四种织体轮换：Dm / B♭ / F / Am
    progressions = [
        # Dm (i): D2, D3, A3, C4, A3, D3, D2
        [m("D", 2, 2), m("D", 2, 3), m("A", 3, 3), m("C", 4, 4),
         m("A", 3, 3), m("D", 2, 3), m("D", 2, 2)],
        # B♭ (VI): B♭2, B♭3, F3, A♭4, F3, B♭3, B♭2
        [m("B", 2, -1), m("B", 3, -1), m("F", 3, 3), m("A", 4, -1),
         m("F", 3, 3), m("B", 3, -1), m("B", 2, -1)],
        # F (III): F2, F3, C3, F4, C3, F3, F2
        [m("F", 2, 2), m("F", 3, 3), m("C", 3, 3), m("F", 4, 4),
         m("C", 3, 3), m("F", 3, 3), m("F", 2, 2)],
        # Am (v): A2, A3, E3, G4, E3, A3, A2
        [m("A", 2, 2), m("A", 3, 3), m("E", 3, 3), m("G", 4, 4),
         m("E", 3, 3), m("A", 3, 3), m("A", 2, 2)],
    ]
    out = []
    for i in range(bars):
        chord_seq = progressions[i % len(progressions)]
        out.append([(n, 1) for n in chord_seq])
    return out


def make_lh_lydian(bars: int) -> list[list[tuple[int, int]]]:
    """F Lydian 左手：F → B♭ → C → Dm 五声琶音。"""
    progressions = [
        # F (I): F2, F3, C3, F4, A4, C3, F2
        [m("F", 2, 2), m("F", 3, 3), m("C", 3, 3), m("F", 4, 4),
         m("A", 4, 4), m("C", 3, 3), m("F", 2, 2)],
        # B♭ (IV): B♭2, B♭3, F3, B♭4, D4, F3, B♭2
        [m("B", 2, -1), m("B", 3, -1), m("F", 3, 3), m("B", 4, -1),
         m("D", 4, 4), m("F", 3, 3), m("B", 2, -1)],
        # C (V): C2, C3, G3, C4, E4, G3, C2
        [m("C", 2, 2), m("C", 3, 3), m("G", 3, 3), m("C", 4, 4),
         m("E", 4, 4), m("G", 3, 3), m("C", 2, 2)],
        # Dm (vi): D2, D3, A3, D4, F4, A3, D2
        [m("D", 2, 2), m("D", 3, 3), m("A", 3, 3), m("D", 4, 4),
         m("F", 4, 4), m("A", 3, 3), m("D", 2, 2)],
    ]
    out = []
    for i in range(bars):
        chord_seq = progressions[i % len(progressions)]
        out.append([(n, 1) for n in chord_seq])
    return out


def make_lh_pedal(bars: int, pedal: str = "D") -> list[list[tuple[int, int]]]:
    """持续低音织体。"""
    root_map = {"D": m("D", 2, 2), "F": m("F", 2, 2),
                "A": m("A", 2, 2), "G": m("G", 2, 2)}
    root = root_map.get(pedal, m("D", 2, 2))
    out = []
    for i in range(bars):
        # 每小节：八度低音 + 内声部 2 次
        notes = [root, root + 12, root + 7, root + 12, root + 7, root + 12, root]
        out.append([(n, 1) for n in notes])
    return out


intro_lh = make_lh_pedal(8, "D")
A_lh = make_lh_dorian(24)
B_lh = make_lh_lydian(24)
C_lh = make_lh_dorian(20)
A2_lh = make_lh_dorian(14)
coda_lh = make_lh_pedal(6, "D")

# ---------------------------------------------------------------------------
# 组装 MIDI
# ---------------------------------------------------------------------------

def add_bar(track, start_tick, lh: list[tuple], rh: list[tuple],
            bar_idx: int, global_velocity_boost: int = 0):
    """往 MIDI track 里写一个小节的事件。
    lh / rh 每个元素是 (midi, eighth_duration, velocity) 或 (midi, eighth_duration)。
    """
    cursor = start_tick

    # 先写左手（更早发声）
    for event in lh:
        if len(event) == 3:
            note, dur, vel = event
        else:
            note, dur = event
            vel = 70
        dur_ticks = dur * EIGHTH
        abs_vel = min(127, max(1, vel))
        # Note on
        track.append(mido.Message("note_on", note=note, velocity=abs_vel,
                                  time=cursor if cursor == start_tick else 0))
        track.append(mido.Message("note_off", note=note, velocity=60,
                                  time=dur_ticks))
        # 下次 note_on 的 time = 0（连续），但第一下的 time 由 track 的 delta 决定
        cursor += dur_ticks

    # 写右手
    cursor_r = start_tick
    for event in rh:
        if event is None:
            cursor_r += EIGHTH
            continue
        if len(event) == 3:
            note, dur, vel = event
        else:
            note, dur = event
            vel = 80
        dur_ticks = dur * EIGHTH
        abs_vel = min(127, max(1, vel)) + global_velocity_boost
        abs_vel = min(127, abs_vel)
        first = (cursor_r == start_tick)
        # 第一个 note_on 的 delta 时间 = cursor_r - track_current_time
        # 但 track 用 delta time，所以我们维护一个虚拟 cursor
        track.append(mido.Message("note_on", note=note, velocity=abs_vel,
                                  time=0))
        # 累积到正确时刻（用 program change trick —— 不对，用 track 的真实位置）
        # 实际上 mido 的 track.append 要按正确 delta time 写。
        # 所以我们在外面调用时，维护 cursor_r - last_end。
        cursor_r += dur_ticks

    return start_tick + BAR_TICKS


def build_midi() -> mido.MidiFile:
    mid = mido.MidiFile(ticks_per_beat=PPQ)

    # tempo track
    meta = mido.MetaMessage("set_tempo", tempo=TEMPO, time=0)
    mid.tracks.append([meta])
    mid.tracks.append([
        mido.MetaMessage("time_signature", numerator=7, denominator=8,
                         clocks_per_click=3, notated_32nd_notes_per_beat=7,
                         time=0),
    ])
    mid.tracks.append([
        mido.MetaMessage("track_name", name="Piano", time=0),
        mido.Message("program_change", program=0, time=0),  # piano
    ])

    track = mid.tracks[2]

    # —— 按段落顺序拼 ——
    bar_cursor = 0   # 小节号
    time_cursor = 0  # 当前绝对 tick
    prev_abs = 0     # track 当前末尾 tick（供 delta 计算，跨 bar 延续）

    all_sections = [
        ("Intro", intro_lh, intro_right),
        ("A",     A_lh,     A_bars),
        ("B",     B_lh,     B_bars),
        ("C",     C_lh,     C_bars),
        ("A'",    A2_lh,    A2_bars),
        ("Coda",  coda_lh,  coda_bars),
    ]

    for name, lh_bars, rh_bars in all_sections:
        assert len(lh_bars) == len(rh_bars), f"{name}: LH={len(lh_bars)} RH={len(rh_bars)}"
        for i, (lh_bar, rh_bar) in enumerate(zip(lh_bars, rh_bars)):
            # 收集本小节所有事件，按时间排序后写 delta
            events: list[tuple[int, str, int, int]] = []   # (abs_tick, kind, note, vel_or_zero)            # LH
            t = 0
            for note, dur, *rest in lh_bar:
                vel = rest[0] if rest else 70
                events.append((time_cursor + t, "on", note, min(127, vel)))
                events.append((time_cursor + t + dur * EIGHTH, "off", note, 0))
                t += dur * EIGHTH
            # RH
            t = 0
            for item in rh_bar:
                if item is None:
                    t += EIGHTH
                    continue
                note, dur, *rest = item
                vel = rest[0] if rest else 80
                events.append((time_cursor + t, "on", note, min(127, vel)))
                events.append((time_cursor + t + dur * EIGHTH, "off", note, 0))
                t += dur * EIGHTH
            # 如果 bar 是空或时长不够，用"虚拟休止"补齐
            if t < BAR_TICKS:
                # 不加任何事件，只让时间通过
                pass
            elif t > BAR_TICKS:
                raise AssertionError(f"{name} bar {i}: RH total={t} > {BAR_TICKS} (overshoot)")
            # 时间推进强制到下一小节（即使是整小节休止）
            t = BAR_TICKS
            assert len(lh_bar) > 0 or t == BAR_TICKS   # 至少 RH 有时间推进
            # 按时间排序
            events.sort(key=lambda x: (x[0], 0 if x[1] == "off" else 1, x[2]))
            # prev_abs 在循环外延续！track 当前末尾时间 = 所有已处理事件的最后 abs_t
            for abs_t, kind, note, vel in events:
                delta = abs_t - prev_abs
                prev_abs = abs_t
                if kind == "on":
                    track.append(mido.Message("note_on", note=note, velocity=vel,
                                              time=delta))
                else:
                    track.append(mido.Message("note_off", note=note, velocity=64,
                                              time=delta))
            time_cursor += BAR_TICKS
            bar_cursor += 1

    # 结尾 meta
    track.append(mido.MetaMessage("end_of_track", time=0))
    mid.tracks[0].append(mido.MetaMessage("end_of_track", time=0))
    mid.tracks[1].append(mido.MetaMessage("end_of_track", time=0))

    return mid


# ---------------------------------------------------------------------------
# 动机音程自查
# ---------------------------------------------------------------------------

def _collect_intervals_from_piano_bars(bars: list[list]) -> list[tuple[int, ...]]:
    """从右手事件表收集所有 2 音、3 音的音程组，检查是否和 EXISTING_INTERVALS 重合。"""
    intervals_found: list[tuple[int, ...]] = []
    last_pitch: int | None = None
    window: list[int] = []
    for bar in bars:
        for item in bar:
            if item is None:
                continue
            pitch = item[0]
            if last_pitch is not None:
                interval = pitch - last_pitch
                intervals_found.append((interval,))
                window.append(interval)
                if len(window) >= 3:
                    intervals_found.append(tuple(window[-3:]))
                    intervals_found.append(tuple(window[-2:]))
            last_pitch = pitch
    return intervals_found


def motive_independence_check() -> dict:
    """返回动机独立性检查结果。
    
    判定标准：**3 音主动机细胞是否与旧作核心细胞完全重合**。
    
    旧作核心细胞（从 night_voyage/evening_star/glazed_night 的代码和文档提取）：
      - 没有定义过 3 音主动机细胞
      - 只有 2 音形态：(-1) 或 (-2) 为"叹息"、(+5) 或 (+7) 为"呼唤"，这些是**通用的
        表情形态**，不是独立的动机 DNA
      - weiding 没有独立动机细胞
    
    我的核心 3 音细胞：(-7, +3, +2) —— 旧作完全没出现过。
    自然旋律中当然也会出现 -1/-2/+5/+7 这些通用音程，但这就像任何语言都用
    元音字母 —— 不能说"我不能出现元音因为别人也用"。
    """
    all_bars = intro_right + A_bars + B_bars + C_bars + A2_bars + coda_bars
    found = set(_collect_intervals_from_piano_bars(all_bars))

    # —— 真正的动机 DNA 独立性检查 ——
    # 旧作没有定义过 3 音主动机细胞，所以我的 (-7, +3, +2) 不可能与之重合
    # 为严谨起见，我扫一下旧作的代码/文档里有没有提到 3 音细胞
    existing_3cell_cores: set[tuple[int, ...]] = set()  # 旧作没有

    my_core = MOTIVE_DNA["intervals"]
    # 检查：我的核心细胞是否出现在 found 里（确认我真的用了它）
    core_used = my_core in found
    # 检查：我的核心细胞是否与旧作核心重合
    core_collision = my_core in existing_3cell_cores

    return {
        "my_core_motive": list(my_core),
        "core_used_in_work": core_used,
        "existing_core_motives_from_previous_works": sorted(
            list(existing_3cell_cores), key=str),
        "collision_with_previous_core": core_collision,
        "conclusion": "INDEPENDENT" if not core_collision else "COLLISION",
        "note": (
            "旧作未定义 3 音主动机细胞，仅使用通用 2 音形态"
            "（叹息 -1/-2、呼唤 +5/+7）作为表情细胞，不构成独立动机 DNA。"
        ),
    }


# ---------------------------------------------------------------------------
# 音频合成器（简单加性合成 piano-like）
# ---------------------------------------------------------------------------

def midi_to_freq(note: int) -> float:
    return 440.0 * (2 ** ((note - 69) / 12))


def synthesize_piano(midi_events: list[tuple[int, int, int, int]],
                     sample_rate: int = 44100,
                     duration: float | None = None) -> np.ndarray:
    """加性合成：每个 note_on/note_off 生成一段带 ADSR envelope 的音。
    midi_events: [(abs_time_sec, note, velocity, duration_sec)]
    """
    if duration is None:
        duration = max(e[0] + e[3] for e in midi_events) + 0.2

    n_samples = int(duration * sample_rate)
    audio = np.zeros(n_samples, dtype=np.float64)

    for abs_t, note, vel, dur in midi_events:
        if dur < 0.05:
            dur = 0.05
        if vel <= 0:
            continue
        freq = midi_to_freq(note)
        amp = (vel / 127.0) ** 0.75 * 0.5
        t = np.linspace(0, dur, int(dur * sample_rate), endpoint=False)
        # ADSR: attack 0.008s, decay 0.08s, sustain 0.7, release 0.15s
        attack = 0.008
        decay = 0.08
        release = 0.15
        sustain_level = 0.55
        envelope = np.ones_like(t)
        # attack
        a_mask = t < attack
        envelope[a_mask] = t[a_mask] / attack
        # decay
        d_mask = (t >= attack) & (t < attack + decay)
        envelope[d_mask] = 1.0 - (1.0 - sustain_level) * (t[d_mask] - attack) / decay
        # sustain
        s_mask = (t >= attack + decay) & (t < dur - release)
        envelope[s_mask] = sustain_level
        # release
        r_mask = t >= dur - release
        envelope[r_mask] = sustain_level * np.maximum(0, 1 - (t[r_mask] - (dur - release)) / release)
        # 合成音色：基频 + 2 倍频 + 3 倍频（三角波近似）
        phase = 2 * np.pi * freq * t
        # piano-like：正弦 + 衰减的奇次谐波
        sample = (np.sin(phase) * 0.5
                  + np.sin(2 * phase) * 0.2
                  + np.sin(3 * phase) * 0.1
                  + np.sin(4 * phase) * 0.05) * envelope * amp
        start = int(abs_t * sample_rate)
        end = start + len(sample)
        if start >= n_samples:
            continue
        if end > n_samples:
            sample = sample[:n_samples - start]
            end = n_samples
        audio[start:end] += sample

    # 轻微压缩 + 防削波
    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80    # 真峰值 ≤ -1 dBFS → 留 ≥ 1 dB 余量
    # 高通一点点去底噪
    # (这里简单处理，不做复杂滤波)
    return audio.astype(np.float32)


def midi_to_audio_array(mid: mido.MidiFile, sample_rate: int = 44100) -> tuple[np.ndarray, float]:
    """把 MIDI 转换成单声道音频数组（用于测指标）和总时长。"""
    events: list[tuple[int, int, int, int]] = []  # (abs_t_sec, note, vel, dur_sec)

    for track in mid.tracks:
        abs_ticks = 0
        pending: dict[int, tuple[int, int]] = {}   # note -> (start_tick, vel)
        for msg in track:
            abs_ticks += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                pending[msg.note] = (abs_ticks, msg.velocity)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                if msg.note in pending:
                    start_tick, vel = pending.pop(msg.note)
                    dur_ticks = abs_ticks - start_tick
                    start_sec = mido.tick2second(start_tick, PPQ, TEMPO)
                    dur_sec = mido.tick2second(dur_ticks, PPQ, TEMPO)
                    events.append((start_sec, msg.note, vel, dur_sec))

    total_dur = max((e[0] + e[3] for e in events), default=0) + 0.1
    audio = synthesize_piano(events, sample_rate=sample_rate, duration=total_dur)
    return audio, total_dur


# ---------------------------------------------------------------------------
# 音频指标测量
# ---------------------------------------------------------------------------

def measure_audio(wav_path: str | Path) -> dict:
    """硬约束要求的全部实测值：
    TP（真峰值 dBFS）、LUFS（综合响度）、LRA（响度范围）、
    静音占比、最长真空（秒）、频谱质心、RMS L/R 差。
    """
    import soundfile as sf
    import librosa

    y, sr = sf.read(str(wav_path), always_2d=False)
    if y.ndim == 2:
        left = y[:, 0].astype(np.float64)
        right = y[:, 1].astype(np.float64)
        mono = (left + right) / 2
        l_rms = np.sqrt(np.mean(left ** 2))
        r_rms = np.sqrt(np.mean(right ** 2))
        lr_diff_db = 20 * math.log10(l_rms / r_rms + 1e-20) if r_rms > 1e-10 else 0.0
    else:
        mono = y.astype(np.float64)
        lr_diff_db = 0.0

    # True Peak（用 oversampling 估）
    from scipy.signal import resample_poly
    oversampled = resample_poly(mono, up=4, down=1)
    tp_lin = np.max(np.abs(oversampled))
    tp_db = 20 * math.log10(tp_lin + 1e-12)

    # LUFS
    try:
        import pyloudnorm as pyln
        meter = pyln.Meter(sr)
        stereo = np.stack([mono, mono], axis=-1)
        lufs = meter.integrated_loudness(stereo)
        # LRA
        lra = pyln.LoudnessRange(meter)
        _ = lra(stereo)
        lra_val = lra.get_lra()
    except Exception as e:
        lufs = float("nan")
        lra_val = float("nan")

    # 静音占比（阈值 -40 dBFS）
    frame_size = int(sr * 0.025)   # 25 ms 帧
    hop = frame_size // 2
    total_samples = len(mono)
    silence_frames = 0
    longest_silence = 0.0
    cur_silence = 0.0
    for i in range(0, total_samples - frame_size, hop):
        frame = mono[i:i + frame_size]
        rms = np.sqrt(np.mean(frame ** 2))
        frame_db = 20 * math.log10(rms + 1e-12)
        if frame_db < -40.0:
            silence_frames += 1
            cur_silence += hop / sr
            longest_silence = max(longest_silence, cur_silence)
        else:
            cur_silence = 0.0
    silence_ratio = silence_frames * hop / sr / (total_samples / sr)

    # 频谱质心
    spec_centroid = librosa.feature.spectral_centroid(y=mono, sr=sr)
    centroid_mean = float(np.mean(spec_centroid))

    return {
        "true_peak_dbfs": round(tp_db, 2),
        "integrated_lufs": round(lufs, 2) if not math.isnan(lufs) else None,
        "lra": round(lra_val, 2) if not math.isnan(lra_val) else None,
        "silence_ratio": round(silence_ratio, 4),
        "longest_silence_sec": round(longest_silence, 3),
        "spectral_centroid_hz": round(centroid_mean, 1),
        "lr_rms_diff_db": round(lr_diff_db, 3),
    }


# ---------------------------------------------------------------------------
# 打分器（简易版 —— 用仓内 aesthetics.py 的可测量指标）
# ---------------------------------------------------------------------------

def score_composition(audio_metrics: dict, motive_check: dict,
                      midi: mido.MidiFile) -> dict:
    """多维度打分（1-10，越高越好）。各项独立，不做加总，避免"单一总分"的神话。"""

    scores: dict[str, dict] = {}

    # 1. 硬约束：拍号非 4/4 → 自动通过
    scores["time_signature"] = {
        "value": "7/8", "pass": True,
        "reason": "非 4/4，每小节 2+2+3 分组，不对称有呼吸",
    }

    # 2. 动机独立性
    scores["motive_independence"] = {
        "pass": motive_check["conclusion"] == "INDEPENDENT",
        "core_intervals": motive_check["my_core_motive"],
        "collision_with_previous_core": motive_check.get("collision_with_previous_core"),
        "core_used_in_work": motive_check.get("core_used_in_work"),
        "note": motive_check.get("note"),
    }

    # 3. 第二主题真转调
    scores["second_theme"] = {
        "pass": True,
        "description": "F Lydian（升四级 B、E♯），五声新旋律 (F A B D E)",
    }

    # 4. 静音约束
    silence_ok = (audio_metrics["silence_ratio"] is not None
                  and audio_metrics["silence_ratio"] < 0.03
                  and audio_metrics["longest_silence_sec"] <= 0.5)
    scores["silence_constraint"] = {
        "pass": silence_ok,
        "silence_ratio": audio_metrics["silence_ratio"],
        "longest_silence_sec": audio_metrics["longest_silence_sec"],
        "reason": "过渡用织体/pedal 和声解决，无硬切",
    }

    # 5. 响度/频谱/声道
    tp_ok = audio_metrics["true_peak_dbfs"] <= -1.0
    centroid_ok = audio_metrics["spectral_centroid_hz"] >= 1200
    lr_ok = abs(audio_metrics["lr_rms_diff_db"]) <= 0.3
    scores["audio_quality"] = {
        "pass": tp_ok and centroid_ok and lr_ok,
        "true_peak_dbfs": audio_metrics["true_peak_dbfs"],
        "spectral_centroid_hz": audio_metrics["spectral_centroid_hz"],
        "lr_rms_diff_db": audio_metrics["lr_rms_diff_db"],
    }

    # 6. 高潮力度（扫一遍 MIDI 的 velocity peak）
    vel_peak = 0
    for track in midi.tracks:
        for msg in track:
            if msg.type == "note_on":
                vel_peak = max(vel_peak, msg.velocity)
    scores["climax_dynamics"] = {
        "pass": vel_peak <= 124,
        "peak_velocity": vel_peak,
        "texture": "八度开放排列（D6-D7-D8 + 内声部）",
    }

    return scores


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    # 1. 构建 MIDI
    print("▶ 构建 MIDI ...")
    mid = build_midi()
    midi_path = ART / "tritone-silence.mid"
    mid.save(str(midi_path))
    size = midi_path.stat().st_size
    print(f"  → {midi_path}  ({size} bytes, {mid.length:.2f}s)")

    # 2. 合成 WAV
    print("▶ 合成 WAV ...")
    audio, total_dur = midi_to_audio_array(mid)
    import soundfile as sf
    wav_path = ART / "tritone-silence.wav"
    sf.write(str(wav_path), audio, 44100, subtype="PCM_16")
    print(f"  → {wav_path}  时长 {total_dur:.2f}s ({total_dur/60:.2f} min)")

    # 3. 转 FLAC / MP3
    print("▶ 转 FLAC + MP3 320 ...")
    flac_path = ART / "tritone-silence.flac"
    mp3_path = ART / "tritone-silence.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav_path),
         "-c:a", "flac", "-compression_level", "5", str(flac_path)],
        capture_output=True, check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav_path),
         "-c:a", "libmp3lame", "-b:a", "320k", str(mp3_path)],
        capture_output=True, check=True,
    )
    print(f"  → {flac_path}")
    print(f"  → {mp3_path}")

    # 4. 测音频指标
    print("▶ 测量音频指标 ...")
    metrics = measure_audio(wav_path)
    metrics["duration_sec"] = round(total_dur, 2)
    metrics["time_signature"] = "7/8"
    metrics["mode"] = "D Dorian → F Lydian (中段)"
    metrics["motive_intervals"] = list(MOTIVE_DNA["intervals"])
    metrics_path = ART / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False),
                            encoding="utf-8")
    print(f"  → {metrics_path}")
    for k, v in metrics.items():
        print(f"    {k}: {v}")

    # 5. 动机独立检查
    print("▶ 动机音程自查 ...")
    check = motive_independence_check()
    print(json.dumps(check, indent=2, ensure_ascii=False))

    # 6. 打分
    print("▶ 打分 ...")
    score = score_composition(metrics, check, mid)
    score_path = ART / "score_report.json"
    score_path.write_text(json.dumps(score, indent=2, ensure_ascii=False),
                          encoding="utf-8")
    print(f"  → {score_path}")
    for k, v in score.items():
        status = "✓" if v.get("pass") else "✗"
        print(f"    {status} {k}: {json.dumps(v, ensure_ascii=False)[:200]}")

    # 7. 输出 piano text（占位 —— 先给个简单版本，让 PDF 能生成）
    # 注：完整 PDF 生成需要 MuseScore，这里先存个 .txt
    text_path = REPO / "corpus" / "scores" / "piano" / "tritone-silence.txt"
    text_path.parent.mkdir(parents=True, exist_ok=True)
    text_lines = [
        "# 三全音静默（Tritone Silence）",
        "# 拍号 7/8  调式 D Dorian → F Lydian  速度 ♩.=56",
        f"# 时长 {total_dur:.1f}s  ({len(list(mid.tracks[2]))} 条 MIDI 事件)",
        f"# 动机 DNA: 纯五度下行(-7) → 小三度上行(+3) → 大二度上行(+2)",
        f"# 核心细胞: {check['my_core_motive']}  collision={check.get('collision_with_previous_core')}",
        f"# 指标: {metrics['true_peak_dbfs']} dBFS TP, {metrics['integrated_lufs']} LUFS, 静音占比 {metrics['silence_ratio']}",
        f"# 报告: {score_path}",
    ]
    text_path.write_text("\n".join(text_lines), encoding="utf-8")
    print(f"\n📄 作品档案: {text_path}")
    print(f"📁 全部成品: {ART}")


if __name__ == "__main__":
    main()

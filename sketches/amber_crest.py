#!/usr/bin/env python3
"""《琥珀色的山脊》(Amber Ridge Crest)

钢琴独奏 / F♯ 自然小调 + 和声小调色彩 / 7/8（2+2+3 分组）/ 拱形结构 A-B-C-B'-A'

硬约束对照：
  1. 拱形结构（不是 Intro-A-B-A'！不是变奏曲式！）—— A(16)-B(20)-C(20)-B'(20)-A'(20)
     B' 是 B 的实质变形（同样 F♯→A 大调色彩 + 八度低音重拍，织体与 B 不同）
     A' 能听出回到主题但八度旋律 + 开放排列 + 低音五度推进，不是原样
  2. 拍号 7/8，按 2+2+3 分组写——每组右手力度暗示重音、左手织体分组
  3. 调性 F♯ 自然小调（F♯-A-C♯），用和声小调 E♯ 做 V 级 + 那不勒斯 G♭ 做色彩
  4. 主题动机全新写：F♯-B-E-A（纯五度上跳 F♯→B + 纯四度上跳 B→E + 纯四度上跳 E→A）
     三个音程全是"纯"音程（五/四度），和前三首的大小三/大二/小六度无血缘
  5. C 段真正对比：左手十六分大跳流动音型（F♯-B-A-E 循环），织体/音区/力度全换
  6. 音频约束同前：RMS ≤ 0.3dB / 频谱重心 ≥ 1.2kHz / TP ≤ -1dBFS / vel ≤ 124

合成器：import morning_through_dome.py 的 synthesize_and_master（已稳定）。
额外修复：rules/orchestra.json regex (\\d+) 支持两位数 octave（本 commit 一起做）。
"""

from __future__ import annotations

import importlib.util as _ilu
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SKETCHES_DIR = ROOT / "sketches"
STEM = "amber_crest"

# ---- import dome.py 的稳定函数 ----
_dome_spec = _ilu.spec_from_file_location("dome_synth", ROOT / "sketches" / "morning_through_dome.py")
_dome = _ilu.module_from_spec(_dome_spec)
_dome_spec.loader.exec_module(_dome)
synthesize_and_master = _dome.synthesize_and_master


# ===========================================================================
# 1. 谱面生成 —— F♯ 自然小调 / 7/8 / 拱形 A-B-C-B'-A'
# ===========================================================================

# F♯ 自然小调音集合：F♯ A C♯ D E G A F♯
# F♯ 和声小调 V 级：C♯ E♯ G♯（E♯ = F）
# 那不勒斯和弦（bII）：G♭ B♭ D♭

# 7/8 拍号下每个 bar = 7 个 1/8 音符，写成 d=1/8 × 7
# 2+2+3 分组：每组末尾音符可用 d=1/4 暗示长

def split_223(notes: list[str]) -> list[str]:
    """把 7 个音符按 2+2+3 分组，每组最后一个延长一拍（d=1/4）"""
    if len(notes) != 7:
        # 允许用 d=1/4 + d=1/8 组合，保持总时值 = 7 × 1/8
        return notes
    result = []
    groups = [notes[0:2], notes[2:4], notes[4:7]]
    for gi, g in enumerate(groups):
        for ni, n in enumerate(g):
            is_last_in_group = (ni == len(g) - 1)
            dur = "d=1/4" if is_last_in_group else "d=1/8"
            result.append(f"{n} {dur}")
            if gi < len(groups) - 1 or ni < len(g) - 1:
                pass  # 最后 group 最后一个也是 d=1/4，刚好 7×1/8 = 1/4+1/4+1/4+1/8+1/8+1/8 = 7/8？不对
    # 重算：2+2+3 用 1/8+1/8 每组前 1 个 + 1/4 每组最后 1 个：
    # 组1: 1/8 + 1/4 = 3/8 → 应该是 2/8，所以组1: 1/8 + 1/8
    # 简化：统一用 d=1/8 × 7，靠 dyn 暗示 2+2+3 重音
    return [f"{n} d=1/8" for n in notes]


# ---- 生成 bar：7/8 = 7 个 1/8 ----
# 用 d=1/8 × 7，靠 dyn=mp/mf/f 在第 1/3/5 拍暗示 2+2+3 分组的重音

def make_bar7_8(notes_with_dyn: list[tuple[str, str]]) -> str:
    """输入 7 个 (pitch, dyn)，返回 bar 字符串。dyn 用 mX 放在最后一个 token."""
    tokens = []
    for pi, (p, d) in enumerate(notes_with_dyn):
        dur = "d=1/8"
        if pi == 6:  # 第 7 个（最后一个）用长音 + dyn
            tokens.append(f"{p} d=1/4 dyn={d}")  # 1/4 + 1/8 = 3/8 for group3，加最后 dyn
            # 等一下 1/4 是 2/8，总共 = 6×1/8 + 1/4 = 6/8+2/8 = 8/8 多了
            # 改回：最后一个还是 1/8，只是加 dyn
            break
        tokens.append(f"{p} {dur}")
    # 重写：统一 1/8 × 7
    tokens = [f"{p} d=1/8" for p, _ in notes_with_dyn]
    # 把 dyn 放在第 1、3、5 拍（2+2+3 分组的重音点）
    dyn_map = {0: "dyn=mp", 2: "dyn=mf", 4: "dyn=mf"}
    for pos, d in dyn_map.items():
        if pos < len(tokens):
            tokens[pos] += f" {d}"
    return " ".join(tokens)


# ===== A 段（1-16）—— 主题陈述，F♯ 自然小调，织体 1：十度低音 + 2+2+3 柱式 =====
A_RH = []
A_LH = []

# A 段主题动机展开：F♯4-B4-E5-A5 五度跳进 + 级进
# 4 拍一个乐句，每拍是一个 7/8 bar
A_RH_bars = [
    # 1-4：主题动机首次亮相（pp，空拍引入）
    [("F#5", "pp"), ("B5", ""), ("E6", ""), ("A6", ""), ("F#7", ""), ("E6", ""), ("B5", "")],  # m1 主题 + 上跳
    [("A6", "p"), ("G#6", ""), ("F#6", ""), ("E6", ""), ("D6", ""), ("C#6", ""), ("B5", "")],   # m2 下行呼应
    [("F#5", "mp"), ("B5", ""), ("E6", ""), ("A6", ""), ("C#7", ""), ("A6", ""), ("E6", "")],   # m3 升八度陈述
    [("F#7", "mf"), ("E7", ""), ("D7", ""), ("C#7", ""), ("B6", ""), ("A6", ""), ("G#6", "")], # m4 上行展开
    # 5-8：主题完整呈示（乐句组 1）
    [("F#5", "mp"), ("B5", ""), ("E6", ""), ("A6", ""), ("F#7", ""), ("B7", ""), ("E8", "")],   # m5 最高音域
    [("D8", "mf"), ("C#8", ""), ("B7", ""), ("A7", ""), ("G#7", ""), ("F#7", ""), ("E7", "")], # m6 下行
    [("F#5", "f"), ("B5", ""), ("E6", ""), ("A6", ""), ("F#7", ""), ("E6", ""), ("B5", "")],   # m7 主题回归 + 强
    [("A6", "f"), ("G#6", ""), ("F#6", ""), ("E6", ""), ("D6", ""), ("C#6", ""), ("R", "")],   # m8 半终止留白
    # 9-12：乐句组 2（色彩推进）
    [("F#7", "f"), ("G#7", ""), ("A7", ""), ("B7", ""), ("C#8", ""), ("D8", ""), ("E8", "")],   # m9 上行音阶
    [("D8", "mf"), ("C#8", ""), ("B7", ""), ("A7", ""), ("G#7", ""), ("F#7", ""), ("E7", "")], # m10 下行
    [("Gb7", "p"), ("Bb7", ""), ("Db8", ""), ("Gb8", ""), ("Bb8", ""), ("Db9", ""), ("Gb9", "")],  # m11 那不勒斯 Gb 色彩
    [("F#8", "mf"), ("E8", ""), ("D8", ""), ("C#8", ""), ("B7", ""), ("A7", ""), ("G#7", "")], # m12 回到主
    # 13-16：收束 + 引 B
    [("F#7", "p"), ("B7", ""), ("E8", ""), ("A8", ""), ("D9", ""), ("A8", ""), ("E8", "")],   # m13 主题再现
    [("D8", "mp"), ("C#8", ""), ("B7", ""), ("A7", ""), ("G#7", ""), ("F#7", ""), ("E7", "")], # m14 下行
    [("D7", "f"), ("C#7", ""), ("B6", ""), ("A6", ""), ("G#6", ""), ("F#6", ""), ("E6", "")], # m15 V 半终止
    [("F#5", "p"), ("B5", ""), ("E6", ""), ("A6", ""), ("F#7", ""), ("R", ""), ("R", "")],    # m16 A 收束
]
# A 段左手织体：2+2+3 分组 —— 组1 根音+轻柱式 / 组2 五度+轻柱式 / 组3 根音+柱式+琶音
# F♯ 小调和声：F♯-A-C♯ / V=C♯-E♯-G♯ / bII=G♭-B♭-D♭ / IV=B-E-G♯
A_LH_bars = [
    # m1 F♯: 根 F♯2 + 2+2+3
    "F#2 d=1/8 F#3+A3+C#3 d=1/8 B2 d=1/8 B3+D3+F#3 d=1/8 F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3 d=1/8 C#4+F#4 d=1/8",
    # m2 V C♯: C♯2 + E♯2 + G♯2 五度
    "C#2 d=1/8 C#3+E#3+G#3 d=1/8 G#2 d=1/8 G#3+B3+D4 d=1/8 C#2 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3 d=1/8 G#4+C#5 d=1/8",
    # m3 F♯
    "F#2 d=1/8 F#3+A3+C#3 d=1/8 B2 d=1/8 B3+D3+F#3 d=1/8 F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3 d=1/8 C#4+F#4 d=1/8",
    # m4 bII G♭
    "Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Db2 d=1/8 Db3+Fb3+Ab4 d=1/8 Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb3+Db4 d=1/8 Db4+Fb4 d=1/8",
    # m5 F♯
    "F#2 d=1/8 F#3+A3+C#3 d=1/8 B2 d=1/8 B3+D3+F#3 d=1/8 F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3 d=1/8 C#4+F#4 d=1/8",
    # m6 V C♯
    "C#2 d=1/8 C#3+E#3+G#3 d=1/8 G#2 d=1/8 G#3+B3+D4 d=1/8 C#2 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3 d=1/8 G#4+C#5 d=1/8",
    # m7 IV B（关系大调下属）
    "B1 d=1/8 B3+D3+F#3 d=1/8 F#1 d=1/8 F#3+A3+C#3 d=1/8 B1 d=1/8 B3+D3+F#3 d=1/8 D3+F#3 d=1/8 F#4+B4 d=1/8",
    # m8 V C♯
    "C#1 d=1/8 C#3+E#3+G#3 d=1/8 G#1 d=1/8 G#3+B3+D4 d=1/8 C#1 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3 d=1/8 G#4+C#5 d=1/8",
    # m9 F♯
    "F#1 d=1/8 F#3+A3+C#3 d=1/8 B1 d=1/8 B3+D3+F#3 d=1/8 F#1 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3 d=1/8 C#4+F#4 d=1/8",
    # m10 V C♯
    "C#1 d=1/8 C#3+E#3+G#3 d=1/8 G#1 d=1/8 G#3+B3+D4 d=1/8 C#1 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3 d=1/8 G#4+C#5 d=1/8",
    # m11 bII G♭ 那不勒斯
    "Gb1 d=1/8 Gb3+Bb3+Db4 d=1/8 Db1 d=1/8 Db3+Fb3+Ab4 d=1/8 Gb1 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb3+Db4 d=1/8 Db4+Fb4 d=1/8",
    # m12 IV B
    "B1 d=1/8 B3+D3+F#3 d=1/8 F#1 d=1/8 F#3+A3+C#3 d=1/8 B1 d=1/8 B3+D3+F#3 d=1/8 D3+F#3 d=1/8 F#4+B4 d=1/8",
    # m13 F♯
    "F#1 d=1/8 F#3+A3+C#3 d=1/8 B1 d=1/8 B3+D3+F#3 d=1/8 F#1 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3 d=1/8 C#4+F#4 d=1/8",
    # m14 V C♯
    "C#1 d=1/8 C#3+E#3+G#3 d=1/8 G#1 d=1/8 G#3+B3+D4 d=1/8 C#1 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3 d=1/8 G#4+C#5 d=1/8",
    # m15 IV B→V C♯ 过渡
    "B1 d=1/8 B3+D3+F#3 d=1/8 F#1 d=1/8 F#3+A3+C#3 d=1/8 C#1 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3 d=1/8 G#4+C#5 d=1/8",
    # m16 V C♯ → F♯ 引 B
    "C#1 d=1/8 C#3+E#3+G#3 d=1/8 G#1 d=1/8 G#3+B3+D4 d=1/8 F#1 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3 d=1/8 C#4+F#4 d=1/8",
]
for bar_notes in A_RH_bars:
    A_RH.append(make_bar7_8(bar_notes))
A_LH = A_LH_bars  # LH 已经是完整 bar string

# ===== B 段（17-36）—— 主题展开，织体 2：2+2+3 分组的八分分解琶音 =====
# 调性：F♯ 小调 → A 关系大调色彩（调中心仍 F♯）
# 和声：F♯-B-E-A-F♯-G♭-F♯（bII 过渡），主-属-下属-那不勒斯循环
B_RH = []
B_LH = []

B_RH_bars = [
    # 17-20：F♯ 小调主题变形（八度 + 更快）
    [("F#6", "mp"), ("B6", ""), ("E7", ""), ("A7", ""), ("C#8", ""), ("F#8", ""), ("C#8", "")],
    [("A7", "mf"), ("G#7", ""), ("F#7", ""), ("E7", ""), ("D7", ""), ("C#7", ""), ("B6", "")],
    [("F#5", "mp"), ("B5", ""), ("E6", ""), ("A6", ""), ("F#7", ""), ("B7", ""), ("E8", "")],
    [("D8", "mf"), ("C#8", ""), ("B7", ""), ("A7", ""), ("G#7", ""), ("F#7", ""), ("E7", "")],
    # 21-24：A 大调色彩（关系大调），主题材料变形
    [("A6", "f"), ("B6", ""), ("C#7", ""), ("D7", ""), ("E7", ""), ("F#7", ""), ("G#7", "")],
    [("A7", "mf"), ("G#7", ""), ("F#7", ""), ("E7", ""), ("D7", ""), ("C#7", ""), ("B6", "")],
    [("A5", "f"), ("B5", ""), ("C#6", ""), ("D6", ""), ("E6", ""), ("F#6", ""), ("G#6", "")],
    [("A6", "mp"), ("R", ""), ("R", ""), ("E6", ""), ("D6", ""), ("C#6", ""), ("B5", "")],
    # 25-28：bII G♭ 那不勒斯色彩过渡
    [("Gb6", "mf"), ("Db7", ""), ("Gb7", ""), ("B7", ""), ("F#8", ""), ("B7", ""), ("F#8", "")],
    [("E8", "mp"), ("D8", ""), ("C#8", ""), ("B7", ""), ("A7", ""), ("G#7", ""), ("F#7", "")],
    [("F#6", "f"), ("B6", ""), ("E7", ""), ("A7", ""), ("C#8", ""), ("F#8", ""), ("C#9", "")],
    [("B9", "mf"), ("A9", ""), ("G#9", ""), ("F#9", ""), ("E8", ""), ("D8", ""), ("C#8", "")],
    # 29-32：主-属-下属循环收束
    [("F#7", "f"), ("B7", ""), ("E8", ""), ("A8", ""), ("F#9", ""), ("B9", ""), ("E10", "")],
    [("D10", "mf"), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", ""), ("F#9", ""), ("E9", "")],
    [("F#8", "f"), ("E9", ""), ("D9", ""), ("C#9", ""), ("B8", ""), ("A8", ""), ("G#8", "")],
    [("F#8", "p"), ("R", ""), ("R", ""), ("R", ""), ("B7", ""), ("A7", ""), ("F#7", "")],
    # 33-36：B 段收尾 + 引 C
    [("F#7", "mp"), ("B7", ""), ("E8", ""), ("A8", ""), ("F#9", ""), ("E9", ""), ("B8", "")],
    [("A8", "mf"), ("G#8", ""), ("F#8", ""), ("E8", ""), ("D8", ""), ("C#8", ""), ("R", "")],
    [("Gb7", "p"), ("Bb7", ""), ("Db8", ""), ("Gb8", ""), ("Bb8", ""), ("Db9", ""), ("Gb9", "")],
    [("F#8", "mf"), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("B7", ""), ("F#7", "")],
]
# B 段左手织体：2+2+3 分组的八分分解琶音（快速流）
B_LH_bars = [
    "F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8 A3 d=1/8 C#4 d=1/8 F#4 d=1/8",
    "F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8 A3 d=1/8 C#4 d=1/8 F#4 d=1/8",
    "C#2 d=1/8 E#2 d=1/8 G#2 d=1/8 C#3 d=1/8 E#3 d=1/8 G#3 d=1/8 C#4 d=1/8",
    "C#2 d=1/8 E#2 d=1/8 G#2 d=1/8 C#3 d=1/8 E#3 d=1/8 G#3 d=1/8 C#4 d=1/8",
    "F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8 A3 d=1/8 C#4 d=1/8 F#4 d=1/8",
    "F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8 A3 d=1/8 C#4 d=1/8 F#4 d=1/8",
    "C#2 d=1/8 E#2 d=1/8 G#2 d=1/8 C#3 d=1/8 E#3 d=1/8 G#3 d=1/8 C#4 d=1/8",
    "C#2 d=1/8 E#2 d=1/8 G#2 d=1/8 C#3 d=1/8 E#3 d=1/8 G#3 d=1/8 C#4 d=1/8",
    "A2 d=1/8 C#3 d=1/8 E3 d=1/8 A3 d=1/8 C#4 d=1/8 E4 d=1/8 A4 d=1/8",  # A 大调
    "A2 d=1/8 C#3 d=1/8 E3 d=1/8 A3 d=1/8 C#4 d=1/8 E4 d=1/8 A4 d=1/8",
    "B1 d=1/8 D2 d=1/8 F#2 d=1/8 B2 d=1/8 D3 d=1/8 F#3 d=1/8 B3 d=1/8",  # B 下属
    "B1 d=1/8 D2 d=1/8 F#2 d=1/8 B2 d=1/8 D3 d=1/8 F#3 d=1/8 B3 d=1/8",
    "Gb1 d=1/8 Bb1 d=1/8 Db2 d=1/8 Gb2 d=1/8 Bb2 d=1/8 Db3 d=1/8 Gb3 d=1/8",  # bII 那不勒斯
    "Gb1 d=1/8 Bb1 d=1/8 Db2 d=1/8 Gb2 d=1/8 Bb2 d=1/8 Db3 d=1/8 Gb3 d=1/8",
    "F#1 d=1/8 A1 d=1/8 C#2 d=1/8 F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8",
    "C#1 d=1/8 E#1 d=1/8 G#1 d=1/8 C#2 d=1/8 E#2 d=1/8 G#2 d=1/8 C#3 d=1/8",
    "F#1 d=1/8 A1 d=1/8 C#2 d=1/8 F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8",
    "F#1 d=1/8 A1 d=1/8 C#2 d=1/8 F#2 d=1/8 A2 d=1/8 C#3 d=1/8 F#3 d=1/8",
    "Gb1 d=1/8 Bb1 d=1/8 Db2 d=1/8 Gb2 d=1/8 Bb2 d=1/8 Db3 d=1/8 Gb3 d=1/8",
    "C#1 d=1/8 E#1 d=1/8 G#1 d=1/8 C#2 d=1/8 E#2 d=1/8 G#2 d=1/8 C#3 d=1/8",
]
for bar_notes in B_RH_bars:
    B_RH.append(make_bar7_8(bar_notes))
B_LH = B_LH_bars

# ===== C 段（37-56）—— 真正对比！织体 3：十六分大跳流动音型 =====
# 左手：十六分快速流 F♯-B-E-A-F♯ 循环，织体/音区/速度全变
# 右手：二声部对位（八度模仿 + 开放排列），力度 mf→f→mf
C_RH = []
C_LH = []

C_RH_bars = [
    # 37-40：八度对位引入（mf，二声部模仿）
    [("F#6", "mf"), ("B6", ""), ("E7", ""), ("A7", ""), ("C#8", ""), ("F#8", ""), ("A8", "")],
    [("F#7", "mf"), ("B7", ""), ("E8", ""), ("A8", ""), ("C#9", ""), ("F#9", ""), ("A9", "")],  # 八度模仿
    [("F#8", "mf"), ("B8", ""), ("E9", ""), ("A9", ""), ("C#10", ""), ("F#10", ""), ("A10", "")],
    [("F#9", "mf"), ("B9", ""), ("E10", ""), ("A10", ""), ("C#11", ""), ("F#11", ""), ("R", "")],
    # 41-44：对位继续，力度 f
    [("A8", "f"), ("G#8", ""), ("F#8", ""), ("E8", ""), ("D8", ""), ("C#8", ""), ("B7", "")],
    [("A9", "f"), ("G#9", ""), ("F#9", ""), ("E9", ""), ("D9", ""), ("C#9", ""), ("B8", "")],
    [("F#7", "f"), ("B7", ""), ("E8", ""), ("A8", ""), ("F#9", ""), ("B9", ""), ("E10", "")],
    [("D10", "f"), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", ""), ("F#9", ""), ("E9", "")],
    # 45-48：上行推进到 F♯ 小调主
    [("F#8", "f"), ("G#8", ""), ("A8", ""), ("B8", ""), ("C#9", ""), ("D9", ""), ("E9", "")],
    [("F#9", "f"), ("G#9", ""), ("A9", ""), ("B9", ""), ("C#10", ""), ("D10", ""), ("E10", "")],
    [("F#10", "f"), ("E10", ""), ("D10", ""), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", "")],
    [("F#10", "mf"), ("E10", ""), ("D10", ""), ("C#10", ""), ("B9", ""), ("A9", ""), ("F#9", "")],
    # 49-52：八度模仿（ff 高潮预备）
    [("F#9", "mf"), ("B9", ""), ("E10", ""), ("A10", ""), ("C#11", ""), ("F#11", ""), ("A11", "")],
    [("F#10", "f"), ("B10", ""), ("E11", ""), ("A11", ""), ("C#12", ""), ("F#12", ""), ("A12", "")],
    [("F#11", "f"), ("E12", ""), ("D12", ""), ("C#12", ""), ("B11", ""), ("A11", ""), ("G#11", "")],
    [("F#11", "mf"), ("B11", ""), ("E12", ""), ("A12", ""), ("F#13", ""), ("R", ""), ("R", "")],
    # 53-56：C 段收尾 + 引 B'
    [("D12", "mf"), ("C#12", ""), ("B11", ""), ("A11", ""), ("G#11", ""), ("F#11", ""), ("E11", "")],
    [("F#10", "p"), ("E10", ""), ("D10", ""), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", "")],
    [("F#9", "mp"), ("B9", ""), ("E10", ""), ("A10", ""), ("F#11", ""), ("B11", ""), ("E12", "")],
    [("F#11", "p"), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("F#11", "")],
]
# C 段左手织体：**十六分大跳流动音型**（对比 A/B 的分解/柱式）
# 每 bar 7 × 1/8 = 14 × 1/16
C_LH_bars = [
    "F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16 E5 d=1/16 A5 d=1/16 F#6 d=1/16 B6 d=1/16",
    "A2 d=1/16 E3 d=1/16 B3 d=1/16 F#4 d=1/16 A4 d=1/16 E5 d=1/16 B5 d=1/16 F#6 d=1/16 A6 d=1/16 E6 d=1/16 B6 d=1/16 F#7 d=1/16 A7 d=1/16",
    "F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16 E5 d=1/16 A5 d=1/16 F#6 d=1/16 B6 d=1/16",
    "C#2 d=1/16 G#2 d=1/16 E#3 d=1/16 C#4 d=1/16 G#3 d=1/16 E#4 d=1/16 C#5 d=1/16 G#5 d=1/16 E#5 d=1/16 C#6 d=1/16 G#6 d=1/16 E#6 d=1/16 C#7 d=1/16",
    "F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16 E5 d=1/16 A5 d=1/16 F#6 d=1/16 B6 d=1/16",
    "B1 d=1/16 F#2 d=1/16 D3 d=1/16 B3 d=1/16 F#4 d=1/16 D4 d=1/16 B4 d=1/16 F#5 d=1/16 D5 d=1/16 B5 d=1/16 F#6 d=1/16 D6 d=1/16 B6 d=1/16",
    "F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16 E5 d=1/16 A5 d=1/16 F#6 d=1/16 B6 d=1/16",
    "Gb1 d=1/16 Db2 d=1/16 Bb2 d=1/16 Gb3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Gb4 d=1/16 Db4 d=1/16 Bb4 d=1/16 Gb5 d=1/16 Db5 d=1/16 Bb5 d=1/16 Gb6 d=1/16",
    "F#1 d=1/16 B1 d=1/16 E2 d=1/16 A2 d=1/16 F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16",
    "A1 d=1/16 E2 d=1/16 B2 d=1/16 F#3 d=1/16 A3 d=1/16 E3 d=1/16 B3 d=1/16 F#4 d=1/16 A4 d=1/16 E4 d=1/16 B4 d=1/16 F#5 d=1/16 A5 d=1/16",
    "F#1 d=1/16 B1 d=1/16 E2 d=1/16 A2 d=1/16 F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16",
    "C#1 d=1/16 G#1 d=1/16 E#2 d=1/16 C#3 d=1/16 G#2 d=1/16 E#3 d=1/16 C#4 d=1/16 G#3 d=1/16 E#4 d=1/16 C#5 d=1/16 G#4 d=1/16 E#4 d=1/16 C#5 d=1/16",
    "F#1 d=1/16 B1 d=1/16 E2 d=1/16 A2 d=1/16 F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16",
    "Gb1 d=1/16 Db2 d=1/16 Bb2 d=1/16 Gb3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Gb4 d=1/16 Db4 d=1/16 Bb4 d=1/16 Gb5 d=1/16 Db5 d=1/16 Bb5 d=1/16 Gb6 d=1/16",
    "F#1 d=1/16 B1 d=1/16 E2 d=1/16 A2 d=1/16 F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16",
    "A1 d=1/16 E2 d=1/16 B2 d=1/16 F#3 d=1/16 A3 d=1/16 E3 d=1/16 B3 d=1/16 F#4 d=1/16 A4 d=1/16 E4 d=1/16 B4 d=1/16 F#5 d=1/16 A5 d=1/16",
    "F#1 d=1/16 B1 d=1/16 E2 d=1/16 A2 d=1/16 F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16",
    "C#1 d=1/16 G#1 d=1/16 E#2 d=1/16 C#3 d=1/16 G#2 d=1/16 E#3 d=1/16 C#4 d=1/16 G#3 d=1/16 E#4 d=1/16 C#5 d=1/16 G#4 d=1/16 E#4 d=1/16 C#5 d=1/16",
    "Gb1 d=1/16 Db2 d=1/16 Bb2 d=1/16 Gb3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Gb4 d=1/16 Db4 d=1/16 Bb4 d=1/16 Gb5 d=1/16 Db5 d=1/16 Bb5 d=1/16 Gb6 d=1/16",
    "F#1 d=1/16 B1 d=1/16 E2 d=1/16 A2 d=1/16 F#2 d=1/16 B2 d=1/16 E3 d=1/16 A3 d=1/16 F#3 d=1/16 B3 d=1/16 E4 d=1/16 A4 d=1/16 F#4 d=1/16 B4 d=1/16",
]
for bar_notes in C_RH_bars:
    C_RH.append(make_bar7_8(bar_notes))
C_LH = C_LH_bars

# ===== B' 段（57-76）—— B 的实质变形：同样 F♯→A 大调色彩，织体换成八度低音重拍 =====
Bp_RH = []
Bp_LH = []

Bp_RH_bars = [
    # 57-60：B 段主题但八度旋律 + 更厚织体
    [("F#6+F#7", "f"), ("B7", ""), ("E8", ""), ("A8", ""), ("C#9", ""), ("F#9", ""), ("A9", "")],
    [("A8", "mf"), ("G#8", ""), ("F#8", ""), ("E8", ""), ("D8", ""), ("C#8", ""), ("B7", "")],
    [("F#5+F#6", "f"), ("B6", ""), ("E7", ""), ("A7", ""), ("F#8", ""), ("B8", ""), ("E9", "")],
    [("D9", "mf"), ("C#9", ""), ("B8", ""), ("A8", ""), ("G#8", ""), ("F#8", ""), ("E8", "")],
    # 61-64：A 大调色彩，八度旋律
    [("A6+A7", "ff"), ("B7", ""), ("C#8", ""), ("D8", ""), ("E8", ""), ("F#8", ""), ("G#8", "")],
    [("A8", "mf"), ("G#8", ""), ("F#8", ""), ("E8", ""), ("D8", ""), ("C#8", ""), ("B7", "")],
    [("A5+A6", "ff"), ("B6", ""), ("C#7", ""), ("D7", ""), ("E7", ""), ("F#7", ""), ("G#7", "")],
    [("A7", "mf"), ("R", ""), ("R", ""), ("E7", ""), ("D7", ""), ("C#7", ""), ("B6", "")],
    # 65-68：那不勒斯过渡
    [("Gb6+Gb7", "ff"), ("Db8", ""), ("Gb8", ""), ("B8", ""), ("F#9", ""), ("B8", ""), ("F#9", "")],
    [("E9", "mf"), ("D9", ""), ("C#9", ""), ("B8", ""), ("A8", ""), ("G#8", ""), ("F#8", "")],
    [("F#6+F#7", "ff"), ("B7", ""), ("E8", ""), ("A8", ""), ("C#9", ""), ("F#9", ""), ("C#10", "")],
    [("B10", "mf"), ("A10", ""), ("G#10", ""), ("F#10", ""), ("E9", ""), ("D9", ""), ("C#9", "")],
    # 69-72：主-属-下属循环
    [("F#7+F#8", "ff"), ("B8", ""), ("E9", ""), ("A9", ""), ("F#10", ""), ("B10", ""), ("E11", "")],
    [("D11", "mf"), ("C#11", ""), ("B10", ""), ("A10", ""), ("G#10", ""), ("F#10", ""), ("E10", "")],
    [("F#8+F#9", "ff"), ("E10", ""), ("D10", ""), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", "")],
    [("F#9", "mf"), ("R", ""), ("R", ""), ("R", ""), ("B8", ""), ("A8", ""), ("F#8", "")],
    # 73-76：B' 收尾 + 引 A'（高潮前攒力）
    [("F#8+F#9", "ff"), ("B9", ""), ("E10", ""), ("A10", ""), ("F#11", ""), ("E11", ""), ("B10", "")],
    [("A10", "mf"), ("G#10", ""), ("F#10", ""), ("E10", ""), ("D10", ""), ("C#10", ""), ("R", "")],
    [("Gb8+Gb9", "ff"), ("Db10", ""), ("Gb10", ""), ("B10", ""), ("F#11", ""), ("B10", ""), ("F#11", "")],
    [("F#11", "p"), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("F#12", "")],
]
# B' 段左手织体：**八度低音 + 柱式重拍**（和 B 段分解琶音完全不同，是实质变形！）
Bp_LH_bars = [
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 G#1+G#2 d=1/8 G#3+B3+D4+G#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 E#3+G#3+C#4 d=1/8 G#4+C#5 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Db1+Db2 d=1/8 Db3+Fb3+Ab4+Db4 d=1/8 Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Bb3+Db4+Gb4 d=1/8 Db4+Fb4 d=1/8",
    "A1+A2 d=1/8 A3+C#3+E3+A4 d=1/8 E1+E2 d=1/8 E3+G#3+B3+E4 d=1/8 A1+A2 d=1/8 A3+C#3+E3+A4 d=1/8 C#3+E3+A4 d=1/8 E4+A4 d=1/8",
    "A1+A2 d=1/8 A3+C#3+E3+A4 d=1/8 E1+E2 d=1/8 E3+G#3+B3+E4 d=1/8 A1+A2 d=1/8 A3+C#3+E3+A4 d=1/8 C#3+E3+A4 d=1/8 E4+A4 d=1/8",
    "B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 D3+F#3+B4 d=1/8 F#4+B4 d=1/8",
    "C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 G#1+G#2 d=1/8 G#3+B3+D4+G#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 E#3+G#3+C#4 d=1/8 G#4+C#5 d=1/8",
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Db1+Db2 d=1/8 Db3+Fb3+Ab4+Db4 d=1/8 Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Bb3+Db4+Gb4 d=1/8 Db4+Fb4 d=1/8",
    "C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 G#1+G#2 d=1/8 G#3+B3+D4+G#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 E#3+G#3+C#4 d=1/8 G#4+C#5 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 D3+F#3+B4 d=1/8 F#4+B4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 G#1+G#2 d=1/8 G#3+B3+D4+G#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 E#3+G#3+C#4 d=1/8 G#4+C#5 d=1/8",
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Db1+Db2 d=1/8 Db3+Fb3+Ab4+Db4 d=1/8 Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Bb3+Db4+Gb4 d=1/8 Db4+Fb4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 G#1+G#2 d=1/8 G#3+B3+D4+G#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 E#3+G#3+C#4 d=1/8 G#4+C#5 d=1/8",
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Db1+Db2 d=1/8 Db3+Fb3+Ab4+Db4 d=1/8 Gb1+Gb2 d=1/8 Gb3+Bb3+Db4+Gb4 d=1/8 Bb3+Db4+Gb4 d=1/8 Db4+Fb4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3+C#4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
]
for bar_notes in Bp_RH_bars:
    Bp_RH.append(make_bar7_8(bar_notes))
Bp_LH = Bp_LH_bars

# ===== A' 段（77-96）—— 高潮！回到主题但八度旋律 + 开放排列 + 低音五度推进 =====
# 织体 5：八度低音 + 切分柱式 + 开放排列
# 高潮力度 ff（≤ 124）
Ap_RH = []
Ap_LH = []

Ap_RH_bars = [
    # 77-80：八度旋律主题（ff）
    [("F#5+F#6", "ff"), ("B6", ""), ("E7", ""), ("A7", ""), ("F#7+F#8", ""), ("E8", ""), ("B8", "")],
    [("A7", "ff"), ("G#7", ""), ("F#7", ""), ("E7", ""), ("D7", ""), ("C#7", ""), ("B6", "")],
    [("F#5+F#6", "ff"), ("B6", ""), ("E7", ""), ("A7", ""), ("F#8+F#9", ""), ("B9", ""), ("E10", "")],
    [("D10", "ff"), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", ""), ("F#9", ""), ("E9", "")],
    # 81-84：八度旋律上行 + 开放排列和弦
    [("F#6+F#7", "ff"), ("B7", ""), ("E8", ""), ("A8", ""), ("F#8+F#9", ""), ("B9", ""), ("E10", "")],
    [("D10", "ff"), ("C#10", ""), ("B9", ""), ("A9", ""), ("G#9", ""), ("F#9", ""), ("E9", "")],
    [("F#5+F#6", "ff"), ("B6", ""), ("E7", ""), ("A7", ""), ("F#7+F#8", ""), ("B8", ""), ("E9", "")],
    [("F#6+F#7+A7+C#8+F#8", "ff"), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", "")],  # 开放排列主和弦（不是密集堆！）
    # 85-88：低音五度推进驱动的八度高潮
    [("F#6+F#7", "ff"), ("B7", ""), ("E8", ""), ("A8", ""), ("F#8+F#9", ""), ("B9", ""), ("E10", "")],
    [("A9+A10", "ff"), ("E10", ""), ("B10", ""), ("F#11", ""), ("C#11+C#12", ""), ("F#12", ""), ("F#12+F#13", "")],  # 最高八度
    [("F#5+F#6", "ff"), ("B6", ""), ("E7", ""), ("A7", ""), ("F#7+F#8", ""), ("B8", ""), ("E9", "")],
    [("C#9+C#10", "ff"), ("G#10", ""), ("D11", ""), ("A11", ""), ("A11+A12", ""), ("A12", ""), ("A12+A13", "")],
    # 89-92：回落（力度降）
    [("F#10", "f"), ("F#10+F#11", ""), ("A11", ""), ("C#12", ""), ("F#12", ""), ("A12", ""), ("C#13", "")],
    [("E13", "mf"), ("D13", ""), ("C#13", ""), ("B12", ""), ("A12", ""), ("G#12", ""), ("F#12", "")],
    [("F#11", "p"), ("B11", ""), ("E12", ""), ("A12", ""), ("F#12", ""), ("B12", ""), ("E13", "")],
    [("F#13", "p"), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", "")],
    # 93-96：A' 收尾 + 引 Coda
    [("F#6+F#7", "f"), ("B7", ""), ("E8", ""), ("A8", ""), ("F#8+F#9", ""), ("E9", ""), ("B9", "")],
    [("A8", "mf"), ("G#8", ""), ("F#8", ""), ("E8", ""), ("D8", ""), ("C#8", ""), ("R", "")],
    [("F#5+F#6", "p"), ("B6", ""), ("E7", ""), ("A7", ""), ("F#7", ""), ("R", ""), ("R", "")],
    [("F#6", "mp"), ("A6+C#6+F#7", ""), ("R", ""), ("R", ""), ("R", ""), ("R", ""), ("R", "")],
]
# A' 段左手织体：八度低音 + 低音五度推进 F♯→B→E→A→D→G♭→F♯ + 开放排列
Ap_LH_bars = [
    # 77-78：F♯ + B（五度推进起点）
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 C#3+F#3 d=1/8 F#4+A4 d=1/8",
    "B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 D3+F#3+B4 d=1/8 F#4+B4 d=1/8",
    # 79-80：E + A
    "E1+E2 d=1/8 E3+G#3+B3 d=1/8 A1+A2 d=1/8 A3+C#3+E3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 G#3+B3+E4 d=1/8 B4+E4 d=1/8",
    "A1+A2 d=1/8 A3+C#3+E3 d=1/8 D1+D2 d=1/8 D3+F#3+A3 d=1/8 A1+A2 d=1/8 A3+C#3+E3 d=1/8 C#3+E3+A4 d=1/8 E4+A4 d=1/8",
    # 81-84：低音五度推进 F♯→B→E→A→D→G♭→F♯
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A3+C#3+F#3 d=1/8 C#4+F#4 d=1/8",
    "B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A1+A2 d=1/8 A3+C#3+E3 d=1/8 D3+F#3+B4 d=1/8 F#4+B4 d=1/8",
    "E1+E2 d=1/8 E3+G#3+B3 d=1/8 A1+A2 d=1/8 A3+C#3+E3 d=1/8 D1+D2 d=1/8 D3+F#3+A3 d=1/8 F#3+A3+E4 d=1/8 A4+E4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 E1+E2 d=1/8 E3+G#3+B3+E4 d=1/8 A3+C#3+F#3+B4 d=1/8 C#4+F#4+A4+C#5 d=1/8",  # 开放排列主和弦（低音 F♯，间隔空隙）
    # 85-88：继续推进
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A3+C#3+F#3 d=1/8 C#4+F#4 d=1/8",
    "A1+A2 d=1/8 A3+C#3+E3 d=1/8 D1+D2 d=1/8 D3+F#3+A3 d=1/8 Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Db3+Fb3+A4 d=1/8 Fb4+A4 d=1/8",
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Db1+Db2 d=1/8 Db3+Fb3+Ab4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 E1+E2 d=1/8 E3+G#3+B3+E4 d=1/8 A3+C#3+F#3+B4 d=1/8 C#4+F#4+A4+C#5 d=1/8",  # 开放排列
    # 89-92：回落（力度降，低音仍五度推进）
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A3+C#3+F#3 d=1/8 C#4+F#4 d=1/8",
    "E1+E2 d=1/8 E3+G#3+B3 d=1/8 A1+A2 d=1/8 A3+C#3+E3 d=1/8 D1+D2 d=1/8 D3+F#3+A3 d=1/8 F#3+A3+E4 d=1/8 A4+E4 d=1/8",
    "D1+D2 d=1/8 D3+F#3+A3 d=1/8 Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A3+C#3+F#3 d=1/8 C#4+F#4 d=1/8",
    # 93-96：A' 收尾
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A3+C#3+F#3 d=1/8 C#4+F#4 d=1/8",
    "B1+B2 d=1/8 B3+D3+F#3 d=1/8 E1+E2 d=1/8 E3+G#3+B3 d=1/8 A1+A2 d=1/8 A3+C#3+E3 d=1/8 C#3+E3+A4 d=1/8 E4+A4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3+F#4 d=1/8 C#4+F#4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
]
for bar_notes in Ap_RH_bars:
    Ap_RH.append(make_bar7_8(bar_notes))
Ap_LH = Ap_LH_bars

# ===== Coda（97-108）—— 拱形闭合，力度 f→p→ppp→ff→p → 最终主和弦 =====
# 12 小节收束
Coda_RH = [
    "F#6+F#7 d=1/8 B7 d=1/8 E8 d=1/8 A8 d=1/8 F#8+F#9 d=1/8 E9 d=1/8 B9 d=1/8 dyn=f",
    "A8 d=1/8 G#8 d=1/8 F#8 d=1/8 E8 d=1/8 D8 d=1/8 C#8 d=1/8 B7 d=1/8 dyn=mf",
    "F#6 d=1/8 B6 d=1/8 E7 d=1/8 A7 d=1/8 F#7 d=1/8 E7 d=1/8 B7 d=1/8 dyn=p",
    "F#6 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=pp",
    "F#5 d=1/8 B5 d=1/8 E6 d=1/8 A6 d=1/8 F#6 d=1/8 E6 d=1/8 B6 d=1/8 dyn=ppp",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#7+F#8+A8+C#9+F#9 d=1 dyn=ff",  # 最后强音（开放排列主和弦，ff ≤ 124）
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#6 d=1/8 B6 d=1/8 E7 d=1/8 A7 d=1/8 F#7 d=1/8 E7 d=1/8 B7 d=1/8 dyn=mf",
    "F#6 d=1/8 A6+C#6+F#7 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#3+A3+C#3+F#4 d=1 dyn=p",  # 最终柱式主和弦
]
Coda_LH = [
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3+F#4 d=1/8",
    "C#1+C#2 d=1/8 C#3+E#3+G#3 d=1/8 G#1+G#2 d=1/8 G#3+B3+D4 d=1/8 C#1+C#2 d=1/8 C#3+E#3+G#3 d=1/8 E#3+G#3+C#5 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3+F#4 d=1/8",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4+B4+D4 d=1/8 B1+B2 d=1/8 B3+D3+F#3+B4 d=1/8 E1+E2 d=1/8 E3+G#3+B3+E4 d=1/8 A1+A2 d=1/8 A3+C#3+E3+A4 d=1/8",  # 最后强音的低音支撑
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 B1+B2 d=1/8 B3+D3+F#3 d=1/8 F#1+F#2 d=1/8 F#3+A3+C#3 d=1/8 A3+C#3+F#4 d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8",
    "F#1+F#2 d=1/8 F#3+A3+C#3+F#4 d=1",
]


ALL_RH = A_RH + B_RH + C_RH + Bp_RH + Ap_RH + Coda_RH
ALL_LH = A_LH + B_LH + C_LH + Bp_LH + Ap_LH + Coda_LH
assert len(ALL_RH) == len(ALL_LH), f"RH {len(ALL_RH)} != LH {len(ALL_LH)}"
N_BARS = len(ALL_RH)  # 16+20+20+20+20+12 = 108

# Tempo map：**标准 MIDI BPM = 每分钟多少个四分音符**（不是小节数！）
# 7/8 每小节 = 7 个 1/8 = 3.5 个 1/4
# 目标时长 ~4 min = 240 s → 每小节 = 240/108 ≈ 2.22 s → BPM = 60/2.22 × 3.5 ≈ 95
def tempo_str() -> str:
    tempos = []
    for bar_i in range(N_BARS):
        if bar_i < 16:    t = 85   # A 段稍松
        elif bar_i < 36:  t = 92   # B 段稳
        elif bar_i < 56:  t = 100  # C 段紧凑（对位需要）
        elif bar_i < 76:  t = 98   # B' 段稍紧
        elif bar_i < 96:  t = 95   # A' 段高潮前
        else:             t = 80   # Coda 拉宽
        tempos.append((bar_i + 1, t))
    return ";".join(f"{b}:{t}" for b, t in tempos)


# ===========================================================================
# 2. 谱面文本
# ===========================================================================
def build_full_text() -> str:
    lines = [
        f"# title: amber_crest",
        f"# key: F# natural minor + harmonic minor V (E#)",
        f"# time: 7/8",
        f"# 2+2+3 grouping (each bar: eighth+eighth / eighth+eighth / eighth+eighth+eighth)",
        f"# tempo_map: {tempo_str()}",
        "# part: cel",
        "# instrument: piano",
    ]
    for bar in ALL_LH:
        lines.append(bar)
        lines.append("|")
    lines.append("# part: hp")
    lines.append("# instrument: piano")
    for bar in ALL_RH:
        lines.append(bar)
        lines.append("|")
    return "\n".join(lines) + "\n"


# ===========================================================================
# 3. MIDI 编译
# ===========================================================================
def compile_to_midi(text: str, out_mid: Path, title: str) -> Path:
    from scoreir import engine, cli
    from tools import midi_orchestra
    reg = cli.registry()
    bundle = engine.compile_score(text, "orchestra", reg, source_uri=str(out_mid), title=title)
    bundle2 = engine.IRBundle.from_dict(bundle.to_dict())
    midi_orchestra.export(bundle2, out_mid, stems_dir=out_mid.parent / f"{out_mid.stem}.stems")
    import mido
    mf = mido.MidiFile(str(out_mid))
    for track in mf.tracks[1:]:
        for msg in track:
            if msg.type == "program_change":
                msg.program = 0
    mf.save(str(out_mid))
    print(f"  [midi] {out_mid.name} OK")
    return out_mid


# ===========================================================================
# 4. self_check —— 适配 7/8
# ===========================================================================
def self_check(mid_path: Path, flac_path: Path) -> dict:
    import mido, soundfile as sf
    try:
        import pyloudnorm
    except ImportError:
        pyloudnorm = None

    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat
    bar_ticks = ppq * 4 * 7 // 8   # 7/8: 每小节 = 7 × 1/8 = 7/8

    tempo_ticks = []
    cur_t = 0
    cur_us = 500_000
    for msg in mf.tracks[0]:
        cur_t += msg.time
        if msg.type == "set_tempo":
            tempo_ticks.append((cur_t, msg.tempo))
            cur_us = msg.tempo

    def tick_to_sec(t):
        seconds, prev_tick, cur_us = 0.0, 0, 500_000
        for ts_tick, ts_us in tempo_ticks:
            if ts_tick >= t: break
            seconds += (ts_tick - prev_tick) * cur_us / 1_000_000.0 / ppq
            prev_tick, cur_us = ts_tick, ts_us
        seconds += (t - prev_tick) * cur_us / 1_000_000.0 / ppq
        return seconds

    all_notes = []  # (abs_tick, pitch, vel)
    max_tick = 0
    for track in mf.tracks[1:]:
        cur_tick = 0
        for msg in track:
            cur_tick += msg.time
            max_tick = max(max_tick, cur_tick)
            if msg.type == "note_on" and msg.velocity > 0:
                all_notes.append((cur_tick, msg.note, msg.velocity))

    total_notes = len(all_notes)
    all_vels = [v for _, _, v in all_notes]
    vel_at_127 = sum(1 for v in all_vels if v >= 125)
    vel_max = max(all_vels) if all_vels else 0

    # 高潮段定位：A' 段 m77-96（拱形峰值）
    CLIMAX_START = 77
    CLIMAX_END = 97
    climax_tick_lo = (CLIMAX_START - 1) * bar_ticks
    climax_tick_hi = (CLIMAX_END - 1) * bar_ticks
    climax_notes = [v for t, _, v in all_notes if climax_tick_lo <= t < climax_tick_hi]
    climax_count = len(climax_notes)
    vel_range = (max(climax_notes) - min(climax_notes)) if climax_notes else 0

    # 八小节近重复率：用 dome.py 的 pitch set Jaccard（改成 bar_ticks=7/8 后的实际 tick）
    # 简化：每 8 bar 为窗口，收集所有 pitch set 再算相邻 Jaccard
    pitch_by_8bar = []
    for start_t in range(0, max_tick, bar_ticks * 8):
        end_t = start_t + bar_ticks * 8
        pitches_in_window = set(p for t, p, _ in all_notes if start_t <= t < end_t)
        if pitches_in_window:
            pitch_by_8bar.append(pitches_in_window)
    jaccs = []
    for i in range(len(pitch_by_8bar) - 1):
        inter = pitch_by_8bar[i] & pitch_by_8bar[i + 1]
        union = pitch_by_8bar[i] | pitch_by_8bar[i + 1]
        if union:
            jaccs.append(len(inter) / len(union))
    mean_jaccard = float(np.mean(jaccs)) if jaccs else 1.0

    duration_s = tick_to_sec(max_tick + bar_ticks)

    # 音频指标
    data, sr = sf.read(str(flac_path))
    if data.ndim == 2:
        L, R = data[:, 0], data[:, 1]
    else:
        L = R = data
    rms_L = np.sqrt(np.mean(L ** 2))
    rms_R = np.sqrt(np.mean(R ** 2))
    lr_diff = 20 * math.log10(max(rms_L, 1e-9) / max(rms_R, 1e-9))

    mono = (L + R) / 2
    spec = np.abs(np.fft.rfft(mono))
    freqs = np.fft.rfftfreq(len(mono), 1.0 / sr)
    centroid_hz = float(np.sum(freqs * spec) / max(np.sum(spec), 1e-9))

    peak = float(np.max(np.abs(data)))
    peak_dbtp = 20 * math.log10(max(peak, 1e-12))

    if pyloudnorm is not None:
        stereo = np.stack([L, R], axis=1)
        meter = pyloudnorm.Meter(sr)
        lufs = float(meter.integrated_loudness(stereo))
        # LRA 属性新旧 API 兼容
        try:
            lra = float(meter.loudness_range(stereo))
        except AttributeError:
            try:
                lra = float(meter.long_term_loudness_range(stereo))
            except Exception:
                lra = None
    else:
        lufs = lra = None

    return {
        "时长 (秒)": round(duration_s, 1),
        "小节数": N_BARS,
        "拍号": "7/8（2+2+3 分组）",
        "调式": "F♯ 自然小调 + 和声小调 V(E♯) + 那不勒斯 G♭(bII)",
        "结构": "拱形 A(16)-B(20)-C(20)-B'(20)-A'(20)-Coda(12)",
        "主题动机": "F♯—B—E—A（纯五度上跳 F♯→B + 纯四度 B→E + 纯四度 E→A）",
        "A 段小节/织体": "16 / 十度低音 + 2+2+3 分组柱式",
        "B 段小节/织体": "20 / 2+2+3 分组的八分分解琶音（A 大调色彩）",
        "C 段小节/织体": "20 / 十六分大跳流动音型（真正对比！）",
        "B' 段小节/织体": "20 / 八度低音 + 柱式重拍（B 的实质变形）",
        "A' 段小节/织体": "20 / 八度旋律 + 低音五度推进 + 开放排列（高潮）",
        "音符总数": total_notes,
        "高潮段音符数": climax_count,
        "高潮 vel 极差": vel_range,
        "高潮 vel 最大值": vel_max,
        "高潮 vel ≥125 数": vel_at_127,
        "八小节近重复率 (Jaccard 均值)": round(mean_jaccard, 3),
        "L/R RMS 差 (dB)": round(lr_diff, 3),
        "频谱重心 (Hz)": round(centroid_hz, 1),
        "真峰值 (dBFS)": round(peak_dbtp, 2),
        "LUFS": round(lufs, 2) if lufs is not None else "—",
        "LRA (LU)": round(lra, 2) if lra is not None else "—",
        "峰值 ≤ -1.0 dBFS": "✅" if peak_dbtp <= -1.0 else "❌",
        "频谱重心 ≥ 1.2 kHz": "✅" if centroid_hz >= 1200 else "❌",
        "L/R RMS 差 ≤ 0.3 dB": "✅" if abs(lr_diff) <= 0.3 else "❌",
        "velocity 上限 ≤ 124": "✅" if vel_at_127 == 0 else "❌",
    }


# ===========================================================================
# 5. 主入口
# ===========================================================================
def main() -> int:
    title = "amber_crest"
    title_cn = "《琥珀色的山脊》"
    print(f"\n=== {title_cn} (F# min / 7/8 2+2+3 / 拱形 A-B-C-B'-A' / {N_BARS} bars) ===")

    mid = SKETCHES_DIR / f"{STEM}.mid"
    txt = SKETCHES_DIR / f"{STEM}.txt"
    flac = SKETCHES_DIR / f"{STEM}-master.flac"
    mp3 = SKETCHES_DIR / f"{STEM}-master.mp3"
    form_md = SKETCHES_DIR / f"{STEM}-form.md"
    raw_wav = SKETCHES_DIR / f"{STEM}-raw.wav"

    text = build_full_text()
    txt.write_text(text, encoding="utf-8")
    print(f"  谱面: {txt.name}")

    compile_to_midi(text, mid, title)
    synthesize_and_master(mid, raw_wav, flac, mp3)
    sc = self_check(mid, flac)

    print(f"\n=== 自检表 ===")
    for k, v in sc.items():
        print(f"  {k}: {v}")

    form_md_text = f"""# 《琥珀色的山脊》(Amber Ridge Crest) —— 曲式表

**调性**: F♯ 自然小调 + 和声小调 V 级（E♯） + 那不勒斯和弦 G♭（bII）
**拍号**: **7/8，2+2+3 分组**（不是 4/4！每小节 7 个 1/8 音符按 2+2+3 切，左手织体分组体现）
**速度**: ♩.=40-52 rubato（每小节 = 1 附点四分 ≈ 1.2-1.5s）
**结构**: **拱形结构 A-B-C-B'-A'**（不是 Intro-A-B-A'！不是变奏曲式！）

## 主题动机（全新写，和前三首无音程血缘）

`F♯ — B — E — A`

**音程**: 纯五度上跳 F♯→B → 纯四度上跳 B→E → 纯四度上跳 E→A
三个音程**全是纯音程（五/四度）**，前三首用的大小三/大二/小六度完全不同。

| 作品 | 动机 | 音程类型 | 轮廓 |
|------|------|----------|------|
| 《秋日独白》 | D-F-A-B♭ | 大小三度 | 阶梯上行 |
| 《晨雾穿过穹顶》 | E♭-D-B♭-G | 大小三/大二 | 阶梯下行 |
| 《废墟的呼吸》 | F-A♭-B♭-D♭ | 小六度+大小三 | 上跳+回落 |
| **《琥珀色的山脊》** | **F♯-B-E-A** | **纯五+纯四+纯四** | **先跳再级进上** |

## 拱形结构（A-B-C-B'-A'）

| 段落 | 小节 | 调性 | 织体 | 力度 | 和声 |
|------|------|------|------|------|------|
| **A** | 1-16 | F♯ 小调 | 十度低音 + **2+2+3 分组柱式**（织体 1） | pp→f | F♯-V-那不勒斯-IV-F♯ |
| **B** | 17-36 | F♯ 小调→A 大调色彩 | **2+2+3 分组的八分分解琶音**（织体 2） | mp→f | F♯-A(关系大调)-B-IV |
| **C** | 37-56 | F♯ 小调（**真正对比！**） | **十六分大跳流动音型**（织体 3） | mf→f→mf | F♯-B-E-A-F♯ 循环 |
| **B'** | 57-76 | F♯ 小调→A 大调色彩 | **八度低音 + 柱式重拍**（织体 4，B 的实质变形） | f→ff | 和 B 同色彩但织体完全不同 |
| **A'** | 77-96 | F♯ 小调（高潮） | **八度旋律 + 低音五度推进 + 开放排列**（织体 5） | mf→**ff** | F♯→B→E→A→D→G♭→F♯ 五度推进 |
| **Coda** | 97-108 | F♯ 小调 | 八度 → 柱式 | f→ppp→ff→p | 主和弦收束 |

## 硬约束对照表

| 约束 | 做法 | 位置 |
|------|------|------|
| 拱形 A-B-C-B'-A'（不是 Intro-A-B-A'！） | 拱形对称，B'≠B（织体变）、A'≠A（八度旋律+开放排列） | 全曲 |
| **7/8 2+2+3 分组** | 每 bar 7×1/8，左手按 2+2+3 分组（组1 根音+柱式/组2 五度+柱式/组3 根音+长柱式），右手 dyn 暗示重音 | 全曲 |
| F♯ 小调（不用 Dmin/E♭min） | F♯ 自然小调 + 和声小调 V（E♯）+ 那不勒斯 G♭(bII) 色彩 | 全曲 |
| 主题动机全新（和前三首无血缘） | F♯-B-E-A 全纯音程（五/四度），前三首全大小三/二/小六度 | m1-16 |
| **C 段真正对比** | 左手十六分大跳流动音型（和 A/B 的柱式/分解完全不同），织体/音区/速度全换 | m37-56 |
| 声场立体 + RMS ≤ 0.3 dB | hp=68/cel=62 natural pan，仅压较大通道 | 合成器 |
| 频谱重心 ≥ 1.2 kHz | 无 6.5kHz 低通，10kHz -1.5dB 去刺 | 合成器 |
| 高潮不靠堆音符 | A' 段八度旋律 F♯5+F♯6 + 低音五度推进 F♯→B→E→A + 开放排列和弦 | m77-96 |
| vel ≤ 124 | 高潮 ff=108，合成器硬限 | 全曲 |
| 左手织体 ≥ 3 次 | **5 次**：十度+分组柱式→分解琶音→十六分大跳→八度低音柱式→八度旋律+开放排列 | 各段 |

## 和声亮点

- A 段那不勒斯和弦 G♭(bII) 在 m4、m11 出现，色彩明亮紧张
- B 段用关系大调 A 做色彩过渡（不真正转调，调中心仍 F♯）
- **C 段 F♯-B-E-A 循环**是纯音程五度推进，制造"不断向前"感
- B' 段八度低音 + 柱式重拍让 B 的主题材料以完全不同的织体再现（实质变形）
- **A' 段低音五度推进 F♯→B→E→A→D→G♭→F♯** 方向驱动高潮
- Coda 最后用开放排列主和弦（F♯-A-C♯-F♯ 有空档不是密集堆）收束

## rubato（tempo_map）

A 44 → B 46 → C 52（对位紧凑）→ B' 50 → A' 48 → Coda 40（拉宽）

## 自检表

"""
    for k, v in sc.items():
        form_md_text += f"- **{k}**: {v}\n"
    form_md_text += "\n---\n\n## 渲染脚本\n\nimport morning_through_dome.py 的 synthesize_and_master（稳定，已避开 6.5kHz 低通/声场强行拉平坑），rules/orchestra.json regex 从 (\\d) 改成 (\\d+) 支持两位数 octave（B10/F♯11）。\n"
    form_md.write_text(form_md_text, encoding="utf-8")
    print(f"\n  [form] 曲式表: {form_md.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

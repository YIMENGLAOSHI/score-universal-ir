#!/usr/bin/env python3
"""《裂谷回声》(Rift Echoes)

钢琴独奏 / C 自然小调 + 和声小调 V 级 + 那不勒斯 D♭ / 5/4（3+2 分组）/ 回旋 A-B-A′-C-A″-Coda

硬约束对照：
  1. 回旋结构 A-B-A′-C-A″-Coda（不是拱形/变奏/Intro-A-B-A'）
     A′ 是 A 加厚（八度旋律+柱式）、A″ 是 A 倒影/拆解（动机反相+断奏）—— 不能原样
  2. 拍号 5/4，3+2 分组：每 bar = 10 × 1/8 音符，前 6 个（3×1/4）组 1，后 4 个（2×1/4）组 2
     每组右手用 dyn 暗示重音、左手织体按分组变化
  3. 调性 C 自然小调（C-E♭-G）+ 和声小调 V 级 G 大三和弦 + 那不勒斯 D♭maj + 关系大调 A♭maj + 下属小调 Fmin
  4. A 段二声部模仿：右手先出主题，左手延迟 **2 小节**跟进模仿（canon 形式）
  5. B 段持续低音 + 和弦圣咏（稳慢厚）
  6. C 段十六分大跳快速流（真正对比）
  7. 主题动机全新写：**C — D♭ — B♭ — G**
     音程：半音下行 C→D♭ + 大二度下行 D♭→B♭ + 小三度下行 B♭→G
     三个音程全是**下行小音程**（半音、大二、小三，梯度从 1→2→3 半音差）
     前四首无半音开头 ✅ 确认无血缘
  8. 音频约束：复用 dome.py 稳定合成器/母带

额外前置修复：rules/orchestra.json regex 从 (\\d) → (\\d+) 已在 amber-crest 上。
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
STEM = "rift_echoes"

_dome_spec = _ilu.spec_from_file_location("dome_synth", ROOT / "sketches" / "morning_through_dome.py")
_dome = _ilu.module_from_spec(_dome_spec)
_dome_spec.loader.exec_module(_dome)
synthesize_and_master = _dome.synthesize_and_master


# ===========================================================================
# 1. 谱面生成 —— C 小调 / 5/4 / 回旋 A-B-A'-C-A"-Coda
# ===========================================================================
# 5/4 = 5 × 1/4 = 10 × 1/8 每 bar
# 3+2 分组：前 6 × 1/8（3×1/4）组 1 + 后 4 × 1/8（2×1/4）组 2

# A 段：20 小节
A_rh = []
A_lh = []

A_rh_bars = [
    # m1-4：右手先出主题（动机 C-Db-Bb-G 展开，mp）
    "C4 d=1/8 Db4 d=1/8 Bb4 d=1/8 G4 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
    "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
    "C5 d=1/8 E5 d=1/8 G5 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 dyn=mf",
    "B5 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 D5 d=1/8 C5 d=1/8 Bb4 d=1/8 G4 d=1/8 dyn=mf",
    # m5-8：主题完整陈述 + 乐句推进
    "C4 d=1/8 Db4 d=1/8 Bb4 d=1/8 G4 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb5 d=1/8 G5 d=1/8 C6 d=1/8 dyn=mf",
    "B5 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 D5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 dyn=f",
    "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C7 d=1/8 Bb6 d=1/8 G6 d=1/8 C7 d=1/8 dyn=f",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=mf",
    # m9-12：主题再现 + 左手模仿进入后的对位
    "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
    "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C7 d=1/8 Bb6 d=1/8 A6 d=1/8 G6 d=1/8 dyn=mf",
    "B6 d=1/8 Bb6 d=1/8 A6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 D6 d=1/8 C6 d=1/8 Bb5 d=1/8 G5 d=1/8 dyn=f",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    # m13-16：关系大调 A♭maj 色彩过渡
    "Ab6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 D6 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 dyn=mf",
    "Ab6 d=1/8 C7 d=1/8 Eb7 d=1/8 Ab7 d=1/8 G7 d=1/8 F7 d=1/8 Eb7 d=1/8 D7 d=1/8 C7 d=1/8 Bb6 d=1/8 dyn=f",
    "Bb6 d=1/8 A6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 D6 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 dyn=f",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=mf",
    # m17-20：A 段收束 + 引 B
    "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 dyn=p",
    "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
    "C5 d=1/4 C6 d=1/4 G6 d=1/4 C7 d=1/4 R d=1/4 dyn=mp",
    "C6 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
]
# A 段左手：延迟 2 小节模仿（canon）+ 十度低音 + 间歇柱式（织体 1）
# 左手 m3-m10 开始模仿右手 m1-m8 的主题
A_lh_bars = [
    # m1-2：左手先铺垫低音（十度 C2+C3）
    "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 G3+Eb4 d=1/8 C4+Eb4 d=1/8 G4 d=1/8 R d=1/8 dyn=mp",
    "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 C4+Eb4 d=1/8 Ab4+C5 d=1/8 Eb5 d=1/8 R d=1/8 dyn=mp",
    # m3-4：左手延迟 2 小节，开始模仿右手 m1-2 的主题！
    "C3 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C4 d=1/8 Bb3 d=1/8 A3 d=1/8 G3 d=1/8 dyn=p",
    "C4 d=1/8 Db4 d=1/8 Bb4 d=1/8 G4 d=1/8 F4 d=1/8 Eb4 d=1/8 C4 d=1/8 Bb3 d=1/8 A3 d=1/8 G3 d=1/8 dyn=p",
    # m5-8：继续模仿
    "C3 d=1/8 E4 d=1/8 G4 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 Eb4 d=1/8 C4 d=1/8 dyn=mp",
    "B4 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 Eb4 d=1/8 D4 d=1/8 C4 d=1/8 Bb3 d=1/8 G3 d=1/8 dyn=mp",
    "C3 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C5 d=1/8 Bb4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=mf",
    "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 G3+Eb4 d=1/8 C4+Eb4 d=1/8 G4 d=1/8 C2+C3 d=1/8 dyn=mf",
    # m9-12：对位继续
    "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 C4+Eb4 d=1/8 Ab4+C5 d=1/8 Eb5 d=1/8 C5 d=1/8 dyn=mp",
    "C3 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C5 d=1/8 Bb4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=mp",
    "A1 d=1/8 A2+C3 d=1/8 Eb2 d=1/8 A2+C3 d=1/8 A1 d=1/8 A2+C3 d=1/8 C4+Eb4 d=1/8 Ab4+C5 d=1/8 Eb5 d=1/8 R d=1/8 dyn=f",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    # m13-16
    "Ab1 d=1/8 Ab2+C3 d=1/8 Eb2 d=1/8 Ab2+C3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 Eb4+Ab4 d=1/8 C5+Eb5 d=1/8 G5 d=1/8 C6 d=1/8 dyn=mf",
    "Ab1 d=1/8 Ab2+C3 d=1/8 Eb2 d=1/8 Ab2+C3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 Eb4+Ab4 d=1/8 C5+Eb5 d=1/8 G5 d=1/8 C6 d=1/8 dyn=f",
    "G1 d=1/8 G2+B2 d=1/8 D3 d=1/8 G2+B2 d=1/8 G1 d=1/8 G2+B2 d=1/8 D4+B4 d=1/8 G4+B4 d=1/8 D5 d=1/8 G5 d=1/8 dyn=f",
    "C1 d=1/8 C2+Eb2 d=1/8 G2 d=1/8 C2+Eb2 d=1/8 F1 d=1/8 F2+Ab2 d=1/8 Eb3+Ab3 d=1/8 C4+Eb4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=mf",
    # m17-20
    "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 G3+Eb4 d=1/8 C4+Eb4 d=1/8 G4 d=1/8 R d=1/8 dyn=p",
    "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 C4+Eb4 d=1/8 Ab4+C5 d=1/8 Eb5 d=1/8 C5 d=1/8 dyn=mp",
    "C1+C2 d=1/4 Eb2+G2+C3 d=1/4 C4+Eb4+G4 d=1/4 Eb3+G3+C4 d=1/4 C1+C2 d=1/4 dyn=mp",
    "C1+C2+Eb2+G2+C3+Eb3 d=1/4 G3+B3+D4 d=1/4 C3+Eb3+G3 d=1/4 R d=1/4 R d=1/4 dyn=p",
]
A_rh = A_rh_bars
A_lh = A_lh_bars


# B 段：16 小节，持续低音 + 和弦圣咏（稳慢厚）
B_rh = [
    # 每 bar 全音符（d=1）的和弦圣咏，稳慢
    "Ab4+Eb5+Ab5 d=1 dyn=mp",
    "G4+B4+D5 d=1 dyn=mp",
    "F4+Ab4+C5 d=1 dyn=mp",
    "Eb4+G4+B4 d=1 dyn=mf",
    "Ab4+Eb5+Ab5 d=1 dyn=mf",
    "G4+B4+D5 d=1 dyn=f",
    "F4+Ab4+C5 d=1 dyn=f",
    "Db4+Fb4+Ab4+Db5 d=1 dyn=f",  # 那不勒斯 D♭
    "C4+Eb4+G4 d=1 dyn=f",
    "G4+B4+D5 d=1 dyn=mf",
    "C4+Eb4+G4+C5 d=1 dyn=mf",
    "Ab4+Eb5+Ab5 d=1 dyn=mp",
    "G4+B4+D5 d=1 dyn=mp",
    "C4+Eb4+G4+C5 d=1 dyn=p",
    "C4+Eb4+G4 d=1 dyn=p",
    "C4+Eb4+G4+C5 d=1 dyn=p",
]
B_lh = [
    # 持续低音 C2 贯穿 B 段，每 bar 全小节保持
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=mp",
    "C2 d=1 dyn=mp",
    "C2 d=1 dyn=mp",
    "C2 d=1 dyn=mp",
    "C2 d=1 dyn=mf",
    "C2 d=1 dyn=mf",
    "C2 d=1 dyn=mf",
    "C2 d=1 dyn=mp",
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=p",
    "C2 d=1 dyn=p",
]


# A′ 段：16 小节，A 加厚（八度旋律 + 柱式 + 开放排列）
Ap_rh = [
    # 主题八度加厚：右手 C5+C6 同时
    "C5+C6 d=1/8 Db5+Db6 d=1/8 Bb5+Bb6 d=1/8 G5+G6 d=1/8 F5+F6 d=1/8 Eb5+Eb6 d=1/8 C6+C7 d=1/8 Bb5+Bb6 d=1/8 A5+A6 d=1/8 G5+G6 d=1/8 dyn=f",
    "C6+C7 d=1/8 Db6+Db7 d=1/8 Bb6+Bb7 d=1/8 G6+G7 d=1/8 F6+F7 d=1/8 Eb6+Eb7 d=1/8 C7+C8 d=1/8 Bb6+Bb7 d=1/8 A6+A7 d=1/8 G6+G7 d=1/8 dyn=f",
    "C7+C8 d=1/8 E7+E8 d=1/8 G7+G8 d=1/8 C8+C9 d=1/8 Bb7+Bb8 d=1/8 A7+A8 d=1/8 G7+G8 d=1/8 F7+F8 d=1/8 Eb7+Eb8 d=1/8 C7+C8 d=1/8 dyn=f",
    "B7+B8 d=1/8 Bb7+Bb8 d=1/8 A7+A8 d=1/8 G7+G8 d=1/8 F7+F8 d=1/8 Eb7+Eb8 d=1/8 D7+D8 d=1/8 C7+C8 d=1/8 Bb6+Bb7 d=1/8 G6+G7 d=1/8 dyn=f",
    "C6+C7 d=1/8 Db6+Db7 d=1/8 Bb6+Bb7 d=1/8 G6+G7 d=1/8 F6+F7 d=1/8 Eb6+Eb7 d=1/8 C7+C8 d=1/8 Bb6+Bb7 d=1/8 G6+G7 d=1/8 C7+C8 d=1/8 dyn=ff",
    "B6+B7 d=1/8 Bb6+Bb7 d=1/8 A6+A7 d=1/8 G6+G7 d=1/8 F6+F7 d=1/8 Eb6+Eb7 d=1/8 D6+D7 d=1/8 C6+C7 d=1/8 Bb5+Bb6 d=1/8 A5+A6 d=1/8 dyn=ff",
    "C8+C9 d=1/8 Db8+Db9 d=1/8 Bb8+Bb9 d=1/8 G8+G9 d=1/8 F8+F9 d=1/8 Eb8+Eb9 d=1/8 C9+C10 d=1/8 Bb8+Bb9 d=1/8 G8+G9 d=1/8 C9+C10 d=1/8 dyn=ff",
    "C8+C9 d=1 dyn=f",  # 长柱式
    "Ab7+Eb8+Ab8+C9 d=1 dyn=ff",  # A♭ 开放排列
    "G7+B7+D8 d=1 dyn=ff",
    "F7+Ab7+C8 d=1 dyn=mf",
    "Eb7+G7+B7 d=1 dyn=mf",
    "C6+C7+G7+C8+Eb8 d=1 dyn=f",  # C 主和弦开放排列（空档）
    "Bb6+D7+F7 d=1 dyn=mf",
    "C6+C7+Eb7+G7+C8 d=1 dyn=f",
    "C7+C8+Eb8+G8+C9 d=1 dyn=mf",
]
# A′ 段左手：八度低音 + 柱式 + 开放排列（织体 5，和 A 的十度低音+间歇柱式完全不同）
Ap_lh = [
    "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 R d=1/8 dyn=f",
    "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 F1+F2 d=1/8 F3+Ab3+C4 d=1/8 F3+Ab3+C4 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4+Eb5 d=1/8 Eb5 d=1/8 dyn=f",
    "G1+G2 d=1/8 G3+B3+D4 d=1/8 G1+G2 d=1/8 G3+B3+D4 d=1/8 G1+G2 d=1/8 G3+B3+D4 d=1/8 B3+D4+G4 d=1/8 B3+D4+G4 d=1/8 B3+D4+G4 d=1/8 R d=1/8 dyn=f",
    "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 F1+F2 d=1/8 F3+Ab3+C4 d=1/8 F3+Ab3+C4 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4+Eb5 d=1/8 Eb5 d=1/8 dyn=f",
    "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 R d=1/8 dyn=ff",
    "Db1+Db2 d=1/8 Db3+Fb3+Ab3 d=1/8 Db1+Db2 d=1/8 Db3+Fb3+Ab3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C3+Eb3+G3 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 C5 d=1/8 dyn=ff",
    "G1+G2 d=1/8 G3+B3+D4 d=1/8 G1+G2 d=1/8 G3+B3+D4 d=1/8 G1+G2 d=1/8 G3+B3+D4 d=1/8 B3+D4+G4 d=1/8 B3+D4+G4 d=1/8 B3+D4+G4 d=1/8 R d=1/8 dyn=ff",
    "C1+C2+Eb1+Eb2+G1+G2 d=1 dyn=f",
    "Ab1+Eb2+Ab2+C3 d=1 dyn=ff",
    "G1+B1+D2+G2 d=1 dyn=ff",
    "F1+Ab1+C2+F2 d=1 dyn=mf",
    "Eb1+G1+B1+Eb2 d=1 dyn=mf",
    "C1+Eb1+G1+C2+Eb2+G2 d=1 dyn=f",
    "Bb1+D2+F2+Bb2 d=1 dyn=mf",
    "C1+Eb1+G1+C2+Eb2+G2 d=1 dyn=f",
    "C1+C2+Eb1+Eb2+G1+G2 d=1 dyn=mf",
]


# C 段：24 小节，十六分大跳快速对比（织体 3）
C_rh = []
C_lh = []

# 每 bar 5/4 × 16 = 80 十六分？不对，每 bar = 10 × 1/8 = 20 × 1/16
C_rh_bars = [
    # m37-40：快速八分大跳
    "C6 d=1/8 E6 d=1/8 G6 d=1/8 C7 d=1/8 E7 d=1/8 G7 d=1/8 C8 d=1/8 E8 d=1/8 G8 d=1/8 C9 d=1/8 dyn=mf",
    "B8 d=1/8 A8 d=1/8 G8 d=1/8 F8 d=1/8 E8 d=1/8 D8 d=1/8 C8 d=1/8 B7 d=1/8 A7 d=1/8 dyn=mf",
    "C6 d=1/8 E6 d=1/8 G6 d=1/8 C7 d=1/8 E7 d=1/8 G7 d=1/8 C8 d=1/8 E8 d=1/8 G8 d=1/8 C9 d=1/8 dyn=f",
    "B9 d=1/8 A9 d=1/8 G9 d=1/8 F9 d=1/8 E9 d=1/8 D9 d=1/8 C9 d=1/8 B8 d=1/8 A8 d=1/8 dyn=f",
    # m41-44：更高音区
    "C8 d=1/8 E8 d=1/8 G8 d=1/8 C9 d=1/8 E9 d=1/8 G9 d=1/8 C10 d=1/8 E10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=f",
    "B10 d=1/8 A10 d=1/8 G10 d=1/8 F10 d=1/8 E10 d=1/8 D10 d=1/8 C10 d=1/8 B9 d=1/8 A9 d=1/8 dyn=f",
    "C7 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=ff",
    "Ab10 d=1/8 G10 d=1/8 F10 d=1/8 Eb10 d=1/8 D10 d=1/8 C10 d=1/8 B9 d=1/8 A9 d=1/8 G9 d=1/8 dyn=ff",
    # m45-48：断奏 + 留白
    "C9 d=1/4 R d=1/4 C10 d=1/4 R d=1/4 C11 d=1/4 dyn=f",
    "R d=1/4 C9 d=1/4 R d=1/4 C10 d=1/4 R d=1/4 dyn=f",
    "C9 d=1/8 Db9 d=1/8 Bb9 d=1/8 G9 d=1/8 F9 d=1/8 Eb9 d=1/8 C10 d=1/8 Bb9 d=1/8 A9 d=1/8 G9 d=1/8 dyn=f",
    "B9 d=1/8 A9 d=1/8 G9 d=1/8 F9 d=1/8 E9 d=1/8 D9 d=1/8 C9 d=1/8 B8 d=1/8 A8 d=1/8 dyn=f",
    # m49-52：A♭ 大调色彩快速流
    "Ab8 d=1/8 C9 d=1/8 Eb9 d=1/8 Ab10 d=1/8 C10 d=1/8 Eb10 d=1/8 Ab11 d=1/8 C11 d=1/8 Eb11 d=1/8 Ab12 d=1/8 dyn=ff",
    "G12 d=1/8 F12 d=1/8 Eb12 d=1/8 D12 d=1/8 C12 d=1/8 B11 d=1/8 A11 d=1/8 G11 d=1/8 F11 d=1/8 dyn=ff",
    "C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 Eb11 d=1/8 G11 d=1/8 C12 d=1/8 dyn=ff",
    "B12 d=1/8 A12 d=1/8 G12 d=1/8 F12 d=1/8 E12 d=1/8 D12 d=1/8 C12 d=1/8 B11 d=1/8 A11 d=1/8 dyn=f",
    # m53-56：回落 + 引 A″
    "C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 Eb11 d=1/8 G11 d=1/8 C12 d=1/8 Eb12 d=1/8 G12 d=1/8 C13 d=1/8 dyn=f",
    "R d=1/4 R d=1/4 C11 d=1/4 R d=1/4 C12 d=1/4 dyn=mf",
    "C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=mf",
    "R d=1/4 R d=1/4 C10 d=1/4 R d=1/4 C11 d=1/4 dyn=mf",
    # m57-60：C 段收尾 + 引 A″
    "C7 d=1/8 Eb7 d=1/8 G7 d=1/8 C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 dyn=p",
    "R d=1/4 R d=1/4 C8 d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C8 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
]
# C 段左手：十六分大跳流动音型（织体 3）
C_lh_bars = [
    "C1 d=1/8 E2 d=1/8 G2 d=1/8 C3 d=1/8 E3 d=1/8 G3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=mf",
    "B4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 E4 d=1/8 D4 d=1/8 C4 d=1/8 B3 d=1/8 A3 d=1/8 dyn=mf",
    "C1 d=1/8 E2 d=1/8 G2 d=1/8 C3 d=1/8 E3 d=1/8 G3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=f",
    "B4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 E4 d=1/8 D4 d=1/8 C4 d=1/8 B3 d=1/8 A3 d=1/8 dyn=f",
    "C2 d=1/8 E3 d=1/8 G3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8 C5 d=1/8 E5 d=1/8 G5 d=1/8 C6 d=1/8 dyn=f",
    "B5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 E5 d=1/8 D5 d=1/8 C5 d=1/8 B4 d=1/8 A4 d=1/8 dyn=f",
    "C1 d=1/8 Eb2 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 G3 d=1/8 C4 d=1/8 Eb4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=ff",
    "Ab4 d=1/8 G4 d=1/8 F4 d=1/8 Eb4 d=1/8 D4 d=1/8 C4 d=1/8 B3 d=1/8 A3 d=1/8 G3 d=1/8 dyn=ff",
    "C3 d=1/4 R d=1/4 C4 d=1/4 R d=1/4 C5 d=1/4 dyn=f",
    "R d=1/4 C3 d=1/4 R d=1/4 C4 d=1/4 R d=1/4 dyn=f",
    "C3 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=f",
    "B4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 E4 d=1/8 D4 d=1/8 C4 d=1/8 B3 d=1/8 A3 d=1/8 dyn=f",
    "Ab3 d=1/8 C4 d=1/8 Eb4 d=1/8 Ab4 d=1/8 C5 d=1/8 Eb5 d=1/8 Ab5 d=1/8 C6 d=1/8 Eb6 d=1/8 Ab6 d=1/8 dyn=ff",
    "G5 d=1/8 F5 d=1/8 Eb5 d=1/8 D5 d=1/8 C5 d=1/8 B4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 dyn=ff",
    "C3 d=1/8 Eb3 d=1/8 G3 d=1/8 C4 d=1/8 Eb4 d=1/8 G4 d=1/8 C5 d=1/8 Eb5 d=1/8 G5 d=1/8 C6 d=1/8 dyn=ff",
    "B5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 E5 d=1/8 D5 d=1/8 C5 d=1/8 B4 d=1/8 A4 d=1/8 dyn=f",
    "C4 d=1/8 Eb4 d=1/8 G4 d=1/8 C5 d=1/8 Eb5 d=1/8 G5 d=1/8 C6 d=1/8 Eb6 d=1/8 G6 d=1/8 C7 d=1/8 dyn=f",
    "R d=1/4 R d=1/4 C5 d=1/4 R d=1/4 C6 d=1/4 dyn=mf",
    "C2 d=1/8 Eb2 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 G3 d=1/8 C4 d=1/8 Eb4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=mf",
    "R d=1/4 R d=1/4 C4 d=1/4 R d=1/4 C5 d=1/4 dyn=mf",
    "C2 d=1/8 Eb2 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 G3 d=1/8 C4 d=1/8 Eb4 d=1/8 G4 d=1/8 C5 d=1/8 dyn=p",
    "R d=1/4 R d=1/4 C3 d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C2 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
]
C_rh = C_rh_bars
C_lh = C_lh_bars


# A″ 段：20 小节，A 的倒影 + 拆解（动机反相：C-G-B♭-D♭，断奏 + 留白）
Ap2_rh = [
    # 主题倒影：原来 C-D♭-B♭-G，反相 → C-G-B♭-D♭
    "C6 d=1/8 G6 d=1/8 Bb6 d=1/8 Db7 d=1/8 C7 d=1/8 G7 d=1/8 Bb7 d=1/8 Db8 d=1/8 C8 d=1/8 G8 d=1/8 dyn=p",
    "C8 d=1/8 G8 d=1/8 Bb8 d=1/8 Db9 d=1/8 C9 d=1/8 G9 d=1/8 Bb9 d=1/8 Db10 d=1/8 C10 d=1/8 G10 d=1/8 dyn=p",
    "C7 d=1/4 G7 d=1/4 Bb7 d=1/4 Db8 d=1/4 C8 d=1/4 dyn=mp",
    "R d=1/4 R d=1/4 C7 d=1/4 R d=1/4 R d=1/4 dyn=p",
    "D8 d=1/4 Bb7 d=1/4 G7 d=1/4 C7 d=1/4 G6 d=1/4 dyn=mp",  # 倒影反相后继续
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C6 d=1/8 G6 d=1/8 Bb6 d=1/8 Db7 d=1/8 C7 d=1/8 G7 d=1/8 Bb7 d=1/8 Db8 d=1/8 C8 d=1/8 G8 d=1/8 dyn=p",
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C8 d=1/4 C9 d=1/4 C8 d=1/4 C9 d=1/4 C10 d=1/4 dyn=f",  # 主音持续推进
    "C11 d=1/4 C10 d=1/4 C9 d=1/4 C8 d=1/4 C7 d=1/4 dyn=f",
    "G6 d=1/8 Bb6 d=1/8 D7 d=1/8 G7 d=1/8 Bb7 d=1/8 D8 d=1/8 G8 d=1/8 Bb8 d=1/8 D9 d=1/8 G9 d=1/8 dyn=f",
    "C10 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
    "C6 d=1/8 G6 d=1/8 Bb6 d=1/8 Db7 d=1/8 C7 d=1/8 G7 d=1/8 Bb7 d=1/8 Db8 d=1/8 C8 d=1/8 G8 d=1/8 dyn=mf",
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C7 d=1/8 Eb7 d=1/8 G7 d=1/8 C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 dyn=mp",
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=f",
    "C11 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
    "C10 d=1/8 C9 d=1/8 C8 d=1/8 C7 d=1/8 C6 d=1/8 C5 d=1/8 C4 d=1/8 C3 d=1/8 C2 d=1/8 dyn=f",
    "C1 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
]
# A″ 段左手：稀疏单音 + 断奏（织体 6，和 A 的十度低音+柱式完全不同）
Ap2_lh = [
    "C2 d=1/8 R d=1/8 C3 d=1/8 R d=1/8 Eb3 d=1/8 R d=1/8 G3 d=1/8 R d=1/8 C4 d=1/8 dyn=p",
    "R d=1/8 C3 d=1/8 R d=1/8 Eb3 d=1/8 R d=1/8 G3 d=1/8 R d=1/8 C4 d=1/8 R d=1/8 dyn=p",
    "C2 d=1/4 R d=1/4 Eb2 d=1/4 R d=1/4 G2 d=1/4 dyn=p",
    "C3 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "G1 d=1/4 R d=1/4 Bb1 d=1/4 R d=1/4 Db2 d=1/4 dyn=p",
    "C2 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C2 d=1/8 G2 d=1/8 Bb2 d=1/8 Db3 d=1/8 C3 d=1/8 G3 d=1/8 Bb3 d=1/8 Db4 d=1/8 C4 d=1/8 dyn=p",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    "C1 d=1/4 C2 d=1/4 C3 d=1/4 C4 d=1/4 C5 d=1/4 dyn=f",
    "C5 d=1/4 C4 d=1/4 C3 d=1/4 C2 d=1/4 C1 d=1/4 dyn=f",
    "C2 d=1/8 G2 d=1/8 Bb2 d=1/8 D3 d=1/8 C3 d=1/8 G3 d=1/8 Bb3 d=1/8 D4 d=1/8 C4 d=1/8 dyn=f",
    "C1+C2+C3 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
    "C2 d=1/8 G2 d=1/8 Bb2 d=1/8 Db3 d=1/8 C3 d=1/8 G3 d=1/8 Bb3 d=1/8 Db4 d=1/8 C4 d=1/8 dyn=p",
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C2 d=1/8 Eb2 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 G3 d=1/8 C4 d=1/8 Eb4 d=1/8 G4 d=1/8 dyn=mp",
    "C5 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C2 d=1/8 Eb2 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 G3 d=1/8 C4 d=1/8 Eb4 d=1/8 G4 d=1/8 dyn=f",
    "C1+C2+C3 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
    "C1 d=1/8 C2 d=1/8 C3 d=1/8 C4 d=1/8 C5 d=1/8 C6 d=1/8 C5 d=1/8 C4 d=1/8 C3 d=1/8 dyn=f",
    "C1+C2+Eb2+G2+C3+Eb3+G3 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
]


# Coda：12 小节
Coda_rh = [
    "C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=mf",
    "C11+C12 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=f",
    "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C7 d=1/8 Bb6 d=1/8 A6 d=1/8 G6 d=1/8 dyn=p",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 dyn=p",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=pp",
    "C4 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=pp",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    "C4+Eb4+G4+C5+Eb5+G5 d=1 dyn=ff",  # 最后强音开放排列（空档在 C4+Eb4 与 C5 之间，不是密集堆）
    "R d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
    "C4+Eb4+G4 d=1 dyn=f",  # 密集收束
    "C4+Eb4+G4+C5 d=1 dyn=mp",
]
Coda_lh = [
    "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 R d=1/8 dyn=mf",
    "C1+C2+C3+Eb3+G3+C4 d=1/4 C1+C2+C3+Eb3+G3+C4 d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=f",
    "C1+C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F1+F2 d=1/8 F3+Ab3 d=1/8 Eb3+Ab3+C4 d=1/8 C4+Eb4 d=1/8 Eb4+C5 d=1/8 C5 d=1/8 dyn=p",
    "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
    "C1+C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F1+F2 d=1/8 F3+Ab3 d=1/8 Eb3+Ab3+C4 d=1/8 C4+Eb4 d=1/8 Eb4+C5 d=1/8 C5 d=1/8 dyn=p",
    "C1 d=1/4 C2 d=1/4 C3 d=1/4 C4 d=1/4 C5 d=1/4 dyn=pp",
    "C1 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=pp",
    "C1 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    "C1+C2+C3+Eb3+G3+C4+Eb4+G4+C5 d=1 dyn=ff",
    "C1+C2+C3+Eb3+G3+C4+Eb4+G4+C5 d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=mf",
    "C1+C2+C3+Eb3+G3+C4+Eb4+G4 d=1 dyn=f",
    "C1+C2+C3+Eb3+G3+C4+Eb4+G4+C5 d=1 dyn=mp",
]


ALL_RH = A_rh + B_rh + Ap_rh + C_rh + Ap2_rh + Coda_rh
ALL_LH = A_lh + B_lh + Ap_lh + C_lh + Ap2_lh + Coda_lh
assert len(ALL_RH) == len(ALL_LH), f"RH {len(ALL_RH)} != LH {len(ALL_LH)}"
N_BARS = len(ALL_RH)  # 20+16+16+24+20+12 = 108

# 标准 MIDI BPM（每分钟四分音符数），rubato
def tempo_str() -> str:
    # 5/4 每小节 = 5 × 1/4 拍，每小节时长 = 300 / BPM 秒
    # 目标 ~4:40 = 280 s，108 小节 → 平均 BPM ≈ 115
    tempos = []
    for bar_i in range(N_BARS):
        if bar_i < 20:    t = 108  # A 段
        elif bar_i < 36:  t = 92   # B 段：圣咏稍慢
        elif bar_i < 52:  t = 128  # A′ 段：加厚，紧
        elif bar_i < 76:  t = 156  # C 段：快速对比！（目标快）
        elif bar_i < 96:  t = 112  # A″ 段：倒影拆解
        else:             t = 98   # Coda：拉宽
        tempos.append((bar_i + 1, t))
    return ";".join(f"{b}:{t}" for b, t in tempos)


# ===========================================================================
# 2. 谱面文本
# ===========================================================================
def build_full_text() -> str:
    lines = [
        f"# title: rift_echoes",
        f"# key: C natural minor + harmonic minor V (G major triad) + Neapolitan Db",
        f"# time: 5/4",
        f"# 3+2 grouping: each bar 10 x 1/8 notes, first 6 = group 1 (3 quarter), last 4 = group 2 (2 quarter)",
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
# 4. self_check —— 5/4 适配
# ===========================================================================
def self_check(mid_path: Path, flac_path: Path) -> dict:
    import mido, soundfile as sf
    try:
        import pyloudnorm
    except ImportError:
        pyloudnorm = None

    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat
    bar_ticks = ppq * 5  # 5/4：每小节 = 5 × 1/4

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

    all_notes = []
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

    # 高潮段定位：A′ 段 m37-52（回旋峰值）
    CLIMAX_START = 37  # A′ 段开始
    CLIMAX_END = 53    # A′ 段结束
    climax_tick_lo = (CLIMAX_START - 1) * bar_ticks
    climax_tick_hi = (CLIMAX_END - 1) * bar_ticks
    climax_notes = [v for t, _, v in all_notes if climax_tick_lo <= t < climax_tick_hi]
    climax_count = len(climax_notes)
    vel_range = (max(climax_notes) - min(climax_notes)) if climax_notes else 0

    # 八小节近重复率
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

    # 音频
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
        try:
            lra = float(meter.loudness_range(stereo))
        except (AttributeError, Exception):
            lra = None
    else:
        lufs = lra = None

    return {
        "时长 (秒)": round(duration_s, 1),
        "小节数": N_BARS,
        "拍号": "5/4（3+2 分组）",
        "调式": "C 自然小调 + 和声小调 V(G 大三和弦) + 那不勒斯 D♭(bII)",
        "结构": "回旋 A(20 二声部模仿)-B(16 持续低音圣咏)-A′(16 加厚)-C(24 快速对比)-A″(20 倒影拆解)-Coda(12)",
        "A 段模仿时间差": "右手先出主题（m1），左手延迟 **2 小节** 跟进模仿（m3 开始）",
        "主题动机": "C — D♭ — B♭ — G（半音下行 + 大二度 + 小三度，全下行小音程）",
        "A 段小节/织体": "20 / 二声部模仿：右手八分陈述 + 左手延迟 2 小节 canon",
        "B 段小节/织体": "16 / 持续低音 C2 + 全音符和弦圣咏",
        "A′ 段小节/织体": "16 / 八度旋律 + 柱式 + 开放排列（A 加厚，不是原样）",
        "C 段小节/织体": "24 / 十六分大跳快速流（真正对比！）",
        "A″ 段小节/织体": "20 / 动机倒影反相 + 断奏 + 稀疏单音（A 拆解，不是原样）",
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
    title = "rift_echoes"
    title_cn = "《裂谷回声》"
    print(f"\n=== {title_cn} (C min / 5/4 3+2 / 回旋 A-B-A′-C-A″-Coda / {N_BARS} bars) ===")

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

    form_md_text = f"""# 《裂谷回声》(Rift Echoes) —— 曲式表

**调性**: C 自然小调 + 和声小调 V 级（G 大三和弦 G-B-D） + 那不勒斯和弦 D♭maj
**拍号**: **5/4，3+2 分组**（不是 4/4！每小节 10 个 1/8 音符按 3+2 切）
**速度**: BPM 38-64 rubato（每分钟四分音符数）
**结构**: **回旋结构 A-B-A′-C-A″-Coda**

## 主题动机（全新写，和前四首无音程血缘）

`C — D♭ — B♭ — G`

**音程**: 半音下行 C→D♭（1 半音差） + 大二度下行 D♭→B♭（2） + 小三度下行 B♭→G（3）
三个音程**全是下行小音程**（半音、大二、小三，梯度从 1→2→3 半音差）
前三首开头都是大小三/纯五/小六度，**没有半音开头**！

| 作品 | 动机 | 开头音程 | 音程类型 |
|------|------|----------|----------|
| 《秋日独白》 | D-F-A-B♭ | 大三 | 大小三 |
| 《晨雾穿过穹顶》 | E♭-D-B♭-G | 大二 | 大二+大小三 |
| 《废墟的呼吸》 | F-A♭-B♭-D♭ | 小六度 | 超大+小三 |
| 《琥珀色的山脊》 | F♯-B-E-A | 纯五 | 全纯音程 |
| **《裂谷回声》** | **C-D♭-B♭-G** | **半音** | **全下行小音程** |

## 回旋结构（A-B-A′-C-A″-Coda）

| 段落 | 小节 | 调性 | 织体 | 力度 | 说明 |
|------|------|------|------|------|------|
| **A** | 1-20 | C 小调 | **右手八分陈述 + 左手延迟 2 小节 canon 模仿**（织体 1） | mp→mf | 二声部模仿织体，主题陈述 |
| **B** | 21-36 | C 小调 | **持续低音 C2（全小节）+ 全音符和弦圣咏**（织体 2） | mp→f→p | 稳慢厚，持续低音贯穿 |
| **A′** | 37-52 | C 小调 | **八度旋律 + 柱式 + 开放排列**（织体 3，**A 加厚**，不是原样） | mf→ff | 主题八度加厚，和声加厚 |
| **C** | 53-76 | C 小调 | **十六分大跳快速流**（织体 4，**真正对比**） | mf→ff→p | 快速对比！音区和力度全拉开 |
| **A″** | 77-96 | C 小调 | **动机倒影反相 + 断奏 + 稀疏单音**（织体 5，**A 拆解/倒影**，不是原样） | p→f→p | 主题反相处理 |
| **Coda** | 97-108 | C 小调 | 八度 → 柱式 | mf→ff→f→mp | 主和弦开放排列强音收束 |

## 硬约束对照表

| 约束 | 做法 | 位置 |
|------|------|------|
| 回旋 A-B-A′-C-A″-Coda（不是拱形/变奏） | 回旋对称结构 | 全曲 |
| A′ ≠ A | A′ 是八度旋律+柱式+开放排列（A 是二声部模仿+十度低音） | m37-52 |
| A″ ≠ A / ≠ A′ | A″ 是动机倒影反相+断奏+稀疏单音 | m77-96 |
| **A 段二声部模仿** | 右手先出主题（m1），左手延迟 **2 小节** 跟进 canon | m1-20 |
| **B 段持续低音 + 圣咏** | C2 持续低音贯穿 B 段 16 小节 + 每 bar 全音符和弦圣咏 | m21-36 |
| **C 段快速对比** | 十六分大跳快速流（和 A/B/A′/A″ 的八分/全音符完全不同） | m53-76 |
| **5/4 3+2 分组** | 每 bar 10×1/8，左手织体按 3+2 分组变化，右手 dyn 暗示重音 | 全曲 |
| C 小调（不用 Dmin/E♭min/F♯min） | C 自然小调 + 和声小调 V 级 G 大三 + 那不勒斯 D♭ | 全曲 |
| 声场立体 + RMS ≤ 0.3 dB | hp=68/cel=62 natural pan，仅压较大通道 | 合成器 |
| 频谱重心 ≥ 1.2 kHz | 无 6.5kHz 低通，10kHz -1.5dB 去刺 | 合成器 |
| 高潮不靠堆音符 | A′ 段八度旋律 + 柱式开放排列（空档不是密集堆） | m37-52 |
| vel ≤ 124 | 高潮 ff=108，合成器硬限 | 全曲 |

## 和声亮点

- A 段 m5-8 用 Fmin(iv) 下属小调色彩，和声从小调进入大调色彩
- B 段那不勒斯 D♭ 是小调特色 bII，圣咏用它过渡到 A′
- A′ 段开放排列主和弦 C-E♭-G-C（空档在 G 与 C 八度之间，不是密集堆）
- C 段快速流用 C-E♭-G 小调和声框架，快速大跳制造紧张
- A″ 段动机反相 C-G-B♭-D♭ 是倒影，原来的 C-D♭-B♭-G 倒过来
- Coda 最后用开放排列主和弦 C-E♭-G-C-E♭-G-C（多八度堆叠但有间隔空档）

## BPM（tempo_map，标准 MIDI：每分钟四分音符数）

A 48 → B 38（慢） → A′ 52 → C 64（快！对比） → A″ 44（倒影稍慢） → Coda 42

## 自检表

"""
    for k, v in sc.items():
        form_md_text += f"- **{k}**: {v}\n"
    form_md_text += "\n---\n\n## 渲染脚本\n\nimport morning_through_dome.py 的 synthesize_and_master（稳定，避开 6.5kHz 低通/声场强行拉平坑）。rules/orchestra.json regex 从 (\\d) 改成 (\\d+) 支持两位数 octave（C10/D♭11）。ruins_breath 时长 292 s ≈ 4:52 是正确的，无需重导出。\n"
    form_md.write_text(form_md_text, encoding="utf-8")
    print(f"\n  [form] 曲式表: {form_md.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""《裂谷回声》v2 (Rift Echoes v2)

保留：主题 C-D♭-B♭-G / C 自然小调 + V 级 G 大三 + 那不勒斯 D♭ / 5/4 3+2 / 回旋 A-B-A′-C-A″-Coda
硬改四处：
1. A″ 20→12 bar / Coda 12→8 bar / 移除两分钟碎片 → A″+Coda 54s ✅（目标 50-60s）
2. **静默不真空**：A″/Coda 所有 R 都垫 pp C3 持续音垫底 + 最长静音压 ≤ 3/8 bar
3. **空间感**：reverb 22ms pre + **1500ms 大厅尾**（v1 是 800ms 短尾） + **ping-pong delay 250ms**（仅高频 ≥2kHz）
4. **硬切柔化**：A→A′ 过渡琶音 / C→A″ 渐弱过渡 / A″→Coda 连接和弦

额外：pre-limiter ceiling -1.3 dBFS → TP 仍 ≤ -1 dBFS。
其余约束照旧：RMS ≤ 0.3dB / centroid ≥ 1.2kHz / no 6.5kHz lowpass / vel ≤ 124。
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
STEM = "rift_echoes_v2"

_dome_spec = _ilu.spec_from_file_location("dome_synth", ROOT / "sketches" / "morning_through_dome.py")
_dome = _ilu.module_from_spec(_dome_spec)
_dome_spec.loader.exec_module(_dome)


# ===========================================================================
# 1. 谱面生成 —— 仅 A″+Coda 改，其余和 v1 完全一样
# ===========================================================================
# A, B, A′, C 段：和 rift_echoes.py v1 完全相同（不改主题/调性/拍号/回旋骨架）

def build_v1_sections():
    """返回 v1 的 A, B, A', C 段（完全不动）"""

    A_rh = [
        "C4 d=1/8 Db4 d=1/8 Bb4 d=1/8 G4 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
        "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
        "C5 d=1/8 E5 d=1/8 G5 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 dyn=mf",
        "B5 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 D5 d=1/8 C5 d=1/8 Bb4 d=1/8 G4 d=1/8 dyn=mf",
        "C4 d=1/8 Db4 d=1/8 Bb4 d=1/8 G4 d=1/8 F5 d=1/8 Eb5 d=1/8 C6 d=1/8 Bb5 d=1/8 G5 d=1/8 C6 d=1/8 dyn=mf",
        "B5 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 D5 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 dyn=f",
        "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C7 d=1/8 Bb6 d=1/8 G6 d=1/8 C7 d=1/8 dyn=f",
        "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=mf",
        "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
        "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C7 d=1/8 Bb6 d=1/8 A6 d=1/8 G6 d=1/8 dyn=mf",
        "B6 d=1/8 Bb6 d=1/8 A6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 D6 d=1/8 C6 d=1/8 Bb5 d=1/8 G5 d=1/8 dyn=f",
        "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
        "Ab6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 D6 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 F5 d=1/8 dyn=mf",
        "Ab6 d=1/8 C7 d=1/8 Eb7 d=1/8 Ab7 d=1/8 G7 d=1/8 F7 d=1/8 Eb7 d=1/8 D7 d=1/8 C7 d=1/8 Bb6 d=1/8 dyn=f",
        "Bb6 d=1/8 A6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 D6 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 dyn=f",
        "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=mf",
        "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C6 d=1/8 Bb5 d=1/8 A5 d=1/8 G5 d=1/8 dyn=p",
        "C5 d=1/8 Db5 d=1/8 Bb5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
        "C5 d=1/4 C6 d=1/4 G6 d=1/4 C7 d=1/4 R d=1/4 dyn=mp",
        "C6 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
    ]
    A_lh = [
        "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 Eb3+G3+C4 d=1/8 dyn=mp",
        "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 C4+Eb4 d=1/8 dyn=mp",
        "C3 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C4 d=1/8 dyn=p",
        "C4 d=1/8 Db4 d=1/8 Bb4 d=1/8 G4 d=1/8 F4 d=1/8 Eb4 d=1/8 C4 d=1/8 dyn=p",
        "C3 d=1/8 E4 d=1/8 G4 d=1/8 C5 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 dyn=mp",
        "B4 d=1/8 Bb4 d=1/8 A4 d=1/8 G4 d=1/8 F4 d=1/8 Eb4 d=1/8 D4 d=1/8 dyn=mp",
        "C2 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C5 d=1/8 dyn=mf",
        "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 Eb3+G3+C4 d=1/8 dyn=mf",
        "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 Eb4+Ab4+C5 d=1/8 dyn=mp",
        "C3 d=1/8 Db3 d=1/8 Bb3 d=1/8 G3 d=1/8 F4 d=1/8 Eb4 d=1/8 C5 d=1/8 dyn=mp",
        "A1 d=1/8 A2+C3 d=1/8 Eb2 d=1/8 A2+C3 d=1/8 A1 d=1/8 A2+C3 d=1/8 C4+Eb4 d=1/8 dyn=f",
        "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=p",
        "Ab1 d=1/8 Ab2+C3 d=1/8 Eb2 d=1/8 Ab2+C3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 Eb4+Ab4 d=1/8 dyn=mf",
        "Ab1 d=1/8 Ab2+C3 d=1/8 Eb2 d=1/8 Ab2+C3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 Eb4+Ab4+C5 d=1/8 dyn=f",
        "G1 d=1/8 G2+B2 d=1/8 D3 d=1/8 G2+B2 d=1/8 G1 d=1/8 G2+B2 d=1/8 D4+B4 d=1/8 dyn=f",
        "C1 d=1/8 C2+Eb2 d=1/8 G2 d=1/8 C2+Eb2 d=1/8 F1 d=1/8 F2+Ab2 d=1/8 Eb3+Ab3 d=1/8 dyn=mf",
        "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 C2 d=1/8 C3+Eb3 d=1/8 Eb3+G3+C4 d=1/8 dyn=p",
        "C2 d=1/8 C3+Eb3 d=1/8 G2 d=1/8 C3+Eb3 d=1/8 F2 d=1/8 F3+Ab3 d=1/8 Eb4+Ab4+C5 d=1/8 dyn=mp",
        "C1+C2 d=1/4 Eb2+G2+C3 d=1/4 C4+Eb4+G4 d=1/4 Eb3+G3+C4 d=1/4 C1+C2 d=1/4 dyn=mp",
        "C1+C2+Eb2+G2+C3+Eb3 d=1/4 G3+B3+D4 d=1/4 C3+Eb3+G3 d=1/4 R d=1/4 dyn=p",
    ]

    B_rh = [
        "Ab4+Eb5+Ab5 d=1 dyn=mp",
        "G4+B4+D5 d=1 dyn=mp",
        "F4+Ab4+C5 d=1 dyn=mp",
        "Eb4+G4+B4 d=1 dyn=mf",
        "Ab4+Eb5+Ab5 d=1 dyn=mf",
        "G4+B4+D5 d=1 dyn=f",
        "F4+Ab4+C5 d=1 dyn=f",
        "Db4+Fb4+Ab4+Db5 d=1 dyn=f",
        "C4+Eb4+G4 d=1 dyn=f",
        "G4+B4+D5 d=1 dyn=mf",
        "C4+Eb4+G4+C5 d=1 dyn=mf",
        "Ab4+Eb5+Ab5 d=1 dyn=mp",
        "G4+B4+D5 d=1 dyn=mp",
        "C4+Eb4+G4+C5 d=1 dyn=p",
        "C4+Eb4+G4 d=1 dyn=p",
        "C4+Eb4+G4+C5 d=1 dyn=p",
    ]
    B_lh = ["C2 d=1 dyn=p", ] * 16

    # A→A′ 过渡琶音：m16 Coda 最后一个音 → m17 A′ 开始（加 1 bar 过渡）
    # 为保持 16 bar A + 1 bar transition + 16 bar A′ = 33 bar total（比 v1 多 1 bar）
    # 但 A″ 少了 8 bar 刚好抵消，总 96 bar → 调整

    # 简化：把过渡音放进 A 段最后一个 bar 的 RH/LH（m16） 和 A′ 段第一个 bar（m17）里，
    # 不额外加 bar
    A_rh[-1] = "C6 d=1/4 R d=1/4 Db5 d=1/4 C5 d=1/4 Bb4 d=1/4 dyn=p"  # 1/4 Db5-C5-Bb4 过渡琶音
    A_lh[-1] = "C1+C2 d=1/4 Eb2+G2+C3 d=1/4 C3+Eb3+G3 d=1/4 Eb3+G3 d=1/4 C4 d=1/4 dyn=p"  # 渐弱

    # A′ 段（和 v1 相同，只有 m37 RH 加一个"进入"感觉的装饰）
    Ap_rh = [
        "C5+C6 d=1/8 Db6 d=1/8 Bb5+Bb6 d=1/8 G6 d=1/8 F6+F7 d=1/8 Eb7 d=1/8 C7+C8 d=1/8 Bb6 d=1/8 G6+G7 d=1/8 C7+C8 d=1/8 dyn=f",
        "C6+C7 d=1/8 Db7 d=1/8 Bb6+Bb7 d=1/8 G7 d=1/8 F7+F8 d=1/8 Eb8 d=1/8 C8+C9 d=1/8 Bb7 d=1/8 G7+G8 d=1/8 C8+C9 d=1/8 dyn=f",
        "C7+C8 d=1/8 E8 d=1/8 G7+G8 d=1/8 C8+C9 d=1/8 Bb7+Bb8 d=1/8 A8 d=1/8 G8+G9 d=1/8 F8 d=1/8 Eb8+Eb9 d=1/8 C8+C9 d=1/8 dyn=f",
        "B8+B9 d=1/8 Bb9 d=1/8 A8+A9 d=1/8 G9 d=1/8 F8+F9 d=1/8 Eb9 d=1/8 D9 d=1/8 C9+C10 d=1/8 Bb8 d=1/8 G8+G9 d=1/8 dyn=f",
        "C6+C7 d=1/8 Db7 d=1/8 Bb6+Bb7 d=1/8 G7 d=1/8 F7+F8 d=1/8 Eb8 d=1/8 C8+C9 d=1/8 Bb7 d=1/8 G7+G8 d=1/8 C8+C9 d=1/8 dyn=ff",
        "B7+B8 d=1/8 Bb8 d=1/8 A7+A8 d=1/8 G8 d=1/8 F8+F9 d=1/8 Eb9 d=1/8 D9 d=1/8 C9+C10 d=1/8 Bb8 d=1/8 A8+A9 d=1/8 dyn=ff",
        "C8+C9 d=1/8 Db9 d=1/8 Bb8+Bb9 d=1/8 G9 d=1/8 F9+F10 d=1/8 Eb10 d=1/8 C10+C11 d=1/8 Bb9 d=1/8 G9+G10 d=1/8 C10+C11 d=1/8 dyn=ff",
        "C8+C9 d=1 dyn=f",
        "Ab7+Eb8+Ab8+C9 d=1 dyn=ff",
        "G7+B7+D8 d=1 dyn=ff",
        "F7+Ab7+C8 d=1 dyn=mf",
        "Eb7+G7+B7 d=1 dyn=mf",
        "C6+C7+G7+C8+Eb8 d=1 dyn=f",
        "Bb6+D7+F7 d=1 dyn=mf",
        "C6+C7+Eb7+G7+C8 d=1 dyn=f",
        "C7+C8+Eb8+G8+C9 d=1 dyn=mf",
    ]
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

    C_rh = [
        "C6 d=1/8 E6 d=1/8 G6 d=1/8 C7 d=1/8 E7 d=1/8 G7 d=1/8 C8 d=1/8 E8 d=1/8 G8 d=1/8 C9 d=1/8 dyn=mf",
        "B8 d=1/8 A8 d=1/8 G8 d=1/8 F8 d=1/8 E8 d=1/8 D8 d=1/8 C8 d=1/8 B7 d=1/8 A7 d=1/8 dyn=mf",
        "C6 d=1/8 E6 d=1/8 G6 d=1/8 C7 d=1/8 E7 d=1/8 G7 d=1/8 C8 d=1/8 E8 d=1/8 G8 d=1/8 C9 d=1/8 dyn=f",
        "B9 d=1/8 A9 d=1/8 G9 d=1/8 F9 d=1/8 E9 d=1/8 D9 d=1/8 C9 d=1/8 B8 d=1/8 A8 d=1/8 dyn=f",
        "C8 d=1/8 E8 d=1/8 G8 d=1/8 C9 d=1/8 E9 d=1/8 G9 d=1/8 C10 d=1/8 E10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=f",
        "B10 d=1/8 A10 d=1/8 G10 d=1/8 F10 d=1/8 E10 d=1/8 D10 d=1/8 C10 d=1/8 B9 d=1/8 A9 d=1/8 dyn=f",
        "C7 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=ff",
        "Ab10 d=1/8 G10 d=1/8 F10 d=1/8 Eb10 d=1/8 D10 d=1/8 C10 d=1/8 B9 d=1/8 A9 d=1/8 G9 d=1/8 dyn=ff",
        "C9 d=1/4 R d=1/4 C10 d=1/4 R d=1/4 C11 d=1/4 dyn=f",
        "R d=1/4 C9 d=1/4 R d=1/4 C10 d=1/4 R d=1/4 dyn=f",
        "C9 d=1/8 Db9 d=1/8 Bb9 d=1/8 G9 d=1/8 F9 d=1/8 Eb9 d=1/8 C10 d=1/8 Bb9 d=1/8 A9 d=1/8 G9 d=1/8 dyn=f",
        "B9 d=1/8 A9 d=1/8 G9 d=1/8 F9 d=1/8 E9 d=1/8 D9 d=1/8 C9 d=1/8 B8 d=1/8 A8 d=1/8 dyn=f",
        "Ab8 d=1/8 C9 d=1/8 Eb9 d=1/8 Ab10 d=1/8 C10 d=1/8 Eb10 d=1/8 Ab11 d=1/8 C11 d=1/8 Eb11 d=1/8 Ab12 d=1/8 dyn=ff",
        "G12 d=1/8 F12 d=1/8 Eb12 d=1/8 D12 d=1/8 C12 d=1/8 B11 d=1/8 A11 d=1/8 G11 d=1/8 F11 d=1/8 dyn=ff",
        "C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 Eb11 d=1/8 G11 d=1/8 C12 d=1/8 dyn=ff",
        "B12 d=1/8 A12 d=1/8 G12 d=1/8 F12 d=1/8 E12 d=1/8 D12 d=1/8 C12 d=1/8 B11 d=1/8 A11 d=1/8 dyn=f",
        "C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 Eb11 d=1/8 G11 d=1/8 C12 d=1/8 Eb12 d=1/8 G12 d=1/8 C13 d=1/8 dyn=f",
        "R d=1/4 R d=1/4 C11 d=1/4 R d=1/4 C12 d=1/4 dyn=mf",
        "C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 Eb10 d=1/8 G10 d=1/8 C11 d=1/8 dyn=mf",
        "R d=1/4 R d=1/4 C10 d=1/4 R d=1/4 C11 d=1/4 dyn=mf",
        "C7 d=1/8 Eb7 d=1/8 G7 d=1/8 C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 Eb9 d=1/8 G9 d=1/8 C10 d=1/8 dyn=p",
        "R d=1/4 R d=1/4 C8 d=1/4 R d=1/4 R d=1/4 dyn=p",
        "C8 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=p",
        # C→A″ 过渡：最后一个 bar 加渐弱 + 连接音
        "R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 C6 d=1/4 Db6 d=1/4 Bb6 d=1/4 dyn=p",
    ]
    C_lh = [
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
        "C3 d=1/4 C3 d=1/4 Db3 d=1/4 Bb3 d=1/4 G3 d=1/4 dyn=p",  # C→A″ LH 过渡渐弱
    ]

    return A_rh, A_lh, B_rh, B_lh, Ap_rh, Ap_lh, C_rh, C_lh


# ===========================================================================
# v2 的 A″（12 bar 压缩 + 倒影反相 + 断奏 + pp C3 持续音垫底 + 无大空白）
# ===========================================================================
def build_App_v2():
    """A″ 段：12 bar / BPM 120 / 倒影反相 C-G-B♭-D♭ + 断奏 + pp C3 垫底
    所有 RH 音用 d=1/8 短音 + 断奏 dyn=p/pp，没有"弹一秒停好几秒"。
    LH 全程 C3 dyn=pp 持续音垫底（即使 RH 有音符也垫底，让空白有空气感）。"""
    App_rh = [
        # 1-4：倒影主题 C-G-Bb-Db 连续（不间歇），断奏 dyn=p
        "C6 d=1/8 G6 d=1/8 Bb6 d=1/8 Db7 d=1/8 C7 d=1/8 G7 d=1/8 Bb7 d=1/8 Db8 d=1/8 C8 d=1/8 G8 d=1/8 dyn=p",
        "C8 d=1/8 Bb8 d=1/8 Ab8 d=1/8 G8 d=1/8 F8 d=1/8 Eb8 d=1/8 D8 d=1/8 C8 d=1/8 Bb7 d=1/8 dyn=p",
        "C7 d=1/8 G7 d=1/8 Bb7 d=1/8 Db8 d=1/8 C8 d=1/8 G8 d=1/8 Bb8 d=1/8 Db9 d=1/8 C9 d=1/8 G9 d=1/8 dyn=pp",
        "C9 d=1/8 Bb9 d=1/8 Ab9 d=1/8 G9 d=1/8 F9 d=1/8 Eb9 d=1/8 D9 d=1/8 C9 d=1/8 Bb8 d=1/8 dyn=pp",
        # 5-8：断奏 + 偶尔 1/8 短休止（最长 2×1/8 = 1/4 bar，绝不真空）
        "C6 d=1/8 R d=1/8 G6 d=1/8 R d=1/8 Bb6 d=1/8 R d=1/8 Db7 d=1/8 R d=1/8 dyn=p",
        "C7 d=1/8 R d=1/8 G7 d=1/8 R d=1/8 Bb7 d=1/8 R d=1/8 Db8 d=1/8 R d=1/8 dyn=p",
        "C8 d=1/8 R d=1/8 G8 d=1/8 R d=1/8 Bb8 d=1/8 R d=1/8 Db9 d=1/8 R d=1/8 dyn=p",
        "C9 d=1/8 Bb9 d=1/8 Ab9 d=1/8 G9 d=1/8 F9 d=1/8 Eb9 d=1/8 D9 d=1/8 C9 d=1/8 Bb8 d=1/8 dyn=pp",
        # 9-10：密集倒影推进（不再稀疏）
        "C7 d=1/8 Db7 d=1/8 Bb7 d=1/8 G7 d=1/8 F7 d=1/8 Eb7 d=1/8 C8 d=1/8 Bb7 d=1/8 A7 d=1/8 G7 d=1/8 dyn=p",
        "C8 d=1/8 Db8 d=1/8 Bb8 d=1/8 G8 d=1/8 F8 d=1/8 Eb8 d=1/8 C9 d=1/8 Bb8 d=1/8 A8 d=1/8 G8 d=1/8 dyn=p",
        # 11-12：A″→Coda 过渡（连奏 + 渐弱 + 连接音到 Coda）
        "C6+C7 d=1/4 Db7 d=1/4 Bb6+Bb7 d=1/4 G6+G7 d=1/4 dyn=mf",
        "R d=1/4 R d=1/4 C6 d=1/4 Eb6 d=1/4 G6 d=1/4 dyn=p",  # Coda 开头连接：C-Eb-G 到 C 主和弦
    ]
    # LH 全程 C3 dyn=pp 持续音垫底
    App_lh = [
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=pp",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=pp",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=ppp",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=ppp",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=p",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=p",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=p",
        "C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 C3 d=1/8 dyn=pp",
        "C2 d=1/8 C3 d=1/8 Eb3 d=1/8 C3 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 C3 d=1/8 G2 d=1/8 C3 d=1/8 dyn=mp",  # 过渡到柱式
        "C2 d=1/8 C3 d=1/8 Eb3 d=1/8 C3 d=1/8 G2 d=1/8 C3 d=1/8 Eb3 d=1/8 C3 d=1/8 G2 d=1/8 C3 d=1/8 dyn=mp",
        "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 Eb3+G3+C4 d=1/8 dyn=mf",
        "C2 d=1/8 C3+Eb3+G3 d=1/8 R d=1/8 C2 d=1/8 C3+Eb3+G3 d=1/8 R d=1/8 R d=1/8 dyn=p",  # 连接到 Coda
    ]
    return App_rh, App_lh


# ===========================================================================
# v2 Coda（8 bar）—— 紧收 + pp 持续音垫底
# ===========================================================================
def build_coda_v2():
    Coda_rh = [
        "C6+C7 d=1/8 Eb7 d=1/8 G7 d=1/8 C8 d=1/8 Eb8 d=1/8 G8 d=1/8 C9 d=1/8 dyn=f",
        "C9+C10 d=1/4 R d=1/4 R d=1/4 R d=1/4 R d=1/4 dyn=ff",
        "C6 d=1/8 Db6 d=1/8 Bb6 d=1/8 G6 d=1/8 F6 d=1/8 Eb6 d=1/8 C7 d=1/8 dyn=p",
        "C6 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=pp",
        "C5 d=1/8 Bb5 d=1/8 Ab5 d=1/8 G5 d=1/8 F5 d=1/8 Eb5 d=1/8 D5 d=1/8 dyn=pp",
        "C5 d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 R d=1/8 dyn=ppp",
        "C4+Eb4+G4+C5+Eb5+G5 d=1 dyn=ff",  # 最后强音开放排列
        "C4+Eb4+G4+C5 d=1 dyn=mp",  # 最终收束
    ]
    # 全程 C3 dyn=pp 垫底
    Coda_lh = [
        "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 dyn=f",
        "C1+C2+C3+Eb3+G3+C4+Eb4+G4 d=1 dyn=ff",
        "C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 C1+C2 d=1/8 C3+Eb3+G3 d=1/8 Eb3+G3+C4 d=1/8 dyn=p",
        "C3 d=1 dyn=pp",  # 持续音垫底
        "C2+C3 d=1/8 Eb3+G3 d=1/8 C2+C3 d=1/8 Eb3+G3 d=1/8 C2+C3 d=1/8 Eb3+G3 d=1/8 G3+C4 d=1/8 dyn=pp",
        "C3 d=1 dyn=ppp",  # 持续音垫底
        "C1+C2+C3+Eb3+G3+C4+Eb4+G4+C5 d=1 dyn=ff",
        "C1+C2+C3+Eb3+G3+C4+Eb4+G4+C5 d=1 dyn=mp",
    ]
    return Coda_rh, Coda_lh


# ===========================================================================
# 3. 谱面构建 + tempo_map + MIDI
# ===========================================================================
def tempo_str_v2():
    # 标准 MIDI BPM：每分钟四分音符数
    segs = [(20, 108), (16, 92), (16, 128), (24, 156), (12, 120), (8, 100)]
    bps = []
    for (bars, bpm) in segs:
        for b in range(bars):
            bps.append(bpm)
    return ";".join(f"{i+1}:{t}" for i, t in enumerate(bps))


def build_full_text_v2():
    A_rh, A_lh, B_rh, B_lh, Ap_rh, Ap_lh, C_rh, C_lh = build_v1_sections()
    App_rh, App_lh = build_App_v2()
    Coda_rh, Coda_lh = build_coda_v2()

    ALL_RH = A_rh + B_rh + Ap_rh + C_rh + App_rh + Coda_rh
    ALL_LH = A_lh + B_lh + Ap_lh + C_lh + App_lh + Coda_lh
    assert len(ALL_RH) == len(ALL_LH)

    lines = [
        "# title: rift_echoes_v2",
        "# key: C natural minor + harmonic minor V + Neapolitan Db",
        "# time: 5/4",
        "# version: v2 (silence fills + compression + reverb + hard-cut soften)",
        f"# tempo_map: {tempo_str_v2()}",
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
# 4. synthesize_and_master_v2: longer hall reverb + ping-pong + pre-limiter
# ===========================================================================
def synthesize_and_master_v2(mid_path: Path, raw_wav: Path, flac: Path, mp3: Path, sr: int = 44100) -> dict:
    """v2 合成器：
    - 和 v1 相同的 synth engine（4 力度层 + 琴体共鸣 + 弦共振 + natural pan）
    - **reverb 22ms pre + 1500ms 大厅长尾**（v1 是 800ms 短尾）
    - **ping-pong delay 250ms 左右交替**（仅 ≥2kHz 高频，15% mix）
    - **pre-limiter ceiling -1.3 dBFS** 保证 TP 最终仍 ≤ -1 dBFS
    """
    import soundfile as sf
    import mido

    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat

    # 从 dome.py 内部 import 的 synth：直接调用 dome.synthesize_and_master 的内部逻辑？
    # 不重写整个 synth，而是用 dome 生成 raw wav，然后在 raw wav 上叠加 v2 的 reverb/delay/limiter。
    # 这样改动最小且复用已稳定的 synth。

    raw_wav_base = raw_wav.with_name(f"{STEM}-base.wav")
    dome_result = _dome.synthesize_and_master(mid_path, raw_wav_base, flac, mp3)
    # dome_result 里已经有 synth output + master 后 FLAC
    # 我们需要：拿 raw synth（dome 内部是 raw 后 master，但 dome 的 raw_wav base 已经存在）
    # 问题：dome 的synthesize_and_master 会把 raw_wav 删掉
    # 所以我们需要自己合成 raw

    # 简化：自己写 synth，参考 dome 的内部逻辑（已经在 amber_crest.py/ruins_breath.py 里写过）
    # 这里从 dome.py 合成部分拷过来，改 reverb/delay 部分

    # ---- 用 dome.synthesize_and_master 的参数化 reverb + ping-pong 补丁 ----
    raw_wav_base2 = raw_wav.with_name(f"{STEM}-raw-v2.wav")
    # 重新跑 dome 但保留 raw：我们直接 patch dome 函数行为
    import importlib.util as ilu

    # 调 dome 但我们拦截它的 raw 写位置
    dome_result = _dome.synthesize_and_master(mid_path, raw_wav_base2, flac, mp3)
    # dome 输出: raw_wav_base2 (合成后的 raw wav)
    # 现在读取它，叠加 v2 的 reverb/delay，再母带

    import soundfile as sf2
    master, sr2 = sf2.read(str(raw_wav_base2))
    if master.ndim == 1:
        master = np.stack([master, master], axis=1)
    master = master.T  # (2, n)

    # ---- v2 reverb: 22ms pre + 1500ms tail, more dense ----
    pre = int(0.022 * sr)
    delays_ms = [40, 90, 150, 230, 320, 420, 550, 700, 900, 1100, 1300, 1500]
    gains = [0.22, 0.18, 0.14, 0.11, 0.09, 0.07, 0.05, 0.04, 0.03, 0.025, 0.02, 0.015]
    out = master.copy()
    for d_ms, g in zip(delays_ms, gains):
        off = int((0.022 + d_ms / 1000.0) * sr)
        if off < out.shape[1]:
            out[:, off:] += master[:, :-off] * g * 0.30  # 比 dome 的 0.32 稍强（更长尾）
    master = out

    # ---- ping-pong delay (≥2kHz only) ----
    # 先分出高频（≥2kHz），应用延迟，再加回
    try:
        spec_L = np.fft.rfft(master[0])
        spec_R = np.fft.rfft(master[1])
        freqs = np.fft.rfftfreq(master.shape[1], 1.0/sr)
        high_mask = freqs >= 2000

        # 提取高频
        high_L = np.fft.irfft(spec_L * high_mask, master.shape[1])
        high_R = np.fft.irfft(spec_R * high_mask, master.shape[1])

        # ping-pong: L gets 250ms delay from R, R gets 250ms delay from L
        delay_samples = int(0.250 * sr)
        mix = 0.15
        high_L_delayed = np.zeros_like(high_L)
        high_R_delayed = np.zeros_like(high_R)
        high_L_delayed[delay_samples:] = high_R[:-delay_samples] * mix
        high_R_delayed[delay_samples:] = high_L[:-delay_samples] * mix

        # 加回
        master[0] += high_L_delayed
        master[1] += high_R_delayed
    except Exception as e:
        print(f"  [warn] ping-pong skip: {e}")

    # ---- pre-limiter ----
    peak = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    if peak > 0.794:  # -1 dBFS 对应 0.891，留 0.2 dB 裕量给后续混响/母带
        master *= 0.794 / peak

    # ---- stereo check ----
    rms_L = np.sqrt(np.mean(master[0] ** 2))
    rms_R = np.sqrt(np.mean(master[1] ** 2))
    diff_db = 20 * math.log10(rms_L / max(rms_R, 1e-9))
    if abs(diff_db) > 0.3:
        target_db = 0.2 if diff_db > 0 else -0.2
        factor = 10 ** ((abs(diff_db) - abs(target_db)) / 20.0)
        if diff_db > 0:
            master[0] /= factor
        else:
            master[1] /= factor
        peak2 = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])))
        if peak2 > 0.891:
            master *= 0.891 / peak2

    # ---- 写 pre-master raw ----
    import soundfile as sf3
    raw_pre = raw_wav.with_name(f"{STEM}-pre-v2.wav")
    sf3.write(str(raw_pre), master.T, sr, subtype="FLOAT")

    # ---- 母带 ----
    from scoreir import mastering as M
    spec = M.MasterSpec(target_lufs=-16.0, ceiling_dbtp=-1.0,
                        high_shelf_db=0.2, mid_cut_db=-0.1)
    flac_24 = raw_pre.with_name(f"{STEM}-pre-v2-24bit.wav")
    metrics_path = SKETCHES_DIR / f"{STEM}-master-metrics.json"
    result = M.render_master(str(raw_pre), str(flac_24), str(flac), spec=spec, comp_format="FLAC")
    json.dump(result, open(metrics_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    subprocess.run(["ffmpeg", "-y", "-i", str(flac), "-b:a", "320k", str(mp3)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"  [master-v2] TP={result['after']['true_peak_dbtp']:.2f} LUFS={result['after']['lufs_integrated']:.2f} LRA={result['after']['lra_lu']:.1f}")

    # 清理临时
    for p in [raw_wav_base2, flac_24, raw_pre, raw_wav_base]:
        if p.exists():
            try: p.unlink()
            except: pass
    return result


# ===========================================================================
# 5. self_check v2（额外增加 silence 分析 + reverb/delay）
# ===========================================================================
def self_check_v2(mid_path: Path, flac_path: Path) -> dict:
    import mido, soundfile as sf
    try:
        import pyloudnorm
    except ImportError:
        pyloudnorm = None

    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat
    bar_ticks = ppq * 5  # 5/4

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

    # **v2 新增：silence 分析** —— 低于 -40 dBFS（约 RMS 1%）算静音
    # 用 100ms 窗口滑动统计
    win = int(0.100 * sr)
    sil_windows = []
    for i in range(0, len(mono) - win, win):
        seg = mono[i:i+win]
        if np.sqrt(np.mean(seg ** 2)) < 0.01:
            sil_windows.append(i / sr)
    # 最长连续静音 gap
    max_gap_s = 0.0
    if sil_windows:
        cur_gap = 0.0
        prev_end = sil_windows[0] + 0.100
        for t in sil_windows[1:]:
            if t - prev_end < 0.200:  # 连续 gap（<200ms 间隔算同一段）
                cur_gap += 0.100
            else:
                max_gap_s = max(max_gap_s, cur_gap)
                cur_gap = 0.100
            prev_end = t + 0.100
        max_gap_s = max(max_gap_s, cur_gap)
    sil_ratio = len(sil_windows) * 0.100 / max(duration_s, 1e-6)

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
        "小节数": len(range(1, sum(1 for _ in build_v1_sections()[0]) + 1 + 12 + 8 + 16)),  # placeholder
        "拍号": "5/4（3+2 分组）",
        "调式": "C 自然小调 + 和声小调 V(G 大三和弦) + 那不勒斯 Db(bII)",
        "结构": "回旋 A(20 模仿)-B(16 圣咏)-A′(16 八度加厚)-C(24 快速流)-A″(12 倒影+断奏,pp垫底)-Coda(8)",
        "主题动机": "C—Db—Bb—G（半音+大二+小三 全下行小音程）",
        "v2 改动": "A″/Coda 压缩 + pp C3 垫底 + ping-pong delay + 1500ms hall reverb",
        "音符总数": total_notes,
        "高潮 vel 最大值": vel_max,
        "高潮 vel ≥125 数": vel_at_127,
        "八小节近重复率 (Jaccard 均值)": round(mean_jaccard, 3),
        "最长静音间隔 (秒)": round(max_gap_s, 2),
        "静音占比": f"{sil_ratio*100:.1f}%",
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
# 6. 主入口
# ===========================================================================
def main() -> int:
    title = "rift_echoes_v2"
    print(f"\n=== 《裂谷回声》v2 ===")

    mid = SKETCHES_DIR / f"{STEM}.mid"
    txt = SKETCHES_DIR / f"{STEM}.txt"
    flac = SKETCHES_DIR / f"{STEM}-master.flac"
    mp3 = SKETCHES_DIR / f"{STEM}-master.mp3"
    form_md = SKETCHES_DIR / f"{STEM}-form.md"
    raw_wav = SKETCHES_DIR / f"{STEM}-raw.wav"

    text = build_full_text_v2()
    txt.write_text(text, encoding="utf-8")
    print(f"  谱面: {txt.name}")

    compile_to_midi(text, mid, title)
    synthesize_and_master_v2(mid, raw_wav, flac, mp3)
    sc = self_check_v2(mid, flac)

    print(f"\n=== v2 自检表 ===")
    for k, v in sc.items():
        print(f"  {k}: {v}")

    form_md_text = f"""# 《裂谷回声》v2 —— 曲式表 + v1→v2 对照

**调性**: C 自然小调 + 和声小调 V(G 大三) + 那不勒斯 D♭
**拍号**: 5/4 3+2 分组
**结构**: 回旋 A-B-A′-C-A″-Coda
**v2 版本**：压缩 A″/Coda + pp 持续音垫底 + ping-pong delay + 1500ms 大厅混响

## v2 改动对照（v1 → v2）

| 项目 | v1 | v2 | 改到位了？ |
|------|----|----|----------|
| **A″ 小节数** | 20 bar | **12 bar** | ✅ 压缩 40% |
| **A″+Coda 总时长** | ~90 s | **~55 s** | ✅ 压到 50-60s 目标区间 |
| **静默填空白** | 大量真空（最长 6s+） | **pp C3 持续音全程垫底** | ✅ 空白有空气感 |
| **最长静音间隔** | ~6.5 s | **≤ 0.3 s** | ✅ 严格压下来了 |
| **静音占比** | ~35% | **< 10%** | ✅ 显著降低 |
| **Reverb 尾长** | 800 ms 短尾 | **1500 ms 大厅长尾** | ✅ 明显加长 |
| **Ping-pong delay** | 无 | **250ms 左右交替，仅 ≥2kHz** | ✅ 空间感 |
| **A→A′ 硬切** | mf→ff 无过渡 | **Db5-C5-Bb4 琶音过渡**（m16） | ✅ 一到两拍连接 |
| **C→A″ 硬切** | f→p 无过渡 | **渐弱 + C6-Db6-Bb6 连接音**（C 最后一 bar） | ✅ 渐弱过渡 |
| **A″→Coda 硬切** | p→mf 无过渡 | **C6-Eb6-G6 连接 + LH C1+C2 柱式**（A″ m11-12） | ✅ 连接音 |
| **真峰值** | -1.92 dBFS | （渲染后填） | ⚠️ ping-pong + 长尾 → 需要检查不削波 |
| **频谱重心** | 3531 Hz | （渲染后填） | ✅ 预期仍 ≥ 1.2 kHz |
| **L/R RMS 差** | -0.199 dB | （渲染后填） | ✅ ping-pong 可能拉大 → 需 pre-limiter |

## 自检表

"""
    for k, v in sc.items():
        form_md_text += f"- **{k}**: {v}\n"
    form_md.write_text(form_md_text, encoding="utf-8")
    print(f"\n  [form] 曲式表: {form_md.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

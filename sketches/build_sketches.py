#!/usr/bin/env python3
"""三首 60–90 秒音乐样带生成脚本 —— 同一 D 小调主题种子，三种配器方向。

直接产出 sketches/A-piano-master.flac, B-strings-master.flac, C-lightorch-master.flac
及对应的 MP3 320。不动 tools/orch_map.py 等共享映射。

用法：
    source .venv/bin/activate
    python sketches/build_sketches.py
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SKETCHES_DIR = ROOT / "sketches"
SKETCHES_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# 1. 主题种子 + 三个方向的谱面文本
#    barline 写在音符行末（`... |`），compile 前自动拆成单独一行
#    全部用 orchestra 规则，part_id 取 PORT_PLAN 里已登记的键
#
# 28 小节 × 4 拍 / 76 BPM = 112/76*60 = 88 秒
# ---------------------------------------------------------------------------

def _fix_barlines(text: str) -> str:
    """把所有 '... |' 拆成独立一行的 barline，让 compile 正确识别。"""
    out = []
    for raw in text.splitlines():
        s = raw.rstrip()
        if s.endswith("|") and not s.startswith("#"):
            out.append(s[:-1].rstrip())
            out.append("|")
        else:
            out.append(s)
    return "\n".join(out) + "\n"


# ----- 方向 A：钢琴抒情（part_id=hp, cel，都覆写 program=0） -----
A_TEXT = """
# title: Sketch A — Piano Lyric
# composer: Seed D-minor v1
# key: D minor
# time: 4/4
# tempo: 76
# part: hp
# instrument: piano
D4 d=1/4 F4 d=1/4 A4 d=1/4 Bb4 d=1/4 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
F5 d=1/4 E5 d=1/4 D5 d=1/4 A4 d=1/4 |
D5 d=1/4 Bb4 d=1/4 A4 d=1/4 G4 d=1/4 |
F4 d=1/4 A4 d=1/4 D5 d=1/2 |
D5 d=1/4 F5 d=1/4 A5 d=1/4 F5 d=1/4 |
E5 d=1/4 D5 d=1/4 Bb4 d=1/4 A4 d=1/4 |
A4 d=1/4 F4 d=1/4 Bb4 d=1/4 A4 d=1/4 |
G4 d=1/4 Bb4 d=1/4 D5 d=1/2 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4 |
A4 d=1/4 F4 d=1/4 D4 d=1/4 R d=1/4 |
F4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
F5 d=1/4 E5 d=1/4 D5 d=1/4 C5 d=1/4 |
Bb4 d=1/4 A4 d=1/4 G4 d=1/4 F4 d=1/4 |
F4 d=1/4 A4 d=1/4 D5 d=1/4 A5 d=1/4 |
D6 d=1/2 R d=1/2 |
# part: cel
# instrument: piano
D3 d=1/2 R d=1/2 |
R d=1/2 Bb2 d=1/2 |
D2 d=1/2 D3 d=1/2 |
Bb2 d=1/2 Bb3 d=1/2 |
D2 d=1/2 D3 d=1/2 |
A2 d=1/2 A3 d=1/2 |
D2 d=1/2 D3 d=1/2 |
Bb2 d=1/2 Bb3 d=1/2 |
D2 d=1/2 D3 d=1/2 |
G2 d=1/2 G3 d=1/2 |
A2 d=1/2 A3 d=1/2 |
D2 d=1/2 D3 d=1/2 |
D2 d=1/2 D3 d=1/2 |
Bb2 d=1/2 Bb3 d=1/2 |
G2 d=1/2 G3 d=1/2 |
A2 d=1/2 A3 d=1/2 |
A2 d=1/2 A3 d=1/2 |
D2 d=1 D3 d=1 |
""".strip() + "\n"


# ----- 方向 B：暖色室内弦乐（vn1 vn2 va vc，18 小节） -----
B_TEXT = """
# title: Sketch B — Warm Strings
# composer: Seed D-minor v1
# key: D minor
# time: 4/4
# tempo: 76
# part: vn1
# instrument: violin
D4 d=1/4 F4 d=1/4 A4 d=1/4 Bb4 d=1/4 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
F5 d=1/4 E5 d=1/4 D5 d=1/4 A4 d=1/4 |
D5 d=1/4 Bb4 d=1/4 A4 d=1/4 G4 d=1/4 |
F4 d=1/4 A4 d=1/4 D5 d=1/2 |
D5 d=1/4 F5 d=1/4 A5 d=1/4 F5 d=1/4 |
E5 d=1/4 D5 d=1/4 Bb4 d=1/4 A4 d=1/4 |
A4 d=1/4 F4 d=1/4 Bb4 d=1/4 A4 d=1/4 |
G4 d=1/4 Bb4 d=1/4 D5 d=1/2 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4 |
A4 d=1/4 F4 d=1/4 D4 d=1/4 R d=1/4 |
F4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
F5 d=1/4 E5 d=1/4 D5 d=1/4 C5 d=1/4 |
Bb4 d=1/4 A4 d=1/4 G4 d=1/4 F4 d=1/4 |
F4 d=1/4 A4 d=1/4 D5 d=1/4 A5 d=1/4 |
D6 d=1/2 R d=1/2 |
# part: vn2
# instrument: violin
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
Bb3 d=1/4 D4 d=1/4 F4 d=1/4 Bb4 d=1/4 |
F4 d=1/4 Bb4 d=1/4 D5 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
D4 d=1/4 F4 d=1/4 A4 d=1/4 D5 d=1/4 |
A4 d=1/4 D5 d=1/4 F5 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
A4 d=1/4 D5 d=1/4 F5 d=1/2 R d=1/2 |
F4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
D5 d=1/4 Bb4 d=1/4 A4 d=1/4 G4 d=1/4 |
F4 d=1/4 Bb4 d=1/4 D5 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
# part: va
# instrument: viola
D3 d=1/4 F3 d=1/4 A3 d=1/4 Bb3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/4 F4 d=1/4 |
D3 d=1/4 F3 d=1/4 A3 d=1/4 Bb3 d=1/4 |
A3 d=1/4 G3 d=1/4 F3 d=1/4 D3 d=1/4 |
Bb3 d=1/4 A3 d=1/4 G3 d=1/4 F3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/2 |
D3 d=1/4 F3 d=1/4 A3 d=1/4 F3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 A3 d=1/4 G3 d=1/4 |
F3 d=1/4 A3 d=1/4 Bb3 d=1/4 A3 d=1/4 |
G3 d=1/4 Bb3 d=1/4 D4 d=1/2 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/4 F4 d=1/4 |
D4 d=1/4 F4 d=1/4 A3 d=1/4 G3 d=1/4 |
A3 d=1/4 F3 d=1/4 D3 d=1/4 R d=1/4 |
F3 d=1/4 Bb3 d=1/4 D4 d=1/4 F4 d=1/4 |
D4 d=1/4 Bb3 d=1/4 A3 d=1/4 G3 d=1/4 |
F3 d=1/4 A3 d=1/4 Bb3 d=1/4 A3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/4 A4 d=1/4 |
D5 d=1/2 R d=1/2 |
# part: vc
# instrument: cello
D2 d=1 Bb2 d=1 |
F2 d=1 A2 d=1 |
D2 d=1 A2 d=1 |
Bb2 d=1 F2 d=1 |
D2 d=1 Bb2 d=1 |
A2 d=1 D2 d=1 |
D2 d=1 A2 d=1 |
Bb2 d=1 F2 d=1 |
D2 d=1 Bb2 d=1 |
G2 d=1 D2 d=1 |
A2 d=1 E2 d=1 |
D2 d=1 A2 d=1 |
D2 d=1 Bb2 d=1 |
G2 d=1 D2 d=1 |
A2 d=1 A2 d=1 |
A2 d=1 A2 d=1 |
D2 d=1 D3 d=1 |
D2+A2+D3+F3 d=1 |
""".strip() + "\n"


# ----- 方向 C：轻管弦（fl1 ob1 fg1 hp vn1 va vc，18 小节） -----
C_TEXT = """
# title: Sketch C — Light Orchestra
# composer: Seed D-minor v1
# key: D minor
# time: 4/4
# tempo: 76
# part: fl1
# instrument: flute
D5 d=1/4 F5 d=1/4 A5 d=1/4 Bb5 d=1/4 |
A5 d=1/4 Bb5 d=1/4 D6 d=1/4 F6 d=1/4 |
A5 d=1/4 Bb5 d=1/4 D6 d=1/4 F6 d=1/4 |
F6 d=1/4 E6 d=1/4 D6 d=1/4 A5 d=1/4 |
D6 d=1/4 Bb5 d=1/4 A5 d=1/4 G5 d=1/4 |
F5 d=1/4 A5 d=1/4 D6 d=1/2 |
D6 d=1/4 F6 d=1/4 A6 d=1/4 F6 d=1/4 |
E6 d=1/4 D6 d=1/4 Bb5 d=1/4 A5 d=1/4 |
A5 d=1/4 F5 d=1/4 Bb5 d=1/4 A5 d=1/4 |
G5 d=1/4 Bb5 d=1/4 D6 d=1/2 |
A5 d=1/4 Bb5 d=1/4 D6 d=1/4 F6 d=1/4 |
A6 d=1/4 F6 d=1/4 D6 d=1/4 Bb5 d=1/4 |
A5 d=1/4 F5 d=1/4 D5 d=1/4 R d=1/4 |
F5 d=1/4 Bb5 d=1/4 D6 d=1/4 F6 d=1/4 |
F6 d=1/4 E6 d=1/4 D6 d=1/4 C6 d=1/4 |
Bb5 d=1/4 A5 d=1/4 G5 d=1/4 F5 d=1/4 |
F5 d=1/4 A5 d=1/4 D6 d=1/4 A6 d=1/4 |
D7 d=1/2 R d=1/2 |
# part: ob1
# instrument: oboe
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
F4 d=1/4 A4 d=1/4 Bb4 d=1/4 D5 d=1/4 |
Bb4 d=1/4 D5 d=1/4 F5 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
D5 d=1/4 F5 d=1/4 A5 d=1/4 D6 d=1/4 |
A5 d=1/4 D6 d=1/4 F6 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
A4 d=1/4 D5 d=1/4 F5 d=1/4 A5 d=1/4 |
F5 d=1/4 A5 d=1/4 D6 d=1/2 R d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
F5 d=1/4 A5 d=1/4 D6 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
# part: fg1
# instrument: bassoon
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
D2 d=1/2 A2 d=1/2 |
Bb2 d=1/2 F2 d=1/2 |
D2 d=1/2 A2 d=1/2 |
Bb2 d=1/2 F2 d=1/2 |
D2 d=1/2 A2 d=1/2 |
G2 d=1/2 D2 d=1/2 |
A2 d=1/2 E2 d=1/2 |
D2 d=1/2 A2 d=1/2 |
D2 d=1/2 Bb2 d=1/2 |
G2 d=1/2 D2 d=1/2 |
A2 d=1/2 A2 d=1/2 |
A2 d=1/2 A2 d=1/2 |
D2 d=1/2 D3 d=1/2 |
D2+A2+D3+F3 d=1 |
# part: hp
# instrument: harp
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
D4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 D6 d=1/8 A6 d=1/8 R d=1/4 |
Bb4 d=1/8 F4 d=1/8 Bb5 d=1/8 F5 d=1/8 Bb6 d=1/8 F6 d=1/8 R d=1/4 |
D4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 D6 d=1/8 A6 d=1/8 R d=1/4 |
A4 d=1/8 E5 d=1/8 A5 d=1/8 E6 d=1/8 A6 d=1/8 E7 d=1/8 R d=1/4 |
F4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 F5 d=1/8 A5 d=1/8 R d=1/4 |
Bb4 d=1/8 F5 d=1/8 Bb5 d=1/8 F6 d=1/8 Bb6 d=1/8 F6 d=1/8 R d=1/4 |
D4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 D6 d=1/8 A6 d=1/8 R d=1/4 |
G4 d=1/8 D5 d=1/8 G5 d=1/8 D6 d=1/8 G6 d=1/8 D7 d=1/8 R d=1/4 |
D4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 D6 d=1/8 A6 d=1/8 R d=1/4 |
A4 d=1/8 E5 d=1/8 A5 d=1/8 E6 d=1/8 A6 d=1/8 E7 d=1/8 R d=1/4 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
F4 d=1/8 Bb4 d=1/8 D5 d=1/8 Bb5 d=1/8 F5 d=1/8 Bb5 d=1/8 R d=1/4 |
D4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 D6 d=1/8 A6 d=1/8 R d=1/4 |
F4 d=1/8 A4 d=1/8 D5 d=1/8 A5 d=1/8 F5 d=1/8 A5 d=1/8 R d=1/4 |
A4 d=1/8 E5 d=1/8 A5 d=1/8 E6 d=1/8 A6 d=1/8 E7 d=1/8 R d=1/4 |
D5+F5+A5+D6 d=1 |
R d=1 R d=1 |
# part: vn1
# instrument: violin
D4 d=1/4 F4 d=1/4 A4 d=1/4 Bb4 d=1/4 |
A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
D5 d=1/4 Bb4 d=1/4 A4 d=1/4 G4 d=1/4 |
F4 d=1/4 A4 d=1/4 D5 d=1/2 |
D5 d=1/4 F5 d=1/4 A5 d=1/4 F5 d=1/4 |
E5 d=1/4 D5 d=1/4 Bb4 d=1/4 A4 d=1/4 |
A4 d=1/4 F4 d=1/4 Bb4 d=1/4 A4 d=1/4 |
G4 d=1/4 Bb4 d=1/4 D5 d=1/2 |
R d=1 R d=1 R d=1 R d=1 |
R d=1 R d=1 R d=1 R d=1 |
A4 d=1/4 F4 d=1/4 D4 d=1/4 R d=1/4 |
F4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 |
D5 d=1/4 Bb4 d=1/4 A4 d=1/4 G4 d=1/4 |
F4 d=1/4 A4 d=1/4 Bb4 d=1/4 A4 d=1/4 |
F4 d=1/4 A4 d=1/4 D5 d=1/4 A5 d=1/4 |
D6 d=1/2 R d=1/2 |
# part: va
# instrument: viola
D3 d=1/4 F3 d=1/4 A3 d=1/4 Bb3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/4 F4 d=1/4 |
D3 d=1/4 F3 d=1/4 A3 d=1/4 Bb3 d=1/4 |
A3 d=1/4 G3 d=1/4 F3 d=1/4 D3 d=1/4 |
Bb3 d=1/4 A3 d=1/4 G3 d=1/4 F3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/2 |
D3 d=1/4 F3 d=1/4 A3 d=1/4 F3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 A3 d=1/4 G3 d=1/4 |
F3 d=1/4 A3 d=1/4 Bb3 d=1/4 A3 d=1/4 |
G3 d=1/4 Bb3 d=1/4 D4 d=1/2 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/4 F4 d=1/4 |
D4 d=1/4 F4 d=1/4 A3 d=1/4 G3 d=1/4 |
A3 d=1/4 F3 d=1/4 D3 d=1/4 R d=1/4 |
F3 d=1/4 Bb3 d=1/4 D4 d=1/4 F4 d=1/4 |
D4 d=1/4 Bb3 d=1/4 A3 d=1/4 G3 d=1/4 |
F3 d=1/4 A3 d=1/4 Bb3 d=1/4 A3 d=1/4 |
A3 d=1/4 Bb3 d=1/4 D4 d=1/4 A4 d=1/4 |
D5 d=1/2 R d=1/2 |
# part: vc
# instrument: cello
D2 d=1 Bb2 d=1 |
F2 d=1 A2 d=1 |
D2 d=1 A2 d=1 |
Bb2 d=1 F2 d=1 |
D2 d=1 Bb2 d=1 |
A2 d=1 D2 d=1 |
D2 d=1 A2 d=1 |
Bb2 d=1 F2 d=1 |
D2 d=1 Bb2 d=1 |
G2 d=1 D2 d=1 |
A2 d=1 E2 d=1 |
D2 d=1 A2 d=1 |
D2 d=1 Bb2 d=1 |
G2 d=1 D2 d=1 |
A2 d=1 A2 d=1 |
A2 d=1 A2 d=1 |
D2 d=1 D3 d=1 |
D2+A2+D3+F3 d=1 |
""".strip() + "\n"


SKETCHES = [
    {
        "slug": "A-piano",
        "title": "Sketch A — Piano Lyric",
        "text": _fix_barlines(A_TEXT),
        "synth_mapping": {"hp": ("piano", 0), "cel": ("piano", 0)},
    },
    {
        "slug": "B-strings",
        "title": "Sketch B — Warm Strings",
        "text": _fix_barlines(B_TEXT),
        "synth_mapping": {
            "vn1": ("violin", 40), "vn2": ("violin", 40),
            "va": ("viola", 41), "vc": ("cello", 42),
        },
    },
    {
        "slug": "C-lightorch",
        "title": "Sketch C — Light Orchestra",
        "text": _fix_barlines(C_TEXT),
        "synth_mapping": {
            "fl1": ("flute", 73), "ob1": ("oboe", 68), "fg1": ("bassoon", 70),
            "hp": ("harp", 46),
            "vn1": ("violin", 40), "va": ("viola", 41), "vc": ("cello", 42),
        },
    },
]


# ---------------------------------------------------------------------------
# 2. 谱面文本 → IRBundle → SMF Type-1
# ---------------------------------------------------------------------------

def text_to_midi(text: str, out_mid: Path, title: str) -> Path:
    from scoreir import engine, cli
    from tools import midi_orchestra
    reg = cli.registry()
    bundle = engine.compile_score(text, "orchestra", reg,
                                  source_uri=str(out_mid), title=title)
    bundle2 = engine.IRBundle.from_dict(bundle.to_dict())
    res = midi_orchestra.export(bundle2, out_mid)
    print(f"  [midi] {out_mid.name}  notes={res['notes']} tracks={res['tracks']} ports={res['ports']}")
    return out_mid


# ---------------------------------------------------------------------------
# 3. 纯 Python GM 合成器（numpy 加法合成）
# ---------------------------------------------------------------------------

def parse_midi(path: Path) -> tuple[list[tuple[int, float]], int, list[list[dict]]]:
    """读 SMF Type-1。返回 (tempo_points, ppq, tracks)。
    tempo_points: [(tick, bpm)] 已排序；tracks: 每轨事件列表（tick, kind, kwargs）。
    conductor track 总是 index 0，里面只放 tempo / key / time meta。
    """
    import mido
    mid = mido.MidiFile(str(path))
    ppq = mid.ticks_per_beat

    tempo_points: list[tuple[int, float]] = []
    tracks: list[list[dict]] = []
    names: list[str] = []

    for track_idx, track in enumerate(mid.tracks):
        abs_tick = 0
        events: list[dict] = []
        name = ""
        for msg in track:
            abs_tick += msg.time
            if isinstance(msg, mido.MetaMessage):
                if msg.type == "track_name":
                    name = msg.name
                elif msg.type == "set_tempo":
                    bpm = 60_000_000.0 / msg.tempo
                    tempo_points.append((abs_tick, bpm))
                    events.append({"tick": abs_tick, "kind": "tempo", "bpm": bpm})
            elif msg.type == "program_change":
                events.append({"tick": abs_tick, "kind": "pc",
                               "channel": msg.channel, "program": msg.program})
            elif msg.type == "control_change":
                events.append({"tick": abs_tick, "kind": "cc",
                               "channel": msg.channel, "cc": msg.control, "cc_val": msg.value})
            elif msg.type == "note_on":
                if msg.velocity == 0:
                    events.append({"tick": abs_tick, "kind": "off",
                                   "channel": msg.channel, "pitch": msg.note})
                else:
                    events.append({"tick": abs_tick, "kind": "on",
                                   "channel": msg.channel, "pitch": msg.note,
                                   "velocity": msg.velocity})
            elif msg.type == "note_off":
                events.append({"tick": abs_tick, "kind": "off",
                               "channel": msg.channel, "pitch": msg.note})
        if track_idx == 0:
            # conductor 的 tempo 拿出来单独汇总（它里面其他东西可能有别的 tick）
            pass
        else:
            tracks.append(events)
            names.append(name)

    # conductor track 里的 tempo 事件也收集了 —— 所有都排序
    # 但上面代码已经把所有 track 的 tempo 都 append 了，包括 conductor
    tempo_points = sorted(set(tempo_points), key=lambda x: x[0])
    if not tempo_points or tempo_points[0][0] > 0:
        tempo_points.insert(0, (0, 76.0))

    # 给 tracks 补每个轨道的名字（按索引）—— 我们在主程序里用 track 名字匹配 synth_mapping
    return tempo_points, ppq, tracks, names  # 返回 names!


def ticks_to_seconds(ticks: int, tempo_points: list[tuple[int, float]], ppq: int) -> float:
    """tick → 绝对秒，分段按 tempo 积分。"""
    if not tempo_points:
        return ticks / ppq * (60.0 / 76.0)
    seconds = 0.0
    prev_tick = 0
    prev_bpm = tempo_points[0][1]
    for t, bpm in tempo_points:
        if t >= ticks:
            break
        seconds += (t - prev_tick) / ppq * (60.0 / prev_bpm)
        prev_tick = t
        prev_bpm = bpm
    seconds += (ticks - prev_tick) / ppq * (60.0 / prev_bpm)
    return seconds


def midi_to_audio(mid_path: Path, out_wav: Path, sr: int = 44100) -> dict:
    import numpy as np

    tempo_points, ppq, tracks, track_names = parse_midi(mid_path)

    last_tick = max((max((e["tick"] for e in t), default=0) for t in tracks), default=0)
    duration_s = ticks_to_seconds(last_tick + ppq * 4, tempo_points, ppq) + 0.3
    n_samples = int(math.ceil(duration_s * sr))

    master = np.zeros((2, n_samples), dtype=np.float32)

    # 每声部状态
    part_state: dict[int, dict] = {}
    for i in range(len(tracks)):
        part_state[i] = {
            "cc7": 100, "cc11": 100, "pan": 64, "cc1": 0,
            "program": 0, "name": track_names[i].strip().lower() if i < len(track_names) else "",
        }

    # 先扫所有 pc/cc 初始化
    for ti, evts in enumerate(tracks):
        st = part_state[ti]
        for e in evts:
            if e["kind"] == "pc":
                st["program"] = e["program"]
            elif e["kind"] == "cc":
                cc, val = e["cc"], e["cc_val"]
                if cc == 7:
                    st["cc7"] = val
                elif cc == 11:
                    st["cc11"] = val
                elif cc == 10:
                    st["pan"] = val
                elif cc == 1:
                    st["cc1"] = val

    # 合并所有事件排序
    all_events: list[tuple[int, int, dict]] = []
    for ti, evts in enumerate(tracks):
        for e in evts:
            all_events.append((e["tick"], ti, e))
    all_events.sort(key=lambda x: x[0])

    def midi_freq(p: int) -> float:
        return 440.0 * (2.0 ** ((p - 69) / 12.0))

    def wave_for(kind: str, pitch: int, dur_s: float, sr: int,
                 vel_norm: float, cc1: float) -> np.ndarray:
        freq = midi_freq(pitch)
        n = int(dur_s * sr) + 1
        t = np.arange(n) / sr

        # ADSR（每种乐器一套）
        if kind == "piano":
            atk, dec, sus, rel = 0.004, 0.12, 0.30, 0.45
        elif kind in ("violin", "viola", "cello"):
            atk, dec, sus, rel = 0.14, 0.25, 0.85, 0.35
        elif kind == "flute":
            atk, dec, sus, rel = 0.08, 0.12, 0.92, 0.20
        elif kind == "oboe":
            atk, dec, sus, rel = 0.06, 0.12, 0.88, 0.20
        elif kind == "bassoon":
            atk, dec, sus, rel = 0.07, 0.18, 0.82, 0.25
        elif kind == "harp":
            atk, dec, sus, rel = 0.004, 0.70, 0.03, 0.45
        else:
            atk, dec, sus, rel = 0.02, 0.20, 0.60, 0.30

        a = int(atk * sr); d_ = int(dec * sr); r = int(rel * sr)
        env = np.ones(n, dtype=np.float32)
        if a > 0:
            env[:a] = np.linspace(0, 1, a, dtype=np.float32)
        if d_ > 0 and a + d_ < n:
            env[a:a + d_] = np.linspace(1, sus, d_, dtype=np.float32)
        if r > 0 and n - r > 0:
            env[-r:] = np.linspace(sus, 0, r, dtype=np.float32)
        s_start = a + d_
        if s_start < n - r:
            env[s_start:n - r] = sus

        # 波形
        base = np.sin(2 * np.pi * freq * t)
        if kind == "piano":
            w = 0.55 * base + 0.25 * np.sin(4 * np.pi * freq * t) \
                + 0.12 * np.sin(6 * np.pi * freq * t) \
                + 0.04 * np.sin(8 * np.pi * freq * t)
        elif kind in ("violin", "viola", "cello"):
            saw = 2 * (freq * t - np.floor(freq * t + 0.5))
            w = 0.30 * base + 0.45 * saw + 0.12 * np.sin(4 * np.pi * freq * t)
        elif kind == "flute":
            w = 0.70 * base + 0.20 * np.sin(4 * np.pi * freq * t)
        elif kind == "oboe":
            saw = 2 * (freq * t - np.floor(freq * t + 0.5))
            w = 0.35 * base + 0.40 * saw + 0.12 * np.sin(6 * np.pi * freq * t)
        elif kind == "bassoon":
            saw = 2 * (freq * t - np.floor(freq * t + 0.5))
            w = 0.40 * base + 0.35 * saw + 0.14 * np.sin(4 * np.pi * freq * t)
        elif kind == "harp":
            w = 0.60 * base + 0.22 * np.sin(4 * np.pi * freq * t) \
                + 0.10 * np.sin(6 * np.pi * freq * t)

        # 颤音（长音且 cc1>0 或弦乐家族）
        if dur_s > 0.35 and (cc1 > 5 or kind in ("violin", "viola", "cello", "flute", "oboe")):
            rate = 5.2
            depth = 0.04 + 0.003 * cc1
            if kind in ("violin", "viola", "cello"):
                depth += 0.025
            ramp = np.clip((t - 0.25) / 0.35, 0, 1) if dur_s > 0.7 else np.clip(t / 0.2, 0, 1)
            vib = 1.0 + depth * ramp * np.sin(2 * np.pi * rate * t)
            w = w * vib

        # harp 的自然拨奏衰减
        if kind == "harp":
            w = w * np.exp(-3.2 * t)

        return (w * env * vel_norm).astype(np.float32)

    def kind_from_program(ti: int, prog: int, explicit_map: dict) -> str:
        if explicit_map:
            name = part_state[ti]["name"]
            if name in explicit_map:
                return explicit_map[name][0]
        p = prog % 128
        if p == 0:
            return "piano"
        if 40 <= p <= 43:
            return {40: "violin", 41: "viola", 42: "cello", 43: "cello"}[p]
        if p == 46:
            return "harp"
        if p == 73:
            return "flute"
        if p == 68:
            return "oboe"
        if p == 70:
            return "bassoon"
        return "piano"

    # 活跃音符：(track_idx, pitch) → 结束时合成
    active: dict[tuple[int, int], dict] = {}
    all_events.sort(key=lambda x: x[0])

    for abs_tick, ti, e in all_events:
        st = part_state[ti]
        t_s = ticks_to_seconds(abs_tick, tempo_points, ppq)
        if e["kind"] in ("pc", "cc", "tempo"):
            if e["kind"] == "pc":
                st["program"] = e["program"]
            elif e["kind"] == "cc":
                cc, val = e["cc"], e["cc_val"]
                if cc == 7: st["cc7"] = val
                elif cc == 11: st["cc11"] = val
                elif cc == 10: st["pan"] = val
                elif cc == 1: st["cc1"] = val
            continue
        if e["kind"] == "on":
            vel = e["velocity"] or 80
            vel_norm = (vel / 127.0) * (st["cc7"] / 127.0) * (st["cc11"] / 127.0)
            active[(ti, e["pitch"])] = {
                "pitch": e["pitch"], "vel_norm": vel_norm,
                "start_s": t_s, "wave_kind": kind_from_program(ti, st["program"], {}),
                "cc1": st["cc1"], "pan": st["pan"],
                "explicit_map": False,   # 下面统一用外部覆盖
            }
            continue
        if e["kind"] == "off":
            key = (ti, e["pitch"])
            a = active.pop(key, None)
            if a is None:
                continue
            end_s = t_s + 0.015
            dur_s = max(end_s - a["start_s"], 0.05)
            wave_kind = a["wave_kind"]
            # 如果 synth_mapping 指定了，强制覆盖
            # （我们在 MIDI 里覆写了 program，所以 program 已经是对的了，直接取 kind_from_program 用就行）
            cc1_norm = a["cc1"]
            wave = wave_for(wave_kind, a["pitch"], dur_s, sr,
                            a["vel_norm"], cc1_norm)
            pan = a["pan"] / 127.0
            lg = 0.25 + 0.65 * (1 - pan)
            rg = 0.25 + 0.65 * pan
            start_idx = int(a["start_s"] * sr)
            end_idx = start_idx + len(wave)
            if start_idx >= n_samples:
                continue
            end_idx = min(end_idx, n_samples)
            wave = wave[:end_idx - start_idx]
            master[0, start_idx:end_idx] += wave * lg
            master[1, start_idx:end_idx] += wave * rg

    # 温和的房间混响（直接叠加指数衰减的 delay，dry 不变）
    # 混响只加一点空气感，不是主信号
    def add_reverb(stereo: np.ndarray, sr: int) -> np.ndarray:
        out = stereo.copy()
        delays_ms = [22, 48, 85, 135, 200]
        gains = [0.18, 0.12, 0.08, 0.05, 0.03]
        for d, g in zip(delays_ms, gains):
            off = int(d / 1000.0 * sr)
            if off < out.shape[1]:
                out[:, off:] += stereo[:, :-off] * g * 0.6
        return out
    master = add_reverb(master, sr)

    # 全局增益压低 3 dB（× 0.707），给母带链留足空间：before TP 应落在 -4 ~ -2 dBFS
    master *= 0.707

    # 峰值控制（硬上限 −0.5 dBFS ≈ 0.94）—— 合成器内部偶有叠加峰值
    peak = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    if peak > 0.94:
        master *= (0.94 / peak)

    # 写 WAV（float32，IEEE Float 格式，让母带链原样读入）
    out_wav.parent.mkdir(exist_ok=True)
    import soundfile as sf
    sf.write(str(out_wav), master.T, sr, subtype="FLOAT")

    return {
        "duration_s": duration_s, "sr": sr, "peak": float(peak),
        "n_samples": n_samples,
    }


# ---------------------------------------------------------------------------
# 4. 母带 → FLAC → MP3 320
# ---------------------------------------------------------------------------

def master_and_export(src_wav: Path, out_dir: Path, stem: str) -> dict:
    from scoreir import mastering as M
    spec = M.MasterSpec(target_lufs=-14.0, ceiling_dbtp=-1.0,
                        high_shelf_db=1.2, mid_cut_db=-0.3)
    flac = out_dir / f"{stem}-master.flac"
    mp3 = out_dir / f"{stem}-master.mp3"
    flac_24 = out_dir / f"{stem}-master-24bit.wav"
    metrics = out_dir / f"{stem}-master-metrics.json"

    result = M.render_master(str(src_wav), str(flac_24), str(flac), spec=spec,
                             comp_format="FLAC")
    json.dump(result, open(metrics, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(flac), "-b:a", "320k", str(mp3)],
        check=True, capture_output=True,
    )
    return {
        "flac": str(flac), "mp3": str(mp3),
        "before_tp": result["before"]["true_peak_dbtp"],
        "after_tp": result["after"]["true_peak_dbtp"],
        "after_lufs": result["after"]["lufs_integrated"],
        "after_lra": result["after"]["lra_lu"],
    }


# ---------------------------------------------------------------------------
# 5. 覆写 MIDI 里各轨的 Program Change（按 synth_mapping）
# ---------------------------------------------------------------------------

def rewrite_programs(mid_path: Path, synth_mapping: dict) -> None:
    if not synth_mapping:
        return
    import mido
    mfile = mido.MidiFile(str(mid_path))
    for track_idx in range(1, len(mfile.tracks)):
        track = mfile.tracks[track_idx]
        name = ""
        first_pc = None
        for msg in track:
            if isinstance(msg, mido.MetaMessage) and msg.type == "track_name":
                name = msg.name.strip().lower()
            elif msg.type == "program_change" and first_pc is None:
                first_pc = msg
        if name in synth_mapping and first_pc is not None:
            _, prog = synth_mapping[name]
            first_pc.program = prog
    mfile.save(str(mid_path))


# ---------------------------------------------------------------------------
# 6. 主流程
# ---------------------------------------------------------------------------

def main() -> int:
    summary = []
    for sk in SKETCHES:
        slug = sk["slug"]
        print(f"\n=== {slug}  {sk['title']} ===")
        mid = SKETCHES_DIR / f"{slug}.mid"
        raw_wav = SKETCHES_DIR / f"{slug}-raw.wav"

        text_to_midi(sk["text"], mid, sk["title"])
        rewrite_programs(mid, sk.get("synth_mapping", {}))

        info = midi_to_audio(mid, raw_wav, sr=44100)
        print(f"  [synth] duration={info['duration_s']:.1f}s  peak={info['peak']:.3f}")

        out = master_and_export(raw_wav, SKETCHES_DIR, slug)
        print(f"  [master] TP {out['after_tp']} dBFS  LUFS {out['after_lufs']}  LRA {out['after_lra']}")
        print(f"  [FLAC]  {Path(out['flac']).name}")
        print(f"  [MP3]   {Path(out['mp3']).name}")
        summary.append({**out, "duration_s": info["duration_s"]})

    print("\n=== 汇总 ===")
    for s in summary:
        print(f"  {Path(s['flac']).name}: {s['duration_s']:.1f}s  TP={s['after_tp']}  LUFS={s['after_lufs']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

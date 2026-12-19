"""《拾穗》—— F 大调 2/2，可逆对位的二重奏（约 3′15″）。

方向：不写"左手伴奏 + 右手旋律"，两条线都能唱，角色可以互换。

* 拍号 2/2（前面十七首里没有用过），以二分音符为脉动；句尾留休止换气，
  乐句常从弱起进入。
* A1：右手奏主题 X、左手奏对句 Y；A2：把 X 交给左手、Y 交给右手 ——
  同一对旋律上下互换仍然成立，这就是可逆对位；B 段换一组句型再走一遍。
* 旋律用"相对和弦根音的音阶级数"写，拼写始终留在 F 大调内；强音之间要求协和、
  任何位置不许出现小二度/三全音/大七度（`consonance_fix`）。

用法：python compositions/shisui.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._duo import (
    R,
    cells_of,
    check,
    consonance_fix,
    make_ladder,
)

SCALE = ["F", "G", "A", "Bb", "C", "D", "E"]
LEN = Fraction(1, 1)          # 2/2 = 一个全音符
UNIT = Fraction(1, 8)

LADDER = make_ladder(SCALE, "F", 4)        # 0 = F4，右手
LADDER_MID = make_ladder(SCALE, "F", 3)    # 0 = F3，左手对句
LADDER_LOW = make_ladder(SCALE, "F", 2)    # 0 = F2，左手奏主题

I, II, III, IV, V, VI, VII = 0, 1, 2, 3, 4, 5, 6


def t(*items):
    """(级数偏移, 八分音符个数) → (级数偏移, 时值分数)。"""
    return [(o, f"{n}/8") for o, n in items]


#: 主题 X（每句两小节，每小节 8 个八分音符）
X = {
    "x1": [t((4, 2), (5, 1), (7, 3), (6, 2)), t((4, 2), (2, 1), (0, 4), (R, 1))],
    "x2": [t((7, 2), (6, 1), (4, 3), (2, 2)), t((0, 2), (2, 1), (4, 3), (7, 2))],
    "x3": [t((0, 2), (2, 1), (4, 3), (5, 2)), t((7, 2), (5, 1), (4, 3), (2, 2))],
    "x4": [t((4, 3), (5, 1), (7, 2), (9, 2)), t((7, 2), (6, 1), (4, 3), (2, 2))],
    "x5": [t((9, 2), (7, 1), (6, 3), (4, 2)), t((5, 2), (4, 1), (2, 3), (0, 2))],
    "xr": [t((4, 2), (6, 1), (7, 3), (9, 2)), t((7, 2), (R, 2), (4, 2), (R, 2))],
}

#: 对句 Y：节奏与 X 互补（X 长音处 Y 走动）
Y = {
    "y1": [t((0, 2), (2, 1), (4, 3), (2, 2)), t((4, 2), (2, 1), (0, 4), (R, 1))],
    "y2": [t((0, 3), (2, 1), (4, 2), (5, 2)), t((7, 2), (5, 1), (4, 3), (2, 2))],
    "y3": [t((2, 2), (0, 1), (2, 3), (4, 2)), t((2, 2), (4, 1), (2, 3), (0, 2))],
    "y4": [t((0, 2), (R, 2), (2, 2), (4, 2)), t((4, 2), (2, 1), (0, 3), (2, 2))],
    "yr": [t((0, 2), (2, 2), (4, 2), (2, 2)), t((R, 2), (0, 2), (R, 2), (2, 2))],
}

SECTIONS = [
    ("引子", [I, V], ["x1", "xr"], ("solo", None)),
    ("A1", [I, V, VI, IV, I, V, IV, I],
     ["x1", "x2", "x3", "x4", "x5", "x1", "x3", "xr"],
     ("duo", ["y1", "y2", "y3", "y4", "y1", "y3", "y2", "yr"])),
    ("A2", [I, II, V, I, VI, IV, V, I],
     ["y1", "y2", "y3", "y4", "y1", "y3", "y2", "yr"],
     ("swap", ["x1", "x2", "x3", "x4", "x5", "x1", "x3", "xr"])),
    ("B", [VI, IV, II, V, VI, IV, V, I],
     ["x4", "x5", "x1", "x2", "x3", "x4", "x5", "xr"],
     ("duo", ["y3", "y4", "y1", "y2", "y3", "y1", "y4", "yr"])),
    ("尾声", [IV, V, I, I, IV, I],
     ["x1", "x3", "x2", "x5", "xr", "xr"], ("duo", ["y1", "y3", "y2", "y4", "yr", "yr"])),
]


def build_sections():
    out = []
    for name, chords, names, rule in SECTIONS:
        kind = rule[0]
        if kind == "solo":
            rh = cells_of(chords, names, X, LADDER, 60, 84)
            lh = [[(R, str(LEN))] for _ in rh]
        elif kind == "duo":
            rh = cells_of(chords, names, X, LADDER, 60, 84)
            lh = cells_of(chords, rule[1], Y, LADDER_MID, 45, 72)
            lh = consonance_fix(rh, lh, LADDER, UNIT, 45, 74, target="lower")
        else:  # swap：主题下放到左手，对句提到右手
            lh = cells_of(chords, rule[1], X, LADDER_LOW, 43, 62)
            rh = cells_of(chords, names, Y, LADDER, 60, 84)
            rh = consonance_fix(rh, lh, LADDER, UNIT, 60, 86, target="upper")
        check(rh, LEN, f"{name}·rh")
        check(lh, LEN, f"{name}·lh")
        out.append((name, rh, lh))
    return out


def build() -> str:
    secs = build_sections()
    head = [
        "# title: 拾穗（F 大调 · {total} 小节可逆对位二重奏）",
        "# composer: ScoreIR AI",
        "# key: F Major",
        "# time: 2/2",
        "# tempo: Andante con moto  ♩=77（tempo map 见 corpus/performance/shisui-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        (
            "# note: {total} 小节；2/2，两条线都能唱 —— A1 右手主题、左手对句，"
            "A2 把主题交给左手、对句提到右手（可逆对位），B 段换一组句型，尾声收拢。"
            "句尾留休止换气，和声两小节一换。"
        ),
    ]
    opts = {
        "引子": {"dyn": "dyn=p", "changes": {2}, "up": True},
        "A1": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "A2": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "B": {"dyn": "dyn=mf", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "尾声": {"dyn": "dyn=p", "changes": {2, 4, 6, 8, 10}, "up": True},
    }
    sections = [(n, rh, lh, opts.get(n, {})) for n, rh, lh in secs]
    from compositions._duo import build as _build
    return _build(head, sections)


BUILDS = {"shisui.txt": build}


def main() -> None:
    out = ROOT / "corpus" / "scores" / "piano"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

"""《雨后街角》—— Eb 大调 5/4，切分对答的小品（约 3′20″）。

方向：不写"左手伴奏 + 右手旋律"，两行谱是一问一答的两个声部。

* 拍号 5/4（3+2 分组，前面十七首里没有用过）。右手主题在第二拍后半起音、
  用附点四分音符跨拍，制造切分；左手专挑右手长音的空隙接句。
* 中段角色互换：左手在低音区奏主题，右手在上方对答。
* 再现段回到卡农（左手晚一小节在下八度模仿）。
* 和声按两小节一换；切分音本身落在弱位，但强拍与长音仍要求协和
  （`consonance_fix`），所以切分是"错位而不打架"。

用法：python compositions/yujiao.py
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
    octave_shift,
)

SCALE = ["Eb", "F", "G", "Ab", "Bb", "C", "D"]
LEN = Fraction(5, 4)
UNIT = Fraction(1, 8)

LADDER = make_ladder(SCALE, "Eb", 4)        # 0 = Eb4，右手用
LADDER_MID = make_ladder(SCALE, "Eb", 3)    # 0 = Eb3，左手接句/卡农用
LADDER_LOW = make_ladder(SCALE, "Eb", 2)    # 0 = Eb2，左手起句用

I, II, III, IV, V, VI, VII = 0, 1, 2, 3, 4, 5, 6


def t(*items):
    """(级数偏移, 八分音符个数) → (级数偏移, 时值分数)。"""
    return [(o, f"{n}/8") for o, n in items]


#: 右手主题句型（每句两小节，每小节 10 个八分音符）
THEME = {
    "a": [t((R, 1), (4, 3), (5, 1), (7, 2), (6, 3)), t((7, 2), (9, 1), (7, 3), (6, 2), (4, 2))],
    "b": [t((4, 2), (5, 1), (7, 3), (9, 1), (7, 3)), t((6, 2), (4, 1), (2, 3), (4, 2), (0, 2))],
    "c": [t((R, 1), (2, 3), (4, 1), (5, 2), (7, 3)), t((9, 2), (7, 1), (6, 3), (4, 2), (2, 2))],
    "d": [t((7, 3), (6, 1), (4, 2), (2, 1), (4, 3)), t((5, 2), (4, 1), (2, 3), (0, 2), (R, 2))],
    "e": [t((0, 2), (2, 1), (4, 3), (5, 2), (7, 2)), t((9, 3), (7, 1), (6, 2), (4, 2), (2, 2))],
    "rest": [t((4, 3), (6, 1), (7, 2), (9, 2), (7, 2)), t((7, 2), (R, 2), (4, 2), (R, 2), (2, 2))],
}

#: 左手接句句型：专挑右手长音的空隙
ANSWER = {
    "a": [t((0, 1), (R, 3), (2, 1), (4, 1), (R, 2), (2, 2)), t((R, 2), (0, 1), (2, 1), (R, 3), (4, 3))],
    "b": [t((R, 2), (0, 1), (2, 3), (R, 2), (4, 2)), t((2, 2), (R, 1), (0, 3), (R, 2), (2, 2))],
    "c": [t((0, 1), (R, 3), (2, 1), (4, 1), (R, 2), (2, 2)), t((R, 2), (0, 1), (2, 1), (R, 3), (0, 3))],
    "d": [t((R, 3), (0, 1), (2, 2), (R, 1), (4, 3)), t((2, 2), (R, 1), (0, 3), (R, 2), (2, 2))],
    "e": [t((R, 2), (0, 1), (2, 1), (R, 2), (4, 2), (2, 2)), t((R, 3), (0, 1), (2, 2), (R, 2), (0, 2))],
    "rest": [t((0, 2), (R, 2), (2, 2), (R, 2), (0, 2)), t((R, 2), (0, 2), (R, 2), (2, 2), (R, 2))],
}

SECTIONS = [
    ("引子", [I, V], ["a", "rest"], ("rest", None)),
    ("A", [I, IV, V, I, VI, IV, V, I],
     ["a", "b", "c", "d", "e", "a", "c", "rest"], ("answer", ["a", "b", "c", "d", "e", "a", "c", "rest"])),
    ("B", [VI, IV, II, V, VI, IV, V, I],
     ["c", "d", "e", "a", "b", "c", "d", "rest"], ("lead", ["a", "b", "c", "d", "e", "a", "c", "rest"])),
    ("A2", [I, IV, V, I, VI, IV, V, I],
     ["b", "c", "d", "e", "a", "b", "d", "rest"], ("canon", 1)),
    ("尾声", [IV, V, I, I, IV, I],
     ["a", "c", "b", "d", "rest", "rest"], ("canon", 1)),
]


def cells(chords, names, table, ladder, floor, ceil):
    return cells_of(chords, names, table, ladder, floor, ceil)


def build_sections():
    out = []
    prev_rh: list[list[tuple[str, str]]] = []
    for name, chords, names, rule in SECTIONS:
        kind = rule[0]
        if kind == "lead":
            lh = cells(chords, rule[1], THEME, LADDER_LOW, 43, 62)
            rh = cells(chords, names, ANSWER, LADDER, 60, 86)
            rh = consonance_fix(rh, lh, LADDER, UNIT, 63, 86, target="upper")
        else:
            rh = cells(chords, names, THEME, LADDER, 60, 86)
            if kind == "rest":
                lh = [[(R, str(LEN))] for _ in rh]
            elif kind == "answer":
                lh = cells(chords, rule[1], ANSWER, LADDER_MID, 45, 74)
                lh = consonance_fix(rh, lh, LADDER, UNIT, 45, 74, target="lower")
            else:
                d = rule[1]
                src = prev_rh + rh
                start = len(prev_rh)
                lh = []
                for i in range(len(rh)):
                    j = start + i - d
                    lh.append(octave_shift(src[j], -1) if 0 <= j < len(src)
                              else [(R, str(LEN))])
                lh = consonance_fix(rh, lh, LADDER, UNIT, 45, 74, target="lower")
        check(rh, LEN, f"{name}·rh")
        check(lh, LEN, f"{name}·lh")
        out.append((name, rh, lh))
        prev_rh = rh
    return out


def build() -> str:
    secs = build_sections()
    head = [
        "# title: 雨后街角（Eb 大调 · {total} 小节切分对答）",
        "# composer: ScoreIR AI",
        "# key: Eb Major",
        "# time: 5/4",
        "# tempo: Allegretto  ♩=96（tempo map 见 corpus/performance/yujiao-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        (
            "# note: {total} 小节；5/4（3+2），右手主题在弱位起音并用附点四分音符跨拍，"
            "左手专挑右手长音的空隙接句；中段左手奏主题、右手对答，再现段回到卡农。"
            "和声两小节一换。"
        ),
    ]
    opts = {
        "引子": {"dyn": "dyn=p", "changes": {2}, "up": True},
        "A": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "B": {"dyn": "dyn=p", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "A2": {"dyn": "dyn=mf", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "尾声": {"dyn": "dyn=p", "changes": {2, 4, 6, 8, 10}, "up": True},
    }
    sections = [(n, rh, lh, opts.get(n, {})) for n, rh, lh in secs]
    from compositions._duo import build as _build
    return _build(head, sections)


BUILDS = {"yujiao.txt": build}


def main() -> None:
    out = ROOT / "corpus" / "scores" / "piano"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

"""《纸鸢》—— Bb 大调 3/8，两声部卡农（约 3′10″）。

方向：不写"左手伴奏 + 右手旋律"。两行谱是对等的两个声部：右手起句，左手晚一小节
在下八度模仿；中段角色互换（左手在低音区起句，右手在上方接句）；再回到卡农，
最后两句收拢到同度。

* 拍号 3/8（前面十七首里没有用过），每小节三个八分音符；乐句常常从弱起开始
  （第一拍休止），句尾留一个四分音符或休止换气。
* 旋律用"相对和弦根音的音阶级数"写，模进时拼写始终留在 Bb 大调内。
* 卡农出来的第二声部逐音检查与上声部的音程：强拍与长音必须协和，不协和处就近
  改到协和音级上（`consonance_fix`），所以模仿是"轮廓相同、音高微调"，
  不是机械复制。
* 和声按两小节一换（一个卡农句 = 两小节），中段换到关系小调色彩（Gm / Eb / Cm）。

用法：python compositions/zhiyuan.py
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

SCALE = ["Bb", "C", "D", "Eb", "F", "G", "A"]
LEN = Fraction(3, 8)
UNIT = Fraction(1, 8)
E, Q = "1/8", "1/4"

LADDER = make_ladder(SCALE, "Bb", 3)          # 0 = Bb3
LADDER_LOW = make_ladder(SCALE, "Bb", 2)      # 0 = Bb2，给低音起句的段落用

I, II, III, IV, V, VI, VII = 0, 1, 2, 3, 4, 5, 6

#: 两小节一句的句型（相对和弦根音的音阶级数；r = 休止）
TEMPLATES = {
    "rise":  [[(R, E), (4, E), (5, E)], [(7, E), (6, E), (4, E)]],
    "fall":  [[(7, E), (6, E), (4, E)], [(2, Q), (4, E)]],
    "arch":  [[(4, E), (5, E), (7, E)], [(9, E), (7, E), (6, E)]],
    "turn":  [[(7, E), (9, E), (7, E)], [(6, E), (4, E), (2, E)]],
    "pick":  [[(R, E), (2, E), (4, E)], [(5, E), (4, E), (2, E)]],
    "climb": [[(0, E), (2, E), (4, E)], [(7, E), (4, E), (2, E)]],
    "wave":  [[(4, E), (2, E), (0, E)], [(2, E), (4, E), (7, E)]],
    "slow":  [[(7, Q), (6, E)], [(4, Q), (2, E)]],
    "call":  [[(7, E), (7, E), (9, E)], [(7, Q), (4, E)]],
    "high":  [[(9, E), (7, E), (6, E)], [(4, E), (6, E), (7, E)]],
    "breath": [[(4, E), (6, E), (7, E)], [(7, Q), (R, E)]],
}

SECTIONS = [
    # (名称, 和弦根音级数, 句型, 左手规则)
    ("引子", [I, V], ["rise", "breath"], ("rest", 0)),
    ("A1", [I, V, VI, IV, I, V, IV, I, III, V, IV, I],
     ["rise", "fall", "arch", "turn", "rise", "pick", "climb", "wave",
      "fall", "slow", "call", "breath"], ("canon", 1, True)),
    ("A2", [I, II, V, I, VI, IV, V, I, III, VI, IV, I],
     ["arch", "turn", "rise", "fall", "climb", "wave", "pick", "call",
      "high", "slow", "fall", "breath"], ("canon", 1, True)),
    ("B1", [VI, IV, II, V, VI, IV, V, I, VI, IV, II, V],
     ["high", "call", "breath", "slow", "high", "call", "arch", "turn",
      "breath", "slow", "high", "breath"], ("lead", ["pick", "climb", "wave", "rise",
                                                     "pick", "climb", "call", "high",
                                                     "fall", "slow", "turn", "breath"])),
    ("B2", [I, IV, V, VI, IV, V, I, I, II, V, IV, I],
     ["climb", "wave", "rise", "fall", "arch", "turn", "call", "high",
      "pick", "climb", "slow", "breath"], ("canon", 2, False)),
    ("A3", [I, V, VI, IV, I, II, V, I, III, V, IV, I],
     ["turn", "arch", "fall", "rise", "high", "call", "slow", "breath",
      "pick", "climb", "wave", "breath"], ("canon", 1, True)),
    ("尾声", [IV, V, I, I, IV, I],
     ["breath", "call", "rise", "fall", "breath", "breath"], ("canon", 1, True)),
]


def cells(chords, names, ladder, floor, ceil):
    return cells_of(chords, names, TEMPLATES, ladder, floor, ceil)


def build_sections():
    out = []
    prev_rh: list[list[tuple[str, str]]] = []
    for name, chords, names, rule in SECTIONS:
        if rule[0] == "lead":
            lh = cells(chords, rule[1], LADDER_LOW, 43, 62)
            rh = cells(chords, names, LADDER, 62, 84)
            rh = consonance_fix(rh, lh, LADDER, UNIT, 62, 86, target="upper")
        else:
            rh = cells(chords, names, LADDER, 60, 82)
            if rule[0] == "rest":
                lh = [[(R, str(LEN))] for _ in rh]
            else:
                _, d, carry = rule
                src = (prev_rh + rh) if carry else rh
                start = len(prev_rh) if carry else 0
                lh = []
                for i in range(len(rh)):
                    j = start + i - d
                    lh.append(octave_shift(src[j], -1) if 0 <= j < len(src)
                              else [(R, str(LEN))])
                lh = consonance_fix(rh, lh, LADDER, UNIT, 50, 74, target="lower")
        check(rh, LEN, f"{name}·rh")
        check(lh, LEN, f"{name}·lh")
        out.append((name, rh, lh))
        prev_rh = rh
    return out


def build() -> str:
    secs = build_sections()
    head = [
        "# title: 纸鸢（Bb 大调 · {total} 小节两声部卡农）",
        "# composer: ScoreIR AI",
        "# key: Bb Major",
        "# time: 3/8",
        "# tempo: Allegretto  ♪=128（tempo map 见 corpus/performance/zhiyuan-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        (
            "# note: {total} 小节；两行谱是对等声部 —— 右手起句、左手晚一小节在下八度模仿，"
            "中段角色互换，最后收拢到同度。乐句多从弱起开始，句尾留四分音符或休止换气；"
            "和声两小节一换，中段转到 Gm / Eb / Cm 色彩。"
        ),
    ]
    opts = {
        "引子": {"dyn": "dyn=p", "changes": {2}, "up": True},
        "A1": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}, "up": True},
        "A2": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}, "up": True},
        "B1": {"dyn": "dyn=p", "changes": {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}, "up": True},
        "B2": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}, "up": True},
        "A3": {"dyn": "dyn=mf", "changes": {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}, "up": True},
        "尾声": {"dyn": "dyn=p", "changes": {2, 4, 6, 8, 10}, "up": True},
    }
    sections = [(name, rh, lh, opts.get(name, {})) for name, rh, lh in secs]
    from compositions._duo import build as _build
    return _build(head, sections)


BUILDS = {"zhiyuan.txt": build}


def main() -> None:
    out = ROOT / "corpus" / "scores" / "piano"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

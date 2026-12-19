"""《经纬》—— G 小调 7/8，两声部卡农（约 3′45″）。

方向：两行谱是对等的两个声部，像织机的经纬 —— 右手投梭（起句），左手晚一小节
原样递回（卡农），中段左右换手，最后由两条线并到同一个音上。

* 拍号 7/8（前面作品未用过），按 2+2+3 分组；小节里既有三拍的长音，也有
  五分音符式的连续八分，让"织"的机械感和呼吸感同时存在。
* 句型按 2 小节一句、和声一句一换（Gm–Dm–Eb–Bb…），G 自然小调，
  中段用 F / Eb 的调式色彩，不借和声小调的导音。
* 卡农的第二声部逐音检查音程（`consonance_fix`）：强拍/长音必须协和，
  刺耳音程任何位置都不许出现；改动只就近一级，模仿轮廓保留。
* 引子只有左手（先由低声部起句），B 段左手在低音区领句、右手在上方应答 ——
  没有哪只手是"伴奏"。

用法：python compositions/jingwei.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._duo import (  # noqa: E402
    R,
    build as _build,
    cells_of,
    check,
    make_ladder,
    octave_shift,
    settle,
)

SCALE = ["G", "A", "Bb", "C", "D", "Eb", "F"]
LEN = Fraction(7, 8)
UNIT = Fraction(1, 8)
E, Q, DQ, H = "1/8", "1/4", "3/8", "1/2"

LADDER = make_ladder(SCALE, "G", 3)          # 0 = G3
LADDER_LOW = make_ladder(SCALE, "G", 2)      # 0 = G2

I, II, III, IV, V, VI, VII = 0, 1, 2, 3, 4, 5, 6

#: 2 小节一句（每小节 7 个八分音符，按 2+2+3 分组）
TEMPLATES = {
    "weave": [[(0, E), (2, E), (4, Q), (5, DQ)],
              [(7, E), (4, E), (2, Q), (4, DQ)]],
    "turn": [[(4, E), (2, E), (0, DQ), (2, Q)],
             [(4, E), (5, E), (7, Q), (4, DQ)]],
    "step": [[(0, Q), (2, E), (4, E), (5, DQ)],
             [(7, Q), (5, E), (4, E), (2, DQ)]],
    "arch": [[(2, Q), (4, Q), (7, DQ)],
             [(9, Q), (7, Q), (4, DQ)]],
    "call": [[(7, Q), (7, E), (9, E), (4, DQ)],
             [(7, Q), (4, Q), (2, DQ)]],
    "hocket": [[(4, E), (R, Q), (7, E), (4, DQ)],
               [(2, E), (R, Q), (4, E), (5, DQ)]],
    "climb": [[(0, E), (2, E), (4, E), (5, E), (7, E), (9, E), (11, E)],
              [(9, Q), (7, E), (4, E), (2, DQ)]],
    "breath": [[(4, Q), (5, E), (4, E), (2, DQ)],
               [(2, H), (R, DQ)]],
    "slow": [[(7, H), (4, DQ)],
             [(5, Q), (4, Q), (2, DQ)]],
    "rise": [[(0, E), (4, E), (7, Q), (9, DQ)],
             [(11, Q), (9, E), (7, E), (4, DQ)]],
    # 弱起：小节从八分休止开始，句子像是从上一句的尾音上接过来的
    "pick": [[(R, E), (2, E), (4, Q), (5, DQ)],
             [(7, E), (5, E), (4, Q), (2, DQ)]],
}

#: (名称, 每句和弦根音级数, 句型, 左手规则)
SECTIONS = [
    ("引子", [I, V, VI], ["weave", "call", "breath"], ("solo-lh", 0)),
    ("A1", [I, V, VI, III, I, IV, V, I, VI, III, IV, I],
     ["weave", "turn", "step", "arch", "call", "hocket",
      "climb", "breath", "slow", "weave", "rise", "breath"], ("canon", 1, True)),
    ("A2", [I, IV, VII, III, VI, II, V, I, IV, III, V, I],
     ["rise", "weave", "arch", "turn", "pick", "hocket",
      "step", "call", "slow", "weave", "pick", "breath"], ("canon", 1, True)),
    ("B", [VI, III, IV, I, VI, VII, III, IV, I, V],
     ["slow", "call", "arch", "breath", "slow", "climb",
      "turn", "call", "arch", "breath"],
     ("lead", ["weave", "step", "rise", "call", "weave",
               "climb", "turn", "arch", "slow", "breath"])),
    ("A3", [I, V, VI, IV, I, VII, III, VI, II, V, I, I],
     ["weave", "pick", "arch", "step", "rise", "weave",
      "call", "hocket", "climb", "slow", "pick", "breath"], ("canon", 2, False)),
    ("尾声", [IV, V, I], ["breath", "slow", "breath"], ("canon", 1, True)),
]


def cells(chords, names, ladder, floor, ceil):
    return cells_of(chords, names, TEMPLATES, ladder, floor, ceil, continuous=True)


def build_sections():
    out = []
    prev_rh: list[list[tuple[str, str]]] = []
    for name, chords, names, rule in SECTIONS:
        if rule[0] == "lead":
            lh = cells(chords, rule[1], LADDER_LOW, 45, 62)
            rh = cells(chords, names, LADDER, 62, 79)
            rh, lh = settle(rh, lh, LADDER, UNIT, 62, 79, target="upper")
        elif rule[0] == "solo-lh":
            lh = cells(chords, names, LADDER_LOW, 45, 62)
            rh = [[(R, str(LEN))] for _ in lh]
        else:
            rh = cells(chords, names, LADDER, 62, 79)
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
                rh, lh = settle(rh, lh, LADDER, UNIT, 50, 67, target="lower")
        check(rh, LEN, f"{name}·rh")
        check(lh, LEN, f"{name}·lh")
        out.append((name, rh, lh))
        prev_rh = rh
    return out


def build() -> str:
    secs = build_sections()
    head = [
        "# title: 经纬（G 小调 · {total} 小节两声部卡农）",
        "# composer: ScoreIR AI",
        "# key: G minor",
        "# time: 7/8",
        "# tempo: Andante moto  ♩=96（tempo map 见 corpus/performance/jingwei-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        (
            "# note: {total} 小节；两行谱互为对等声部 —— 右手投梭起句，左手晚一小节在"
            "下八度递回，B 段换左手领句、右手应答，再现段改成晚两小节进入。"
            "7/8 按 2+2+3 分组，句尾常留休止换气；和声两小节一换，"
            "中段走 F / Eb 的调式色彩，不用和声小调导音。"
        ),
    ]
    changes = {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}
    opts = {
        "引子": {"dyn": "dyn=p", "changes": {2, 4}, "up": True},
        "A1": {"dyn": "dyn=mp", "changes": changes, "up": True},
        "A2": {"dyn": "dyn=mp", "changes": changes, "up": True},
        "B": {"dyn": "dyn=mf", "changes": {2, 4, 6, 8, 10, 12, 14, 16, 18}, "up": True},
        "A3": {"dyn": "dyn=mp", "changes": changes, "up": True},
        "尾声": {"dyn": "dyn=p", "changes": {2, 4}, "up": True},
    }
    sections = [(name, rh, lh, opts.get(name, {})) for name, rh, lh in secs]
    return _build(head, sections)


BUILDS = {"jingwei.txt": build}


def main() -> None:
    out = ROOT / "corpus" / "scores" / "piano"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

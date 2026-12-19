"""《暗涌》—— D 小调 12/8，两声部卡农 + 可逆对位（约 3′45″）。

方向：两行谱是对等的两条线。A1 右手奏主题、左手晚一小节在下四度应答；A2 把两条线
**上下互换**（右手奏原来的对句、左手奏主题），同一对旋律换位后依然成立；B 段左手
在低音区领句、右手在上方跟句；A3 回到卡农，收在并拢的五度上。

* 拍号 12/8（前面未用过）：以附点四分为脉动，一小节四个脉动；句型在
  「三音一组」与「长音 + 跑动」之间交替，避免整段一个节奏型。
* D 自然小调，和声两小节一换，B 段用到 Gm / Bb / C 的调式色彩。
* 卡农的第二声部逐音检查音程；可逆段换位后再查一遍（`settle`）。
* 音区：右手 62–79（D4–G5），左手 50–67（D3–G4），B 段左手领句时下探到 41。

用法：python compositions/anyong.py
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
    fit,
    make_ladder,
    midi,
    octave_shift,
    scale_shift,
    settle,
)

SCALE = ["D", "E", "F", "G", "A", "Bb", "C"]
LEN = Fraction(3, 2)          # 12/8
UNIT = Fraction(1, 8)
E, Q, DQ, H, DH = "1/8", "1/4", "3/8", "1/2", "3/4"

LADDER = make_ladder(SCALE, "D", 3)          # 0 = D3
LADDER_LOW = make_ladder(SCALE, "D", 2)      # 0 = D2

I, II, III, IV, V, VI, VII = 0, 1, 2, 3, 4, 5, 6

#: 2 小节一句；每小节四个附点四分脉动（3/8 + 3/8 + 3/8 + 3/8）
TEMPLATES = {
    "gigue": [[(0, DQ), (2, DQ), (4, E), (5, E), (7, E), (9, DQ)],
              [(9, DQ), (7, DQ), (5, E), (4, E), (2, E), (0, DQ)]],
    "hover": [[(4, DH), (5, DQ), (7, DQ)],
              [(5, DH), (4, DQ), (2, DQ)]],
    "sweep": [[(0, E), (2, E), (4, E), (5, DQ), (7, E), (9, E), (11, E), (12, DQ)],
              [(9, DQ), (5, DQ), (2, DQ), (0, DQ)]],
    "turn": [[(4, Q), (5, E), (4, DQ), (2, DQ), (0, DQ)],
             [(2, Q), (4, E), (5, DQ), (4, DQ), (2, DQ)]],
    "call": [[(7, DQ), (7, E), (9, E), (4, E), (2, DQ), (0, DQ)],
             [(4, DQ), (5, DQ), (7, DQ), (4, DQ)]],
    "hocket": [[(0, DQ), (R, DQ), (4, E), (5, E), (4, E), (2, DQ)],
               [(2, DQ), (R, DQ), (4, E), (5, E), (4, E), (2, DQ)]],
    "slow": [[(0, DQ), (2, DQ), (4, DQ), (5, DQ)],
             [(7, DQ), (5, DQ), (4, DQ), (2, DQ)]],
    "breath": [[(4, DH), (2, DQ), (R, DQ)],
               [(0, DH), (R, DQ), (R, DQ)]],
    "rise": [[(0, E), (2, E), (4, E), (5, DQ), (7, DQ), (9, DQ)],
             [(11, DQ), (9, DQ), (7, DQ), (4, DQ)]],
    "fall": [[(9, DQ), (7, DQ), (5, DQ), (4, DQ)],
             [(4, DQ), (2, DQ), (0, DQ), (0, DQ)]],
    # 弱起：从附点四分休止起，接着三音一组
    "pick": [[(R, DQ), (4, E), (5, E), (4, E), (2, DQ), (0, DQ)],
             [(2, DQ), (4, DQ), (5, DQ), (4, DQ)]],
}

#: (名称, 每句和弦根音, 右手句型, 左手规则)
SECTIONS = [
    ("引子", [I, V], ["hover", "breath"], ("solo-rh",)),
    ("A1", [I, V, VI, III, I, IV],
     ["gigue", "pick", "sweep", "turn", "call", "slow"],
     ("canon", 1, -3)),
    ("A2", [I, IV, VII, III, VI, V],
     ["gigue", "hover", "sweep", "turn", "call", "slow"],
     ("invert",)),
    ("B", [VI, III, IV, I, VI, VII, III, V],
     ["slow", "call", "pick", "breath", "sweep", "turn", "rise", "pick"],
     ("lead", ["gigue", "sweep", "call", "turn", "rise", "hover", "fall", "breath"])),
    ("A3", [I, V, VI, IV, I, VII],
     ["gigue", "sweep", "pick", "call", "hover", "turn"],
     ("canon", 2, 0)),
    ("尾声", [IV, V], ["breath", "slow"], ("canon", 1, -3)),
]


def cells(chords, names, ladder, floor, ceil):
    return cells_of(chords, names, TEMPLATES, ladder, floor, ceil, continuous=True)


def shift_bars(bars, octaves: int):
    return [octave_shift(b, octaves) for b in bars]


def follower(src, start: int, d: int, steps: int, n: int):
    """从 src 的 start 处起，写 n 小节、晚 d 小节进入的应答：先移 steps 个音级，
    再逐小节收进音域并保持音区连续。"""
    out, ref = [], None
    for i in range(n):
        j = start + i - d
        if not 0 <= j < len(src):
            out.append([(R, str(LEN))])
            continue
        cand = fit([scale_shift(src[j], LADDER, steps)], LADDER, 50, 67, ref)[0]
        out.append(cand)
        ms = [midi(p) for p, _d in cand if p != R]
        if ms:
            ref = sum(ms) / len(ms)
    return out


def build_sections():
    out = []
    prev_rh: list = []
    for name, chords, names, rule in SECTIONS:
        if rule[0] == "solo-rh":
            rh = cells(chords, names, LADDER, 62, 79)
            lh = [[(R, str(LEN))] for _ in rh]
        elif rule[0] == "canon":
            _, d, steps = rule
            rh = cells(chords, names, LADDER, 62, 79)
            src = prev_rh + rh
            lh = follower(src, len(prev_rh), d, steps, len(rh))
            rh, lh = settle(rh, lh, LADDER, UNIT, 50, 67, target="lower")
        elif rule[0] == "invert":
            # 可逆对位：右手接过上一段的对句，左手接过上一段的主句
            rh = shift_bars(cells(chords, names, LADDER, 50, 67), 1)
            lh = shift_bars(cells(chords, names, LADDER, 62, 79), -1)
            rh, lh = settle(rh, lh, LADDER, UNIT, 62, 79, target="upper")
        else:
            lh = cells(chords, rule[1], LADDER_LOW, 41, 58)
            rh = cells(chords, names, LADDER, 62, 79)
            rh, lh = settle(rh, lh, LADDER, UNIT, 41, 58, target="lower")
        check(rh, LEN, f"{name}·rh")
        check(lh, LEN, f"{name}·lh")
        out.append((name, rh, lh))
        prev_rh = rh
    return out


def build() -> str:
    secs = build_sections()
    head = [
        "# title: 暗涌（D 小调 · {total} 小节两声部卡农与可逆对位）",
        "# composer: ScoreIR AI",
        "# key: D minor",
        "# time: 12/8",
        "# tempo: Andante  ♩=96（tempo map 见 corpus/performance/anyong-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        (
            "# note: {total} 小节；两行谱是对等声部 —— A1 右手起句、左手晚一小节在"
            "下四度应答；A2 两条线上下互换（可逆对位）；B 段左手在低音区领句；"
            "A3 再见时卡农推后两小节、同度进入。12/8 以附点四分为脉动，"
            "句尾留长音或休止换气；和声两小节一换，B 段用 Gm / Bb / C 的调式色彩。"
        ),
    ]
    ch = {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}
    opts = {
        "引子": {"dyn": "dyn=p", "changes": {2}, "up": True},
        "A1": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10}, "up": True},
        "A2": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10}, "up": True},
        "B": {"dyn": "dyn=mf", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "A3": {"dyn": "dyn=mp", "changes": {2, 4, 6, 8, 10}, "up": True},
        "尾声": {"dyn": "dyn=p", "changes": {2}, "up": True},
    }
    sections = [(name, rh, lh, opts.get(name, {})) for name, rh, lh in secs]
    return _build(head, sections)


BUILDS = {"anyong.txt": build}


def main() -> None:
    out = ROOT / "corpus" / "scores" / "piano"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

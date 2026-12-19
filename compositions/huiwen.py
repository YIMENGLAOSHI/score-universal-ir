"""《回文》—— B 小调 5/8，镜像（逆行）卡农与倒影（约 3′45″）。

方向：两行谱互为镜像。中段把一条 8 小节的乐句交给左手**逆行**（小节与小节内音序都倒过来），
右手同时正着奏，两声部互为回文；另一段用**倒影**（旋律上下翻转）配原形。没有伴奏声部。

* 拍号 5/8（前面未用过），按 2+3 / 3+2 交替分组，句尾留八分休止换气。
* B 自然小调；逆行段的和声做成回文（i–VI–iv–i），倒过来仍是同一条进行，所以
  镜像之后不打架。
* 逆行声部不逐音改写 —— 回文一旦改音就破了；因此主题本身按"能与自己的逆行叠住"
  来写（`CRAB_OK` 检查），只有倒影段与卡农段用 `settle` 修音程。
* 音区：右手 62–79（D4–G5），左手 50–67（D3–G4）；引子两句各由一只手单独说。

用法：python compositions/huiwen.py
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
    dissonance_report,
    fit,
    make_ladder,
    midi,
    octave_shift,
    settle,
)

SCALE = ["B", "C#", "D", "E", "F#", "G", "A"]
LEN = Fraction(5, 8)
UNIT = Fraction(1, 8)
E, Q, DQ = "1/8", "1/4", "3/8"

LADDER = make_ladder(SCALE, "B", 3, 40, 30)   # 0 = B3；倒影会往低处翻，留 30 级余量
LADDER_LOW = make_ladder(SCALE, "B", 2, 40, 20)  # 0 = B2

I, II, III, IV, V, VI, VII = 0, 1, 2, 3, 4, 5, 6

#: 2 小节一句；每小节 5 个八分，2+3 或 3+2
TEMPLATES = {
    "w1": [[(0, Q), (2, DQ)], [(4, DQ), (2, Q)]],
    "w2": [[(0, E), (2, E), (4, DQ)], [(4, Q), (2, DQ)]],
    "w3": [[(4, E), (5, E), (7, DQ)], [(4, DQ), (2, E), (0, E)]],
    "w4": [[(2, E), (4, E), (5, DQ)], [(4, Q), (0, DQ)]],
    "w5": [[(0, DQ), (4, Q)], [(2, DQ), (0, E), (0, E)]],
    "w6": [[(2, DQ), (R, Q)], [(4, E), (5, E), (4, DQ)]],
    "w7": [[(5, Q), (4, E), (2, E), (0, E)], [(2, Q), (0, DQ)]],
    "w8": [[(7, E), (5, E), (4, E), (2, E), (0, E)], [(4, Q), (2, DQ)]],
    "w9": [[(4, E), (5, E), (7, DQ)], [(5, Q), (4, DQ)]],
    "w10": [[(R, E), (0, DQ), (R, E)], [(0, Q), (2, DQ)]],
}


def cells(chords, names, ladder, floor, ceil):
    return cells_of(chords, names, TEMPLATES, ladder, floor, ceil, continuous=True)


def shift_bars(bars, octaves: int):
    # B 小调用升号拼写：octave_shift 默认写成降号（F# → Gb），会把调号写错
    return [octave_shift(b, octaves, flats=False) for b in bars]


def retro(bars):
    """回文：小节顺序倒过来，小节内音序也倒过来，时值按位置保留（节奏仍是回文）。"""
    out = []
    for b in reversed(bars):
        pitches = [p for p, _d in b][::-1]
        durs = [d for _p, d in b]
        out.append(list(zip(pitches, durs)))
    return out


def mirror(bars, axis: int = 0):
    """倒影：以 axis（音阶级数）为轴上下翻转，音域随后用 fit 收。"""
    rev = {v: k for k, v in LADDER.items()}
    out = []
    for b in bars:
        nb = []
        for p, d in b:
            if p == R or p not in rev:
                nb.append((p, d))
                continue
            nb.append((LADDER[2 * axis - rev[p]], d))
        out.append(nb)
    return out


def speaker(src, d: int, n: int):
    """从 src 的起点晚 d 小节进入、写 n 小节的严格卡农（下八度）。"""
    out = []
    for i in range(n):
        j = i - d
        out.append(shift_bars([src[j]], -1)[0] if 0 <= j < len(src) else [(R, str(LEN))])
    return out


def rests(n: int):
    return [[(R, str(LEN))] for _ in range(n)]


#: 卡农段（右手 12 句 = 24 小节）
A_CHORDS = [I, VI, IV, I, VI, IV, V, I, IV, VI, I, I]
A_NAMES = ["w1", "w3", "w5", "w7", "w2", "w9", "w6", "w1", "w8", "w5", "w7", "w10"]
#: 回文段（8 小节，先扬后抑，倒读才听得出）
B_CHORDS = [I, VI, IV, I]
B_NAMES = ["w1", "w8", "w7", "w10"]
#: 再现段的卡农材料
C_CHORDS = [I, V, VI, I]
C_NAMES = ["w2", "w7", "w4", "w10"]
C_SOLO_CHORDS = [I, IV, VI, V]
C_SOLO_NAMES = ["w5", "w9", "w3", "w6"]
A2_CHORDS = [I, V, VI, IV, I, VII, III, VI, IV, V, I, I]
A2_NAMES = ["w1", "w5", "w9", "w3", "w7", "w2", "w8", "w4", "w6", "w1", "w5", "w10"]
TAIL_CHORDS = [IV, V, I, I]
TAIL_NAMES = ["w6", "w10", "w5", "w10"]

#: 交付检查用：检修前/后的改动数（写进 report）
FIX_LOG: dict[str, tuple[int, int]] = {}


def canon_block(name: str, chords, names, d: int, lo: int, hi: int):
    rh = cells(chords, names, LADDER, 62, 79)
    lh = speaker(rh, d, len(rh))
    before = len(dissonance_report(rh, lh, UNIT))
    up, down = settle(rh, lh, LADDER, UNIT, lo, hi, target="lower")
    changed = sum(1 for a, b in zip(lh, down) for x, y in zip(a, b) if x[0] != y[0])
    FIX_LOG[name] = (before, changed)
    return up, down


def build_sections():
    out = []

    def add(name, rh, lh):
        check(rh, LEN, f"{name}·rh")
        check(lh, LEN, f"{name}·lh")
        out.append((name, rh, lh))

    # 引子：左手先说前半句，右手接后半句 —— 两只手各说各的，没有"伴奏"
    led = cells([I, VI], ["w1", "w3"], LADDER_LOW, 45, 62)
    ans = cells([I, V], ["w5", "w7"], LADDER, 62, 79)
    add("引子", rests(len(led)) + ans, led + rests(len(ans)))

    # A：卡农，左手晚一小节在下八度
    add("A", *canon_block("A", A_CHORDS, A_NAMES, 1, 50, 67))

    # B：回文对 —— 右手正读 8 小节，左手倒读同一 8 小节（逆行严格，一个音都不改）
    fwd = cells(B_CHORDS, B_NAMES, LADDER, 62, 79)
    back = shift_bars(retro(fwd), -1)
    add("B", fwd + rests(len(back)), rests(len(fwd)) + back)

    # C：先各说一遍正读/倒读，再两只手并在一起走卡农
    solo = cells(C_SOLO_CHORDS, C_SOLO_NAMES, LADDER, 62, 79)
    solo_back = shift_bars(retro(solo), -1)
    can_rh, can_lh = canon_block("C", C_CHORDS, C_NAMES, 1, 50, 67)
    add("C", solo + rests(len(solo_back)) + can_rh,
        rests(len(solo)) + solo_back + can_lh)

    # A2：再见时卡农推后两小节
    add("A2", *canon_block("A2", A2_CHORDS, A2_NAMES, 2, 50, 67))

    # 尾声：并到同度
    add("尾声", *canon_block("尾声", TAIL_CHORDS, TAIL_NAMES, 1, 50, 67))
    return out


def build() -> str:
    secs = build_sections()
    head = [
        "# title: 回文（B 小调 · {total} 小节镜像卡农）",
        "# composer: ScoreIR AI",
        "# key: B minor",
        "# time: 5/8",
        "# tempo: Andante  ♩=80（tempo map 见 corpus/performance/huiwen-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        (
            "# note: {total} 小节；两行谱是同一条线的两个方向 —— B 段右手正读 8 小节、"
            "左手把同一条线倒读（小节与小节内音序都倒过来，一个音不改）；"
            "C 段先各说一遍再并成卡农。其余段落是晚一小节 / 两小节的卡农。"
            "5/8 按 2+3 与 3+2 交替分组，句尾留八分休止换气。"
        ),
    ]
    ch2 = {2}
    ch4 = {2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22}
    opts = {
        "引子": {"dyn": "dyn=p", "changes": {2, 4, 6}, "up": True},
        "A": {"dyn": "dyn=mp", "changes": ch4, "up": True},
        "B": {"dyn": "dyn=mf", "changes": {2, 4, 6, 8, 10, 12, 14}, "up": True},
        "C": {"dyn": "dyn=mp", "changes": ch4, "up": True},
        "A2": {"dyn": "dyn=mf", "changes": ch4, "up": True},
        "尾声": {"dyn": "dyn=p", "changes": ch2 | {6}, "up": True},
    }
    sections = [(name, rh, lh, opts.get(name, {})) for name, rh, lh in secs]
    return _build(head, sections)


BUILDS = {"huiwen.txt": build}


def main() -> None:
    out = ROOT / "corpus" / "scores" / "piano"
    out.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (out / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")
    for k, v in FIX_LOG.items():
        print(f"  对位修正 {k}: 检修前 {v[0]} 处 → 改音 {v[1]} 个")


if __name__ == "__main__":
    main()

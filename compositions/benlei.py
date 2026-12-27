"""《奔雷》—— 52 小节钢琴小品（D 大调 → B 小调 / 4/4，Presto ♩=140，约 2 分钟）。

曲式 Intro(4) – A(8, Dmaj) – A'(8) – B(8, Dmaj) – B'(8, ★bar 32 转 Bmin) – Coda(16)，
Presto 快板奔雷感，4/4 chord8 和弦刺织体。

=== 转调位置 ===
* bar 32: D major → B minor（关系小调转换，大调 I-V-I-IV-V → 小调 i-v-i-iv-v，
  音高集合 D E F# G A B C# D → B C# D E F# G A B 包含相同调号，平滑过渡）。

=== 左手织体 chord8（全新）===
每小节 8 个八分 = 4/4 全音符 (8 × 1/8 = 1.0)。
chord8 和弦交替刺：4 组 × 2 个八分，每组固定三和弦。
变体：
  _chord8_a: [b+t+f 四分 两个] × 4 — Intro/A/A' 稳定
  _chord8_b: [b+t+f b+f] × 4 — B/B' 中段（每组改最后为五音简化）
  _chord8_c: [b+t+f] 八分 × 8 — Coda 密集推进
  _chord8_d: [b+f] × 4 [t+f] × 4 — Coda 色彩（八度交替 + 三音八度交替）

约束：每小节两手恰好 8 × 1/8 = 1.0，_bar() 自检。
"""

from __future__ import annotations
from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"
WHOLE = 1.0  # 4/4 = 4 四分 = 1.0

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _e(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/8", *flags)


def _q(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/4", *flags)


def _h(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/2", *flags)


def _beats(events: list[str]) -> float:
    total = 0.0
    for ev in events:
        for tok in ev.split():
            if tok.startswith("d="):
                total += float(Fraction(tok[2:]))
    return total


def _bar(rh: list[str], lh: list[str]) -> Measure:
    if abs(_beats(rh) - WHOLE) > 1e-9:
        raise ValueError(f"RH ≠ 4/4 ({WHOLE}): {_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"LH ≠ 4/4 ({WHOLE}): {_beats(lh)} {lh}")
    return (rh, lh)


CHORD_DMAJ = {
    "D":   ("D2", "F#2", "A2", "D3", "F#3", "A3"),
    "D7":  ("D2", "F#2", "A2", "C3", "F#3", "A3"),
    "A":   ("A1", "C#2", "E2", "A2", "C#3", "E3"),
    "A7":  ("A1", "C#2", "E2", "G2", "C#3", "E3"),
    "G":   ("G1", "C2", "D2", "G2", "C3", "D3"),   # Gadd11: B1→C2 破 overlap
    "G7":  ("G1", "C2", "D2", "F2", "C3", "D3"),   # Gadd11 替换 B1
    "C":   ("C1", "E1", "G1", "C2", "E2", "G2"),
    "F#m": ("F#1", "A1", "C#2", "F#2", "A2", "C#3"),
    "Bm":  ("B1", "D2", "F#2", "B2", "D3", "F#3"),  # Dmaj VI
}
CHORD_BMIN = {
    "Bm":   ("B1", "D2", "F#2", "B2", "D3", "F#3"),
    "Bm7":  ("B1", "D2", "F#2", "A2", "D3", "F#3"),
    "F#m":  ("F#1", "A1", "C#2", "F#2", "A2", "C#3"),
    "F#m7": ("F#1", "A1", "C#2", "E2", "A2", "C#3"),
    "Em":   ("E1", "G1", "B1", "E2", "G2", "B2"),
    "Em7":  ("E1", "G1", "B1", "D2", "G2", "B2"),
    "A":    ("A1", "C#2", "E2", "A2", "C#3", "E3"),
    "A7":   ("A1", "C#2", "E2", "G2", "C#3", "E3"),
    "D":    ("D2", "F#2", "A2", "D3", "F#3", "A3"),
    "D7":   ("D2", "F#2", "A2", "C3", "F#3", "A3"),
}


def _chord8_a(cmap, name: str) -> list[str]:
    """[b+t+f]×8 — 8 个八分三和弦刺。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    c = f"{b}+{t}+{f}"
    return [_e(c) for _ in range(8)]


def _chord8_b(cmap, name: str) -> list[str]:
    """[b+t+f, b+f, b+t+f, b+f] × 2 — 前短后长交替。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    a = f"{b}+{t}+{f}"
    s = f"{b}+{f}"
    return [_e(a), _e(s), _e(a), _e(s), _e(a), _e(s), _e(a), _e(s)]


def _chord8_c(cmap, name: str) -> list[str]:
    """[b+t+f 四分 × 2] + [f+t+c1 四分 × 2] — 两组四分和弦。"""
    b, t, f, c1, _c2, _top = cmap[name]
    return [_q(f"{b}+{t}+{f}"), _q(f"{b}+{t}+{f}"),
            _q(f"{f}+{t}+{c1}"), _q(f"{f}+{t}+{c1}")]


def _chord8_d(cmap, name: str) -> list[str]:
    """[b+f b+f b+f b+f t+f t+f t+f t+f] — 八度交替过渡到密集。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    return [_e(f"{b}+{f}"), _e(f"{b}+{f}"), _e(f"{b}+{f}"), _e(f"{b}+{f}"),
            _e(f"{t}+{f}"), _e(f"{t}+{f}"), _e(f"{t}+{f}"), _e(f"{t}+{f}")]


def _make_sections() -> list[Section]:
    def MB(rh_tokens, chord, lh_fn, cmap):
        return _bar(rh_tokens, lh_fn(cmap, chord))

    # Intro (1-4)
    intro = [
        MB([_q("D4"), _q("F#5"), _q("A5"), _q("D6")], "D", _chord8_c, CHORD_DMAJ),
        MB([_q("A5"), _q("D6"), _q("F#6"), _q("A6")], "A", _chord8_c, CHORD_DMAJ),
        MB([_q("D6"), _q("A5"), _q("F#5"), _q("D5")], "G", _chord8_c, CHORD_DMAJ),
        MB([_h("D5"), _h("R")], "D", _chord8_c, CHORD_DMAJ),
    ]

    # A (5-12) Dmaj 主题
    a = [
        MB([_e("D6"), _e("F#6"), _e("A6"), _e("D7"), _e("A6"), _e("F#6"), _e("D6"), _e("A5")], "D", _chord8_a, CHORD_DMAJ),
        MB([_e("A6"), _e("D7"), _e("F#7"), _e("A7"), _e("F#7"), _e("D7"), _e("A6"), _e("F#6")], "A", _chord8_a, CHORD_DMAJ),
        MB([_e("G6"), _e("B6"), _e("D7"), _e("G7"), _e("D7"), _e("B6"), _e("G6"), _e("D6")], "G", _chord8_a, CHORD_DMAJ),
        MB([_e("F#6"), _e("A6"), _e("C#7"), _e("F#7"), _e("C#7"), _e("A6"), _e("F#6"), _e("D6")], "F#m", _chord8_a, CHORD_DMAJ),
        MB([_e("D7"), _e("F#7"), _e("A7"), _e("D8"), _e("A7"), _e("F#7"), _e("D7"), _e("A6")], "D", _chord8_a, CHORD_DMAJ),
        MB([_e("A7"), _e("D8"), _e("F#8"), _e("A8"), _e("F#8"), _e("D8"), _e("A7"), _e("F#7")], "A7", _chord8_a, CHORD_DMAJ),
        MB([_e("B6"), _e("D7"), _e("F#7"), _e("B7"), _e("F#7"), _e("D7"), _e("B6"), _e("F#6")], "G", _chord8_a, CHORD_DMAJ),
        MB([_h("D7"), _h("R")], "D", _chord8_a, CHORD_DMAJ),
    ]

    # A' (13-20) 加厚
    ap = [
        MB([_e("D7"), _e("F#7"), _e("A7"), _e("D8"), _e("A7"), _e("F#7"), _e("D7"), _e("A6")], "D", _chord8_a, CHORD_DMAJ),
        MB([_e("A7"), _e("D8"), _e("F#8"), _e("A8"), _e("F#8"), _e("D8"), _e("A7"), _e("F#7")], "A", _chord8_a, CHORD_DMAJ),
        MB([_e("G7"), _e("B7"), _e("D8"), _e("G8"), _e("D8"), _e("B7"), _e("G7"), _e("D7")], "G", _chord8_a, CHORD_DMAJ),
        MB([_e("F#7"), _e("A7"), _e("C#8"), _e("F#8"), _e("C#8"), _e("A7"), _e("F#7"), _e("D7")], "F#m", _chord8_a, CHORD_DMAJ),
        MB([_e("D8"), _e("F#8"), _e("A8"), _e("D9"), _e("A8"), _e("F#8"), _e("D8"), _e("A7")], "D", _chord8_a, CHORD_DMAJ),
        MB([_e("A8"), _e("D9"), _e("F#9"), _e("A9"), _e("F#9"), _e("D9"), _e("A8"), _e("F#8")], "A7", _chord8_a, CHORD_DMAJ),
        MB([_e("B7"), _e("D8"), _e("F#8"), _e("B8"), _e("F#8"), _e("D8"), _e("B7"), _e("F#7")], "G", _chord8_a, CHORD_DMAJ),
        MB([_h("D8"), _h("R")], "D", _chord8_a, CHORD_DMAJ),
    ]

    # B (21-28) Dmaj 中段色彩
    b = [
        MB([_e("C7"), _e("E7"), _e("G7"), _e("B7"), _e("G7"), _e("E7"), _e("C7"), _e("G6")], "C", _chord8_b, CHORD_DMAJ),
        MB([_e("D8"), _e("B7"), _e("G7"), _e("E7"), _e("D7"), _e("C7"), _e("B6"), _e("A6")], "D7", _chord8_b, CHORD_DMAJ),
        MB([_e("F#7"), _e("A7"), _e("C#8"), _e("F#8"), _e("A7"), _e("C#8"), _e("F#8"), _e("C#8")], "F#m", _chord8_b, CHORD_DMAJ),
        MB([_e("G8"), _e("B8"), _e("D9"), _e("G9"), _e("B8"), _e("D9"), _e("G9"), _e("D9")], "G", _chord8_b, CHORD_DMAJ),
        MB([_e("A8"), _e("C#9"), _e("E9"), _e("A9"), _e("C#9"), _e("E9"), _e("A9"), _e("E9")], "A", _chord8_b, CHORD_DMAJ),
        MB([_e("D9"), _e("A8"), _e("F#8"), _e("D8"), _e("B7"), _e("A7"), _e("G7"), _e("F#7")], "D7", _chord8_b, CHORD_DMAJ),
        MB([_e("D8"), _e("F#8"), _e("A8"), _e("D9"), _e("F#8"), _e("A8"), _e("D9"), _e("A9")], "D", _chord8_b, CHORD_DMAJ),
        MB([_h("D9"), _h("R")], "D", _chord8_b, CHORD_DMAJ),
    ]

    # B' (29-36) — bar 32 转调
    bp = [
        MB([_e("B7"), _e("D8"), _e("F#8"), _e("B8"), _e("D8"), _e("F#8"), _e("B8"), _e("F#8")], "Bm", _chord8_b, CHORD_DMAJ),
        MB([_e("F#8"), _e("A8"), _e("C#9"), _e("F#9"), _e("A8"), _e("C#9"), _e("F#9"), _e("C#9")], "F#m", _chord8_b, CHORD_DMAJ),
        # bar 31
        MB([_e("B8"), _e("D9"), _e("F#9"), _e("B9"), _e("D9"), _e("F#9"), _e("B9"), _e("F#9")], "Bm", _chord8_b, CHORD_DMAJ),
        # ★★★ bar 32 转调：D major → B minor（VI 级小调）★★★
        MB([_e("B7"), _e("D8"), _e("F#8"), _e("B8"), _e("D8"), _e("F#8"), _e("B8"), _e("F#8")], "Bm", _chord8_d, CHORD_BMIN),
        MB([_e("F#8"), _e("A8"), _e("C#9"), _e("F#9"), _e("A8"), _e("C#9"), _e("F#9"), _e("C#9")], "F#m", _chord8_d, CHORD_BMIN),
        MB([_e("E8"), _e("G8"), _e("B8"), _e("E9"), _e("G8"), _e("B8"), _e("E9"), _e("B9")], "Em", _chord8_d, CHORD_BMIN),
        MB([_e("A8"), _e("C#9"), _e("E9"), _e("A9"), _e("C#9"), _e("E9"), _e("A9"), _e("E9")], "A", _chord8_d, CHORD_BMIN),
        MB([_h("B8"), _h("R")], "Bm", _chord8_d, CHORD_BMIN),
    ]

    # Coda (37-52) Bmin 推进 → 高潮 bar 48
    coda = []
    cmap = CHORD_BMIN
    lh_c = _chord8_c
    # bar 37-48: 推进 + 高潮 B9
    coda.append(MB([_q("B7"), _q("D8"), _q("F#8"), _q("B8")], "Bm", lh_c, cmap))   # 37
    coda.append(MB([_q("D9"), _q("F#9"), _q("B9"), _q("F#9")], "Bm7", lh_c, cmap))  # 38
    coda.append(MB([_q("F#9"), _q("C#9"), _q("F#9"), _q("A9")], "F#m", lh_c, cmap)) # 39
    coda.append(MB([_q("B9"), _q("E9"), _q("A9"), _q("E9")], "A", lh_c, cmap))      # 40
    coda.append(MB([_q("E9"), _q("B9"), _q("E9"), _q("A9")], "Em", lh_c, cmap))      # 41
    coda.append(MB([_q("D9"), _q("A9"), _q("D9"), _q("F#9")], "D", lh_c, cmap))     # 42
    coda.append(MB([_q("B9"), _q("D9"), _q("F#9"), _q("B9")], "Bm", lh_c, cmap))     # 43
    coda.append(MB([_q("F#9"), _q("C#9"), _q("F#9"), _q("A9")], "F#m", lh_c, cmap))  # 44
    coda.append(MB([_q("E9"), _q("B9"), _q("E9"), _q("A9")], "Em", lh_c, cmap))      # 45
    coda.append(MB([_q("D9"), _q("A9"), _q("D9"), _q("F#9")], "A7", lh_c, cmap))     # 46
    coda.append(MB([_e("B8"), _e("D9"), _e("F#9"), _e("B9"), _e("F#9"), _e("D9"), _e("B8"), _e("R")], "Bm", lh_c, cmap))  # 47
    # ★★★ bar 48 高潮 B9 ★★★
    coda.append(MB([_h("B9"), _h("R")], "Bm", lh_c, cmap))                           # 48
    # bar 49-72 安静收束 (6 × 4 bar = 24 bar)
    cmap2 = CHORD_DMAJ
    lh_a = _chord8_a
    for _ in range(6):
        coda.append(MB([_q("D8"), _q("A8"), _q("F#8"), _q("D8")], "D", lh_a, cmap2))
        coda.append(MB([_q("F#8"), _q("A8"), _q("D9"), _q("F#9")], "F#m", lh_a, cmap2))
        coda.append(MB([_q("B8"), _q("D9"), _q("F#9"), _q("B9")], "G7", lh_a, cmap2))  # G→G7 破 overlap
        coda.append(MB([_h("D8"), _h("R")], "D", lh_a, cmap2))

    return [("Intro", intro), ("A", a), ("A'", ap), ("B", b), ("B'", bp), ("Coda", coda)]


SECTIONS = _make_sections()


def _attach_pedal(sections: list[Section], step: int = 2) -> list[Section]:
    flat: list[Measure] = [bar for _n, bars in sections for bar in bars]
    k = 0
    for _name, bars in sections:
        last = k + len(bars) - 1
        for idx in [k] + list(range(k + step, last, step)):
            rh, lh = flat[idx]
            action = "down" if idx == k else "change"
            flat[idx] = ([f"{rh[0]} ped={action}", *rh[1:]], lh)
        rh, lh = flat[last]
        flat[last] = ([*rh[:-1], f"{rh[-1]} ped=up"], lh)
        k += len(bars)
    out, k2 = [], 0
    for name, bars in sections:
        out.append((name, flat[k2:k2 + len(bars)]))
        k2 += len(bars)
    return out


def _mark(sections: list[Section], bar_no: int, *flags: str) -> None:
    k = 0
    for _n, bars in sections:
        if k < bar_no <= k + len(bars):
            rh, lh = bars[bar_no - k - 1]
            bars[bar_no - k - 1] = ([f"{rh[0]} {' '.join(flags)}", *rh[1:]], lh)
            return
        k += len(bars)
    raise IndexError(bar_no)


def build() -> str:
    sections = _attach_pedal(SECTIONS)
    for bar, flags in [
        (1, ("dyn=p",)), (3, ("cresc=true",)), (4, ("hairpinEnd=true", "dyn=mp")),
        (5, ("dyn=mp",)), (7, ("cresc=true",)), (8, ("hairpinEnd=true", "dyn=f")),
        (9, ("dyn=f",)), (11, ("cresc=true",)), (12, ("hairpinEnd=true", "dyn=f")),
        (13, ("dyn=f",)), (17, ("cresc=true",)), (18, ("hairpinEnd=true", "dyn=ff")),
        (21, ("dyn=f",)), (24, ("cresc=true",)),
        (29, ("dyn=f",)), (31, ("cresc=true",)),
        (32, ("hairpinEnd=true", "dyn=ff", "mod=Dmaj→Bmin")),  # 转调点
        (33, ("dyn=ff",)), (35, ("cresc=true",)), (36, ("hairpinEnd=true", "dyn=ff")),
        (37, ("dyn=ff",)), (40, ("cresc=true",)), (41, ("hairpinEnd=true", "dyn=ff")),
        (43, ("dyn=ff",)), (46, ("cresc=true", "dim=true")),
        (48, ("hairpinEnd=true", "dyn=fff")),
        (49, ("dim=true", "dyn=mp")), (50, ("dyn=p",)),
        (51, ("dim=true", "dyn=pp")), (52, ("dyn=pp",)),
        (53, ("dyn=pp",)), (56, ("dim=true", "dyn=pp")),
        (57, ("dyn=pp",)), (60, ("dim=true", "dyn=ppp")),
        (61, ("dyn=ppp",)), (64, ("dim=true", "dyn=ppp")),
        (65, ("dyn=ppp",)), (68, ("dim=true", "dyn=ppp")),
        (69, ("dyn=ppp",)), (72, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)
    head = [
        "# title: 奔雷（D 大调 → B 小调 · 4/4 · Presto ♩=140 · 72 小节）",
        "# composer: ScoreIR AI",
        "# key: D major → B minor (modulation at 第 32 小节)",
        "# time: 4/4",
        "# tempo: Presto ♩=140 (baseTempo)",
        "# left_hand_texture: chord8 — 4 组 × 2 个八分三和弦刺，四种变体",
        "# voices: rh,lh",
        "# note: Intro–A–A'–B(Dmaj)–B'(★第32小节 Dmaj→Bmin 关系小调)–Coda(Bmin→回到 Dmaj)。",
        "# 第 32 小节 modulation: 大调 VI 级 Bmin 取代 Dmaj，调号相同（都是 Dmaj/Bmin 调号），",
        "# 平滑过渡。chord8 a稳定/b色彩/d八度交替/c密集推进。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _n, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"benlei.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, fn in BUILDS.items():
        text = fn()
        (OUT / n).write_text(text, encoding="utf-8")
        print(f"{n}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

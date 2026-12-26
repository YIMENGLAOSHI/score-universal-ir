"""《断弦》—— 48 小节钢琴小品（C 小调 → A♭ 大调 / 6/8，Largo ♩.=50，约 2 分 30 秒）。

曲式 Intro(4) – A(8, Cmin) – A'(8) – B(8, Cmin) – B'(12, ★bar 25 转 A♭maj) – Coda(8)，
Largo 缓慢的断弦感，6/8 pulse6 重音脉冲织体。

=== 转调位置 ===
* bar 25: C natural minor → A♭ major（同主音大小调转换，小三和弦→大三和弦，
  五声骨架 F G A♭ B♭ C 不变，只改 E♭→E♮、D♭→D♮、A♭→A♮）。

=== 左手织体 pulse6（全新，不同于 qinglu oom3 / songfeng wave6 / liuyun walk8
hanchan arp16 / yeyu weave9 / shanlan stagger5 / guzhou drone4）===
每小节 6 个八分 = 3/4 全音符 (6 × 1/8 = 0.75)。
pulse6 重音脉冲：前 3 个八分 = rest + 低音+三音脉冲（弱），
后 3 个八分 = rest + 低音+五音脉冲（弱）。变体：
  _pulse6_a: R b+t  R b+f  R b+t   — Intro/A/A' 稳定
  _pulse6_b: R b+t  R f+t  R b+f   — B/B' 中段色彩（改五音为三音）
  _pulse6_c: b+t R  f+t R  b+f R   — B' 推进（脉冲提前半拍）
  _pulse6_d: b+t b+t  f+t f+t  b+f b+f  — Coda 密集脉冲（全八分）

约束：每小节两手各自恰好 6 × 1/8 = 0.75 全音符，_bar() 自检。
"""

from __future__ import annotations
from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"
WHOLE = 0.75  # 6/8 = 6 八分 = 0.75 全音符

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
        raise ValueError(f"RH ≠ 6/8 ({WHOLE}): {_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"LH ≠ 6/8 ({WHOLE}): {_beats(lh)} {lh}")
    return (rh, lh)


CHORD_CMIN = {
    "Cm":   ("C2", "Eb2", "G2", "C3", "Eb3", "G3"),
    "Cm7":  ("C2", "Eb2", "G2", "Bb2", "Eb3", "G3"),
    "Eb":   ("Eb2", "G2", "Bb2", "Eb3", "G3", "Bb3"),
    "EbM7": ("Eb2", "G2", "Bb2", "D3", "G3", "Bb3"),
    "Bb":   ("Bb1", "D2", "F2", "Bb2", "D3", "F3"),
    "Bb7":  ("Bb1", "D2", "F2", "Ab2", "D3", "F3"),
    "Ab":   ("Ab2", "C3", "Eb3", "Ab3", "C4", "Eb4"),
    "AbM7": ("Ab2", "C3", "Eb3", "G3", "C4", "Eb4"),
    "F":    ("F2", "A2", "C3", "F3", "A3", "C4"),
    "Fm":   ("F2", "Ab2", "C3", "F3", "Ab3", "C4"),
}
# === 转调后 A♭ Major 和声 ===
CHORD_ABMAJ = {
    "Ab":   ("Ab2", "C3", "Eb3", "Ab3", "C4", "Eb4"),
    "AbM7": ("Ab2", "C3", "Eb3", "G3", "C4", "Eb4"),
    "Eb":   ("Eb2", "G2", "Bb2", "Eb3", "G3", "Bb3"),
    "EbM7": ("Eb2", "G2", "Bb2", "D3", "G3", "Bb3"),
    "Bb":   ("Bb1", "D2", "F2", "Bb2", "D3", "F3"),
    "Bb7":  ("Bb1", "D2", "F2", "Ab2", "D3", "F3"),
    "Db":   ("Db2", "F2", "Ab2", "Db3", "F3", "Ab3"),
    "DbM7": ("Db2", "F2", "Ab2", "C3", "F3", "Ab3"),
    "G":    ("G2", "B2", "D3", "G3", "B3", "D4"),
    "G7":   ("G2", "B2", "D3", "F3", "B3", "D4"),
}


def _pulse6_a(b_t_f_c1_c2_top, name: str) -> list[str]:
    """前 3 个八分 rest + b+t, 后 3 个 rest + b+f."""
    b, t, f, _c1, _c2, _top = b_t_f_c1_c2_top[name]
    return [_e("R"), _e(f"{b}+{t}"), _e("R"), _e("R"), _e(f"{b}+{f}"), _e("R")]


def _pulse6_b(b_t_f_c1_c2_top, name: str) -> list[str]:
    """前 3 rest + b+t, 后 3 rest + f+t (中段色彩)。"""
    b, t, f, _c1, _c2, _top = b_t_f_c1_c2_top[name]
    return [_e("R"), _e(f"{b}+{t}"), _e("R"), _e("R"), _e(f"{t}+{f}"), _e("R")]


def _pulse6_c(b_t_f_c1_c2_top, name: str) -> list[str]:
    """推进：脉冲提前半拍。前 3 b+t + rest + rest, 后 3 f+t + rest + rest."""
    b, t, f, _c1, _c2, _top = b_t_f_c1_c2_top[name]
    return [_e(f"{b}+{t}"), _e("R"), _e("R"), _e(f"{f}+{t}"), _e("R"), _e("R")]


def _pulse6_d(b_t_f_c1_c2_top, name: str) -> list[str]:
    """Coda 密集脉冲：全八分和弦刺，无 rest。"""
    b, t, f, c1, _c2, _top = b_t_f_c1_c2_top[name]
    return [_e(f"{b}+{t}"), _e(f"{b}+{t}"), _e(f"{t}+{f}"), _e(f"{t}+{f}"), _e(f"{b}+{f}"), _e(f"{b}+{f}")]


def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn, chord_map) -> Measure:
        return _bar(rh_tokens, lh_fn(chord_map, chord))

    # === Intro (1-4) · Cmin ===
    intro = [
        MB([_e("R"), _e("R"), _e("R"), _e("C4"), _e("Eb5"), _e("G5")], "Cm", _pulse6_a, CHORD_CMIN),
        MB([_e("R"), _e("R"), _e("Eb5"), _e("Bb5"), _e("G5"), _e("Eb5")], "Eb", _pulse6_a, CHORD_CMIN),
        MB([_e("R"), _e("R"), _e("R"), _e("Bb4"), _e("D5"), _e("F5")], "Bb", _pulse6_a, CHORD_CMIN),
        MB([_q("R"), _h("R")], "Cm", _pulse6_a, CHORD_CMIN),
    ]

    # === A (5-12) · 主题陈述 Cmin ===
    a = [
        MB([_e("C5"), _e("Eb5"), _e("G5"), _e("Bb5"), _e("G5"), _e("Eb5")], "Cm", _pulse6_a, CHORD_CMIN),
        MB([_e("C6"), _e("Bb5"), _e("G5"), _e("Eb5"), _e("C5"), _e("Eb5")], "Cm7", _pulse6_a, CHORD_CMIN),
        MB([_e("Eb5"), _e("G5"), _e("Bb5"), _e("D6"), _e("Bb5"), _e("G5")], "Eb", _pulse6_a, CHORD_CMIN),
        MB([_e("Eb6"), _e("D6"), _e("Bb5"), _e("G5"), _e("Eb5"), _e("G5")], "EbM7", _pulse6_a, CHORD_CMIN),
        MB([_e("Bb5"), _e("D6"), _e("F6"), _e("Ab5"), _e("F5"), _e("D5")], "Bb", _pulse6_a, CHORD_CMIN),
        MB([_e("Bb6"), _e("Ab6"), _e("F6"), _e("D6"), _e("Bb5"), _e("D6")], "Bb7", _pulse6_a, CHORD_CMIN),
        MB([_e("Ab5"), _e("C6"), _e("Eb6"), _e("G6"), _e("Eb6"), _e("C6")], "Ab", _pulse6_a, CHORD_CMIN),
        MB([_q("C5"), _q("R"), _q("R")], "F", _pulse6_a, CHORD_CMIN),
    ]

    # === A' (13-20) · 主题加厚 Cmin ===
    ap = [
        MB([_e("C5"), _e("Eb5"), _e("G5"), _e("Bb5"), _e("C6"), _e("Eb6")], "Cm", _pulse6_a, CHORD_CMIN),
        MB([_e("Eb6"), _e("D6"), _e("Bb5"), _e("G5"), _e("Eb5"), _e("C5")], "Cm7", _pulse6_a, CHORD_CMIN),
        MB([_e("Eb5"), _e("G5"), _e("Bb5"), _e("D6"), _e("Eb6"), _e("G6")], "Eb", _pulse6_a, CHORD_CMIN),
        MB([_e("G6"), _e("F6"), _e("D6"), _e("Bb5"), _e("G5"), _e("Eb5")], "EbM7", _pulse6_a, CHORD_CMIN),
        MB([_e("Bb5"), _e("D6"), _e("F6"), _e("Ab6"), _e("Bb6"), _e("D7")], "Bb", _pulse6_a, CHORD_CMIN),
        MB([_e("Ab7"), _e("G7"), _e("F7"), _e("Ab6"), _e("Bb6"), _e("D7")], "Bb7", _pulse6_a, CHORD_CMIN),
        MB([_e("Ab6"), _e("C7"), _e("Eb7"), _e("G7"), _e("Ab7"), _e("C8")], "Ab", _pulse6_a, CHORD_CMIN),
        MB([_q("C6"), _q("R"), _q("R")], "F", _pulse6_a, CHORD_CMIN),
    ]

    # === B (21-28) · 中段色彩 — bar 25 转调 ===
    # 注意：B 段 8 bar，但 bar 25 是 B 段第 5 小节。
    # bar 21-24: Cmin 色彩，bar 25-28: A♭maj 转调
    b = [
        MB([_e("G6"), _e("Eb6"), _e("C6"), _e("Ab5"), _e("F5"), _e("D5")], "Cm", _pulse6_b, CHORD_CMIN),
        MB([_e("C7"), _e("Bb6"), _e("Ab6"), _e("G6"), _e("F6"), _e("Eb6")], "Cm7", _pulse6_b, CHORD_CMIN),
        MB([_e("Bb6"), _e("G6"), _e("Eb6"), _e("D6"), _e("C6"), _e("Bb5")], "Eb", _pulse6_b, CHORD_CMIN),
        MB([_e("Eb7"), _e("D7"), _e("Bb6"), _e("G6"), _e("Eb6"), _e("C6")], "EbM7", _pulse6_b, CHORD_CMIN),
        # ★★★ bar 25 转调：C natural minor → A♭ major ★★★
        MB([_e("Ab6"), _e("Eb7"), _e("Ab7"), _e("C8"), _e("Ab7"), _e("Eb7")], "Ab", _pulse6_b, CHORD_ABMAJ),
        MB([_e("G7"), _e("F7"), _e("D7"), _e("Bb6"), _e("G6"), _e("Eb6")], "AbM7", _pulse6_b, CHORD_ABMAJ),
        MB([_e("Eb7"), _e("Bb6"), _e("Eb7"), _e("G7"), _e("Eb7"), _e("Bb7")], "Eb", _pulse6_b, CHORD_ABMAJ),
        MB([_q("Ab6"), _q("R"), _q("R")], "EbM7", _pulse6_b, CHORD_ABMAJ),
    ]

    # === B' (29-40) · A♭maj 推进 → 高潮 bar 37 ===
    bp = [
        MB([_e("C8"), _e("Ab7"), _e("Eb7"), _e("Bb7"), _e("Eb7"), _e("Ab7")], "Ab", _pulse6_c, CHORD_ABMAJ),
        MB([_e("Db8"), _e("Bb7"), _e("F7"), _e("Ab7"), _e("F7"), _e("Bb7")], "AbM7", _pulse6_c, CHORD_ABMAJ),
        MB([_e("Eb8"), _e("Bb7"), _e("F7"), _e("Ab7"), _e("Eb7"), _e("Bb7")], "Eb", _pulse6_c, CHORD_ABMAJ),
        MB([_e("D8"), _e("C8"), _e("Bb7"), _e("Ab7"), _e("G7"), _e("F7")], "EbM7", _pulse6_c, CHORD_ABMAJ),
        MB([_e("Bb7"), _e("D8"), _e("F8"), _e("Ab8"), _e("F8"), _e("D8")], "Bb", _pulse6_c, CHORD_ABMAJ),
        MB([_e("Ab8"), _e("D8"), _e("F8"), _e("Ab8"), _e("F8"), _e("D8")], "Bb7", _pulse6_c, CHORD_ABMAJ),
        MB([_e("Db8"), _e("Ab8"), _e("Eb8"), _e("G8"), _e("Eb8"), _e("Ab8")], "Db", _pulse6_c, CHORD_ABMAJ),
        MB([_q("Ab8"), _q("R"), _q("R")], "DbM7", _pulse6_c, CHORD_ABMAJ),
        MB([_e("G8"), _e("B8"), _e("D9"), _e("F9"), _e("D9"), _e("B8")], "G", _pulse6_c, CHORD_ABMAJ),
        MB([_q("Bb8"), _q("R"), _q("R")], "G7", _pulse6_c, CHORD_ABMAJ),
        MB([_e("Ab8"), _e("C9"), _e("Eb9"), _e("G9"), _e("Eb9"), _e("C9")], "Ab", _pulse6_c, CHORD_ABMAJ),
        # ★★★ bar 40: 高潮 Ab9 ★★★
        MB([_q("Ab9"), _q("R"), _q("R")], "AbM7", _pulse6_c, CHORD_ABMAJ),
    ]

    # === Coda (41-48) · 安静收束 A♭maj ===
    coda = [
        MB([_q("Ab6"), _q("Ab6"), _q("Ab6")], "Ab", _pulse6_d, CHORD_ABMAJ),
        MB([_e("Ab6"), _e("C7"), _e("Eb7"), _e("Ab7"), _e("Eb7"), _e("C7")], "Ab", _pulse6_d, CHORD_ABMAJ),
        MB([_q("Eb7"), _q("Eb7"), _q("Eb7")], "Eb", _pulse6_d, CHORD_ABMAJ),
        MB([_e("Eb7"), _e("Bb7"), _e("D8"), _e("Eb8"), _e("D8"), _e("Bb7")], "Eb", _pulse6_d, CHORD_ABMAJ),
        MB([_q("Bb7"), _q("Bb7"), _q("Bb7")], "Bb", _pulse6_d, CHORD_ABMAJ),
        MB([_e("Bb7"), _e("D8"), _e("F8"), _e("Bb8"), _e("F8"), _e("D8")], "Bb", _pulse6_d, CHORD_ABMAJ),
        MB([_h("Ab6"), _e("Eb7"), _e("C7")], "Ab", _pulse6_d, CHORD_ABMAJ),
        MB([_q("Ab5"), _q("R"), _q("R")], "Ab", _pulse6_d, CHORD_ABMAJ),
    ]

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
        (1, ("dyn=pp",)), (3, ("dyn=p",)), (4, ("dim=true", "dyn=ppp")),
        (5, ("dyn=p",)), (7, ("cresc=true",)), (8, ("hairpinEnd=true", "dyn=mp")),
        (9, ("dyn=mp",)), (11, ("cresc=true",)), (12, ("hairpinEnd=true", "dyn=p")),
        (13, ("dyn=p",)), (17, ("cresc=true",)), (18, ("hairpinEnd=true", "dyn=mp")),
        (21, ("dyn=mp",)), (24, ("cresc=true",)),
        (25, ("hairpinEnd=true", "dyn=f", "mod=Cmin→Abmaj")),  # 转调点
        (29, ("dyn=f",)), (33, ("cresc=true",)), (34, ("hairpinEnd=true", "dyn=ff")),
        (37, ("cresc=true",)), (38, ("cresc=true",)), (39, ("cresc=true",)), (40, ("hairpinEnd=true", "dyn=fff")),
        (41, ("dyn=f",)), (42, ("dim=true", "dyn=mp")), (43, ("dyn=mp",)), (44, ("dim=true", "dyn=p")),
        (45, ("dyn=p",)), (46, ("dim=true", "dyn=pp")), (47, ("dyn=pp",)), (48, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)
    head = [
        "# title: 断弦（C 小调 → A♭ 大调 · 6/8 · Largo ♩.=50 · 48 小节）",
        "# composer: ScoreIR AI",
        "# key: C natural minor → A♭ major (modulation at 第 25 小节)",
        "# time: 6/8 (compound triple)",
        "# tempo: Largo ♩.=50 (baseTempo)",
        "# left_hand_texture: pulse6 — 6 八分重音脉冲 rest+b+t rest+b+f rest+b+t",
        "# voices: rh,lh",
        "# note: Intro–A–A'(Cmin)–B(★第25小节 Cmin→Abmaj)–B'(推进)–Coda(安静收束 Abmaj)。",
        "# 第 25 小节 modulation 是同主音大小调转换：Cmin 小三→Abmaj 大三，五声骨架 F-G-Ab-Bb-C 不变，",
        "# 只改 Eb→E♮ / Db→D♮ / Ab→A♮。pulse6 四种变体：a稳定/b色彩/c推进/d密集。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _n, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"duanxian.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, fn in BUILDS.items():
        text = fn()
        (OUT / n).write_text(text, encoding="utf-8")
        print(f"{n}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

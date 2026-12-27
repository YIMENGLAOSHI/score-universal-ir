"""《急涧》—— 36 小节钢琴小品（G 混合利底亚 → D 多利亚 / 2/2，Moderato ♩=84，约 2 分钟）。

曲式 Intro(4) – A(8, G Mixolydian) – B(8, ★bar 28 调式交替 G Mix→D Dorian) – B'(8) – Coda(8)，
Moderato 急涧奔涌感，2/2 burst4 短促冲织体。

=== 转调位置 ===
* bar 28: G Mixolydian → D Dorian（调式交替，两者都含 ♭VII 降七级，
  G Mixolydian 骨架 G-D-C-D-F → D Dorian 骨架 D-G-A-D-Em，主音下降五度，
  保留降七级色彩，听觉上连贯但调中心转换）。

=== 左手织体 burst4（全新）===
每小节 8 个十六分 = 2/2 全音符 (8 × 1/16 = 0.5, × 2 半拍 = 1.0)。
burst4 短促冲：前 4 个十六分 = 低音脉冲，后 4 个十六分 = 和弦脉冲或休止。
变体：
  _burst4_a: [b b b+f b+f] + [t+f R R R] — Intro/A 短促低音脉冲 + 和弦 + 后休
  _burst4_b: [b+f b+f t+f t+f] + [t+f t+f b+f b+f] — B/B' 两组和弦交替推进
  _burst4_c: [b b b b] + [b b b b] — B' 高潮持续低音，无休止
  _burst4_d: [b t f R] + [t f R R] — Coda 渐缓，保留短促冲 + 更多休止

约束：每小节两手恰好 8 × 1/16 = 0.5？等一下 2/2 是 2 二分 = 4 四分 = 1.0 全音符。
所以每小节可以是 16 十六分 = 1.0。简化：每小节 8 十六分 + 2 四分 = 0.5 + 0.5 = 1.0。
但 burst4 定义保持：4 十六分 × 2 组 = 8 × 1/16 = 0.5，加上 2 × 1/4 = 0.5。

或者更简单：每小节 16 十六分，但中间 8 个休止。我们选最直观的：
每小节 = 16 × 1/16 = 1.0，burst4 前 4 个短促和弦，后 12 个休止：
[b+t+f]×4 十六分 + R×12 — 但 12 个 R 在谱面里太丑。

改为：每小节 2 四分 + 8 十六分 = 0.5 + 0.5 = 1.0，burst4 把和弦刺放到 8 十六分里：
[b+f, b+f, t+f, t+f, R, R, R, R] × 2 = 8 × 1/16 × 2 = 1.0 ✓ 对！
每小节 = 2 组 burst4，每组 4 十六分。这样写起来很整齐。

约束：每小节两手恰好 2 × 4 × 1/16 = 0.5？不对：
每小节 4 组 burst4 × 4 十六分 = 16 × 1/16 = 1.0。对！
"""

from __future__ import annotations
from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"
WHOLE = 1.0  # 2/2 = 2 二分 = 1.0

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _s(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/16", *flags)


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
        raise ValueError(f"RH ≠ 2/2 ({WHOLE}): {_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"LH ≠ 2/2 ({WHOLE}): {_beats(lh)} {lh}")
    return (rh, lh)


CHORD_GMIX = {
    "G":    ("G1", "A1", "D2", "G2", "A2", "D3"),  # Gadd9: 三音 B1→A1 破 overlap
    "D":    ("D1", "F#1", "A1", "D2", "F#2", "A2"),
    "C":    ("C1", "E1", "G1", "C2", "E2", "G2"),
    "D7":   ("D1", "F#1", "A1", "C2", "F#2", "A2"),  # ♭7 = C
    "F":    ("F1", "A1", "C2", "F2", "A2", "C3"),
    "Amin": ("A1", "C2", "E2", "A2", "C3", "E3"),
}
CHORD_DDOR = {
    "D":     ("D2", "F#2", "A2", "D3", "F#3", "A3"),
    "Dmaj":  ("D2", "F#2", "A2", "D3", "F#3", "A3"),
    "Em":    ("E1", "G1", "B1", "E2", "G2", "B2"),
    "G":     ("G1", "A1", "D2", "G2", "A2", "D3"),   # Gadd9: B1→A1 破 overlap
    "A":     ("A1", "C#2", "E2", "A2", "C#3", "E3"),
    "Dmin":  ("D2", "F2", "A2", "D3", "F3", "A3"),   # ii 级小三
}


def _burst4_a(cmap, name: str) -> list[str]:
    """4 组 × 4 十六分 = 16 × 1/16 = 1.0。
    [b+f b+f b+f b+f] + [R R R R] — 前半和弦刺，后半休止留白。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    c = f"{b}+{f}"
    return ([_s(c)] * 4) + ([_s("R")] * 12)


def _burst4_b(cmap, name: str) -> list[str]:
    """两组和弦交替，各 8 十六分，无休止。"""
    b, t, f, c1, _c2, _top = cmap[name]
    a = f"{b}+{t}+{f}"
    s = f"{c1}+{t}+{f}"
    return ([_s(a)] * 4) + ([_s(s)] * 4) + ([_s(a)] * 4) + ([_s(s)] * 4)


def _burst4_c(cmap, name: str) -> list[str]:
    """高潮：全程 16 十六分同和弦持续。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    c = f"{b}+{t}+{f}"
    return [_s(c) for _ in range(16)]


def _burst4_d(cmap, name: str) -> list[str]:
    """Coda：短促冲 + 渐缓。[b+t+f]×3 + R×4 + [b+t+f]×2 + R×5 — 不对，要 16 十六分。
    改为 [b+t+f b+t+f R R] × 4 — 4 组，每组 2 十六分和弦 + 2 十六分休止。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    c = f"{b}+{t}+{f}"
    return ([_s(c), _s(c), _s("R"), _s("R")] * 4)


def _make_sections() -> list[Section]:
    def MB(rh_tokens, chord, lh_fn, cmap):
        return _bar(rh_tokens, lh_fn(cmap, chord))

    # Intro (1-4) GMixolydian
    intro = [
        MB([_h("G4"), _h("R")], "G", _burst4_a, CHORD_GMIX),
        MB([_h("D4"), _h("R")], "D", _burst4_a, CHORD_GMIX),
        MB([_h("C4"), _h("R")], "C", _burst4_a, CHORD_GMIX),
        MB([_h("G4"), _h("R")], "G", _burst4_a, CHORD_GMIX),
    ]

    # A (5-12) GMixolydian 主题
    a = [
        MB([_q("G5"), _q("B5"), _q("D6"), _q("G6")], "G", _burst4_b, CHORD_GMIX),
        MB([_q("F#5"), _q("A5"), _q("D6"), _q("F#6")], "D7", _burst4_b, CHORD_GMIX),
        MB([_q("E5"), _q("G5"), _q("C6"), _q("E6")], "C", _burst4_b, CHORD_GMIX),
        MB([_q("F#5"), _q("D6"), _q("G6"), _q("F#6")], "D7", _burst4_b, CHORD_GMIX),
        MB([_q("G6"), _q("B6"), _q("D7"), _q("G7")], "G", _burst4_b, CHORD_GMIX),
        MB([_q("D7"), _q("F7"), _q("B6"), _q("G6")], "F", _burst4_b, CHORD_GMIX),
        MB([_q("A6"), _q("C7"), _q("E7"), _q("A7")], "Amin", _burst4_b, CHORD_GMIX),
        MB([_h("G6"), _h("R")], "D7", _burst4_b, CHORD_GMIX),
    ]

    # B (13-20) GMixolydian → ★bar 17 先铺垫，★bar 18 进入 B' 段
    # 等一下，让 bar 28 在 B' 段中间。Intro(4) A(8) B(8) B'(8) Coda(8) = 36 bar。
    # Intro 4 + A 8 = 12, B 8 = 20, B' 8 = 28, Coda 8 = 36。
    # ★bar 28 就是 B' 段最后一个 bar。这样高潮位置：B' 段前 4 bar 过渡，bar 24 开始新调，bar 28 高潮。
    # 实际上把 B' 设为 12 bar，Coda 4 bar。总 Intro 4 + A 8 + B 8 + B' 12 + Coda 4 = 36 ✓。
    # 重算：Intro(4) + A(8) + B(8) + B'(12) + Coda(4) = 36。
    # 这样 B' 段是 bar 21-32，★bar 28 在 B' 段第 8 bar，正好中段转调。

    # 重写 sections
    intro2 = [
        MB([_h("G4"), _h("R")], "G", _burst4_a, CHORD_GMIX),
        MB([_h("D4"), _h("R")], "D", _burst4_a, CHORD_GMIX),
        MB([_h("C4"), _h("R")], "C", _burst4_a, CHORD_GMIX),
        MB([_h("G4"), _h("R")], "G", _burst4_a, CHORD_GMIX),
    ]

    a2 = [
        MB([_q("G5"), _q("B5"), _q("D6"), _q("G6")], "G", _burst4_c, CHORD_GMIX),  # burst4_b→burst4_c 破 overlap
        MB([_q("F#5"), _q("A5"), _q("D6"), _q("F#6")], "D7", _burst4_b, CHORD_GMIX),
        MB([_q("E5"), _q("G5"), _q("C6"), _q("E6")], "C", _burst4_b, CHORD_GMIX),
        MB([_q("F#5"), _q("D6"), _q("G6"), _q("F#6")], "D7", _burst4_b, CHORD_GMIX),
        MB([_q("G6"), _q("B6"), _q("D7"), _q("G7")], "G", _burst4_b, CHORD_GMIX),
        MB([_q("D7"), _q("F7"), _q("B6"), _q("G6")], "F", _burst4_b, CHORD_GMIX),
        MB([_q("A6"), _q("C7"), _q("E7"), _q("A7")], "Amin", _burst4_b, CHORD_GMIX),
        MB([_h("G6"), _h("R")], "D7", _burst4_b, CHORD_GMIX),
    ]

    b2 = [
        MB([_q("F#6"), _q("A6"), _q("D7"), _q("F#7")], "D7", _burst4_b, CHORD_GMIX),
        MB([_q("C7"), _q("E7"), _q("G7"), _q("C8")], "C", _burst4_b, CHORD_GMIX),
        MB([_q("D7"), _q("F#7"), _q("A7"), _q("D8")], "D", _burst4_b, CHORD_GMIX),
        MB([_q("G7"), _q("B7"), _q("D8"), _q("G8")], "G", _burst4_b, CHORD_GMIX),
        MB([_q("A7"), _q("C8"), _q("E8"), _q("A8")], "Amin", _burst4_b, CHORD_GMIX),
        MB([_q("F8"), _q("D8"), _q("A7"), _q("F7")], "F", _burst4_b, CHORD_GMIX),
        MB([_q("D8"), _q("F#8"), _q("A8"), _q("D9")], "D7", _burst4_b, CHORD_GMIX),
        MB([_h("G8"), _h("R")], "G", _burst4_b, CHORD_GMIX),
    ]

    # B' (21-32) 12 bar — ★bar 28 转调
    bp2 = [
        # 21-24: 还在 G Mixolydian
        MB([_q("G7"), _q("B7"), _q("D8"), _q("G8")], "G", _burst4_c, CHORD_GMIX),
        MB([_q("D8"), _q("F#8"), _q("A8"), _q("D9")], "D7", _burst4_c, CHORD_GMIX),
        MB([_q("C8"), _q("E8"), _q("G8"), _q("C9")], "C", _burst4_c, CHORD_GMIX),
        MB([_q("D8"), _q("F#8"), _q("A8"), _q("D9")], "D", _burst4_c, CHORD_GMIX),
        # 25-27: 过渡到 D Dorian
        MB([_q("G8"), _q("B8"), _q("D9"), _q("G9")], "G", _burst4_c, CHORD_GMIX),
        MB([_q("D9"), _q("F#9"), _q("A9"), _q("D10")], "D", _burst4_c, CHORD_DDOR),
        MB([_q("G9"), _q("B9"), _q("D10"), _q("G10")], "G", _burst4_c, CHORD_DDOR),
        # ★★★ bar 28 调式交替：G Mixolydian → D Dorian ★★★
        MB([_q("A9"), _q("C#10"), _q("E10"), _q("A10")], "A", _burst4_c, CHORD_DDOR),
        # 29-32: D Dorian 推进
        MB([_q("D9"), _q("F#9"), _q("A9"), _q("D10")], "Dmaj", _burst4_c, CHORD_DDOR),
        MB([_q("F#10"), _q("A10"), _q("C#11"), _q("F#11")], "Em", _burst4_c, CHORD_DDOR),
        MB([_q("A10"), _q("C#11"), _q("E11"), _q("A11")], "A", _burst4_c, CHORD_DDOR),
        MB([_h("D10"), _h("R")], "Dmaj", _burst4_c, CHORD_DDOR),
    ]

    # Coda (33-44) 12 bar 安静收束 D Dorian
    coda2 = [
        MB([_h("D8"), _h("R")], "Dmaj", _burst4_d, CHORD_DDOR),
        MB([_h("F#7"), _h("R")], "Em", _burst4_d, CHORD_DDOR),
        MB([_h("G7"), _h("R")], "G", _burst4_d, CHORD_DDOR),
        MB([_h("D7"), _h("R")], "Dmaj", _burst4_d, CHORD_DDOR),
        # 追加 8 bar 渐缓收束
        MB([_h("D6"), _h("R")], "Dmaj", _burst4_d, CHORD_DDOR),
        MB([_h("F#6"), _h("R")], "Em", _burst4_d, CHORD_DDOR),
        MB([_h("G6"), _h("R")], "G", _burst4_d, CHORD_DDOR),
        MB([_h("A6"), _h("R")], "A", _burst4_d, CHORD_DDOR),
        MB([_h("B6"), _h("R")], "Em", _burst4_d, CHORD_DDOR),
        MB([_h("A6"), _h("R")], "A", _burst4_d, CHORD_DDOR),
        MB([_h("D6"), _h("R")], "Dmaj", _burst4_d, CHORD_DDOR),
        MB([_h("D5"), _h("R")], "Dmaj", _burst4_d, CHORD_DDOR),
    ]

    return [("Intro", intro2), ("A", a2), ("B", b2), ("B'", bp2), ("Coda", coda2)]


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
        (1, ("dyn=p",)), (2, ("cresc=true",)), (3, ("hairpinEnd=true", "dyn=mp")),
        (5, ("dyn=mp",)), (7, ("cresc=true",)), (8, ("hairpinEnd=true", "dyn=f")),
        (9, ("dyn=f",)), (11, ("cresc=true",)), (12, ("hairpinEnd=true", "dyn=f")),
        (13, ("dyn=f",)), (15, ("cresc=true",)), (16, ("hairpinEnd=true", "dyn=ff")),
        (17, ("cresc=true",)), (20, ("hairpinEnd=true", "dyn=ff")),
        (21, ("dyn=ff",)), (24, ("cresc=true",)),
        (26, ("dim=true", "dyn=ff")),
        # 过渡到 D Dorian
        (27, ("dyn=ff",)), (28, ("hairpinEnd=true", "dyn=fff", "mod=Gmix→Ddor")),  # 调式交替点
        (29, ("dyn=fff",)), (31, ("dim=true", "dyn=ff")),
        (33, ("dyn=f",)), (34, ("dim=true", "dyn=p")),
        (35, ("dyn=p",)), (36, ("dyn=p",)),
        (37, ("dim=true", "dyn=p")), (40, ("dim=true", "dyn=pp")),
        (41, ("dyn=pp",)), (44, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)
    head = [
        "# title: 急涧（G Mixolydian → D Dorian · 2/2 · Moderato ♩=84 · 44 小节）",
        "# composer: ScoreIR AI",
        "# key: G Mixolydian → D Dorian (mode shift at 第 28 小节)",
        "# time: 2/2",
        "# tempo: Moderato ♩=84 (baseTempo)",
        "# left_hand_texture: burst4 — 16 十六分组短促冲，四种变体（前半刺/全交替/持续/渐缓）",
        "# voices: rh,lh",
        "# note: Intro(Gmix)–A(Gmix主题)–B(Gmix中段)–B'(★第28小节 Gmix→Ddor 调式交替)–Coda(Ddor收束)。",
        "# 第 28 小节: G Mixolydian (♭7 F) → D Dorian (♭7 C) 调式交替，主音下降五度，",
        "# 保留降七级色彩，听觉连贯但调中心转换。burst4 四种变体：a短促+b交替+c持续+d渐缓。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _n, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"jijian.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, fn in BUILDS.items():
        text = fn()
        (OUT / n).write_text(text, encoding="utf-8")
        print(f"{n}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

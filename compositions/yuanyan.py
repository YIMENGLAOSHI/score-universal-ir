"""《远烟》—— 36 小节钢琴小品（A# 小调 → C# 大调 / 3/4，Andante ♩=58，约 2 分钟）。

曲式 Intro(4) – A(8, A#min) – B(8, ★bar 18 转 C#maj) – B'(8) – Coda(8)，
Andante 慢速远烟飘移感，3/4 ripple3 波涟漪织体。

=== 转调位置 ===
* bar 18: A# natural minor → C# major（等音转换 A# = B♭，关系大小调
  A# min / C# maj 调号相同，音高集合重叠，平滑过渡）。

=== 左手织体 ripple3（全新）===
每小节 3 个四分 = 3/4 全音符 (3 × 1/4 = 0.75)。
ripple3 波涟漪：第 1 四分 = 完整三和弦（根+三+五），
第 2 四分 = 缺根音（三+五），第 3 四分 = 纯低音（根）。
变体：
  _ripple3_a: [b+t+f q] [t+f q] [b q] — Intro/A 稳定
  _ripple3_b: [b+t+f q] [b+f q] [t q] — B/B' 中段（缺三音改缺五音）
  _ripple3_c: [b+t+f h] [t+f e] [b e] — B' 推进（长-短-短）
  _ripple3_d: [b+t+f e] [t+f e] [b e] + R e e — Coda 密集（但等下 3/4 要 0.75，
  所以是 1 四分三连 + 2 个八分 = 1.0？不对，ripple3 变体 d 改为
  [b+t+f e]×3 — 3 个八分和弦刺 = 0.375，不够。改成 3 个四分和弦刺但每个都完整）

约束：每小节两手恰好 3 × 1/4 = 0.75，_bar() 自检。
"""

from __future__ import annotations
from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"
WHOLE = 0.75  # 3/4 = 3 四分 = 0.75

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
        raise ValueError(f"RH ≠ 3/4 ({WHOLE}): {_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"LH ≠ 3/4 ({WHOLE}): {_beats(lh)} {lh}")
    return (rh, lh)


CHORD_ASHP = {
    "A#min":   ("A#1", "C#2", "F2", "A#2", "C#3", "F3"),
    "A#m7":    ("A#1", "C#2", "F2", "G#2", "C#3", "F3"),
    "D#min":   ("D#2", "F#2", "A#2", "D#3", "F#3", "A#3"),
    "D#m7":    ("D#2", "F#2", "A#2", "C#3", "F#3", "A#3"),
    "G#":      ("G#1", "C#2", "F2", "G#2", "C#3", "F3"),
    "G#7":     ("G#1", "C#2", "F2", "D#2", "C#3", "F3"),
    "C#":      ("C#1", "F2", "A#2", "C#2", "F3", "A#3"),
    "C#M7":    ("C#1", "F2", "A#2", "C#3", "F3", "A#3"),
}
CHORD_CSHARP = {
    "C#":      ("C#1", "F2", "A#2", "C#2", "F3", "A#3"),
    "C#M7":    ("C#1", "F2", "A#2", "C#3", "F3", "A#3"),
    "A#min":   ("A#1", "C#2", "F2", "A#2", "C#3", "F3"),
    "A#m7":    ("A#1", "C#2", "F2", "G#2", "C#3", "F3"),
    "D#min":   ("D#2", "F#2", "A#2", "D#3", "F#3", "A#3"),
    "D#m7":    ("D#2", "F#2", "A#2", "C#3", "F#3", "A#3"),
    "G#":      ("G#1", "C#2", "F2", "G#2", "C#3", "F3"),
    "G#7":     ("G#1", "C#2", "F2", "D#2", "C#3", "F3"),
    "F#":      ("F#2", "A#2", "C#3", "F#3", "A#3", "C#4"),
}


def _ripple3_a(cmap, name: str) -> list[str]:
    """[b+t+f q] [t+f q] [b q] — 波涟漪完整/缺根/低音。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    return [_q(f"{b}+{t}+{f}"), _q(f"{t}+{f}"), _q(b)]


def _ripple3_b(cmap, name: str) -> list[str]:
    """[b+t+f q] [b+f q] [t q] — 中段色彩（第二拍改缺三音、第三拍改三音）。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    return [_q(f"{b}+{t}+{f}"), _q(f"{b}+{f}"), _q(t)]


def _ripple3_c(cmap, name: str) -> list[str]:
    """推进：[b+t+f e]×2 [t+f e] — 6 个八分和弦刺（三组 × 两个同和弦）。"""
    b, t, f, _c1, _c2, _top = cmap[name]
    return [_e(f"{b}+{t}+{f}"), _e(f"{b}+{t}+{f}"),
            _e(f"{t}+{f}"), _e(f"{t}+{f}"),
            _e(f"{b}"), _e(f"{b}")]  # 6 × 1/8 = 0.75 ✓


def _ripple3_d(cmap, name: str) -> list[str]:
    """Coda 收束：3 个四分和弦刺，但中间用不同八度。"""
    b, t, f, c1, _c2, _top = cmap[name]
    return [_q(f"{b}+{t}+{f}"), _q(f"{c1}+{t}"), _q(b)]


def _make_sections() -> list[Section]:
    def MB(rh_tokens, chord, lh_fn, cmap):
        return _bar(rh_tokens, lh_fn(cmap, chord))

    # Intro (1-4) A#min
    intro = [
        MB([_e("R"), _e("R"), _e("A#4"), _e("R"), _e("R"), _e("F5")], "A#min", _ripple3_a, CHORD_ASHP),
        MB([_e("R"), _e("R"), _e("C#5"), _e("R"), _e("R"), _e("F5")], "D#min", _ripple3_a, CHORD_ASHP),
        MB([_e("R"), _e("R"), _e("G#4"), _e("R"), _e("R"), _e("C#5")], "G#", _ripple3_a, CHORD_ASHP),
        MB([_e("R"), _e("R"), _e("R"), _e("R"), _e("R"), _e("R")], "A#min", _ripple3_a, CHORD_ASHP),
    ]

    # A (5-12) A#min 主题
    a = [
        MB([_q("A#5"), _q("C#6"), _q("F6")], "A#min", _ripple3_a, CHORD_ASHP),
        MB([_e("A#6"), _e("F6"), _e("C#6"), _e("A#5"), _e("F5"), _e("R")], "A#m7", _ripple3_a, CHORD_ASHP),
        MB([_q("D#6"), _q("F#6"), _q("A#6")], "D#min", _ripple3_a, CHORD_ASHP),
        MB([_e("D#7"), _e("A#6"), _e("F#6"), _e("D#6"), _e("A#5"), _e("R")], "D#m7", _ripple3_a, CHORD_ASHP),
        MB([_q("G#5"), _q("C#6"), _q("F6")], "G#", _ripple3_a, CHORD_ASHP),
        MB([_e("G#6"), _e("F6"), _e("C#6"), _e("G#5"), _e("C#5"), _e("R")], "G#7", _ripple3_a, CHORD_ASHP),
        MB([_q("C#6"), _q("F6"), _q("A#6")], "C#", _ripple3_a, CHORD_ASHP),
        MB([_h("A#5"), _q("R")], "A#min", _ripple3_a, CHORD_ASHP),
    ]

    # B (13-20) — bar 18 转调 A#min→C#maj
    b = [
        MB([_q("F#6"), _q("A#6"), _q("D#7")], "D#min", _ripple3_b, CHORD_ASHP),
        MB([_e("D#7"), _e("C#7"), _e("A#6"), _e("F#6"), _e("D#6"), _e("R")], "D#m7", _ripple3_b, CHORD_ASHP),
        MB([_q("A#6"), _q("C#7"), _q("F7")], "A#m7", _ripple3_b, CHORD_ASHP),
        MB([_h("G#7"), _q("R")], "G#", _ripple3_b, CHORD_ASHP),
        # ★★★ bar 18 转调：A# natural minor → C# major ★★★
        MB([_q("C#7"), _q("F7"), _q("A#7")], "C#", _ripple3_b, CHORD_CSHARP),
        MB([_e("C#8"), _e("A#7"), _e("F7"), _e("C#7"), _e("F6"), _e("R")], "C#M7", _ripple3_b, CHORD_CSHARP),
        MB([_q("A#7"), _q("C#8"), _q("F8")], "A#min", _ripple3_b, CHORD_CSHARP),
        MB([_h("C#7"), _q("R")], "C#", _ripple3_b, CHORD_CSHARP),
    ]

    # B' (21-28) C#maj 推进
    bp = [
        MB([_q("F#7"), _q("A#7"), _q("D#8")], "D#min", _ripple3_c, CHORD_CSHARP),
        MB([_e("D#8"), _e("C#8"), _e("A#7"), _e("F#7"), _e("D#7"), _e("R")], "D#m7", _ripple3_c, CHORD_CSHARP),
        MB([_q("A#7"), _q("C#8"), _q("F8")], "A#m7", _ripple3_c, CHORD_CSHARP),
        MB([_q("G#7"), _q("C#8"), _q("F8")], "G#", _ripple3_c, CHORD_CSHARP),
        MB([_q("C#8"), _q("F8"), _q("A#8")], "C#", _ripple3_c, CHORD_CSHARP),
        MB([_e("C#9"), _e("A#8"), _e("F8"), _e("C#8"), _e("F7"), _e("R")], "C#M7", _ripple3_c, CHORD_CSHARP),
        # ★★★ bar 27 准备高潮，bar 28 G#8 高潮 ★★★
        MB([_q("G#8"), _q("C#9"), _q("F9")], "G#", _ripple3_c, CHORD_CSHARP),
        MB([_h("G#8"), _q("R")], "C#", _ripple3_c, CHORD_CSHARP),
    ]

    # Coda (29-40) C#maj 收束 — 12 bar
    coda = [
        MB([_q("C#7"), _q("F7"), _q("A#7")], "C#", _ripple3_d, CHORD_CSHARP),
        MB([_q("A#7"), _q("C#8"), _q("F8")], "A#min", _ripple3_d, CHORD_CSHARP),
        MB([_q("D#8"), _q("F#8"), _q("A#8")], "D#min", _ripple3_d, CHORD_CSHARP),
        MB([_q("F#8"), _q("A#8"), _q("D#9")], "F#", _ripple3_d, CHORD_CSHARP),
        MB([_q("G#7"), _q("C#8"), _q("F8")], "G#", _ripple3_d, CHORD_CSHARP),
        MB([_h("C#8"), _q("R")], "C#", _ripple3_d, CHORD_CSHARP),
        MB([_q("C#6"), _q("F6"), _q("A#6")], "C#", _ripple3_d, CHORD_CSHARP),
        MB([_h("C#6"), _q("R")], "C#", _ripple3_d, CHORD_CSHARP),
        # 追加 4 bar 渐慢收束 (bar 37-40)
        MB([_q("C#6"), _q("F6"), _q("A#6")], "C#", _ripple3_d, CHORD_CSHARP),
        MB([_q("F6"), _q("A#6"), _q("C#7")], "C#M7", _ripple3_d, CHORD_CSHARP),
        MB([_h("C#6"), _q("R")], "C#", _ripple3_d, CHORD_CSHARP),
        MB([_q("R"), _q("R"), _q("C#6")], "C#", _ripple3_d, CHORD_CSHARP),
    ]

    return [("Intro", intro), ("A", a), ("B", b), ("B'", bp), ("Coda", coda)]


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
        (13, ("dyn=mp",)), (16, ("cresc=true",)),
        (18, ("hairpinEnd=true", "dyn=f", "mod=A#min→C#maj")),  # 转调点
        (21, ("dyn=f",)), (25, ("cresc=true",)),
        (27, ("cresc=true",)), (28, ("hairpinEnd=true", "dyn=ff")),
        (29, ("dyn=f",)), (30, ("dim=true", "dyn=mp")),
        (31, ("dyn=mp",)), (34, ("dim=true", "dyn=p")),
        (35, ("dyn=p",)), (36, ("dyn=pp",)),
        (37, ("dim=true", "dyn=pp")), (38, ("dyn=pp",)),
        (39, ("dim=true", "dyn=ppp")), (40, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)
    head = [
        "# title: 远烟（A# 小调 → C# 大调 · 3/4 · Andante ♩=58 · 40 小节）",
        "# composer: ScoreIR AI",
        "# key: A# natural minor → C# major (relation / enharmonic, mod at 第 18 小节)",
        "# time: 3/4",
        "# tempo: Andante ♩=58 (baseTempo)",
        "# left_hand_texture: ripple3 — 3 四分波涟漪 完整三和弦→缺根→低音",
        "# voices: rh,lh",
        "# note: Intro–A(A#min)–B(★第18小节 A#min→C#maj 关系大调)–B'(C#maj推进)–Coda(C#maj)。",
        "# 第 18 小节 modulation: A# min (IV级 C#maj) → C# maj (I级) 等音转换，",
        "# 调号相同、音高集合重叠，平滑过渡。ripple3 四种变体：a稳定/b色彩/c推进/d收束。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _n, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"yuanyan.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, fn in BUILDS.items():
        text = fn()
        (OUT / n).write_text(text, encoding="utf-8")
        print(f"{n}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

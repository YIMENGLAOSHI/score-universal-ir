"""《熹微》—— 44 小节钢琴小品（E 大调 / 4/4，演奏约 2.5 分钟）。

曲式 **Intro(4) – A(8) – B(8) – C(12, 发展+高潮) – A′(8) – Coda(4)**，
单乐章叙事曲式，起承转合清晰。

核心区别于"分解和弦套子"：右手是**独立歌唱性旋律线**——有长线条、有休止符呼吸、
不是从织体里挖出来的；左手分解和弦是**纯伴奏层**，密度低、力度轻。

与《长明》《锦瑟》的呼应：同样是"织体为背景 + 独立旋律"的结构，但织体密度
更低（左手每拍 2 个八分），给旋律更多呼吸空间。

材料：
* M1「晨光」：**E–G♯–B–E** 四音上行（Intro 引入、全曲贯穿）；
* M2「舒展」：**B–E–F♯** 五声上行（A 段旋律头）；
* M3「收束」：**E–D♯–C♯–B** 级进下行（句尾终止型）。

高潮（第 24 小节）：**E6 只出现一次**。

约束：
* 每小节两手各自恰好 1 个全音符（= 4 个四分 = 8 个八分），`_bar` 自检；
* 踏板每 2 小节换一次，段末抬起；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里。
"""

from __future__ import annotations

from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 1.0   # 每小节 = 1 全音符 = 4 四分 = 8 八分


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
        raise ValueError(f"右手时值 ≠ 4/4：{_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 4/4：{_beats(lh)}  {lh}")
    return (rh, lh)


def _m(line: str) -> list[str]:
    return [s.strip() for s in line.split(";") if s.strip()]


# ---------------------------------------------------------------- 和声

CHORD: dict[str, tuple[str, ...]] = {
    # (bass, third, fifth, color1, color2, top)
    "E":       ("E2", "G#2", "B2", "E3", "G#3", "B3"),
    "Emaj7":   ("E2", "G#2", "B2", "E3", "G#3", "D#4"),
    "Esus4":   ("E2", "A2", "B2", "E3", "A3", "B3"),
    "A":       ("A2", "C#3", "E3", "A3", "C#4", "E4"),
    "B":       ("B2", "D#3", "F#3", "B3", "D#4", "F#4"),
    "B7":      ("B2", "D#3", "F#3", "A3", "D#4", "F#4"),
    "C#m":     ("C#3", "E3", "G#3", "C#4", "E4", "G#4"),
    "C#m7":    ("C#3", "E3", "G#3", "B3", "E4", "G#4"),
    "D":       ("D2", "F#2", "A2", "D3", "F#3", "A3"),
    "F#7":     ("F#2", "A2", "C#3", "E3", "A3", "C#4"),
    "F#m":     ("F#2", "A2", "C#3", "F#3", "A3", "C#4"),
    "G#":      ("G#2", "C#3", "D#3", "G#3", "C#4", "D#4"),
    "G#maj7":  ("G#2", "C#3", "D#3", "F#3", "C#4", "D#4"),
    "C#":      ("C#3", "F#3", "G#3", "C#4", "F#4", "G#4"),
    "Bm":      ("B2", "D3", "F#3", "B3", "D4", "F#4"),
}


# ---------------------------------------------------------------- 左手织体（纯伴奏，每拍 2 八分 = 8 八分/小节）

def _light_arp(name: str) -> list[str]:
    """Intro + A 段用：最轻的分解。"""
    b, t, f, _c1, _c2, _top = CHORD[name]
    seq = [b, f, b, f, t, f, t, f]
    return [_e(p) for p in seq]


def _arp8(name: str) -> list[str]:
    """B 段 + A′ 段用：稍宽的分解，音域更大。"""
    b, t, f, c1, c2, top = CHORD[name]
    seq = [b, f, t, f, c1, c2, top, c2]
    return [_e(p) for p in seq]


def _oct8(name: str) -> list[str]:
    """高潮 C2/C3 段：八分八度和弦加厚织体。"""
    b, t, f, c1, c2, top = CHORD[name]
    return [
        _e(f"{b}+{t}"), _e(f"{f}+{c1}"),
        _e(f"{t}+{c1}"), _e(f"{f}+{c2}"),
        _e(f"{b}+{t}"), _e(f"{f}+{c1}"),
        _e(f"{c2}+{top}"), _e(f"{c2}+{top}"),
    ]


def _close4(name: str) -> list[str]:
    """Coda：两个二分分解和弦收束。"""
    b, t, f, _c1, _c2, _top = CHORD[name]
    return [_h(f"{b}+{f}"), _h(f"{t}+{b}")]


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    """构造全部段落，返回 [(name, bars), ...]，每小节左右手各自时值=1.0。"""

    # 每小节的右手 + chord
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _light_arp
    lh_a = _light_arp
    lh_b = _arp8
    lh_c1 = _light_arp
    lh_c2 = _oct8
    lh_c3 = _oct8
    lh_ap = _arp8
    lh_coda = _close4

    # ============ Intro (1–4) ============
    # 每小节右手时值 = 1.0
    # m1: 四分 E + 二分 G# + 四分休 = 0.25+0.5+0.25 = 1.0
    intro = [
        MB([_q("E4"), _h("G#4"), _q("R")], "E", lh_intro),
        # m2: 8 个八分 = 1.0
        MB([_e("E4"), _e("G#4"), _e("B4"), _e("E5"),
            _e("G#4"), _e("B4"), _e("E5"), _e("G#5")], "E", lh_intro),
        # m3: 两个二分 = 1.0
        MB([_h("E5"), _h("B4")], "Emaj7", lh_intro),
        # m4: 二分休 + 四分 B + 八分 A + 八分 G# = 0.5+0.25+0.125+0.125 = 1.0
        MB([_h("R"), _q("B4"), _e("A4"), _e("G#4")], "A", lh_intro),
    ]

    # ============ A 段 (5–12) ============
    a = [
        # m5: 两个二分 = 1.0
        MB([_h("B4"), _h("E5")], "E", lh_a),
        # m6: 二分 F# + 四分 G# + 八分 E + 八分 R = 0.5+0.25+0.125+0.125 = 1.0
        MB([_h("F#5"), _q("G#5"), _e("E5"), _e("R")], "Esus4", lh_a),
        # m7: 8 个八分 = 1.0
        MB([_e("D#5"), _e("E5"), _e("G#5"), _e("B5"),
            _e("A5"), _e("G#5"), _e("E5"), _e("D#5")], "C#m7", lh_a),
        # m8: 两个二分 = 1.0
        MB([_h("E5"), _h("B4")], "A", lh_a),
        # m9: 两个二分（移高八度）
        MB([_h("B5"), _h("E6")], "E", lh_a),
        # m10: 二分 F# + 四分 G# + 八分 G# + 八分 R = 1.0
        MB([_h("F#6"), _q("G#6"), _e("G#5"), _e("R")], "Emaj7", lh_a),
        # m11: M3 收束型（级进下行）8 个八分
        MB([_e("F#5"), _e("E5"), _e("D#5"), _e("C#5"),
            _e("B4"), _e("G#4"), _e("F#4"), _e("E4")], "B7", lh_a),
        # m12: 二分 E + 二分休
        MB([_h("E5"), _h("R")], "E", lh_a),
    ]

    # ============ B 段 (13–20) ============
    b = [
        MB([_h("C#5"), _h("G#5")], "G#", lh_b),
        MB([_e("C#6"), _e("B5"), _e("A5"), _e("G#5"),
            _e("F#5"), _e("E5"), _e("D#5"), _e("C#5")], "G#maj7", lh_b),
        MB([_h("G#5"), _h("F#5")], "C#m7", lh_b),
        MB([_h("G#5"), _h("G#4")], "C#", lh_b),
        MB([_h("D#5"), _h("G#5")], "G#", lh_b),
        MB([_e("G#6"), _e("F#6"), _e("E6"), _e("D#6"),
            _e("C#6"), _e("B5"), _e("A5"), _e("G#5")], "D", lh_b),
        MB([_h("C#6"), _h("A5")], "G#maj7", lh_b),
        MB([_h("G#5"), _h("R")], "G#", lh_b),
    ]

    # ============ C 段 (21–32) ============

    # C1 发展 (21–24)
    c1 = [
        # m21: M1 完整（四音 × 2）
        MB([_e("E5"), _e("G#5"), _e("B5"), _e("E6"),
            _e("D#6"), _e("B5"), _e("G#5"), _e("E5")], "E", lh_c1),
        MB([_e("C#6"), _e("B5"), _e("A5"), _e("G#5"),
            _e("F#5"), _e("E5"), _e("D#5"), _e("C#5")], "F#7", lh_c1),
        MB([_h("G#5"), _h("E5")], "Bm", lh_c1),
        # m24: ★高潮★ E6 二分 + 四分 R + 四分 B5
        MB([_h("E6"), _q("R"), _q("B5")], "E", lh_c1),
    ]

    # C2 加厚 (25–28)
    c2 = [
        MB([_h("E6"), _h("C#6")], "C#m", lh_c2),
        MB([_h("B5"), _h("A5")], "B7", lh_c2),
        MB([_h("G#5"), _h("F#5")], "F#m", lh_c2),
        MB([_h("E5"), _h("D#5")], "B7", lh_c2),
    ]

    # C3 收束回落 (29–32)
    c3 = [
        MB([_h("E5"), _h("G#5")], "E", lh_c3),
        MB([_e("B5"), _e("E6"), _e("G#6"), _e("E6"),
            _e("D#6"), _e("B5"), _e("G#5"), _e("E5")], "Emaj7", lh_c3),
        MB([_e("D#6"), _e("C#6"), _e("B5"), _e("A5"),
            _e("G#5"), _e("F#5"), _e("E5"), _e("D#5")], "A", lh_c3),
        MB([_h("G#5"), _h("E5")], "E", lh_c3),
    ]

    # ============ A′ 段 (33–40) 再现 ============
    ap = [
        # 同 A 段，但左手稍密
        MB([_h("B4"), _h("E5")], "E", lh_ap),
        MB([_h("F#5"), _q("G#5"), _e("E5"), _e("R")], "Esus4", lh_ap),
        MB([_e("D#5"), _e("E5"), _e("G#5"), _e("B5"),
            _e("A5"), _e("G#5"), _e("E5"), _e("D#5")], "C#m7", lh_ap),
        MB([_h("E5"), _h("B4")], "A", lh_ap),
        MB([_h("B5"), _h("E6")], "E", lh_ap),
        MB([_h("F#6"), _q("G#6"), _e("G#5"), _e("R")], "Emaj7", lh_ap),
        MB([_e("F#5"), _e("E5"), _e("D#5"), _e("C#5"),
            _e("B4"), _e("G#4"), _e("F#4"), _e("E4")], "B7", lh_ap),
        MB([_h("E5"), _h("R")], "E", lh_ap),
    ]

    # ============ Coda (41–44) ============
    coda = [
        MB([_h("E4"), _h("G#4")], "E", lh_coda),
        MB([_e("B4"), _e("E5"), _e("G#5"), _e("B5"),
            _e("A5"), _e("G#5"), _e("E5"), _e("B4")], "Emaj7", lh_coda),
        MB([_h("E5"), _h("B4")], "E", lh_coda),
        MB([_h("G#4"), _h("E4")], "E", lh_coda),
    ]

    return [
        ("Intro", intro),
        ("A", a),
        ("B", b),
        ("C1", c1),
        ("C2", c2),
        ("C3", c3),
        ("A'", ap),
        ("Coda", coda),
    ]


SECTIONS: list[Section] = _make_sections()


# ---------------------------------------------------------------- 踏板 + 力度

def _attach_pedal(sections: list[Section], step: int) -> list[Section]:
    flat: list[Measure] = [bar for _name, bars in sections for bar in bars]
    starts, k = [], 0
    for _name, bars in sections:
        starts.append((k, len(bars)))
        k += len(bars)
    for s, n in starts:
        last = s + n - 1
        for idx in [s] + list(range(s + step, last, step)):
            rh, lh = flat[idx]
            action = "down" if idx == s else "change"
            flat[idx] = ([f"{rh[0]} ped={action}", *rh[1:]], lh)
        rh, lh = flat[last]
        flat[last] = ([*rh[:-1], f"{rh[-1]} ped=up"], lh)
    out, k = [], 0
    for name, bars in sections:
        out.append((name, flat[k:k + len(bars)]))
        k += len(bars)
    return out


def _mark(sections: list[Section], bar_no: int, *flags: str) -> None:
    k = 0
    for _name, bars in sections:
        if k < bar_no <= k + len(bars):
            rh, lh = bars[bar_no - k - 1]
            bars[bar_no - k - 1] = ([f"{rh[0]} {' '.join(flags)}", *rh[1:]], lh)
            return
        k += len(bars)
    raise IndexError(bar_no)


def build() -> str:
    sections = _attach_pedal(SECTIONS, step=2)

    for bar, flags in [
        # Intro：极弱引入
        (1, ("dyn=pp",)), (2, ("dyn=pp",)),
        (3, ("dyn=p",)),  (4, ("dyn=p",)),
        # A 段
        (5, ("dyn=mp",)),
        (7, ("cresc=true",)),
        (9, ("hairpinEnd=true", "dyn=mf")),
        (11, ("dyn=mp",)), (12, ("dyn=p",)),
        # B 段
        (13, ("dyn=mf",)),
        (15, ("cresc=true",)),
        (18, ("hairpinEnd=true", "dyn=f")),
        (19, ("dim=true",)),
        (20, ("hairpinEnd=true", "dyn=mp")),
        # C 段：推高潮
        (21, ("dyn=mf",)),
        (22, ("cresc=true",)),
        (23, ("cresc=true",)),
        (24, ("hairpinEnd=true", "dyn=ff")),   # ★高潮！
        (25, ("dyn=ff",)),
        (26, ("dim=true",)),
        (27, ("dyn=f",)),
        (28, ("dim=true",)),
        (29, ("hairpinEnd=true", "dyn=mp")),
        (30, ("dyn=mf",)),
        (31, ("dim=true",)),
        (32, ("hairpinEnd=true", "dyn=p")),
        # A′ 再现
        (33, ("dyn=mf",)),
        (36, ("cresc=true",)),
        (37, ("hairpinEnd=true", "dyn=f")),
        (40, ("dyn=p",)),
        # Coda 收束
        (41, ("dyn=p",)), (42, ("dyn=pp",)),
        (43, ("dyn=pp",)), (44, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 熹微（E 大调 · {total} 小节叙事曲）",
        "# composer: ScoreIR AI",
        "# key: E Major",
        "# time: 4/4",
        "# tempo: Andante  ♩=72（演奏用 tempo map 见 corpus/performance/xiwei-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro（M1 晨光动机引入）–A（E 宫五声主题陈述）–"
        "B（G♯ 大调色彩段）–C（发展 + 高潮 E6 只在第 24 小节一次）–"
        "A′（再现加厚）–Coda（回环收束），演奏约 2.5 分钟。"
        "右手独立歌唱性旋律，左手轻量分解和弦伴奏；"
        "有休止符制造乐句呼吸，避免全量化织体。"
        "速度/力度/踏板之外的演奏层（rubato、微时差、分声部力度）不写进谱面。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"xiwei.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

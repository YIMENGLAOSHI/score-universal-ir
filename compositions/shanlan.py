"""《山岚》—— 40 小节钢琴小品（E 混合利底亚 / 5/8，演奏约 2 分 10 秒）。

曲式 Intro(4) – A(8) – B(8) – B'(8) – Coda(12)，
山岚飘移的 5/8 非对称复合拍（2+3 分组），左手 stagger5 低音-和弦非对称点刺。

与前三首的核心区别：
* 5/8 非对称复合拍（2+3 分组，WHOLE = 5/8 = 0.625）；
* 左手 stagger5 — 每小节 5 个八分，2+3 非对称分组：
  前 2 拍 = 低音+五音点刺，后 3 拍 = 低音+三音+五音交错；
* 右手 E 混合利底亚（E F# G# A B C# D E — V 级 D 大三和弦飘移感），
  E 五声（E G# B D F# — 其实是 E 混合利底亚带升 V 级）；
* B5 高潮只在 B' 段第 28 小节出现一次。

约束：
* 每小节两手各自恰好 5/8 全音符时值（5 个八分 = 0.625），`_bar` 自检；
* 踏板每 2 小节换一次，段末抬起；
* 演奏层不写在谱面。
"""

from __future__ import annotations

from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

# 5/8 拍：每小节 = 5 八分 = 2.5 四分 = 0.625 全音符
WHOLE = 0.625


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
        raise ValueError(f"右手时值 ≠ 5/8 ({WHOLE}): {_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 5/8 ({WHOLE}): {_beats(lh)}  {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声（E 混合利底亚 — V 级 D 大三）

CHORD: dict[str, tuple[str, ...]] = {
    "E":      ("E2", "G#2", "B2", "E3", "G#3", "B3"),
    "E7":     ("E2", "G#2", "B2", "D3", "G#3", "B3"),
    "D":      ("D2", "F#2", "A2", "D3", "F#3", "A3"),  # V 级大三（混合利底亚特征）
    "D7":     ("D2", "F#2", "A2", "C3", "F#3", "A3"),
    "C#m":    ("C#1", "E1", "G#1", "C#2", "E2", "G#2"),
    "C#m7":   ("C#1", "E1", "G#1", "B1", "E2", "G#2"),
    "A":      ("A1", "C#2", "E2", "A2", "C#3", "E3"),
    "A7":     ("A1", "C#2", "E2", "G2", "C#3", "E3"),
    "F#m":    ("F#1", "A1", "C#2", "F#2", "A2", "C#3"),
    "F#m7":   ("F#1", "A1", "C#2", "E2", "A2", "C#3"),
}


# ---------------------------------------------------------------- 左手织体（stagger5 — 2+3 非对称点刺）

def _stagger5_a(name: str) -> list[str]:
    """Intro + A 段：2+3 分组，低音-五-低音-三-五。
    [b, f,  b, t, f] — 5 × 1/8 = 0.625 ✓
    前 2 拍低音+五，后 3 拍 bass-triplet bass-three-five 交替。
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    seq = [b, f, b, t, f]
    return [_e(p) for p in seq]


def _stagger5_b(name: str) -> list[str]:
    """B 段：和弦双音点刺，2+3 分组。
    [b+f, b+f,  b+t, f+t, b+f] — 5 个八分 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    seq = [f"{b}+{f}", f"{b}+{f}", b, f"{t}+{f}", f"{b}+{f}"]
    return [_e(p) for p in seq]


def _stagger5_c(name: str) -> list[str]:
    """B' 段（推进）：八度低音，2+3 分组。
    [b+b8, b+b8,  b, f, t] — 5 个八分 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    b8 = b[:-1] + str(int(b[-1]) + 1)
    seq = [f"{b}+{b8}", f"{b}+{b8}", b, f, t]
    return [_e(p) for p in seq]


def _close5(name: str) -> list[str]:
    """Coda：半音符 + 四分和弦 = 0.5 + 0.25 = 0.75，超过 0.625 了。
    改：四分和弦 + 半音符 = 0.25 + 0.5 = 0.75，还是超。
    5/8 = 0.625 = 5 × 1/8。用 2 个四分 + 1 个八分 = 0.5 + 0.125 = 0.625 ✓
    或 1 个二分 + 1 个十六分三连 ≈ 0.5 + 0.125 ✓
    最简单：[b+t, f+b, b] — 第一个四分和弦，第二个四分和弦，最后一个八分低音。
    等等：四分是 1/4 = 0.25，两个四分 = 0.5 + 一个八分 = 0.125，总和 0.625 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    return [_q(f"{b}+{t}+{f}"), _q(f"{b}+{t}"), _e(b)]


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _stagger5_a
    lh_a = _stagger5_a
    lh_b = _stagger5_b
    lh_bp = _stagger5_c
    lh_coda = _close5

    # ============ Intro (1–4) ============
    intro = [
        # m1: RH = 5 个八分（E 混合利底亚上行）
        MB([_e("E4"), _e("G#4"), _e("B4"), _e("D5"), _e("F#5")], "E", lh_intro),
        # m2: RH = 半 F#5 + 四分 B4 = 0.5 + 0.25 = 0.75 超过了
        # 改：四分 + 半？还是超。5/8=0.625。只能用 5 个八分 / 2 个四分 + 1 个八分 这种组合。
        MB([_q("F#5"), _q("B4"), _e("D5")], "D", lh_intro),
        # m3: RH = 5 个八分（下行）
        MB([_e("G#5"), _e("F#5"), _e("E5"), _e("D5"), _e("B4")], "C#m", lh_intro),
        # m4: RH = 四分 + 四分 + 八分
        MB([_q("A5"), _q("F#5"), _e("E5")], "A7", lh_intro),
    ]

    # ============ A (5–12) 主题陈述 ============
    a = [
        MB([_e("B5"), _e("D6"), _e("G#5"), _e("F#5"), _e("E5")], "E", lh_a),
        MB([_q("B5"), _q("E6"), _e("D6")], "E7", lh_a),
        MB([_e("D6"), _e("F#6"), _e("A6"), _e("G#6"), _e("F#6")], "D", lh_a),
        MB([_q("B6"), _q("F#6"), _e("D6")], "D7", lh_a),
        MB([_e("C#6"), _e("E6"), _e("G#6"), _e("F#6"), _e("E6")], "C#m", lh_a),
        MB([_q("G#6"), _q("D6"), _e("B5")], "C#m7", lh_a),
        MB([_e("A6"), _e("C#7"), _e("E7"), _e("D7"), _e("C#7")], "A", lh_a),
        MB([_q("E7"), _q("B6"), _e("A6")], "A7", lh_a),
    ]

    # ============ B (13–20) 中段色彩 ============
    b = [
        MB([_e("F#7"), _e("A7"), _e("C#8"), _e("B7"), _e("A7")], "F#m", lh_b),
        MB([_q("C#8"), _q("F#8"), _e("E8")], "F#m7", lh_b),
        MB([_e("E7"), _e("G#7"), _e("B7"), _e("D8"), _e("F#8")], "E", lh_b),
        MB([_q("B7"), _q("E8"), _e("G#8")], "E7", lh_b),
        MB([_e("D7"), _e("F#7"), _e("A7"), _e("G#7"), _e("F#7")], "D", lh_b),
        MB([_q("A7"), _q("D8"), _e("F#8")], "D7", lh_b),
        MB([_e("C#7"), _e("E7"), _e("G#7"), _e("F#7"), _e("E7")], "C#m", lh_b),
        MB([_q("G#7"), _q("C#8"), _e("B7")], "C#m7", lh_b),
    ]

    # ============ B' (21–28) 推进高潮 ============
    bp = [
        MB([_e("F#7"), _e("A7"), _e("C#8"), _e("B7"), _e("A7")], "F#m", lh_bp),
        MB([_q("C#8"), _q("F#8"), _e("E8")], "F#m7", lh_bp),
        MB([_e("E7"), _e("G#7"), _e("B7"), _e("D8"), _e("F#8")], "E", lh_bp),
        MB([_q("B8"), _q("E8"), _e("G#8")], "E7", lh_bp),
        MB([_e("D8"), _e("F#8"), _e("A8"), _e("G#8"), _e("F#8")], "D", lh_bp),
        MB([_q("A8"), _q("D9"), _e("F#9")], "D7", lh_bp),
        MB([_e("B8"), _e("D9"), _e("G#8"), _e("F#8"), _e("E8")], "E", lh_bp),
        # m28: ★★★ B5 高潮 ★★★（降回低音域更有对比）
        MB([_q("B5"), _q("E5"), _e("D5")], "E7", lh_bp),
    ]

    # ============ Coda (29–40) 收束 ============
    coda = [
        MB([_q("E4"), _q("G#4"), _e("B4")], "E", lh_coda),
        MB([_q("B4"), _q("E5"), _e("G#5")], "E7", lh_coda),
        MB([_q("D5"), _q("F#5"), _e("A5")], "D", lh_coda),
        MB([_q("A5"), _q("D6"), _e("F#6")], "D7", lh_coda),
        MB([_q("C#6"), _q("E6"), _e("G#6")], "C#m", lh_coda),
        MB([_q("G#6"), _q("D6"), _e("B5")], "C#m7", lh_coda),
        MB([_q("A6"), _q("C#7"), _e("E7")], "A", lh_coda),
        MB([_q("E7"), _q("B6"), _e("A6")], "A7", lh_coda),
        MB([_q("E5"), _q("G#5"), _e("B5")], "E", lh_coda),
        MB([_q("B5"), _q("E6"), _e("D6")], "E7", lh_coda),
        MB([_q("E5"), _q("G#5"), _e("B5")], "E", lh_coda),
        MB([_q("E5"), _q("G#5"), _e("E5")], "E", lh_coda),
    ]

    return [
        ("Intro", intro),
        ("A", a),
        ("B", b),
        ("B'", bp),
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
        # Intro
        (1, ("dyn=pp",)), (3, ("dyn=p",)),
        # A
        (5, ("dyn=p",)), (7, ("cresc=true",)), (8, ("hairpinEnd=true", "dyn=mp")),
        (9, ("dyn=mp",)), (11, ("cresc=true",)), (12, ("hairpinEnd=true", "dyn=p")),
        # B
        (13, ("dyn=mp",)), (15, ("cresc=true",)), (16, ("hairpinEnd=true", "dyn=mf")),
        (19, ("cresc=true",)), (20, ("hairpinEnd=true", "dyn=mp")),
        # B' 推高潮
        (21, ("dyn=mf",)), (23, ("cresc=true",)), (24, ("hairpinEnd=true", "dyn=f")),
        (27, ("cresc=true",)), (28, ("hairpinEnd=true", "dyn=ff")),
        # Coda
        (29, ("dyn=mp",)), (35, ("cresc=true",)), (36, ("hairpinEnd=true", "dyn=mp")),
        (37, ("dyn=p",)), (39, ("dim=true", "dyn=pp")),
        (40, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 山岚（E 混合利底亚 · {total} 小节飘移）",
        "# composer: ScoreIR AI",
        "# key: E Mixolydian",
        "# time: 5/8",
        "# tempo: Moderato  ♩.=72",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro（山岚飘移引子）– A（E 五声主题）– B（中段 F#m/D/C#m 色彩）– "
        "B'（B5 高潮只一次）– Coda（E 混合利底亚飘移收束）。"
        "左手 stagger5 三种变体：低音-五点刺、和弦双音点刺、八度低音 punch。"
        "右手 E 混合利底亚（E F# G# A B C# D E，V 级 D 大三飘移感）。演奏约 2 分 10 秒。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"shanlan.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

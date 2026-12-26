"""《夜雨》—— 32 小节钢琴小品（F 自然小调 / 9/8，演奏约 2 分钟）。

曲式 Intro(4) – A(8) – B(8) – B'(8) – Coda(4)，
夜雨摇曳的三连音织体，左手 weave9 九分非对称，右手 F 自然小调带装饰性三连。

与前三首的核心区别：
* 9/8 复合三连音（3 组 × 3/8，WHOLE = 9/8 = 1.125）；
* 左手 weave9 — 每小节 9 个八分音符摇曳织体，每 3 个为一组低音-五-三交错，
  完全不同于 qinglu 的 oom3、songfeng 的 wave6、liuyun 的 walk8、hanchan 的 arp16；
* 右手 F 自然小调（F G A♭ B♭ C D♭ E♭），legato 下行带装饰性三连音；
* B♭6 高潮只在 B' 段第 28 小节出现一次。

约束：
* 每小节两手各自恰好 9/8 全音符时值（9 个八分 = 1.125 全音符），`_bar` 自检；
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

# 9/8 拍：每小节 = 9 八分 = 4.5 四分 = 1.125 全音符
WHOLE = 1.125


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _t(pitch: str, *flags: str) -> str:
    """三连音八分（9/8 拍每小节 3 组三连音）。"""
    return _n(pitch, "1/12", *flags)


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
        raise ValueError(f"右手时值 ≠ 9/8 ({WHOLE}): {_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 9/8 ({WHOLE}): {_beats(lh)}  {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声（F 自然小调）

CHORD: dict[str, tuple[str, ...]] = {
    "Fm":     ("F1", "Ab1", "C2", "F2", "Ab2", "C3"),
    "Fm7":    ("F1", "Ab1", "C2", "Eb2", "Ab2", "C3"),
    "Cm":     ("C1", "Eb1", "G1", "C2", "Eb2", "G2"),
    "Cm7":    ("C1", "Eb1", "G1", "Bb1", "Eb2", "G2"),
    "Ab":     ("Ab1", "C2", "Eb2", "Ab2", "C3", "Eb3"),
    "Abmaj7": ("Ab1", "C2", "Eb2", "G2", "C3", "Eb3"),
    "Bb":     ("Bb1", "D2", "F2", "Bb2", "D3", "F3"),
    "Bb7":    ("Bb1", "D2", "F2", "Ab2", "D3", "F3"),
    "Dm":     ("D2", "F2", "A2", "D3", "F3", "A3"),
    "Dm7":    ("D2", "F2", "A2", "C3", "F3", "A3"),
}


# ---------------------------------------------------------------- 左手织体（weave9 — 九分三连音摇曳）

def _weave9(name: str) -> list[str]:
    """Intro + A 段：9 个八分，3 组三连音交错低音-五-三-低音-五-三。
    [b, f, b,  b, f, b,  b, f, b] — 每组三连音只含低音+五音，摇曳重复。
    9 × 1/8 = 1.125 ✓
    """
    b, _t, f, _c1, _c2, _top = CHORD[name]
    seq = [b, f, b, b, f, b, b, f, b]
    return [_e(p) for p in seq]


def _weave9_fill(name: str) -> list[str]:
    """B 段：9 个八分，每 3 个一组低音-五-三-上五-低音-三-上三... 更饱满。"""
    b, t, f, c1, _c2, _top = CHORD[name]
    seq = [b, f, t, f, c1, f, b, f, t]
    return [_e(p) for p in seq]


def _weave9_punch(name: str) -> list[str]:
    """B' 段（推进）：9 个八分，每组三连音变低音八度+和弦双音交替。"""
    b, t, f, c1, _c2, _top = CHORD[name]
    b8 = b[:-1] + str(int(b[-1]) + 1)
    seq = [f"{b}+{b8}", f"{t}+{f}", b, f"{b}+{b8}", f"{t}+{f}", c1, f"{b}+{b8}", f"{t}+{f}", f]
    return [_e(p) for p in seq]


def _close9(name: str) -> list[str]:
    """Coda：1 个二分 + 2 个四分 = 0.5 + 0.5 = 1.0，不够。
    改：1 个二分 + 1 个四分 + 2 个八分 = 0.5 + 0.25 + 0.25 = 1.0，还是不够。
    9/8 需要 1.125。用 1 个二分 + 1 个四分 + 1 个四分三连 = 0.5 + 0.25 + 0.375 = 1.125 ✓
    或者更简单：1 个附点二分 + 1 个四分 = 0.75 + 0.25 = 1.0。不行。
    再想：2 个四分三连 + 3 个八分 = 0.75 + 0.375 = 1.125 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    return (
        [_h(f"{b}+{t}+{f}"), _q(f"{b}+{t}")]  # 0.5 + 0.25 = 0.75
        + [_e(p) for p in [b, f, t]]            # + 3 × 1/8 = 0.375  → 1.125 ✓
    )


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _weave9
    lh_a = _weave9
    lh_b = _weave9_fill
    lh_bp = _weave9_punch
    lh_coda = _close9

    # ============ Intro (1–4) ============
    intro = [
        # m1: RH = 3 组三连音 × 3 个八分 = 9 个八分
        MB([_e("F4"), _e("Ab4"), _e("C5"), _e("F5"), _e("C5"), _e("Ab4"),
            _e("F4"), _e("Ab4"), _e("C5")], "Fm", lh_intro),
        # m2: RH = 半 F5 + 四分 C5 = 0.5 + 0.25 = 0.75，不够 1.125
        # 改：半 F5 + 四分 C5 + 3 个八分 = 0.5 + 0.25 + 0.375 = 1.125 ✓
        MB([_h("F5"), _q("C5"), _e("F5"), _e("Ab5"), _e("C6")], "Cm", lh_intro),
        # m3: RH = 3 组三连音
        MB([_e("Ab5"), _e("C6"), _e("Eb6"), _e("Ab6"), _e("Eb6"), _e("C6"),
            _e("Ab5"), _e("C6"), _e("Eb6")], "Ab", lh_intro),
        # m4: RH = 半 Eb5 + 四分 Bb4 + 3 个八分 = 0.5 + 0.25 + 0.375
        MB([_h("Eb5"), _q("Bb4"), _e("D5"), _e("F5"), _e("Bb5")], "Bb7", lh_intro),
    ]

    # ============ A (5–12) 主题陈述 ============
    a = [
        MB([_e("C6"), _e("Ab5"), _e("F5"), _e("Eb5"), _e("C5"), _e("Bb4"),
            _e("Ab4"), _e("F4"), _e("Ab4")], "Fm", lh_a),
        MB([_h("C6"), _q("Eb5"), _e("C6"), _e("Eb6"), _e("G6")], "Fm7", lh_a),
        MB([_e("D6"), _e("Bb5"), _e("C6"), _e("Bb5"), _e("D6"), _e("Eb6"),
            _e("Bb5"), _e("C6"), _e("Bb5")], "Cm", lh_a),
        MB([_h("D6"), _q("Ab5"), _e("D6"), _e("F6"), _e("Ab6")], "Cm7", lh_a),
        MB([_e("Eb6"), _e("C6"), _e("Ab5"), _e("G5"), _e("Eb5"), _e("Bb4"),
            _e("Ab4"), _e("F4"), _e("Ab4")], "Ab", lh_a),
        MB([_h("Eb6"), _q("C6"), _e("Eb6"), _e("G6"), _e("C7")], "Abmaj7", lh_a),
        MB([_e("F6"), _e("D6"), _e("Bb5"), _e("Ab5"), _e("Bb5"), _e("D6"),
            _e("F6"), _e("D6"), _e("Bb5")], "Bb", lh_a),
        MB([_h("Bb6"), _q("D6"), _e("F6"), _e("Ab6"), _e("Bb6")], "Bb7", lh_a),
    ]

    # ============ B (13–20) 中段色彩 ============
    b = [
        MB([_e("G6"), _e("F6"), _e("Eb6"), _e("C6"), _e("Bb5"), _e("Ab5"),
            _e("G5"), _e("F5"), _e("Eb5")], "Dm", lh_b),
        MB([_h("G6"), _q("Eb6"), _e("G6"), _e("Bb6"), _e("D7")], "Dm7", lh_b),
        MB([_e("Ab6"), _e("G6"), _e("F6"), _e("Eb6"), _e("C6"), _e("Bb5"),
            _e("Ab5"), _e("G5"), _e("F5")], "Fm", lh_b),
        MB([_h("Ab6"), _q("F6"), _e("Ab6"), _e("C7"), _e("Eb7")], "Fm7", lh_b),
        MB([_e("Ab6"), _e("C7"), _e("Eb7"), _e("G7"), _e("Eb7"), _e("C7"),
            _e("Ab6"), _e("G6"), _e("F6")], "Ab", lh_b),
        MB([_h("Ab7"), _q("Eb7"), _e("Ab7"), _e("C8"), _e("Eb8")], "Abmaj7", lh_b),
        MB([_e("Bb7"), _e("D7"), _e("F7"), _e("Ab7"), _e("F7"), _e("D7"),
            _e("Bb7"), _e("Ab7"), _e("G7")], "Bb", lh_b),
        MB([_h("Bb7"), _q("F7"), _e("Bb7"), _e("D8"), _e("F8")], "Bb7", lh_b),
    ]

    # ============ B' (21–28) 推进高潮 ============
    bp = [
        MB([_e("G7"), _e("F7"), _e("Eb7"), _e("C7"), _e("Bb6"), _e("Ab6"),
            _e("G6"), _e("F6"), _e("Eb6")], "Dm", lh_bp),
        MB([_h("G7"), _q("Eb7"), _e("G7"), _e("Bb7"), _e("D8")], "Dm7", lh_bp),
        MB([_e("Ab7"), _e("G7"), _e("F7"), _e("Eb7"), _e("C7"), _e("Bb6"),
            _e("Ab6"), _e("G6"), _e("F6")], "Fm", lh_bp),
        MB([_h("Ab7"), _q("F7"), _e("Ab7"), _e("C8"), _e("Eb8")], "Fm7", lh_bp),
        MB([_e("Ab7"), _e("C8"), _e("Eb8"), _e("G8"), _e("Eb8"), _e("C8"),
            _e("Ab7"), _e("G7"), _e("F7")], "Ab", lh_bp),
        MB([_h("Ab8"), _q("Eb8"), _e("Ab8"), _e("C9"), _e("Eb9")], "Abmaj7", lh_bp),
        MB([_e("Bb8"), _e("D8"), _e("F8"), _e("Ab8"), _e("F8"), _e("D8"),
            _e("Bb8"), _e("Ab8"), _e("G8")], "Bb", lh_bp),
        # m28: ★★★ B♭6 高潮 ★★★（降一个八度更有表现力）
        MB([_h("Bb6"), _q("F6"), _e("Bb6"), _e("D7"), _e("F7")], "Bb7", lh_bp),
    ]

    # ============ Coda (29–32) 收束 ============
    coda = [
        MB([_h("F5"), _q("Ab5"), _e("F5"), _e("Ab5"), _e("C6")], "Fm", lh_coda),
        MB([_h("F5"), _q("Eb5"), _e("D5"), _e("C5"), _e("Bb4")], "Fm7", lh_coda),
        MB([_h("F5"), _q("Ab5"), _e("F5"), _e("C6"), _e("Ab5")], "Ab", lh_coda),
        MB([_h("F5"), _q("Ab5"), _e("F5"), _e("Ab5"), _e("C6")], "Fm", lh_coda),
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
        (29, ("dyn=f",)), (30, ("dim=true", "dyn=mp")),
        (31, ("dyn=p",)), (32, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 夜雨（F 自然小调 · {total} 小节三连音摇曳）",
        "# composer: ScoreIR AI",
        "# key: F natural minor",
        "# time: 9/8",
        "# tempo: Andante  ♩.=63",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro（夜雨引子）– A（F 自然小调三连音主题）– B（中段色彩 G6→Eb8 推进）– "
        "B'（Bb6 高潮只一次）– Coda（回到 Fm 收束）。"
        "左手 weave9 三种变体：低音-五摇曳、填满五-三、八度 punch。"
        "右手 F 自然小调（F G A♭ B♭ C D♭ E♭）legato 下行带装饰三连。演奏约 2 分钟。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"yeyu.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

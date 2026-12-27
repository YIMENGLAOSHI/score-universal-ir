"""《孤舟》—— 64 小节钢琴小品（G 大调 → E 小调色彩 / 2/4，演奏约 2 分 30 秒）。

曲式 Intro(4) – A(16) – B(16) – B'(16) – Coda(12)，
孤舟航行的二拍子，左手 drone4 低音持续 + 偶发和弦点缀。

与前三首的核心区别：
* 2/4 二拍子（每小节 = 2 四分 = 4 八分 = 0.5 全音符）；
* 左手 drone4 — 每小节 4 个八分，第 1、3 拍纯低音单音（drone 持续），
  第 2、4 拍低音八度 + 三音点缀，完全不同于 hanchan 的 16 分密集分解、
  qinglu 的 oom3、songfeng 的 wave6、liuyun 的 walk8、yeyu 的 weave9、shanlan 的 stagger5；
* 右手 G 大调五声（G A B D E），缓慢 legato 航行线条；中段转 E 小调色彩；
* B5 高潮只在 B' 段第 48 小节出现一次。

约束：
* 每小节两手各自恰好 0.5 全音符时值（4 个八分），`_bar` 自检；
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

# 2/4 拍：每小节 = 2 四分 = 4 八分 = 0.5 全音符
WHOLE = 0.5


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
        raise ValueError(f"右手时值 ≠ 2/4 (0.5): {_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 2/4 (0.5): {_beats(lh)}  {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声（G 大调 → E 小调色彩）

CHORD: dict[str, tuple[str, ...]] = {
    "G":      ("G1", "B1", "D2", "G2", "B2", "D3"),
    "G7":     ("G1", "B1", "D2", "F1", "B2", "D3"),  # F1 是 B♭ 位置？不对
    # 等一下 G7 的 7 是 F（降七级），低音层：G B D F — F 应该在 G1 下方？
    # 规范：低音是 octave 1。G1 (35), B1 (47), D2 (50), F2 (53)... 所以 G7 的 c1 应该是 F2 不是 F1
    "G7f":    ("G1", "B1", "D2", "F2", "B2", "D3"),
    "D":      ("D1", "F#1", "A1", "D2", "F#2", "A2"),
    "D7":     ("D1", "F#1", "A1", "C2", "F#2", "A2"),
    "Em":     ("E1", "G1", "B1", "E2", "G2", "B2"),
    "Em7":    ("E1", "G1", "B1", "D2", "G2", "B2"),
    "Am":     ("A1", "C2", "E2", "A2", "C3", "E3"),
    "Am7":    ("A1", "C2", "E2", "G2", "C3", "E3"),
    "C":      ("C1", "E1", "G1", "C2", "E2", "G2"),
    "Cmaj7":  ("C1", "E1", "G1", "B1", "E2", "G2"),
}


# ---------------------------------------------------------------- 左手织体（drone4 — 持续低音 + 偶发点缀）

def _drone4_a(name: str) -> list[str]:
    """Intro + A 段：drone 持续。4 个八分：低音、低音八度+低音、低音、低音八度+三音。
    [b, b+b8, b, b+b8+t] — 4 × 1/8 = 0.5 ✓
    第 1、3 拍纯低音单音（drone），第 2 拍八度，第 4 拍加三音点缀。
    """
    b, t, _f, _c1, _c2, _top = CHORD[name]
    b8 = b[:-1] + str(int(b[-1]) + 1)
    return [_e(b), _e(f"{b}+{b8}"), _e(b), _e(f"{b}+{b8}+{t}")]


def _drone4_b(name: str) -> list[str]:
    """B 段：drone + 五音点缀。4 个八分。"""
    b, _t, f, _c1, _c2, _top = CHORD[name]
    b8 = b[:-1] + str(int(b[-1]) + 1)
    return [_e(b), _e(f"{b}+{b8}+{f}"), _e(b), _e(f"{b}+{b8}+{f}")]


def _drone4_c(name: str) -> list[str]:
    """B' 段（推进）：八度 drone + 和弦刺。4 个八分。"""
    b, t, f, _c1, _c2, _top = CHORD[name]
    b8 = b[:-1] + str(int(b[-1]) + 1)
    return [_e(f"{b}+{b8}"), _e(f"{t}+{f}"), _e(f"{b}+{b8}"), _e(f"{b}+{t}+{f}")]


def _close4(name: str) -> list[str]:
    """Coda：两个二分和弦 = 2 × 1/2 = 1.0，超了。
    2/4 = 0.5。用 1 个二分 = 0.5 ✓
    或者：1 个四分 + 2 个八分 = 0.25 + 0.25 = 0.5 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    return [_h(f"{b}+{t}+{f}")]


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _drone4_a
    lh_a = _drone4_a
    lh_b = _drone4_b
    lh_bp = _drone4_c
    lh_coda = _close4

    # ============ Intro (1–4) ============
    intro = [
        MB([_q("G4"), _q("B4")], "G", lh_intro),
        MB([_q("D5"), _q("G5")], "G7f", lh_intro),
        MB([_q("D5"), _q("F#5")], "D", lh_intro),
        MB([_q("B4"), _q("R")], "D7", lh_intro),
    ]

    # ============ A (5–20) 主题陈述 — 16 bars，两小遍 ============
    a = [
        # 第 1 遍
        MB([_q("G5"), _q("B5")], "G", lh_a),
        MB([_q("D6"), _q("G5")], "G7f", lh_a),
        MB([_q("A5"), _q("D6")], "C", lh_a),
        MB([_q("G5"), _q("B5")], "G", lh_a),
        MB([_q("E5"), _q("B5")], "Am", lh_a),
        MB([_q("E6"), _q("B5")], "Am7", lh_a),
        MB([_q("D6"), _q("F#6")], "D", lh_a),
        MB([_q("G6"), _q("G5")], "D7", lh_a),
        # 第 2 遍（加厚）
        MB([_q("G5"), _q("B5")], "G", lh_a),
        MB([_q("D6"), _q("G5")], "G7f", lh_a),
        MB([_q("A5"), _q("D6")], "Cmaj7", lh_a),
        MB([_q("G5"), _q("B5")], "G", lh_a),
        MB([_q("E5"), _q("B5")], "Em", lh_a),
        MB([_q("E6"), _q("B5")], "Em7", lh_a),
        MB([_q("D6"), _q("F#6")], "D", lh_a),
        MB([_q("G6"), _q("G5")], "D7", lh_a),
    ]

    # ============ B (21–36) 中段转 E 小调色彩 ============
    b = [
        MB([_q("E6"), _q("G6")], "Em", lh_b),
        MB([_q("B6"), _q("E6")], "Em7", lh_b),
        MB([_q("D6"), _q("F#6")], "Am", lh_b),
        MB([_q("A6"), _q("D6")], "Am7", lh_b),
        MB([_q("C6"), _q("E6")], "C", lh_b),
        MB([_q("G6"), _q("C6")], "Cmaj7", lh_b),
        MB([_q("D6"), _q("F#6")], "D", lh_b),
        MB([_q("F#6"), _q("A6")], "D7", lh_b),
        MB([_q("E6"), _q("G6")], "Em", lh_b),
        MB([_q("B6"), _q("E6")], "Em7", lh_b),
        MB([_q("G6"), _q("B6")], "G", lh_b),
        MB([_q("D7"), _q("G6")], "G7f", lh_b),
        MB([_q("A6"), _q("D7")], "Am", lh_b),
        MB([_q("E7"), _q("A6")], "Am7", lh_b),
        MB([_q("G6"), _q("B6")], "G", lh_b),
        MB([_q("D7"), _q("R")], "G7f", lh_b),
    ]

    # ============ B' (37–52) 推进高潮 — 16 bars ============
    bp = [
        MB([_q("G6"), _q("B6")], "G", lh_bp),
        MB([_q("D7"), _q("G6")], "G7f", lh_bp),
        MB([_q("A6"), _q("D7")], "C", lh_bp),
        MB([_q("G6"), _q("B6")], "G", lh_bp),
        MB([_q("E6"), _q("B6")], "Em", lh_bp),
        MB([_q("E7"), _q("B6")], "Em7", lh_bp),
        MB([_q("D7"), _q("F#7")], "D", lh_bp),
        MB([_q("G7"), _q("G6")], "D7", lh_bp),
        MB([_q("G6"), _q("B6")], "G", lh_bp),
        MB([_q("D7"), _q("G6")], "G7f", lh_bp),
        MB([_q("A6"), _q("D7")], "Cmaj7", lh_bp),
        MB([_q("G6"), _q("B6")], "G", lh_bp),
        MB([_q("E6"), _q("B6")], "Em", lh_bp),
        MB([_q("E7"), _q("B6")], "Em7", lh_bp),
        # m51
        MB([_q("B7"), _q("A7")], "D", lh_bp),
        # m52: ★★★ B5 高潮 ★★★ （回到低音域，对比前面的高八度推进）
        MB([_h("B5")], "G", lh_bp),  # 等一下 h 是 1/2 = 0.5，刚好 ✓
    ]

    # ============ Coda (53–64) 收束 ============
    coda = [
        MB([_q("B5"), _q("G5")], "G", lh_coda),
        MB([_h("G5")], "G7f", lh_coda),
        MB([_q("B4"), _q("D5")], "C", lh_coda),
        MB([_h("G5")], "Cmaj7", lh_coda),
        MB([_q("B4"), _q("D5")], "Am", lh_coda),
        MB([_h("E5")], "Am7", lh_coda),
        MB([_q("F#4"), _q("A4")], "D", lh_coda),
        MB([_h("D5")], "D7", lh_coda),
        MB([_q("G4"), _q("B4")], "G", lh_coda),
        MB([_h("G5")], "G7f", lh_coda),
        MB([_q("G4"), _q("B4")], "G", lh_coda),
        MB([_h("G4")], "G", lh_coda),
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
        (5, ("dyn=p",)), (9, ("cresc=true",)), (10, ("hairpinEnd=true", "dyn=mp")),
        (13, ("dyn=mp",)), (17, ("cresc=true",)), (18, ("hairpinEnd=true", "dyn=f")),
        # B 中段
        (21, ("dyn=f",)), (25, ("cresc=true",)), (26, ("hairpinEnd=true", "dyn=mp")),
        (29, ("dyn=mp",)), (33, ("cresc=true",)), (34, ("hairpinEnd=true", "dyn=p")),
        # B' 推高潮
        (37, ("dyn=mp",)), (41, ("cresc=true",)), (42, ("hairpinEnd=true", "dyn=f")),
        (45, ("cresc=true",)), (46, ("hairpinEnd=true", "dyn=f")),
        (49, ("cresc=true",)), (50, ("cresc=true",)),
        (51, ("cresc=true",)), (52, ("hairpinEnd=true", "dyn=ff")),
        # Coda 收束
        (53, ("dyn=mp",)), (54, ("dim=true", "dyn=p")),
        (55, ("dyn=p",)), (56, ("dim=true", "dyn=pp")),
        (57, ("dyn=pp",)), (58, ("dim=true", "dyn=ppp")),
        (59, ("dyn=p",)), (60, ("dim=true", "dyn=pp")),
        (61, ("dyn=pp",)), (62, ("dim=true", "dyn=ppp")),
        (63, ("dyn=pp",)), (64, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 孤舟（G 大调 · {total} 小节航行）",
        "# composer: ScoreIR AI",
        "# key: G Major",
        "# time: 2/4",
        "# tempo: Andante  ♩=72",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro（孤舟引子）– A（G 大调主题两小遍）– B（中段转 E 小调色彩）– "
        "B'（B5 高潮只一次）– Coda（安静收束）。"
        "左手 drone4 三种变体：纯 drone 持续、drone+五音、八度 drone 和弦刺。"
        "右手 G 大调五声（G A B D E）缓慢航行线条。演奏约 2.5 分钟。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"guzhou.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

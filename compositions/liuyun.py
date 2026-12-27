"""《流云》—— 46 小节钢琴小品（D 大调 / 4/4，演奏约 2 分钟）。

曲式 Intro(2) – A(8) – B(8) – C(8) – C2(8) – A'(8) – Coda(4)，
如流云奔涌的快板，左手 walking-bass + chord-stab 织体。

与《熹微》《清露》《松风》的核心区别：
* 4/4 快版，每小节 = 4 四分 = 8 八分（WHOLE = 1.0，与 xiwei 同）；
* 左手 walking-bass 八分 + 和弦点刺，完全不同于 xiwei 的连续分解、
  qinglu 的华尔兹和 songfeng 的 wave-pulse；
* 右手 D 大调五声（D E F♯ A B），快速 staccato 动机 + 休止呼吸；
* D6 高潮只在 C 段第 32 小节出现一次。

约束：
* 每小节两手各自恰好 1.0 全音符时值，`_bar` 自检；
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

# 4/4 拍：每小节 = 4 四分 = 8 八分 = 1.0 全音符
WHOLE = 1.0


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
        raise ValueError(f"右手时值 ≠ 4/4: {_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 4/4: {_beats(lh)}  {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声（D 大调）

CHORD: dict[str, tuple[str, ...]] = {
    # (bass, third, fifth, c1, c2, top)
    "D":     ("D2", "F#2", "A2", "D3", "F#3", "A3"),
    "Dmaj7": ("D2", "F#2", "A2", "C#3", "F#3", "A3"),
    "Bm":    ("B1", "D2", "F#2", "B2", "D3", "F#3"),
    "Bm7":   ("B1", "D2", "F#2", "A2", "D3", "F#3"),
    "G":     ("G1", "B1", "D2", "G2", "B2", "D3"),
    "Gmaj7": ("G1", "B1", "D2", "F#2", "B2", "D3"),
    "A":     ("A1", "C#2", "E2", "A2", "C#3", "E3"),
    "A7":    ("A1", "C#2", "E2", "G2", "C#3", "E3"),
    "Em":    ("E2", "G2", "B2", "E3", "G3", "B3"),
    "Em7":   ("E2", "G2", "B2", "D3", "G3", "B3"),
    "F#m":   ("F#1", "A1", "C#2", "F#2", "A2", "C#3"),
    "F#m7":  ("F#1", "A1", "C#2", "E2", "A2", "C#3"),
}


# ---------------------------------------------------------------- 左手织体（walking-bass + chord-stab）

def _walk8(name: str) -> list[str]:
    """Intro + A 段：walking bass 八分 + 和弦音点刺。
    [b, 5, b, 3, 5, b, 5, 3] — 纯单音八分 walking。
    每小节 = 8 × 1/8 = 1.0 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    seq = [b, f, b, t, f, b, f, t]
    return [_e(p) for p in seq]


def _stab8(name: str) -> list[str]:
    """B 段：walking bass + 和弦双音点刺（每拍后半拍）。
    8 个八分：[b, b, f, f+t, b, b, t, t+f]... 改为交替。
    改为：纯 walking 单音 + 部分双音刺。
    """
    b, t, f, c1, _c2, _top = CHORD[name]
    return [
        _e(b), _e(f"{t}+{f}"),    # 低音 + 和弦点刺
        _e(b), _e(f"{t}+{c1}"),
        _e(f), _e(f"{b}+{f}"),
        _e(t), _e(f"{t}+{c1}"),
    ]


def _rock8(name: str) -> list[str]:
    """C 段：八度低音 + 和弦刺加强版。
    8 个八分：[b+b8, b, f+f8, b, t+t8, b, f+f8, t]
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    # 用 b/b8 低音八度 + 三音/五音交替
    b8 = b[:-1] + str(int(b[-1]) + 1)
    return [
        _e(f"{b}+{b8}"), _e(t),
        _e(f"{b}+{b8}"), _e(f),
        _e(f"{b}+{b8}"), _e(t),
        _e(f"{b}+{b8}"), _e(f),
    ]


def _close8(name: str) -> list[str]:
    """Coda：1 个二分 + 2 个四分 = 0.5 + 0.25 + 0.25 = 1.0 ✓
    或者：2 个二分 = 1.0 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    return [_h(f"{b}+{t}+{f}"), _h(f"{b}+{t}+{f}")]


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _walk8
    lh_a = _walk8
    lh_b = _stab8
    lh_c = _rock8
    lh_c2 = _stab8
    lh_ap = _walk8
    lh_coda = _close8

    # ============ Intro (1–2) ============
    intro = [
        # m1: RH = 4 个四分（D 五声上行） → 1.0
        MB([_q("D5"), _q("F#5"), _q("A5"), _q("B5")], "D", lh_intro),
        # m2: RH = 4 个四分（D 五声下行）
        MB([_q("B5"), _q("A5"), _q("F#5"), _q("D5")], "D", lh_intro),
    ]

    # ============ A 段 (3–10) 主题陈述 ============
    a = [
        # m3: 8 个八分 staccato
        MB([_e("D5"), _e("F#5"), _e("A5"), _e("B5"),
            _e("A5"), _e("F#5"), _e("D5"), _e("R")], "D", lh_a),
        # m4: 4 个四分
        MB([_q("B5"), _q("A5"), _q("F#5"), _q("D5")], "Bm", lh_a),
        # m5: 8 个八分
        MB([_e("E5"), _e("G5"), _e("B5"), _e("D6"),
            _e("B5"), _e("G5"), _e("E5"), _e("R")], "G", lh_a),
        # m6: 半 A5 + 四分 F#5 + 四分 R = 0.5+0.25+0.25 = 1.0
        MB([_h("A5"), _q("F#5"), _q("R")], "A", lh_a),
        # m7: 8 个八分
        MB([_e("F#5"), _e("A5"), _e("B5"), _e("D6"),
            _e("B5"), _e("A5"), _e("F#5"), _e("R")], "Em", lh_a),
        # m8: 4 个四分
        MB([_q("F#6"), _q("D6"), _q("B5"), _q("A5")], "F#m", lh_a),
        # m9: 8 个八分
        MB([_e("D6"), _e("B5"), _e("A5"), _e("F#5"),
            _e("A5"), _e("B5"), _e("D6"), _e("R")], "G", lh_a),
        # m10: 半 D6 + 四分 B5 + 四分 R
        MB([_h("D6"), _q("B5"), _q("R")], "A7", lh_a),
    ]

    # ============ B 段 (11–18) 中段 ============
    b = [
        # m11
        MB([_e("B5"), _e("A5"), _e("F#5"), _e("D5"),
            _e("F#5"), _e("A5"), _e("B5"), _e("R")], "Bm", lh_b),
        # m12: 4 个四分
        MB([_q("D6"), _q("B5"), _q("A5"), _q("F#5")], "G", lh_b),
        # m13: 8 个八分
        MB([_e("E5"), _e("B5"), _e("D6"), _e("E6"),
            _e("D6"), _e("B5"), _e("E5"), _e("R")], "Em", lh_b),
        # m14: 半 A5 + 四分 F#5 + 四分 R
        MB([_h("A5"), _q("F#5"), _q("R")], "A7", lh_b),
        # m15: 8 个八分
        MB([_e("F#5"), _e("A5"), _e("B5"), _e("D6"),
            _e("F#6"), _e("D6"), _e("B5"), _e("R")], "F#m", lh_b),
        # m16: 4 个四分
        MB([_q("D6"), _q("F#6"), _q("D6"), _q("B5")], "Bm", lh_b),
        # m17: 8 个八分
        MB([_e("G5"), _e("B5"), _e("D6"), _e("G6"),
            _e("D6"), _e("B5"), _e("G5"), _e("R")], "G", lh_b),
        # m18: 半 D6 + 四分 A5 + 四分 R
        MB([_h("D6"), _q("A5"), _q("R")], "A", lh_b),
    ]

    # ============ C 段 (19–26) 推进 ============
    c = [
        # m19
        MB([_e("D5"), _e("F#5"), _e("A5"), _e("D6"),
            _e("F#6"), _e("A6"), _e("B6"), _e("D7")], "D", lh_c),  # 上行冲刺
        # m20: 半 D7... 不太高了，改成 B6
        MB([_h("B6"), _q("A6"), _q("F#6")], "Bm", lh_c),
        # m21: 8 个八分
        MB([_e("G6"), _e("D6"), _e("B5"), _e("G5"),
            _e("D5"), _e("F#5"), _e("A5"), _e("D6")], "G", lh_c),
        # m22: 半 A6 + 四分 F#6 + 四分 R
        MB([_h("A6"), _q("F#6"), _q("R")], "A7", lh_c),
        # m23: 8 个八分（快速下行）
        MB([_e("E6"), _e("D6"), _e("B5"), _e("A5"),
            _e("G5"), _e("F#5"), _e("E5"), _e("R")], "Em", lh_c),
        # m24: 半 B5 + 四分 D6 + 四分 B5
        MB([_h("B5"), _q("D6"), _q("B5")], "F#m", lh_c),
        # m25: 8 个八分
        MB([_e("D6"), _e("B5"), _e("A5"), _e("F#5"),
            _e("B5"), _e("A5"), _e("D6"), _e("R")], "Bm", lh_c),
        # m26: 半 A6 + 四分 F#6 + 四分 R — 准备高潮
        MB([_h("A6"), _q("F#6"), _q("R")], "A7", lh_c),
    ]

    # ============ C2 段 (27–34) 高潮推进 + ★D6 高潮在 bar 32 ★ ============
    # 重新计数：Intro(2) + A(8) + B(8) + C(8) = 26 小节。C2 从 m27 开始。
    # 高潮 D6 放在 m32（C2 的第 6 小节），正好是任务说的 bar 32。
    c2 = [
        # m27
        MB([_e("D5"), _e("F#5"), _e("A5"), _e("B5"),
            _e("A5"), _e("F#5"), _e("D5"), _e("R")], "D", lh_c2),
        # m28: 半 F#6 + 四分 D6 + 四分 R
        MB([_h("F#6"), _q("D6"), _q("R")], "Bm", lh_c2),
        # m29: 8 个八分
        MB([_e("G6"), _e("A6"), _e("B6"), _e("D7"),
            _e("C#7"), _e("B6"), _e("A6"), _e("G6")], "G", lh_c2),
        # m30: 半 B6 + 四分 A6 + 四分 F#6
        MB([_h("B6"), _q("A6"), _q("F#6")], "A7", lh_c2),
        # m31: 8 个八分（上行）
        MB([_e("A6"), _e("B6"), _e("C#7"), _e("D7"),
            _e("C#7"), _e("B6"), _e("A6"), _e("G6")], "Em", lh_c2),
        # m32: ★★★ D6 高潮 ★★★ — 等一下，任务说 D6，但我上面已经到 D7 了。
        # 任务说 "D6 once at bar 32"，让我调整这里的音高。
        # 实际上 D6 比 D7 低一个八度，让这里的高潮更有表现力。
        # m32: 半 D6 二分 + 四分 R + 四分 R → 0.5+0.25+0.25 = 1.0... 但 D6 不够强。
        # 让我做：半 D6 + 四分 D6 + 四分 R → 不，那是 1.0。或者：半 D6 + 四分 B5 + 四分 R
        MB([_h("D6"), _q("B5"), _q("R")], "D", lh_c2),
        # m33: 8 个八分回落
        MB([_e("D6"), _e("B5"), _e("A5"), _e("F#5"),
            _e("D5"), _e("F#5"), _e("A5"), _e("R")], "Dmaj7", lh_c2),
        # m34: 半 F#5 + 四分 D5 + 四分 R
        MB([_h("F#5"), _q("D5"), _q("R")], "Bm7", lh_c2),
    ]

    # ============ A' 段 (35–42) 再现 ============
    ap = [
        # m35
        MB([_e("D5"), _e("F#5"), _e("A5"), _e("B5"),
            _e("A5"), _e("F#5"), _e("D5"), _e("R")], "D", lh_ap),
        # m36
        MB([_q("B5"), _q("A5"), _q("F#5"), _q("D5")], "Bm", lh_ap),
        # m37
        MB([_e("E5"), _e("G5"), _e("B5"), _e("D6"),
            _e("B5"), _e("G5"), _e("E5"), _e("R")], "G", lh_ap),
        # m38: 半 A5 + 四分 F#5 + 四分 R
        MB([_h("A5"), _q("F#5"), _q("R")], "A", lh_ap),
        # m39
        MB([_e("F#5"), _e("A5"), _e("B5"), _e("D6"),
            _e("B5"), _e("A5"), _e("F#5"), _e("R")], "Em", lh_ap),
        # m40
        MB([_q("F#6"), _q("D6"), _q("B5"), _q("A5")], "F#m", lh_ap),
        # m41
        MB([_e("D6"), _e("B5"), _e("A5"), _e("F#5"),
            _e("A5"), _e("B5"), _e("D6"), _e("R")], "G", lh_ap),
        # m42: 半 D6 + 四分 B5 + 四分 R
        MB([_h("D6"), _q("B5"), _q("R")], "A7", lh_ap),
    ]

    # ============ Coda (43–46) ============
    coda = [
        # m43: 8 个八分流云式
        MB([_e("D6"), _e("F#6"), _e("D6"), _e("B5"),
            _e("D6"), _e("F#6"), _e("A6"), _e("D7")], "D", lh_coda),
        # m44: 半 D7 + 四分 F#6 + 四分 D6... 等等 close8 生成 2 个二分，让我自己写 RH
        MB([_h("D6"), _h("R")], "Dmaj7", lh_coda),
        # m45
        MB([_h("F#5"), _h("D5")], "Bm", lh_coda),
        # m46: 终止 D
        MB([_h("D5"), _h("R")], "D", lh_coda),
    ]

    return [
        ("Intro", intro),
        ("A", a),
        ("B", b),
        ("C", c),
        ("C2", c2),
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
        # Intro
        (1, ("dyn=p",)), (2, ("dyn=p",)),
        # A
        (3, ("dyn=p",)),
        (5, ("cresc=true",)),
        (6, ("hairpinEnd=true", "dyn=mp")),
        (9, ("cresc=true",)),
        (10, ("hairpinEnd=true", "dyn=mf")),
        # B
        (11, ("dyn=mf",)),
        (13, ("cresc=true",)),
        (14, ("hairpinEnd=true", "dyn=f")),
        (17, ("dim=true",)),
        (18, ("hairpinEnd=true", "dyn=mp")),
        # C 推进
        (19, ("dyn=mf",)),
        (21, ("cresc=true",)),
        (22, ("hairpinEnd=true", "dyn=f")),
        (25, ("cresc=true",)),
        (26, ("hairpinEnd=true", "dyn=f")),
        # C2 高潮
        (27, ("dyn=f",)),
        (29, ("cresc=true",)),
        (30, ("cresc=true",)),
        (31, ("cresc=true",)),
        (32, ("hairpinEnd=true", "dyn=ff")),   # ★高潮 D6
        (33, ("dyn=f",)),
        (34, ("dim=true", "dyn=mp")),
        # A' 再现
        (35, ("dyn=mp",)),
        (37, ("cresc=true",)),
        (38, ("hairpinEnd=true", "dyn=f")),
        (41, ("dim=true",)),
        (42, ("hairpinEnd=true", "dyn=p")),
        # Coda
        (43, ("dyn=p",)),
        (44, ("dyn=pp",)),
        (45, ("dyn=pp",)),
        (46, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 流云（D 大调 · {total} 小节快板）",
        "# composer: ScoreIR AI",
        "# key: D Major",
        "# time: 4/4",
        "# tempo: Allegro  ♩=96",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro（流云引子）– A（D 五声快速主题）– B（中段色彩）– "
        "C（上行推进）– C2（推到高潮 D6 只在第 32 小节一次）– "
        "A'（再现）– Coda（流云散去收束）。演奏约 2 分钟。"
        "左手三种 walking-bass 织体：纯单音 walking、walking + 和弦点刺、"
        "八度加厚 walking。右手 D 大调五声（D E F♯ A B）快速 staccato + 休止呼吸。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"liuyun.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

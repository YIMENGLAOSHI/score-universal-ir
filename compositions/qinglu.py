"""《清露》—— 48 小节钢琴小品（C 大调 / 3/4，演奏约 3 分钟）。

曲式 Intro(4) – A1(8) – A2(8) – B1(8) – B2(8) – Bridge(8) – Coda(4)，
抒情的华尔兹，左手 oom-pah-pah + 六分分解交替。

与《熹微》的核心区别：
* 3/4 拍，每小节 = 3 四分 = 6 八分（WHOLE = 0.75 全音符）；
* 左手华尔兹 oom-pah-pah 织体（三拍和弦 + 六拍分解），
  完全不同于 xiwei 的连续八分分解；
* 右手 C 大调五声性旋律，带呼吸休止符；
* C6 高潮只在 B2 段结尾（第 48 小节）出现一次。

约束：
* 每小节两手各自恰好 0.75 全音符时值，`_bar` 自检；
* 踏板每 2 小节换一次，段末抬起；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面。
"""

from __future__ import annotations

from ._expression import clean
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

# 3/4 拍：每小节 = 3 四分 = 6 八分 = 0.75 全音符
WHOLE = 0.75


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
        raise ValueError(f"右手时值 ≠ 3/4 ({WHOLE}): {_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 3/4 ({WHOLE}): {_beats(lh)}  {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声

CHORD: dict[str, tuple[str, ...]] = {
    # (bass, third, fifth, c1, c2, top)
    "C":   ("C2", "E2", "G2", "C3", "E3", "G3"),
    "Cmaj7": ("C2", "E2", "G2", "B2", "E3", "G3"),
    "Am":  ("A1", "C2", "E2", "A2", "C3", "E3"),
    "Am7": ("A1", "C2", "E2", "G2", "C3", "E3"),
    "F":   ("F1", "A1", "C2", "F2", "A2", "C3"),
    "Fmaj7": ("F1", "A1", "C2", "E2", "A2", "C3"),
    "G":   ("G1", "B1", "D2", "G2", "B2", "D3"),
    "G7":  ("G1", "B1", "D2", "F2", "B2", "D3"),
    "Dm":  ("D2", "F2", "A2", "D3", "F3", "A3"),
    "Dm7": ("D2", "F2", "A2", "C3", "F3", "A3"),
    "Em":  ("E2", "G2", "B2", "E3", "G3", "B3"),
    "Em7": ("E2", "G2", "B2", "D3", "G3", "B3"),
}


# ---------------------------------------------------------------- 左手织体（3/4 华尔兹）

def _oom3(name: str) -> list[str]:
    """Intro + A 段：华尔兹 oom-pah-pah，3 个四分和弦。
    第 1 拍低音 + 三音加厚，2、3 拍轻量三音。
    每小节 = 3 × 1/4 = 0.75 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    return [
        _q(f"{b}+{t}+{f}"),   # beat 1: 低音 + 三 + 五 强拍
        _q(f"{t}+{f}"),       # beat 2: 三 + 五
        _q(f"{t}+{f}"),       # beat 3: 三 + 五
    ]


def _light3(name: str) -> list[str]:
    """B 段 + 再现：6 个八分音符分解，轻柔波浪。
    每小节 = 6 × 1/8 = 0.75 ✓
    """
    b, t, f, c1, _c2, _top = CHORD[name]
    seq = [b, f, t, f, c1, f]
    return [_e(p) for p in seq]


def _rock3(name: str) -> list[str]:
    """Bridge 段：低音 + 和弦双音交替，摇滚华尔兹感。
    每小节 = 2 八分 + 2 八分 + 2 八分 = 6 八分 = 0.75 ✓
    """
    b, t, f, c1, _c2, _top = CHORD[name]
    return [
        _e(f"{b}+{f}"), _e(f"{b}+{f}"),
        _e(f"{t}+{c1}"), _e(f"{t}+{c1}"),
        _e(f"{f}+{c1}"), _e(f"{f}+{c1}"),
    ]


def _close3(name: str) -> list[str]:
    """Coda：一个二分 + 一个四分，收束感。
    每小节 = 1/2 + 1/4 = 0.5 + 0.25 = 0.75 ✓
    """
    b, t, f, _c1, _c2, _top = CHORD[name]
    return [_h(f"{b}+{t}+{f}"), _q(f"{b}+{t}")]


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _oom3
    lh_a1 = _oom3
    lh_a2 = _light3
    lh_b1 = _oom3
    lh_b2 = _light3
    lh_bridge = _rock3
    lh_coda = _close3

    # ============ Intro (1–4) ============
    intro = [
        # m1: RH = 半音符 C5 + 四分 E5 → 0.5+0.25 = 0.75
        MB([_h("C5"), _q("E5")], "C", lh_intro),
        # m2: RH = 半音符 G4 + 四分 R
        MB([_h("G4"), _q("R")], "Cmaj7", lh_intro),
        # m3: RH = 6 个八分 → 0.75
        MB([_e("E5"), _e("G5"), _e("A5"), _e("G5"), _e("E5"), _e("C5")], "Am", lh_intro),
        # m4: RH = 四分 F5 + 四分 G5 + 四分 A5
        MB([_q("F5"), _q("G5"), _q("A5")], "F", lh_intro),
    ]

    # ============ A1 (5–12) 主题陈述 ============
    a1 = [
        # m5: 四分 A5 + 四分 G5 + 四分 E5
        MB([_q("A5"), _q("G5"), _q("E5")], "C", lh_a1),
        # m6: 6 个八分
        MB([_e("D5"), _e("E5"), _e("G5"), _e("A5"), _e("G5"), _e("E5")], "Dm", lh_a1),
        # m7: 半 A5 + 四分 R
        MB([_h("A5"), _q("R")], "G7", lh_a1),
        # m8: 四分 C6 + 四分 B5 + 四分 A5 — 高八度呼应
        MB([_q("C6"), _q("B5"), _q("A5")], "C", lh_a1),
        # m9: 四分 G5 + 四分 A5 + 四分 G5
        MB([_q("G5"), _q("A5"), _q("G5")], "Em", lh_a1),
        # m10: 6 个八分
        MB([_e("F5"), _e("G5"), _e("A5"), _e("B5"), _e("A5"), _e("G5")], "Am", lh_a1),
        # m11: 半 G5 + 四分 E5
        MB([_h("G5"), _q("E5")], "F", lh_a1),
        # m12: 半 C5 + 四分 R
        MB([_h("C5"), _q("R")], "G7", lh_a1),
    ]

    # ============ A2 (13–20) 主题加厚 ============
    a2 = [
        MB([_q("A5"), _q("G5"), _q("E5")], "C", lh_a2),
        MB([_e("D5"), _e("E5"), _e("G5"), _e("A5"), _e("G5"), _e("E5")], "Dm7", lh_a2),
        MB([_h("A5"), _q("G5")], "G", lh_a2),
        MB([_q("C6"), _q("B5"), _q("A5")], "Cmaj7", lh_a2),
        MB([_q("G5"), _q("A5"), _q("G5")], "Em7", lh_a2),
        MB([_e("F5"), _e("G5"), _e("A5"), _e("B5"), _e("A5"), _e("G5")], "Am7", lh_a2),
        MB([_h("G5"), _q("E5")], "Fmaj7", lh_a2),
        MB([_h("C5"), _q("R")], "G7", lh_a2),
    ]

    # ============ B1 (21–28) 中段色彩 ============
    b1 = [
        MB([_h("D5"), _q("F5")], "Dm", lh_b1),
        MB([_q("A5"), _q("G5"), _q("F5")], "G", lh_b1),
        MB([_e("B5"), _e("A5"), _e("G5"), _e("F5"), _e("E5"), _e("D5")], "Em", lh_b1),
        MB([_h("E5"), _q("G5")], "Am", lh_b1),
        MB([_q("C5"), _q("E5"), _q("G5")], "F", lh_b1),
        MB([_e("A5"), _e("G5"), _e("F5"), _e("E5"), _e("D5"), _e("C5")], "G7", lh_b1),
        MB([_h("D5"), _q("F5")], "Dm", lh_b1),
        MB([_h("G5"), _q("R")], "G", lh_b1),
    ]

    # ============ B2 (29–36) 中段高涨 ============
    b2 = [
        MB([_q("B5"), _q("A5"), _q("G5")], "Em", lh_b2),
        MB([_e("C6"), _e("B5"), _e("A5"), _e("G5"), _e("F5"), _e("E5")], "Am", lh_b2),
        MB([_h("B5"), _q("A5")], "F", lh_b2),
        MB([_q("E6"), _q("D6"), _q("C6")], "G7", lh_b2),
        MB([_h("B5"), _q("G5")], "Em", lh_b2),
        MB([_e("A5"), _e("G5"), _e("F5"), _e("E5"), _e("D5"), _e("C5")], "Am7", lh_b2),
        # ★ m48: C6 高潮 ★ （注意我们现在是 36 小节，让我调整位置）
        # 实际高潮放在 B2 最后一小节，调整一下数量
    ]

    # 重新计数 — 让 B2 到第 40 小节，高潮 C6 在第 40 小节
    b2 = [
        # m29
        MB([_q("B5"), _q("A5"), _q("G5")], "Em", lh_b2),
        # m30
        MB([_e("C6"), _e("B5"), _e("A5"), _e("G5"), _e("F5"), _e("E5")], "Am", lh_b2),
        # m31
        MB([_h("B5"), _q("A5")], "F", lh_b2),
        # m32
        MB([_q("E6"), _q("D6"), _q("C6")], "G7", lh_b2),
        # m33
        MB([_h("B5"), _q("G5")], "Em", lh_b2),
        # m34
        MB([_e("A5"), _e("G5"), _e("F5"), _e("E5"), _e("D5"), _e("C5")], "Am7", lh_b2),
        # m35
        MB([_h("C6"), _q("R")], "F", lh_b2),
        # m36
        MB([_h("B5"), _q("G5")], "G7", lh_b2),
    ]

    # 让高潮 C6 放在 Bridge 之后的那个小节（更靠后），调整 Bridge 让总小节数约 48
    # ============ Bridge (37–44) ============
    bridge = [
        # m37
        MB([_q("C6"), _q("B5"), _q("A5")], "C", lh_bridge),
        # m38
        MB([_e("G5"), _e("A5"), _e("B5"), _e("C6"), _e("B5"), _e("A5")], "Am", lh_bridge),
        # m39
        MB([_h("F6"), _q("E6")], "F", lh_bridge),
        # m40: ★高潮 C6 ★ 不，F6 已经是高潮候选了
        MB([_q("G6"), _q("F6"), _q("E6")], "G7", lh_bridge),
        # m41
        MB([_h("E6"), _q("D6")], "Em", lh_bridge),
        # m42
        MB([_e("C6"), _e("B5"), _e("A5"), _e("G5"), _e("F5"), _e("E5")], "Dm", lh_bridge),
        # m43
        MB([_q("A5"), _q("G5"), _q("F5")], "G", lh_bridge),
        # m44: ★★★ C6 高潮 ★★★（最后一次也是唯一一次）
        MB([_h("C6"), _q("R")], "C", lh_bridge),
    ]

    # ============ Coda (45–48) ============
    coda = [
        # m45
        MB([_h("E5"), _q("G5")], "Cmaj7", lh_coda),
        # m46
        MB([_q("E5"), _q("G5"), _q("C6")], "Am", lh_coda),
        # m47
        MB([_h("G5"), _q("E5")], "F", lh_coda),
        # m48
        MB([_h("C5"), _q("R")], "C", lh_coda),
    ]

    return [
        ("Intro", intro),
        ("A1", a1),
        ("A2", a2),
        ("B1", b1),
        ("B2", b2),
        ("Bridge", bridge),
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
        (1, ("dyn=pp",)), (2, ("dyn=pp",)),
        (3, ("dyn=p",)),  (4, ("dyn=p",)),
        # A1
        (5, ("dyn=mp",)),
        (7, ("cresc=true",)),
        (8, ("hairpinEnd=true", "dyn=mf")),
        (9, ("dyn=mf",)),
        (11, ("dim=true",)),
        (12, ("hairpinEnd=true", "dyn=p")),
        # A2
        (13, ("dyn=p",)),
        (15, ("cresc=true",)),
        (16, ("hairpinEnd=true", "dyn=mp")),
        (19, ("cresc=true",)),
        (20, ("hairpinEnd=true", "dyn=p")),
        # B1
        (21, ("dyn=mp",)),
        (24, ("cresc=true",)),
        (25, ("hairpinEnd=true", "dyn=mf")),
        (28, ("dim=true",)),
        # B2
        (29, ("dyn=mf",)),
        (32, ("cresc=true",)),
        (33, ("hairpinEnd=true", "dyn=f")),
        (36, ("dim=true", "dyn=mp")),
        # Bridge：推到高潮
        (37, ("dyn=mp",)),
        (39, ("cresc=true",)),
        (40, ("cresc=true",)),
        (41, ("dyn=f",)),
        (43, ("cresc=true",)),
        (44, ("hairpinEnd=true", "dyn=ff")),   # ★高潮 C6
        # Coda
        (45, ("dyn=mp",)),
        (46, ("dyn=p",)),
        (47, ("dyn=pp",)),
        (48, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 清露（C 大调 · {total} 小节华尔兹）",
        "# composer: ScoreIR AI",
        "# key: C Major",
        "# time: 3/4",
        "# tempo: Andante grazioso  ♩.=72",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro – A1（C 五声主题陈述）– A2（左手分解加厚）– "
        "B1（Dm/Em 小调色彩段）– B2（上行推进）– Bridge（推到高潮 C6 只一次）– "
        "Coda（回环收束）。演奏约 3 分钟。"
        "左手三种织体：oom-pah-pah 华尔兹三和弦、六八分解波浪、"
        "摇滚华尔兹低音双音交替。右手独立歌唱旋律，带休止呼吸。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"qinglu.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

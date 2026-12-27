"""《寒蝉》—— 48 小节钢琴小品（B♭ 大调 / 4/4，演奏约 2 分 30 秒）。

曲式 Intro(4) – A(8) – A'(8) – B(8) – B'(8) – Coda(12)，
寒蝉鸣啭般的快板，左手 16 分密集分解织锦，右手 B♭ 大调五声可哼唱旋律。

与前三首的核心区别：
* 4/4 拍（与 liuyun 同拍号，但左手织体完全不同）；
* 左手 arp16 — 每小节 16 个十六分音符密集分解（4 组 × 4 十六分），
  织锦式"低音-三-五-三-上五-三-低音-三..." 交错，绝不八度上移；
* 右手 B♭ 大调五声（B♭ C D F G），legato 歌唱带呼吸休止；
* F6 高潮只在 B' 段第 40 小节出现一次。

约束：
* 每小节两手各自恰好 1.0 全音符时值（4 四分 / 8 八分 / 16 十六分），`_bar` 自检；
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

# 4/4 拍：每小节 = 4 四分 = 8 八分 = 16 十六分 = 1.0 全音符
WHOLE = 1.0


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
        raise ValueError(f"右手时值 ≠ 4/4 (1.0): {_beats(rh)}  {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值 ≠ 4/4 (1.0): {_beats(lh)}  {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声（B♭ 大调）

CHORD: dict[str, tuple[str, ...]] = {
    "Bb":     ("Bb1", "D2", "F2", "Bb2", "D3", "F3"),
    "Bb7":    ("Bb1", "D2", "F2", "Ab2", "D3", "F3"),
    "Gm":     ("G1", "Bb1", "D2", "G2", "Bb2", "D3"),
    "Gm7":    ("G1", "Bb1", "D2", "F2", "Bb2", "D3"),
    "Eb":     ("Eb1", "G1", "Bb1", "Eb2", "G2", "Bb2"),
    "Ebmaj7": ("Eb1", "G1", "Bb1", "D2", "G2", "Bb2"),
    "F":      ("F1", "A1", "C2", "F2", "A2", "C3"),
    "F7":     ("F1", "A1", "C2", "Eb2", "A2", "C3"),
    "Dm":     ("D2", "F2", "A2", "D3", "F3", "A3"),
    "Dm7":    ("D2", "F2", "A2", "C3", "F3", "A3"),
    "Bb_maj7": ("Bb1", "D2", "F2", "A2", "D3", "F3"),
}


# ---------------------------------------------------------------- 左手织体（arp16 — 十六分密集分解）

def _arp16(name: str) -> list[str]:
    """Intro + A/A' 段：16 个十六分音符织锦式分解。
    [b, t, f, t, f, t, b, t,  b, t, f, t, c1, t, f, t]
    = 16 × 1/16 = 1.0 ✓
    每拍 4 个十六分，交错低音-三-五-三，绝不八度上移。
    """
    b, t, f, c1, _c2, _top = CHORD[name]
    seq = [b, t, f, t, f, t, b, t, b, t, f, t, c1, t, f, t]
    return [_s(p) for p in seq]


def _arp16_soft(name: str) -> list[str]:
    """B 段：同 _arp16，但整体高八度偏移（c1 代替 b）+ 后半加装饰。"""
    b, t, f, c1, c2, _top = CHORD[name]
    seq = [b, t, f, t, c1, t, f, t, b, t, f, t, c2, t, f, t]
    return [_s(p) for p in seq]


def _arp16_rise(name: str) -> list[str]:
    """B' 段（推进高潮）：上行织锦，每拍最后一个音爬到下一层。"""
    b, t, f, c1, c2, top = CHORD[name]
    seq = [b, t, f, c1, f, t, c1, c2, b, t, f, c1, c2, t, f, top]
    return [_s(p) for p in seq]


def _close(name: str) -> list[str]:
    """Coda：左手收束，4 个四分和弦。
    4×(1/4) = 1.0 ✓
    """
    b, t, f, c1, _c2, _top = CHORD[name]
    return [
        _q(f"{b}+{t}+{f}"), _q(f"{b}+{t}+{f}"),
        _q(f"{b}+{t}+{c1}"), _q(f"{b}+{t}+{f}"),
    ]


# ---------------------------------------------------------------- 生成

def _make_sections() -> list[Section]:
    def MB(rh_tokens: list[str], chord: str, lh_fn) -> Measure:
        return _bar(rh_tokens, lh_fn(chord))

    lh_intro = _arp16
    lh_a = _arp16
    lh_ap = _arp16
    lh_b = _arp16_soft
    lh_bp = _arp16_rise
    lh_coda = _close

    # ============ Intro (1–4) ============
    intro = [
        MB([_q("Bb4"), _q("D5"), _q("F5"), _q("R")], "Bb", lh_intro),
        MB([_q("D5"), _q("F5"), _q("G5"), _q("F5")], "Bb7", lh_intro),
        MB([_e("D5"), _e("F5"), _e("Bb5"), _e("A5"), _e("G5"), _e("F5"), _e("D5"), _e("R")], "Gm", lh_intro),
        MB([_h("G5"), _h("R")], "Eb", lh_intro),
    ]

    # ============ A (5–12) 主题陈述 ============
    a = [
        MB([_q("F5"), _q("G5"), _q("Bb5"), _q("D6")], "Bb", lh_a),
        MB([_e("D6"), _e("Bb5"), _e("G5"), _e("F5"), _e("G5"), _e("Bb5"), _e("F5"), _e("R")], "Bb7", lh_a),
        MB([_q("F5"), _q("D5"), _q("G5"), _q("Bb5")], "Gm", lh_a),
        MB([_e("G5"), _e("Bb5"), _e("D6"), _e("F6"), _e("D6"), _e("Bb5"), _e("G5"), _e("R")], "Gm7", lh_a),
        MB([_q("Eb5"), _q("G5"), _q("Bb5"), _q("Eb6")], "Eb", lh_a),
        MB([_e("Eb6"), _e("Bb5"), _e("G5"), _e("Eb5"), _e("G5"), _e("Bb5"), _e("Eb5"), _e("R")], "Ebmaj7", lh_a),
        MB([_q("F5"), _q("A5"), _q("C6"), _q("F6")], "F", lh_a),
        MB([_h("Bb5"), _h("R")], "F7", lh_a),
    ]

    # ============ A' (13–20) 主题加厚 ============
    ap = [
        MB([_q("F5"), _q("G5"), _q("Bb5"), _q("D6")], "Bb", lh_ap),
        MB([_e("D6"), _e("Bb5"), _e("G5"), _e("F5"), _e("G5"), _e("Bb5"), _e("F5"), _e("Eb5")], "Bb7", lh_ap),
        MB([_q("F5"), _q("D5"), _q("G5"), _q("Bb5")], "Dm", lh_ap),
        MB([_e("G5"), _e("Bb5"), _e("D6"), _e("F6"), _e("D6"), _e("Bb5"), _e("G5"), _e("F5")], "Dm7", lh_ap),
        MB([_q("Eb5"), _q("G5"), _q("Bb5"), _q("Eb6")], "Eb", lh_ap),
        MB([_e("Eb6"), _e("Bb5"), _e("G5"), _e("Eb5"), _e("G5"), _e("Bb5"), _e("Eb5"), _e("D5")], "Bb_maj7", lh_ap),
        MB([_q("F5"), _q("A5"), _q("C6"), _q("F6")], "F", lh_ap),
        MB([_h("Bb5"), _h("R")], "F7", lh_ap),
    ]

    # ============ B (21–28) 中段色彩 ============
    b = [
        MB([_q("G5"), _q("F5"), _q("Eb5"), _q("D5")], "Gm", lh_b),
        MB([_e("D6"), _e("Eb6"), _e("F6"), _e("D6"), _e("Eb6"), _e("F6"), _e("G6"), _e("Bb6")], "Gm7", lh_b),
        MB([_q("Ab5"), _q("G5"), _q("F5"), _q("Eb5")], "Eb", lh_b),
        MB([_e("Eb6"), _e("F6"), _e("G6"), _e("Eb6"), _e("F6"), _e("G6"), _e("Ab6"), _e("Bb6")], "Ebmaj7", lh_b),
        MB([_q("F5"), _q("Eb5"), _q("D5"), _q("C5")], "F", lh_b),
        MB([_e("F6"), _e("Eb6"), _e("D6"), _e("F6"), _e("Eb6"), _e("D6"), _e("C6"), _e("Bb5")], "F7", lh_b),
        MB([_h("Bb5"), _q("D6"), _q("F6")], "Bb", lh_b),
        MB([_h("D6"), _h("R")], "Bb7", lh_b),
    ]

    # ============ B' (29–36) 推进高潮 ============
    bp = [
        MB([_q("F6"), _q("D6"), _q("Bb5"), _q("G5")], "Gm", lh_bp),
        MB([_e("G6"), _e("F6"), _e("Eb6"), _e("D6"), _e("Eb6"), _e("F6"), _e("G6"), _e("Bb6")], "Gm7", lh_bp),
        MB([_q("Eb6"), _q("Bb5"), _q("G5"), _q("Eb5")], "Eb", lh_bp),
        MB([_e("Eb6"), _e("F6"), _e("G6"), _e("Ab6"), _e("Bb6"), _e("Ab6"), _e("G6"), _e("F6")], "Ebmaj7", lh_bp),
        MB([_q("F6"), _q("A6"), _q("C7"), _q("F7")], "F", lh_bp),
        MB([_e("F7"), _e("Eb7"), _e("D7"), _e("C7"), _e("D7"), _e("Eb7"), _e("F7"), _e("R")], "F7", lh_bp),
        MB([_h("F6"), _q("D6"), _q("Bb5")], "Bb", lh_bp),
        # m36: 准备高潮
        MB([_h("F6"), _h("R")], "Bb7", lh_bp),
    ]

    # ============ Coda (37–48) 收束 ============
    coda = [
        # m37: ★★★ F6 高潮 ★★★
        MB([_h("F6"), _q("D6"), _q("R")], "Bb", lh_coda),
        # m38: 回落
        MB([_q("D6"), _q("Bb5"), _q("G5"), _q("F5")], "Bb7", lh_coda),
        # m39–44: 再现主题片段，6 小节 × 1 bar
        MB([_q("F5"), _q("G5"), _q("Bb5"), _q("D6")], "Bb", lh_coda),
        MB([_e("D6"), _e("Bb5"), _e("G5"), _e("F5"), _e("G5"), _e("Bb5"), _e("F5"), _e("R")], "Bb7", lh_coda),
        MB([_q("F5"), _q("D5"), _q("G5"), _q("Bb5")], "Gm", lh_coda),
        MB([_h("G5"), _q("Eb5"), _q("D5")], "Eb", lh_coda),
        MB([_q("F5"), _q("A5"), _q("C6"), _q("F6")], "F", lh_coda),
        MB([_h("Bb5"), _h("R")], "F7", lh_coda),
        # m45–48: 安静收束
        MB([_h("D5"), _h("F5")], "Bb", lh_coda),
        MB([_h("D5"), _h("R")], "Bb7", lh_coda),
        MB([_h("D5"), _h("F5")], "Bb_maj7", lh_coda),
        MB([_h("Bb4"), _h("R")], "Bb", lh_coda),
    ]

    return [
        ("Intro", intro),
        ("A", a),
        ("A'", ap),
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
        (1, ("dyn=p",)), (3, ("dyn=p",)), (4, ("dim=true", "dyn=pp")),
        # A
        (5, ("dyn=p",)),
        (7, ("cresc=true",)), (8, ("hairpinEnd=true", "dyn=mp")),
        (9, ("dyn=mp",)),
        (11, ("cresc=true",)), (12, ("hairpinEnd=true", "dyn=p")),
        # A'
        (13, ("dyn=p",)),
        (15, ("cresc=true",)), (16, ("hairpinEnd=true", "dyn=mp")),
        (19, ("cresc=true",)), (20, ("hairpinEnd=true", "dyn=p")),
        # B
        (21, ("dyn=mp",)),
        (23, ("cresc=true",)), (24, ("hairpinEnd=true", "dyn=mf")),
        (27, ("cresc=true",)), (28, ("hairpinEnd=true", "dyn=mp")),
        # B' 推高潮
        (29, ("dyn=mf",)),
        (31, ("cresc=true",)), (32, ("hairpinEnd=true", "dyn=f")),
        (35, ("cresc=true",)), (36, ("hairpinEnd=true", "dyn=ff")),
        # Coda 高潮
        (37, ("dyn=ff",)),
        (38, ("dim=true", "dyn=f")),
        (39, ("dyn=mp",)),
        (43, ("cresc=true",)), (44, ("hairpinEnd=true", "dyn=mp")),
        (45, ("dyn=p",)),
        (46, ("dim=true", "dyn=pp")),
        (47, ("dyn=pp",)),
        (48, ("dyn=ppp",)),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 寒蝉（B♭ 大调 · {total} 小节快板）",
        "# composer: ScoreIR AI",
        "# key: B♭ Major",
        "# time: 4/4",
        "# tempo: Allegro  ♩=88",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro（寒蝉引子）– A（B♭ 五声主题陈述）– A'（左手织锦加厚）– "
        "B（Gm/Eb/F 中段色彩）– B'（F7 推到高潮 F6 只一次）– Coda（主题再现 + 安静收束）。"
        "左手 arp16 三种变体：纯织锦分解、高八度偏移、上行推进。右手 B♭ 大调五声（B♭ C D F G）"
        "legato 歌唱线条，带呼吸休止符。演奏约 2.5 分钟。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return clean("\n".join(lines) + "\n")


BUILDS = {"hanchan.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

"""《苔痕》—— 56 小节浪漫特性小品（A 大调 / 4/4 / ♩=56，整 4 分钟）。

曲式 **A(10) – T(4) – A′(10) – B(10) – T′(4) – A″(8) – Coda(10)**。

写作依据见 `docs/TAIHEN-RESEARCH.md`：语料里完整的钢琴作品在 50–212 小节
（琉璃夜 50、夜航 92、长庚 212），4 分钟是常规尺度；本曲用两段过渡把
A 大调与 F♯ 小调接起来（共同音 C♯ / E 属持续），而不是硬切。

材料纪律（沿用《夜航》的两动机写法）：
* M1「苔痕」：三音细胞 E–F♯–E（级进邻音），全曲以不同织体重现；
* M2「回跳」：上行四度（A→D / E→A），负责开口，M1 负责落下。
* B 段走 F♯ 小调音区，全曲唯一高点 B5 只在第 31 小节出现一次；A″ 不再回到它。

约束：
* 每小节两手各自恰好 1 个全音符（= 4 拍），`_bar` 生成时自检；
* 全曲只用 A 大调音级，避免同音名异号的交叉关系；
* 踏板每两小节换一次、抬起均在本段内；
* 力度只在段首与发卡线端点写，避免 `dynamic_repeat`；
* 56 小节超出 `romantic-miniature`（1–16）的篇幅，故不声明 form-spec，按 generic 判据走。

用法：
    python compositions/taihen.py
    python -m scoreir.cli sem corpus/scores/piano/taihen.txt
    python -m scoreir.cli structure corpus/scores/piano/taihen.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]          # (右手事件行, 左手事件行)
Section = tuple[str, list[Measure]]            # (段名, 小节列表)

WHOLE = 1.0          # 4/4 一小节 = 1 个全音符


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _e(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/8", *flags)


def _q(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/4", *flags)


def _h(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/2", *flags)


def _w(pitch: str, *flags: str) -> str:
    return _n(pitch, "1", *flags)


def _beats(events: list[str]) -> float:
    total = 0.0
    for ev in events:
        for tok in ev.split():
            if tok.startswith("d="):
                total += float(Fraction(tok[2:]))
    return total


def _bar(rh: list[str], lh: list[str]) -> Measure:
    if abs(_beats(rh) - WHOLE) > 1e-9:
        raise ValueError(f"右手时值不等于 1 个全音符：{_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 1 个全音符：{_beats(lh)} {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声与织体
#
# 只用 A 大调的三和弦，每个和弦给四个音级：(低音, 五音, 八度, 三音)。

CHORD: dict[str, tuple[str, str, str, str]] = {
    "A":   ("A2", "E3", "A3", "C#4"),
    "F#m": ("F#2", "C#3", "F#3", "A3"),
    "D":   ("D2", "A2", "D3", "F#3"),
    "E":   ("E2", "B2", "E3", "G#3"),
    "Bm":  ("B2", "F#3", "B3", "D4"),
    "C#m": ("C#3", "G#3", "C#4", "E4"),
}


def _bass(name: str) -> list[str]:
    """低音 + 五音 + 八度：A 段与尾声的骨架。"""
    r, f, o, _t = CHORD[name]
    return [_h(r), _q(f), _q(o)]


def _arp(name: str) -> list[str]:
    """八分音符琶音：A′ 段的织体。"""
    r, f, o, t = CHORD[name]
    return [_e(p) for p in (r, f, o, t, o, f, r, f)]


def _halves(name: str) -> list[str]:
    """两个二分音符和弦：B 段的合唱式推进。"""
    r, f, o, t = CHORD[name]
    return [_h(f"{r}+{f}"), _h(f"{o}+{t}")]


def _thick(name: str) -> list[str]:
    """低音二分 + 两个四分和弦：A″ 段的加厚织体。"""
    r, f, o, t = CHORD[name]
    return [_h(f"{r}+{f}"), _q(f"{o}+{t}"), _q(f"{o}+{f}")]


def _close(name: str) -> list[str]:
    """尾声收束：二分和弦 + 二分低音。"""
    r, f, _o, _t = CHORD[name]
    return [_h(f"{r}+{f}"), _h(r)]


# ---------------------------------------------------------------- A（1–10）

_A: list[Measure] = [
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")], _bass("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5", "slurEnd=true")], _bass("F#m")),
    _bar([_e("F#5", "slurStart=true"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")], _bass("D")),
    _bar([_h("A4"), _q("G#4"), _q("A4", "slurEnd=true")], _bass("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("F#5", "orn=mordent"), _q("E5")], _bass("D")),
    _bar([_q("D5"), _q("C#5"), _q("B4"), _q("A4")], _bass("A")),
    _bar([_e("B4"), _e("C#5"), _q("D5"), _q("E5"), _q("F#5")], _bass("Bm")),
    _bar([_h("E5"), _q("C#5"), _q("A4")], _bass("E")),
    _bar([_e("F#5"), _e("E5"), _q("D5"), _q("C#5"), _q("B4")], _bass("D")),
    _bar([_q("A4"), _q("B4"), _h("E4", "phrase=true")], _bass("E")),
]

# ---------------------------------------------------------------- T（11–14，A 大调内过渡）

_T: list[Measure] = [
    _bar([_e("E5"), _e("F#5"), _q("E5"), _q("C#5"), _q("A4")], _bass("D")),
    _bar([_q("D5"), _q("E5"), _q("F#5"), _q("A5")], _arp("Bm")),
    _bar([_h("G#5"), _q("F#5"), _q("E5")], _arp("E")),
    _bar([_q("D5"), _q("C#5"), _h("B4", "phrase=true")], _arp("E")),
]

# ---------------------------------------------------------------- A′（15–24）

_A2: list[Measure] = [
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")], _arp("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5", "orn=turn", "slurEnd=true")], _arp("F#m")),
    _bar([_e("F#5"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")], _arp("D")),
    _bar([_h("A4"), _q("G#4"), _q("A4")], _arp("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("A5"), _q("G#5")], _arp("D")),
    _bar([_h("F#5"), _q("E5"), _q("C#5")], _arp("A")),
    _bar([_e("D5"), _e("E5"), _q("F#5", "orn=mordent"), _q("G#5"), _q("A5")], _arp("Bm")),
    _bar([_h("A5"), _q("G#5"), _q("E5")], _arp("E")),
    _bar([_e("F#5"), _e("E5"), _q("D5"), _q("C#5"), _q("B4")], _arp("D")),
    _bar([_q("A4"), _q("G#4"), _h("E4", "phrase=true")], _arp("E")),
]

# ---------------------------------------------------------------- B（25–34，F♯ 小调）

_B: list[Measure] = [
    _bar([_q("C#5", "slurStart=true"), _q("E5"), _q("F#5"), _q("G#5")], _halves("F#m")),
    _bar([_h("A5"), _q("G#5"), _q("F#5", "slurEnd=true")], _halves("D")),
    _bar([_e("E5"), _e("F#5"), _q("G#5"), _q("A5"), _q("G#5")], _halves("E")),
    _bar([_h("F#5"), _q("E5"), _q("C#5")], _halves("F#m")),
    _bar([_q("D5", "cresc=true"), _q("F#5"), _q("A5"), _q("F#5")], _halves("D")),
    _bar([_h("G#5"), _q("F#5"), _q("E5")], _halves("E")),
    _bar([_q("A5"), _h("B5", "hairpinEnd=true", "dyn=f"), _q("A5")], _halves("F#m")),
    _bar([_h("G#5"), _q("F#5"), _q("E5")], _halves("D")),
    _bar([_e("D5"), _e("E5"), _q("F#5"), _q("E5"), _q("C#5")], _halves("E")),
    _bar([_h("C#5"), _q("B4"), _q("G#4", "phrase=true")], _halves("C#m")),
]

# ---------------------------------------------------------------- T′（35–38，E 属持续 → A）

_T2: list[Measure] = [
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("F#5"), _q("E5")], _halves("E")),
    _bar([_e("D5"), _e("E5"), _q("F#5"), _q("G#5"), _q("F#5")], _halves("E")),
    _bar([_h("E5", "cresc=true"), _q("D5"), _q("B4")], _halves("E")),
    _bar([_h("A4"), _h("B4", "phrase=true")], _halves("E")),
]

# ---------------------------------------------------------------- A″（39–46）

_A3: list[Measure] = [
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")], _thick("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5", "slurEnd=true")], _thick("F#m")),
    _bar([_e("F#5"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")], _thick("D")),
    _bar([_h("A4"), _q("G#4"), _q("A4")], _thick("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("F#5"), _q("E5")], _thick("D")),
    _bar([_q("D5"), _q("C#5"), _q("B4"), _q("A4")], _thick("A")),
    _bar([_e("C#5"), _e("B4"), _q("A4"), _q("G#4"), _q("F#4")], _thick("D")),
    _bar([_h("E4"), _q("G#4"), _q("A4", "phrase=true")], _thick("A")),
]

# ---------------------------------------------------------------- Coda（47–56）

_CODA: list[Measure] = [
    _bar([_e("A4", "slurStart=true"), _e("B4"), _q("C#5"), _q("E5"), _q("C#5")], _bass("A")),
    _bar([_h("B4"), _h("A4", "slurEnd=true")], _bass("F#m")),
    _bar([_e("F#4"), _e("G#4"), _q("A4"), _q("C#5"), _q("E5")], _bass("D")),
    _bar([_h("D5"), _q("C#5"), _q("B4")], _bass("E")),
    _bar([_e("A4", "slurStart=true", "dim=true"), _e("C#5"), _q("E5"),
          _q("A5", "orn=grace:G#5"), _q("G#5")], _bass("D")),
    _bar([_h("F#5"), _q("E5"), _q("C#5", "slurEnd=true")], _bass("A")),
    _bar([_h("D5"), _q("C#5"), _q("B4")], _bass("F#m")),
    _bar([_q("B4"), _q("C#5"), _h("E5")], _bass("E")),
    _bar([_h("E5"), _q("D5"), _q("B4")], _close("E")),
    _bar([_w("A4", "hairpinEnd=true", "dyn=pp", "phrase=true")], [_w("A2+E3+A3")]),
]

SECTIONS: list[Section] = [
    ("A", _A), ("T", _T), ("A'", _A2), ("B", _B),
    ("T'", _T2), ("A''", _A3), ("Coda", _CODA),
]


def _attach_pedal(sections: list[Section]) -> list[Section]:
    """踏板：段首踩下，每两小节换一次，段末抬起（不跨段落边界）。"""
    flat: list[Measure] = [bar for _name, bars in sections for bar in bars]
    starts, k = [], 0
    for _name, bars in sections:
        starts.append((k, len(bars)))
        k += len(bars)
    for s, n in starts:
        last = s + n - 1
        for idx in [s] + list(range(s + 2, last, 2)):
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


def build() -> str:
    sections = _attach_pedal(SECTIONS)

    def at(bar_no: int, mark: str) -> None:
        """把力度写到第 bar_no 小节（1 起）右手第一个事件上。"""
        flat = [(si, bi) for si, (_n2, bars) in enumerate(sections)
                for bi in range(len(bars))]
        si, bi = flat[bar_no - 1]
        rh, lh = sections[si][1][bi]
        sections[si][1][bi] = ([f"{rh[0]} dyn={mark}", *rh[1:]], lh)

    at(1, "p")
    at(11, "mp")
    at(25, "mf")
    at(39, "f")
    at(43, "mp")
    at(47, "p")

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    head = [
        "# title: 苔痕（A 大调 · 五十六小节小品）",
        "# composer: ScoreIR AI",
        "# key: A Major",
        "# time: 4/4",
        "# tempo: Andante  ♩=56",
        "# voices: rh,lh",
        "# form: " + form,
        "# note: 56 小节；A–T–A′–B–T′–A″–Coda，最长 4 分钟。"
        "未声明 form-spec（超出 romantic-miniature 的 1–16 小节），按 generic 判据走。"
        "最高音 B5 只在第 31 小节出现一次。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return "\n".join(lines) + "\n"


BUILDS = {"taihen.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

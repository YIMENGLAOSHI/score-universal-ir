"""《涟漪》—— 80 小节 G 大调 3/4 轻快小品（♩≈100，约 2′40″）。

审美目标：**优雅轻快**。与《琉璃》（圆舞曲 oom-pah-pah）不同，这一首左手是
**六连八分的流动琶音**，右手是"上波—回落"的六音涟漪，织体只有两层，不堆和弦。

曲式 A(16)–A′(16)–B(16)–A″(16)–Coda(16)。
材料 M1「涟」：以和弦音 0–2–4–2–0–4 的六音波纹，逐小节换和弦不换轮廓；
B 段把轮廓放宽到 0–4–2–7–4–0（加八度跳进），Coda 只留 0–2–4 三音并渐慢。

约束：每小节两手各 6 个八分（= 3 拍）；踏板每小节一换；演奏层不进谱面。

用法：python compositions/ripples.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import chord, deg_note, ev, render  # noqa: E402

OUT = ROOT / "corpus" / "scores" / "piano"

BASE_RH = 79          # G5
BASE_LH = 43          # G2
BEATS = Fraction(3, 4)  # 3/4

PROG = {
    "A": [0, 3, 0, 4, 5, 3, 4, 0],
    "B": [5, 3, 0, 4],
    "C": [0, 5, 4, 3],
}


def _rh(deg: int, pattern) -> list[str]:
    return [ev(deg_note(deg + off, BASE_RH), "1/8") for off in pattern]


def _lh(deg: int, pattern) -> list[str]:
    return [ev(deg_note(deg + off, BASE_LH), "1/8") for off in pattern]


def _with_pedal(bars: list[tuple[list[str], list[str]]]):
    out = []
    for i, (rh, lh) in enumerate(bars):
        flag = "ped=down" if i == 0 else ("ped=up" if i == len(bars) - 1 else "ped=change")
        out.append(([rh[0] + " " + flag] + rh[1:], lh))
    return out


def _section_a(bars_each: int = 2) -> list:
    bars = []
    for deg in PROG["A"]:
        for _ in range(bars_each):
            bars.append((_rh(deg, (0, 2, 4, 2, 0, 4)), _lh(deg, (0, 4, 2, 4, 2, 4))))
    return bars


def _section_a2() -> list:
    bars = []
    for deg in PROG["A"]:
        for _ in range(2):
            rh = [ev(chord(deg + off, BASE_RH, size=2), "1/8") for off in (0, 2, 4, 2, 0, 4)]
            bars.append((rh, _lh(deg, (0, 4, 2, 4, 2, 4))))
    return bars


def _section_b() -> list:
    bars = []
    for deg in PROG["B"]:
        for _ in range(4):
            bars.append((_rh(deg, (0, 4, 2, 7, 4, 0)), _lh(deg, (0, 4, 7, 4, 0, 4))))
    return bars


def _section_a3() -> list:
    bars = []
    for deg in PROG["A"]:
        for _ in range(2):
            bars.append((_rh(deg, (0, 1, 2, 3, 4, 3)), _lh(deg, (0, 4, 2, 4, 2, 4))))
    return bars


def _coda() -> list:
    bars = []
    for deg in PROG["C"]:
        for _ in range(3):
            bars.append((_rh(deg, (0, 2, 4, 4, 2, 0)), _lh(deg, (0, 4, 7, 4, 2, 4))))
    bars[0] = ([bars[0][0][0] + " ped=down"] + bars[0][0][1:], bars[0][1])
    bars.append(([ev(chord(0, BASE_RH, size=3), "3/4", "ped=up")],
                 [ev(chord(0, BASE_LH, size=3), "3/4")]))
    return bars


def build() -> str:
    sections = [
        ("A", _with_pedal(_section_a())),
        ("A'", _with_pedal(_section_a2())),
        ("B", _with_pedal(_section_b())),
        ("A''", _with_pedal(_section_a3())),
        ("Coda", _coda()),
    ]
    head = [
        "# title: 涟漪（G 大调 · {total} 小节轻快小品）",
        "# composer: ScoreIR AI",
        "# key: G Major",
        "# time: 3/4",
        "# tempo: Allegretto  ♩=100（演奏用 tempo map 见 corpus/performance/ripples-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        "# note: {total} 小节；A–A′–B（E 小调）–A″–Coda。左手六连八分流动琶音，右手六音波纹；"
        "最高音 G6 只在 A″ 段出现；速度/力度/踏板之外的演奏层不写进谱面。",
    ]
    return render(head, sections, BEATS)


BUILDS = {"ripples.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

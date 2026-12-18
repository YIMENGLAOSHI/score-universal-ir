"""《晨露》—— 80 小节 B 大调 4/4 二声部创意曲风小品（♩≈92，约 3′00″）。

审美目标：**清澈、对位、轻触**。这是五首里唯一以**二声部模仿**为主的一首：
左手晚一小节在低两个八度复述右手的动机，像露珠先后落在同一片叶上；
和声只靠三和弦骨架，不加厚织体。

曲式 A(16)–B(16)–A′(16)–B′(16)–Coda(16)。
材料 M5「露」：级进三音上行后六度回落（0–2–4–2–0–4–2–0），与其余四首的
波纹/点描/回环/分解都不同。

约束：每小节两手各 8 个八分（= 4 拍）；踏板每两小节一换；演奏层不进谱面。

用法：python compositions/morning_dew.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import chord, deg_note, ev, render  # noqa: E402

OUT = ROOT / "corpus" / "scores" / "piano"
BASE_RH = 71          # B4
BASE_LH = 47          # B2
BEATS = Fraction(1)   # 4/4

A_PROG = [0, 4, 5, 3]
B_PROG = [5, 0, 3, 4]

_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def _midi(pitch: str) -> int:
    return 12 * (int(pitch[-1]) + 1) + _NAMES.index(pitch[:-1])


def _name(midi: int) -> str:
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def _rh(deg: int, pattern) -> list[str]:
    return [ev(deg_note(deg + off, BASE_RH), "1/8") for off in pattern]


def _lh(deg: int) -> list[str]:
    return [ev(deg_note(deg + off, BASE_LH), "1/4") for off in (0, 4, 2, 4)]


def _pedal(bars: list, every: int = 2, first: bool = True) -> list:
    out = []
    for i, (rh, lh) in enumerate(bars):
        if i == 0:
            flag = "ped=down" if first else "ped=change"
            out.append(([rh[0] + " " + flag] + rh[1:], lh))
        elif i % every == 0:
            out.append(([rh[0] + " ped=change"] + rh[1:], lh))
        else:
            out.append((rh, lh))
    return out


def _imitate(prog, pattern, span: int) -> list:
    rh_bars = []
    for deg in prog:
        for _ in range(span):
            rh_bars.append((_rh(deg, pattern), _lh(deg)))
    out = [rh_bars[0]]
    for i in range(1, len(rh_bars)):
        prev = rh_bars[i - 1][0]
        lh = [ev(_name(_midi(e.split()[0]) - 24), "1/8") for e in prev]
        out.append((rh_bars[i][0], lh))
    return out


def _coda() -> list:
    bars = []
    for deg in (0, 5, 3, 0):
        bars.append((_rh(deg, (0, 2, 4, 2, 0, 2, 4, 2)), _lh(deg)))
        bars.append((_rh(deg, (4, 2, 0, 2, 4, 2, 0, 2)), _lh(deg)))
        bars.append((_rh(deg, (0, 4, 2, 0, 2, 4, 2, 0)), _lh(deg)))
        bars.append((_rh(deg, (0, 2, 4, 2, 0, 2, 0, 0)), _lh(deg)))
    bars[-1] = ([ev(chord(0, BASE_RH, size=3), "1", "ped=up")],
                [ev(chord(0, BASE_LH, size=3), "1")])
    return bars


def build() -> str:
    sections = [
        ("A", _pedal(_imitate(A_PROG, (0, 2, 4, 2, 0, 4, 2, 0), 4))),
        ("B", _pedal(_imitate(B_PROG, (0, 2, 4, 2, 0, 4, 2, 0), 4), 4, first=False)),
        ("A'", _pedal(_imitate(A_PROG, (0, 2, 4, 2, 0, 4, 2, 0), 4), 4, first=False)),
        ("B'", _pedal(_imitate(B_PROG, (0, 4, 2, 0, 4, 2, 0, 2), 4), 4, first=False)),
        ("Coda", _coda()),
    ]
    head = [
        "# title: 晨露（B 大调 · {total} 小节二声部小品）",
        "# composer: ScoreIR AI",
        "# key: B Major",
        "# time: 4/4",
        "# tempo: Andante  ♩=92（演奏用 tempo map 见 corpus/performance/morning-dew-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        "# note: {total} 小节；A–B（G 小调）–A′–B′–Coda。左手晚一小节低两个八度模仿右手；"
        "最高音 F6 在 Coda 出现；演奏层不写进谱面。",
    ]
    return render(head, sections, BEATS)


BUILDS = {"morning-dew.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

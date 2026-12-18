"""《风铃》—— 72 小节 A 大调 6/8 轻盈小品（附点四分 ≈ 60，约 2′40″）。

审美目标：**透明、摇曳、有回声**。6/8 的六连音分解像风铃相互碰撞；A′ 段让左手
晚一小节模仿右手（卡农式回声），是最薄的一首——左手大部分时间只留根音与五度。

曲式 A(16)–B(16)–A′(24)–Coda(16)。
材料 M4「铃」：上行四音后回落（0–2–4–7–4–2），B 段移高到 F♯ 小调并改为 0–4–2–7。

约束：每小节两手各 6 个八分（= 3 拍）；踏板每两小节一换；演奏层不进谱面。

用法：python compositions/wind_chime.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import chord, deg_note, ev, render  # noqa: E402

OUT = ROOT / "corpus" / "scores" / "piano"
BASE_RH = 81          # A5
BASE_LH = 45          # A2
BEATS = Fraction(3, 4)  # 6/8

A_PROG = [0, 5, 3, 4]
B_PROG = [5, 0, 4, 3]


def _rh(deg: int, pattern) -> list[str]:
    return [ev(deg_note(deg + off, BASE_RH), "1/8") for off in pattern]


def _lh(deg: int) -> list[str]:
    return [ev(deg_note(deg, BASE_LH), "3/8"), ev(deg_note(deg + 4, BASE_LH), "3/8")]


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


def _section(prog, pattern, span: int) -> list:
    out = []
    for deg in prog:
        for _ in range(span):
            out.append((_rh(deg, pattern), _lh(deg)))
    return out


def _canon(prog, pattern, span: int) -> list:
    """右手原样，左手晚一小节在下两个八度回声。"""
    rh_bars = _section(prog, pattern, span)
    out = []
    first = rh_bars[0][0]
    echo = [ev(deg_note(0, BASE_LH), "3/8"), ev(deg_note(4, BASE_LH), "3/8")]
    out.append((first, echo))
    for i in range(1, len(rh_bars)):
        prev = rh_bars[i - 1][0]
        lh = []
        for e in prev:
            pitch = e.split()[0]
            midi = _to_midi(pitch)
            lh.append(ev(_name(midi - 24), "1/8"))
        out.append((rh_bars[i][0], lh))
    return out


_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def _base(pitch: str) -> int:
    return 12 * (int(pitch[-1]) + 1) + _NAMES.index(pitch[:-1])


def _to_midi(pitch: str) -> int:
    return _base(pitch)


def _name(midi: int) -> str:
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def _coda() -> list:
    bars = []
    for deg in (4, 3, 0, 0):
        bars.append((_rh(deg, (0, 2, 4, 7, 4, 2)), _lh(deg)))
        bars.append((_rh(deg, (7, 4, 2, 0, 2, 4)), _lh(deg)))
    bars.append(([ev(chord(0, BASE_RH, size=3), "3/4", "ped=up")],
                 [ev(chord(0, BASE_LH, size=3), "3/4")]))
    return bars


def build() -> str:
    sections = [
        ("A", _pedal(_section(A_PROG, (0, 2, 4, 7, 4, 2), 4))),
        ("B", _pedal(_section(B_PROG, (0, 4, 2, 7, 4, 2), 4), 4, first=False)),
        ("A'", _pedal(_canon(A_PROG, (0, 2, 4, 7, 4, 2), 6), 4, first=False)),
        ("Coda", _coda()),
    ]
    head = [
        "# title: 风铃（A 大调 · {total} 小节 6/8 小品）",
        "# composer: ScoreIR AI",
        "# key: A Major",
        "# time: 6/8",
        "# tempo: Andante  ♩.=60（演奏用 tempo map 见 corpus/performance/wind-chime-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        "# note: {total} 小节；A–B（F♯ 小调）–A′（左手晚一小节卡农回声）–Coda。"
        "右手六音分解、左手根音与五度；演奏层不写进谱面。",
    ]
    return render(head, sections, BEATS)


BUILDS = {"wind-chime.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

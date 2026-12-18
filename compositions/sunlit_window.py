"""《晴窗》—— 96 小节 D 大调 2/4 轻快小品（♩≈126，约 2′20″）。

审美目标：**明快、跃动、不厚重**。2/4 的短句结构，右手四音一组的小跳回环，
左手只走"根音—五度"两拍，像窗台上跳跃的光斑；与《锦瑟》的 9/8 长句、《长明》的
四拍铺陈都不一样。

曲式 A(24)–B(24)–A′(24)–C(16)–Coda(8)。
材料 M3「跳」：二度上行接四度回落（0–2–4–2），A′ 段改成双音，C 段移到下属调。

约束：每小节两手各 2 拍；踏板每四小节一换；演奏层不进谱面。

用法：python compositions/sunlit_window.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import chord, deg_note, ev, render  # noqa: E402

OUT = ROOT / "corpus" / "scores" / "piano"
BASE_RH = 74          # D5
BASE_LH = 38          # D2
BEATS = Fraction(1, 2)  # 2/4

A_PROG = [0, 4, 5, 3]
B_PROG = [5, 3, 0, 4]
C_PROG = [3, 0, 4, 5]


def _rh(deg: int, pattern, dyad: bool = False) -> list[str]:
    if dyad:
        return [ev(chord(deg + off, BASE_RH, size=2), "1/8") for off in pattern]
    return [ev(deg_note(deg + off, BASE_RH), "1/8") for off in pattern]


def _lh(deg: int) -> list[str]:
    return [ev(deg_note(deg + off, BASE_LH), "1/4") for off in (0, 4)]


def _bars(prog, pattern, span: int, dyad: bool = False) -> list:
    out = []
    for deg in prog:
        for _ in range(span):
            out.append((_rh(deg, pattern, dyad), _lh(deg)))
    return out


def _pedal(bars: list, every: int = 4, first: bool = True) -> list:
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


def _coda() -> list:
    bars = []
    for deg in (3, 0, 4, 0):
        bars.append((_rh(deg, (0, 2, 4, 2)), _lh(deg)))
        bars.append((_rh(deg, (4, 2, 0, 2)), _lh(deg)))
    bars[-1] = ([ev(chord(0, BASE_RH, size=3), "1/2", "ped=up")], [ev(chord(0, BASE_LH, size=2), "1/2")])
    return bars


def build() -> str:
    sections = [
        ("A", _pedal(_bars(A_PROG, (0, 2, 4, 2), 6))),
        ("B", _pedal(_bars(B_PROG, (0, 2, 4, 5), 6), 4, first=False)),
        ("A'", _pedal(_bars(A_PROG, (0, 2, 4, 2), 6, dyad=True), 4, first=False)),
        ("C", _pedal(_bars(C_PROG, (0, 4, 2, 4), 4), 4, first=False)),
        ("Coda", _coda()),
    ]
    head = [
        "# title: 晴窗（D 大调 · {total} 小节 2/4 小品）",
        "# composer: ScoreIR AI",
        "# key: D Major",
        "# time: 2/4",
        "# tempo: Vivace  ♩=126（演奏用 tempo map 见 corpus/performance/sunlit-window-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        "# note: {total} 小节；A–B（B 小调）–A′（双音）–C（G 大调）–Coda。右手四音回环、"
        "左手根音—五度；演奏层不写进谱面。",
    ]
    return render(head, sections, BEATS)


BUILDS = {"sunlit-window.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

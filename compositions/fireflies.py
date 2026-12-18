"""《流萤》—— 72 小节 E 小调 4/4 轻快小品（♩≈116，约 2′30″）。

审美目标：**轻、闪、流动**。右手在高音区做八分"萤火"点描（0–2–4–2 的窄幅回环，
每小节换和弦不换轮廓），左手只给四分音的骨架，不弹和弦，织体比《云锦》更薄。

曲式 A(16)–B(16)–A′(16)–B′(16)–Coda(8)。
材料 M2「萤」：三度内回环 + 一次六度上跳；B 段把回环压到五度内，B′ 段移到 A 小调。

约束：每小节两手各 8 个八分（= 4 拍）；踏板每两小节一换；演奏层不进谱面。

用法：python compositions/fireflies.py
"""

from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import MINOR, chord, deg_note, ev, render  # noqa: E402

OUT = ROOT / "corpus" / "scores" / "piano"
BASE_RH = 76          # E5
BASE_LH = 40          # E2
BEATS = Fraction(1)   # 4/4

A_PROG = [0, 5, 3, 6]
B_PROG = [5, 3, 0, 6]
B2_PROG = [3, 6, 0, 5]


def _rh(deg: int, pattern, base=BASE_RH) -> list[str]:
    return [ev(deg_note(deg + off, base, MINOR), "1/8") for off in pattern]


def _lh(deg: int) -> list[str]:
    return [ev(deg_note(deg + off, BASE_LH, MINOR), "1/4") for off in (0, 4, 2, 4)]


def _bars(prog, pattern, span: int = 4, dyad: bool = False) -> list:
    out = []
    for deg in prog:
        for _ in range(span):
            if dyad:
                rh = [ev(chord(deg + off, BASE_RH, MINOR, size=2), "1/8")
                      for off in pattern]
            else:
                rh = _rh(deg, pattern)
            out.append((rh, _lh(deg)))
    return out


def _pedal(bars: list, every: int = 2, first: bool = True) -> list:
    out = []
    for i, (rh, lh) in enumerate(bars):
        flag = None
        if i == 0:
            flag = "ped=down" if first else "ped=change"
        elif i % every == 0:
            flag = "ped=change"
        if flag:
            out.append(([rh[0] + " " + flag] + rh[1:], lh))
        else:
            out.append((rh, lh))
    return out


def _coda() -> list:
    bars = []
    for deg, pattern in ((0, (0, 2, 4, 2, 0, 2, 4, 2)), (6, (0, 2, 4, 7, 4, 2, 0, 2)),
                          (0, (0, 2, 4, 2, 0, 2, 4, 2)), (0, (0, 4, 2, 0, 2, 4, 2, 0))):
        rh = [ev(deg_note(deg + off, 88, MINOR), "1/8") for off in pattern]
        lh = [ev(deg_note(deg + off, BASE_LH, MINOR), "1/4") for off in (0, 4, 2, 4)]
        bars.append((rh, lh))
        bars.append((_rh(deg, (4, 2, 0, 2, 4, 2, 0, 2)), _lh(deg)))
    last_rh = [bars[-1][0][0] + " ped=up"] + bars[-1][0][1:]
    bars[-1] = (last_rh, bars[-1][1])
    return bars


def build() -> str:
    sections = [
        ("A", _pedal(_bars(A_PROG, (0, 2, 4, 2, 0, 2, 4, 2), 4))),
        ("B", _pedal(_bars(B_PROG, (0, 2, 4, 5, 4, 2, 0, 2), 4), 4, first=False)),
        ("A'", _pedal(_bars(A_PROG, (0, 2, 4, 2, 0, 2, 4, 2), 4, dyad=True), 4, first=False)),
        ("B'", _pedal(_bars(B2_PROG, (0, 2, 4, 5, 4, 2, 0, 2), 4), 4, first=False)),
        ("Coda", _coda()),
    ]
    head = [
        "# title: 流萤（E 小调 · {total} 小节点描小品）",
        "# composer: ScoreIR AI",
        "# key: E Minor",
        "# time: 4/4",
        "# tempo: Allegretto  ♩=116（演奏用 tempo map 见 corpus/performance/fireflies-tempo.json）",
        "# voices: rh,lh",
        "# form: {form}",
        "# note: {total} 小节；A–B（C 大调）–A′–B′（A 小调）–Coda。右手高音点描、左手四分骨架；"
        "最高音 E7 只在 Coda 出现一次；演奏层不写进谱面。",
    ]
    return render(head, sections, BEATS)


BUILDS = {"fireflies.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

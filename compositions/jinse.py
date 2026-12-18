"""《锦瑟》—— 84 小节钢琴小品（B 大调 / 9/8，演奏约 5 分钟）。

曲式 **A(16) – B(16) – C(16) – B′(16) – A′(12) – Coda(8)**，严格的**拱形**：
两端的 A/A′ 是同一支歌，B/B′ 是关系小调上的对比，C 在 ♭III 的 D 大调上拱到顶。

审美目标：**优雅华丽**。五首里这一首是"拱形"：
* 拍号 **9/8**（复三拍），与《琉璃》的 3/4 圆舞曲、《云锦》的 6/8 船歌都不同；
* 调性 **B 大调**（五个升号），中段走 **G♯ 小调**（关系小调）与
  **D 大调**（♭III 半音中音），不碰前三首用过的 A / D♭ / E / A♭；
* 织体是**九音琶音**：左手每小节九个八分音符像弦上的揉，C 段换成
  八度低音 + 宽和弦，靠加宽而不是加音符。

材料：
* M1「弦」：**B–D♯–F♯** 三音上行（主题头，每句起句都用它）；
* M2「柱」：**F♯–E–D♯** 下行叹息（句末落尾）；
* M3「转」：**C♯–D♯–C♯** 的邻音回环（连接句）。

高潮（C 段，33–48）：把 M1 **移调到 D 大调**（D–F♯–A），
**时值扩大**成每小节三个附点四分，再从 37 小节起按同一材料向上模进；
**B6 只在第 47 小节出现一次**，是全曲最高音。和声在 D 大调属功能上加
**A7 / E7**，左手换成八度低音 + 宽和弦。

约束：
* 每小节两手各自恰好 9 个八分（= 9/8 全音符），`_bar` 生成时自检；
* 踏板每小节换一次（`_attach_pedal(..., step=1)`），段末抬起；
* 力度只在段首与发卡线端点写，避免 `dynamic_repeat`；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/perform.py --time-signature 9/8` + `corpus/performance/jinse-tempo.json`。

用法：
    python compositions/jinse.py
    python -m scoreir.cli sem corpus/scores/piano/jinse.txt
    python -m scoreir.cli structure corpus/scores/piano/jinse.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 9 / 8          # 9/8：每小节 9 个八分 = 4.5 个四分


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _e(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/8", *flags)


def _q(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/4", *flags)


def _dq(pitch: str, *flags: str) -> str:
    return _n(pitch, "3/8", *flags)


def _h(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/2", *flags)


def _dh(pitch: str, *flags: str) -> str:
    return _n(pitch, "3/4", *flags)


def _beats(events: list[str]) -> float:
    total = 0.0
    for ev in events:
        for tok in ev.split():
            if tok.startswith("d="):
                total += float(Fraction(tok[2:]))
    return total


def _bar(rh: list[str], lh: list[str]) -> Measure:
    if abs(_beats(rh) - WHOLE) > 1e-9:
        raise ValueError(f"右手时值不等于 9/8：{_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 9/8：{_beats(lh)} {lh}")
    return (rh, lh)


def _m(line: str) -> list[str]:
    return [s.strip() for s in line.split(";") if s.strip()]


# ---------------------------------------------------------------- 和声与织体

CHORD: dict[str, tuple[str, str, str, str, str, str]] = {
    # B 大调
    "B":       ("B2", "F#3", "B3", "D#4", "F#4", "B4"),
    "Bmaj7":   ("B2", "F#3", "B3", "D#4", "A#4", "F#4"),
    "Emaj7":   ("E2", "B2", "E3", "G#3", "D#4", "B3"),
    "E":       ("E2", "B2", "E3", "G#3", "B3", "E4"),
    "G#m7":    ("G#2", "D#3", "G#3", "B3", "F#4", "D#4"),
    "D#m7":    ("D#3", "A#3", "D#4", "F#4", "C#5", "A#4"),
    "C#m7":    ("C#3", "G#3", "C#4", "E4", "B4", "G#4"),
    "F#7":     ("F#2", "C#3", "F#3", "A#3", "E4", "C#4"),
    "F#7sus":  ("F#2", "C#3", "F#3", "B3", "E4", "C#4"),
    "C#7":     ("C#3", "G#3", "C#4", "F4", "B4", "G#4"),
    "B/D#":    ("D#3", "A#3", "D#4", "F#4", "B4", "F#4"),
    # G♯ 小调
    "G#m":     ("G#2", "D#3", "G#3", "B3", "D#4", "B4"),
    "D#7":     ("D#3", "A#3", "D#4", "F#4", "C#5", "A#4"),
    # D 大调（♭III）
    "D":       ("D3", "A3", "D4", "F#4", "A4", "D5"),
    "D/F#":    ("F#2", "D3", "F#3", "A3", "D4", "A4"),
    "Bm7":     ("B2", "F#3", "B3", "D4", "A4", "F#4"),
    "G":       ("G2", "D3", "G3", "B3", "D4", "G4"),
    "Gmaj7":   ("G2", "D3", "G3", "B3", "F#4", "D4"),
    "Em7":     ("E2", "B2", "E3", "G3", "D4", "B3"),
    "A7":      ("A2", "E3", "A3", "C#4", "G4", "E4"),
    "F#m7":    ("F#2", "C#3", "F#3", "A3", "E4", "C#4"),
    "E7":      ("E2", "B2", "E3", "G#3", "D4", "B3"),
}


def _arp9(name: str) -> list[str]:
    """A 段：九音琶音，上行再落回，像手指在弦上走一遍。"""
    b, f, o, t, c, _ = CHORD[name]
    return [_e(b), _e(f), _e(o), _e(t), _e(c), _e(t), _e(o), _e(f), _e(b)]


def _roll9(name: str) -> list[str]:
    """B 段：附点四分低音 + 六个八分，稳重里带一点滚动。"""
    b, f, o, t, c, _ = CHORD[name]
    return [_dq(b), _e(f), _e(o), _e(t), _e(c), _e(t), _e(o)]


def _wave9(name: str) -> list[str]:
    """B′ 段：宽音程来回，比 B 段更开。"""
    b, f, o, t, c, top = CHORD[name]
    return [_e(b), _e(o), _e(f), _e(top), _e(c), _e(top), _e(f), _e(t), _e(f)]


def _oct9(name: str) -> list[str]:
    """C 段（高潮）：八度低音 + 宽和弦 + 三个八分上行。"""
    b, f, o, t, c, top = CHORD[name]
    return [_dq(f"{b}+{o}"), _dq(f"{f}+{t}+{c}"), _e(o), _e(top), _e(c)]


def _close9(name: str) -> list[str]:
    """Coda：二分低音 + 附点五音，收干净。"""
    b, f, o, _t, _c, _top = CHORD[name]
    return [_dh(f"{b}+{f}"), _dq(o)]


def _bars(rows: list[tuple[str, str]], tex) -> list[Measure]:
    return [_bar(_m(m), tex(c)) for m, c in rows]


# ---------------------------------------------------------------- A（1–16，B 大调）

_A_ROWS: list[tuple[str, str]] = [
    ("B4 d=3/8; D#5 d=3/8; F#5 d=3/8", "B"),
    ("E5 d=3/8; D#5 d=1/4; C#5 d=1/4; B4 d=1/4", "Emaj7"),
    ("G#4 d=1/4; B4 d=1/4; D#5 d=3/8; C#5 d=1/4", "G#m7"),
    ("B4 d=3/4; F#4 d=1/4; B4 d=1/8", "B"),
    ("D#5 d=3/8; F#5 d=3/8; B5 d=3/8", "B/D#"),
    ("A#5 d=3/8; F#5 d=1/4; E5 d=1/4; C#5 d=1/4", "F#7"),
    ("D#5 d=1/4; C#5 d=1/4; A#4 d=1/4; C#5 d=3/8", "D#m7"),
    ("B4 d=3/4; F#4 d=3/8", "B"),
    ("G#4 d=1/4; B4 d=1/4; D#5 d=1/4; F#5 d=3/8", "G#m7"),
    ("E5 d=3/8; D#5 d=1/4; C#5 d=1/4; B4 d=1/4", "Emaj7"),
    ("C#5 d=3/8; E5 d=3/8; G#5 d=3/8", "C#m7"),
    ("F#5 d=3/8; E5 d=1/4; D#5 d=1/4; C#5 d=1/4", "F#7sus"),
    ("D#5 d=1/4; F#5 d=1/4; A#5 d=1/4; G#5 d=3/8", "D#m7"),
    ("F#5 d=3/8; D#5 d=1/4; B4 d=1/4; C#5 d=1/4", "G#m7"),
    ("C#5 d=1/4; D#5 d=1/4; E5 d=1/4; F#5 d=3/8", "C#7"),
    ("D#5 d=3/4; F#4 d=1/4; B4 d=1/8", "F#7"),
]

_A = _bars(_A_ROWS, _arp9)

# ---------------------------------------------------------------- B（17–32，G♯ 小调）

_B_ROWS: list[tuple[str, str]] = [
    ("G#4 d=3/8; B4 d=3/8; D#5 d=3/8", "G#m"),
    ("C#5 d=1/4; B4 d=1/4; A#4 d=1/4; G#4 d=3/8", "D#7"),
    ("E4 d=1/4; G#4 d=1/4; B4 d=1/4; E5 d=3/8", "Emaj7"),
    ("D#5 d=1/4; C#5 d=1/4; B4 d=1/4; G#4 d=3/8", "G#m"),
    ("B4 d=3/8; D#5 d=3/8; F#5 d=3/8", "B"),
    ("E5 d=1/4; D#5 d=1/4; C#5 d=1/4; B4 d=3/8", "Emaj7"),
    ("A#4 d=1/4; C#5 d=1/4; E5 d=1/4; G#5 d=3/8", "F#7"),
    ("F#5 d=3/4; D#5 d=3/8", "D#7"),
    ("G#4 d=1/4; B4 d=1/4; D#5 d=1/4; B4 d=3/8", "G#m"),
    ("C#5 d=3/8; E5 d=3/8; D#5 d=3/8", "C#m7"),
    ("B4 d=1/4; G#4 d=1/4; E4 d=1/4; F#4 d=3/8", "Emaj7"),
    ("D#4 d=3/4; F#4 d=3/8", "D#7"),
    ("G#4 d=1/4; B4 d=1/4; D#5 d=1/4; G#5 d=3/8", "G#m"),
    ("F#5 d=1/4; E5 d=1/4; D#5 d=1/4; B4 d=3/8", "Emaj7"),
    ("C#5 d=1/4; D#5 d=1/4; E5 d=1/4; F#5 d=3/8", "F#7sus"),
    ("A#4 d=3/4; D#5 d=3/8", "D#7"),
]

_B = _bars(_B_ROWS, _roll9)

# ---------------------------------------------------------------- C（33–48，D 大调，高潮）

_C_ROWS: list[tuple[str, str]] = [
    ("D4 d=3/8; F#4 d=3/8; A4 d=3/8", "D"),
    ("B4 d=1/4; A4 d=1/4; G4 d=1/4; F#4 d=3/8", "Bm7"),
    ("D5 d=3/8; F#5 d=3/8; A5 d=3/8", "D"),
    ("G5 d=1/4; F#5 d=1/4; E5 d=1/4; D5 d=3/8", "G"),
    ("F#5 d=3/8; A5 d=3/8; D6 d=3/8", "D"),
    ("C#6 d=1/4; B5 d=1/4; A5 d=1/4; F#5 d=3/8", "Bm7"),
    ("E5 d=1/4; G5 d=1/4; B5 d=1/4; E6 d=3/8", "Em7"),
    ("D6 d=3/4; A5 d=3/8", "A7"),
    ("D5 d=1/4; F#5 d=1/4; A5 d=1/4; F#5 d=3/8", "D"),
    ("G5 d=3/8; B5 d=3/8; A5 d=3/8", "G"),
    ("F#5 d=1/4; E5 d=1/4; D5 d=1/4; E5 d=3/8", "Bm7"),
    ("C#5 d=3/4; E5 d=3/8", "Em7"),
    ("D5 d=3/8; F#5 d=3/8; A5 d=3/8", "D"),
    ("B5 d=3/8; D6 d=3/8; F#6 d=3/8", "Gmaj7"),
    ("B6 d=3/8; F#6 d=1/4; D6 d=1/4; B5 d=1/4", "D"),
    ("A5 d=3/4; C#6 d=3/8", "A7"),
]

_C = _bars(_C_ROWS, _oct9)

# ---------------------------------------------------------------- B′（49–64，G♯ 小调）

# 前八小节照 B 段原样；57–60 把 B 段的 25–28 小节整体移高八度，拱顶之后仍留余温。
_B2_ROWS = list(_B_ROWS[:8]) + [
    ("G#5 d=1/4; B5 d=1/4; D#6 d=1/4; B5 d=3/8", "G#m"),
    ("C#6 d=3/8; E6 d=3/8; D#6 d=3/8", "C#m7"),
    ("B5 d=1/4; G#5 d=1/4; E5 d=1/4; F#5 d=3/8", "Emaj7"),
    ("D#5 d=3/4; F#5 d=3/8", "D#7"),
] + list(_B_ROWS[12:])

_B2 = _bars(_B2_ROWS, _wave9)

# ---------------------------------------------------------------- A′（65–76，B 大调）

_A2 = _bars(list(_A_ROWS[:12]), _arp9)

# ---------------------------------------------------------------- Coda（77–84）

_CODA = _bars([
    ("B4 d=3/8; D#5 d=3/8; F#5 d=3/8", "B"),
    ("E5 d=3/8; D#5 d=1/4; C#5 d=1/4; B4 d=1/4", "Emaj7"),
    ("G#4 d=3/8; F#4 d=3/8; D#4 d=3/8", "G#m7"),
    ("B4 d=3/4; F#4 d=3/8", "B"),
    ("B4 d=1/4; D#5 d=1/4; F#5 d=1/4; B5 d=3/8", "B"),
    ("A#5 d=1/4; F#5 d=1/4; D#5 d=1/4; B4 d=3/8", "F#7"),
    ("C#5 d=1/4; E5 d=1/4; F#5 d=1/4; D#5 d=3/8", "C#m7"),
    ("B4 d=3/4; F#4 d=3/8", "B"),
], _close9)

SECTIONS: list[Section] = [
    ("A", _A), ("B", _B), ("C", _C), ("B2", _B2), ("A2", _A2), ("Coda", _CODA),
]


def _attach_pedal(sections: list[Section], step: int) -> list[Section]:
    """踏板：段首踩下，每 step 小节换一次，段末抬起（不跨段落边界）。"""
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


def build() -> str:
    sections = _attach_pedal(SECTIONS, step=1)

    flat_index = [(si, bi) for si, (_n2, bars) in enumerate(sections)
                  for bi in range(len(bars))]

    def at(bar_no: int, *flags: str) -> None:
        si, bi = flat_index[bar_no - 1]
        rh, lh = sections[si][1][bi]
        sections[si][1][bi] = ([f"{rh[0]} {' '.join(flags)}", *rh[1:]], lh)

    at(1, "dyn=pp")
    at(5, "dyn=p")
    at(9, "dyn=mp")
    at(13, "cresc=true")
    at(16, "hairpinEnd=true", "dyn=f")
    at(17, "dyn=mp")
    at(25, "cresc=true")
    at(32, "hairpinEnd=true", "dyn=f")
    at(33, "dyn=ff")
    at(40, "dim=true")
    at(44, "hairpinEnd=true", "dyn=mf")
    at(45, "cresc=true")
    at(48, "hairpinEnd=true", "dyn=ff")
    at(49, "dyn=f")
    at(56, "dim=true")
    at(57, "hairpinEnd=true", "dyn=mp")
    at(61, "cresc=true")
    at(64, "hairpinEnd=true", "dyn=mf")
    at(65, "dyn=mp")
    at(72, "cresc=true")
    at(73, "hairpinEnd=true", "dyn=f")
    at(77, "dyn=p")
    at(81, "dim=true")
    at(84, "hairpinEnd=true", "dyn=pp")

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 锦瑟（B 大调 · {total} 小节拱形小品）",
        "# composer: ScoreIR AI",
        "# key: B Major",
        "# time: 9/8",
        "# tempo: Andante con moto  ♩=76（演奏用 tempo map 见 corpus/performance/jinse-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；A–B（G♯ 小调）–C（D 大调，♭III）–B′–A′–Coda，"
        "演奏约 5 分钟。9/8 九音琶音织体；最高音 B6 只在第 47 小节出现一次，"
        "由主题头 B–D♯–F♯ 移调到 D 大调并把时值扩大到附点四分后向上模进推到。"
        "速度/力度/踏板之外的演奏层（rubato、微时差、分声部力度）不写进谱面。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return "\n".join(lines) + "\n"


BUILDS = {"jinse.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

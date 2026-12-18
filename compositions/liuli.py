"""《琉璃》—— 112 小节钢琴小品（E 大调 / 3/4，演奏约 5 分钟）。

曲式 **Intro(8) – A(16) – A′(16) – C(16) – B(20) – A″(16) – Climax(12) – Coda(8)**。

审美目标：**优雅华丽**。这一首刻意换掉《苔痕》与《鎏光》的两件外衣：
* 拍子换成 **3/4 圆舞曲**，织体是"低音—和弦—和弦"的 oom-pah-pah，
  中段再拆成琶音与宽音程，和另两首的 4/4 分解和弦不重叠；
* 调性选 **E 大调**（四个升号），最亮处用 **A♯ 的利底亚色彩**，
  中段走半音中音 **G 大调**，私语段落在 **C♯ 小调**；
* 曲式是 **回旋式**（A 三次回来，中间夹 C、B 两个对比段），
  不是《鎏光》的"引子—发展—高潮"一次性推进。

材料（三音，全部新写；与《苔痕》《鎏光》无关）：
* M1「莹」：上邻音回环 **G♯–A♯–G♯**，A♯ 是 E 大调的 ♯4，
  像光在玻璃棱上转一下；引子与尾声都只用它；
* M2「扬」：**上行六度后级进下行**（E–C♯–B–A），负责 B 段的抬头；
* M3「缀」：**同音反复**（G–G–B–D），C 段颗粒性的装饰，只在 G 大调出现。

调性弧：E（Intro / A / A′）→ **G**（C，半音中音，全曲最亮）→
**C♯ 小调**（B，最暗）→ E（A″）→ E（Climax）→ E（Coda）。
每次转调都靠共同音或三度关系，不硬切。

高潮（93–104，不新堆素材、不加难度）：
* **A 的主题头（G♯–B）扩大时值到每小节一个音**，从 93 小节起由 G♯5 走到 E6；
* 95–97 接 A 段第 10–11 小节的 C♯6–B5–A♯5 邻音，材料原样搬运、只是加宽织体；
* 98 的 **E6** 是全曲最高音，也是唯一一次，出现在 87% 处；
* 和声在属功能上加 **B9** 与 **F♯7**，比 A 段的三和弦多一层张力；
* 左手从圆舞曲的三拍和弦换成 `_surge3` 的八度低音 + 和弦，靠织体加宽而不是加音符。

约束：
* 每小节两手各自恰好 3 拍（= 3/4 全音符），`_bar` 生成时自检；
* 踏板每小节换一次（`_attach_pedal(..., step=1)`），段末抬起；
* 力度只在段首与发卡线端点写，避免 `dynamic_repeat`；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/perform.py` + `corpus/performance/liuli-tempo.json`。
* 112 小节超出 `romantic-miniature`（1–16）的篇幅，故不声明 form-spec。

用法：
    python compositions/liuli.py
    python -m scoreir.cli sem corpus/scores/piano/liuli.txt
    python -m scoreir.cli structure corpus/scores/piano/liuli.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 3 / 4          # 3/4 拍：每小节 3 个四分音符


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _e(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/8", *flags)


def _q(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/4", *flags)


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
        raise ValueError(f"右手时值不等于 3/4：{_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 3/4：{_beats(lh)} {lh}")
    return (rh, lh)


def _m(line: str) -> list[str]:
    """把 '音 d=.. ; 音 d=..' 拆成一串事件。"""
    return [s.strip() for s in line.split(";") if s.strip()]


# ---------------------------------------------------------------- 和声与织体
#
# 五个位置：(低音, 五音, 根音八度, 三音, 色彩音)。色彩音放七/九/六音，
# 圆舞曲的"第二、三拍和弦"就取 根八度+三音+色彩音。

CHORD: dict[str, tuple[str, str, str, str, str]] = {
    "E":      ("E2", "B2", "E3", "G#3", "B3"),
    "Elyd":   ("E2", "B2", "E3", "G#3", "A#4"),
    "Emaj7":  ("E2", "B2", "E3", "G#3", "D#4"),
    "Emaj9":  ("E2", "B2", "E3", "G#3", "F#4"),
    "E/G#":   ("G#2", "E3", "G#3", "B3", "E4"),
    "A":      ("A2", "E3", "A3", "C#4", "E4"),
    "Amaj7":  ("A2", "E3", "A3", "C#4", "G#4"),
    "B7":     ("B2", "F#3", "B3", "D#4", "A4"),
    "B7sus":  ("B2", "F#3", "B3", "E4", "A4"),
    "B9":     ("B2", "F#3", "B3", "D#4", "C#5"),
    "C#m":    ("C#3", "G#3", "C#4", "E4", "G#4"),
    "C#m7":   ("C#3", "G#3", "C#4", "E4", "B4"),
    "F#m7":   ("F#2", "C#3", "F#3", "A3", "E4"),
    "F#7":    ("F#2", "C#3", "F#3", "A#3", "E4"),
    "G#m7":   ("G#2", "D#3", "G#3", "B3", "F#4"),
    "G#7":    ("G#2", "D#3", "G#3", "C4", "F#4"),
    "G":      ("G2", "D3", "G3", "B3", "D4"),
    "Gmaj7":  ("G2", "D3", "G3", "B3", "F#4"),
    "C":      ("C3", "G3", "C4", "E4", "G4"),
    "Cmaj7":  ("C3", "G3", "C4", "E4", "B4"),
    "D7":     ("D3", "A3", "D4", "F#4", "C5"),
    "Bm7":    ("B2", "F#3", "B3", "D4", "A4"),
    "Em7":    ("E2", "B2", "E3", "G3", "D4"),
    "Am7":    ("A2", "E3", "A3", "C4", "G4"),
}


def _arp_high3(name: str) -> list[str]:
    """引子：六个八分音符从高往低铺开，明亮而薄。"""
    r, f, o, t, c = CHORD[name]
    return [_e(o), _e(t), _e(c), _e(t), _e(o), _e(f)]


def _waltz(name: str) -> list[str]:
    """A 段主体：低音—和弦—和弦的圆舞曲。"""
    r, f, o, t, c = CHORD[name]
    return [_q(r), _q(f"{o}+{t}+{c}"), _q(f"{o}+{t}+{c}")]


def _waltz_arp(name: str) -> list[str]:
    """A′：低音后接四个八分音符琶音，把圆舞曲拆开。"""
    r, f, o, t, c = CHORD[name]
    return [_q(r), _e(o), _e(t), _e(c), _e(t)]


def _waltz_wide(name: str) -> list[str]:
    """C 段：低音加八度，二、三拍和弦拉宽。"""
    r, f, o, t, c = CHORD[name]
    return [_q(f"{r}+{o}"), _q(f"{c}+{t}"), _q(f"{o}+{t}")]


def _chorale3(name: str) -> list[str]:
    """B 段：二分低音 + 一个四分和弦，圆舞曲收住，像合唱。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{f}"), _q(f"{o}+{t}+{c}")]


def _waltz_thick(name: str) -> list[str]:
    """A″：八度低音，和弦加厚。"""
    r, f, o, t, c = CHORD[name]
    return [_q(f"{r}+{o}"), _q(f"{f}+{t}"), _q(f"{c}+{t}")]


def _surge3(name: str) -> list[str]:
    """Climax：二分八度低音 + 四分高和弦。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{o}+{f}"), _q(f"{o}+{t}+{c}")]


def _close3(name: str) -> list[str]:
    """尾声：二分低音 + 四分三音，收干净。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{f}"), _q(f"{o}+{t}")]


def _bars(rows: list[tuple[str, str]], tex) -> list[Measure]:
    return [_bar(_m(m), tex(c)) for m, c in rows]


# ---------------------------------------------------------------- Intro（1–8）

_INTRO = _bars([
    ("G#5 d=1/2 slurStart=true; A#5 d=1/4", "Elyd"),
    ("B5 d=1/2; G#5 d=1/4 slurEnd=true", "Emaj7"),
    ("F#5 d=1/4; G#5 d=1/4; A5 d=1/4", "Amaj7"),
    ("B5 d=3/4 phrase=true", "B7"),
    ("C#6 d=1/2 slurStart=true; B5 d=1/4", "C#m7"),
    ("A5 d=1/2; G#5 d=1/4 slurEnd=true", "Amaj7"),
    ("F#5 d=1/4; G#5 d=1/4; A#5 d=1/4", "F#7"),
    ("B5 d=3/4 phrase=true", "B7"),
], _arp_high3)

# ---------------------------------------------------------------- A（9–24）

_A = _bars([
    ("G#5 d=1/2 slurStart=true; B5 d=1/4", "E"),
    ("A5 d=1/4; G#5 d=1/4; F#5 d=1/4", "Amaj7"),
    ("E5 d=1/2; F#5 d=1/4", "E"),
    ("G#5 d=3/4 slurEnd=true", "B7"),
    ("B5 d=1/2 slurStart=true; C#6 d=1/4", "C#m7"),
    ("B5 d=1/4; A5 d=1/4; G#5 d=1/4", "Amaj7"),
    ("F#5 d=1/4; G#5 d=1/4; A5 d=1/4", "F#m7"),
    ("B5 d=3/4 slurEnd=true phrase=true", "B7"),
    ("E5 d=1/2 slurStart=true; G#5 d=1/4", "E"),
    ("B5 d=1/2; C#6 d=1/4", "C#m7"),
    ("B5 d=1/4; A#5 d=1/4; B5 d=1/4", "F#7"),
    ("C#6 d=3/4 slurEnd=true", "F#m7"),
    ("A5 d=1/2 slurStart=true; B5 d=1/4", "Amaj7"),
    ("C#6 d=1/2; B5 d=1/4", "B7"),
    ("A5 d=1/4; G#5 d=1/4; F#5 d=1/4", "F#m7"),
    ("G#5 d=3/4 slurEnd=true phrase=true", "Emaj9"),
], _waltz)

# ---------------------------------------------------------------- A′（25–40）
#
# 主题原样，长音下方加三度/六度内声部；左手拆成琶音。

_A2 = _bars([
    ("G#5+E5 d=1/2 slurStart=true; B5+G#5 d=1/4", "E"),
    ("A5+F#5 d=1/4; G#5+E5 d=1/4; F#5+D#5 d=1/4", "Amaj7"),
    ("E5+C#5 d=1/2; F#5+D#5 d=1/4", "E"),
    ("G#5+E5 d=3/4 slurEnd=true", "B7"),
    ("B5+G#5 d=1/2 slurStart=true; C#6+A5 d=1/4", "C#m7"),
    ("B5+G#5 d=1/4; A5+F#5 d=1/4; G#5+E5 d=1/4", "Amaj7"),
    ("F#5+D#5 d=1/4; G#5+E5 d=1/4; A5+F#5 d=1/4", "F#m7"),
    ("B5+G#5 d=3/4 slurEnd=true", "B7"),
    ("E5+C#5 d=1/2 slurStart=true; G#5+E5 d=1/4", "E"),
    ("B5+G#5 d=1/2; C#6+A5 d=1/4", "C#m7"),
    ("B5+G#5 d=1/4; A#5+E5 d=1/4; B5+G#5 d=1/4", "F#7"),
    ("C#6+A5 d=3/4 slurEnd=true", "F#m7"),
    ("A5+F#5 d=1/2 slurStart=true; B5+G#5 d=1/4", "Amaj7"),
    ("C#6+A5 d=1/2; B5+G#5 d=1/4", "B7"),
    ("A5+F#5 d=1/4; G#5+E5 d=1/4; F#5+D#5 d=1/4", "F#m7"),
    ("G#5+E5 d=3/4 slurEnd=true phrase=true", "Emaj9"),
], _waltz_arp)

# ---------------------------------------------------------------- C（41–56，G 大调）
#
# 半音中音，最亮的十六小节：右手同音反复（M3「缀」）后接宽音程下行。

_C = _bars([
    ("G5 d=1/8; G5 d=1/8; B5 d=1/4; D6 d=1/4", "G"),
    ("C6 d=1/4; B5 d=1/4; A5 d=1/4", "Cmaj7"),
    ("G5 d=1/8; G5 d=1/8; A5 d=1/4; B5 d=1/4", "G"),
    ("D6 d=3/4 phrase=true", "D7"),
    ("B5 d=1/8; B5 d=1/8; C6 d=1/4; B5 d=1/4", "Em7"),
    ("A5 d=1/4; G5 d=1/4; F#5 d=1/4", "Am7"),
    ("G5 d=1/8; G5 d=1/8; A5 d=1/4; B5 d=1/4", "C"),
    ("D6 d=3/4", "D7"),
    ("G5 d=1/4; B5 d=1/4; D6 d=1/4", "G"),
    ("D6 d=1/4; C6 d=1/4; B5 d=1/4", "Cmaj7"),
    ("A5 d=1/8; A5 d=1/8; B5 d=1/4; C6 d=1/4", "Am7"),
    ("D6 d=3/4", "D7"),
    ("B5 d=1/4; A5 d=1/4; G5 d=1/4", "Em7"),
    ("F#5 d=1/4; G5 d=1/4; A5 d=1/4", "Am7"),
    ("B5 d=1/4; D6 d=1/4; C6 d=1/4", "D7"),
    ("B5 d=3/4 phrase=true", "B7"),
], _waltz_wide)

# ---------------------------------------------------------------- B（57–76，C♯ 小调）
#
# 最暗的二十小节，合唱式织体，旋律压到 E4–C♯5；第 69 小节起上行六度抬头。

_B = _bars([
    ("G#4 d=1/2 slurStart=true; E4 d=1/4", "C#m"),
    ("F#4 d=1/4; E4 d=1/4; D#4 d=1/4", "G#7"),
    ("C#5 d=1/2; B4 d=1/4", "C#m"),
    ("G#4 d=3/4 slurEnd=true", "C#m7"),
    ("A4 d=1/2 slurStart=true; G#4 d=1/4", "F#m7"),
    ("F#4 d=1/2; D#4 d=1/4", "G#7"),
    ("E4 d=1/2; G#4 d=1/4", "C#m"),
    ("B4 d=3/4 slurEnd=true phrase=true", "C#m7"),
    ("C#5 d=1/2 slurStart=true; E5 d=1/4", "A"),
    ("B4 d=1/2; G#4 d=1/4", "E/G#"),
    ("A4 d=1/2; F#4 d=1/4", "F#m7"),
    ("G#4 d=3/4 slurEnd=true", "G#7"),
    ("E4 d=1/4; C#5 d=1/2", "A"),
    ("B4 d=1/2; A4 d=1/4", "F#m7"),
    ("G#4 d=1/4; A4 d=1/4; B4 d=1/4", "G#7"),
    ("C#5 d=3/4 phrase=true", "C#m"),
    ("B4 d=1/2 slurStart=true; A4 d=1/4", "A"),
    ("G#4 d=1/2; F#4 d=1/4", "F#m7"),
    ("E4 d=1/4; F#4 d=1/4; G#4 d=1/4", "G#7"),
    ("F#4 d=3/4 slurEnd=true phrase=true", "B7"),
], _chorale3)

# ---------------------------------------------------------------- A″（77–92）
#
# 主题第三次回来，织体加厚；83 小节起把旋律推到 D♯6，停在属九挂留上。

_A3 = _bars([
    ("G#5 d=1/2 slurStart=true; B5 d=1/4", "Emaj9"),
    ("A5 d=1/4; G#5 d=1/4; F#5 d=1/4", "Amaj7"),
    ("E5 d=1/2; F#5 d=1/4", "E"),
    ("G#5 d=3/4 slurEnd=true", "B7"),
    ("B5 d=1/2 slurStart=true; C#6 d=1/4", "C#m7"),
    ("B5 d=1/4; A5 d=1/4; G#5 d=1/4", "Amaj7"),
    ("F#5 d=1/4; G#5 d=1/4; A5 d=1/4", "F#m7"),
    ("B5 d=3/4 slurEnd=true", "B7"),
    ("E5 d=1/2 slurStart=true; G#5 d=1/4", "E"),
    ("B5 d=1/2; C#6 d=1/4", "C#m7"),
    ("B5 d=1/4; A#5 d=1/4; B5 d=1/4", "F#7"),
    ("C#6 d=3/4 slurEnd=true", "F#m7"),
    ("A5 d=1/2 slurStart=true; B5 d=1/4", "Amaj7"),
    ("D#6 d=1/2; C#6 d=1/4", "B7"),
    ("B5 d=1/4; A5 d=1/4; G#5 d=1/4", "F#m7"),
    ("F#5 d=3/4 slurEnd=true phrase=true", "B7sus"),
], _waltz_thick)

# ---------------------------------------------------------------- Climax（93–104）
#
# A 的主题头扩大时值（每小节一音，G♯5→B5），95–97 搬 A 段 21–23 的邻音，
# 98 的 E6 是全曲最高音、也是唯一一次。

_CLIMAX = _bars([
    ("G#5 d=3/4 slurStart=true", "Emaj9"),
    ("B5 d=3/4", "A"),
    ("C#6 d=3/4", "C#m7"),
    ("B5 d=1/2; A#5 d=1/4", "F#7"),
    ("B5 d=3/4", "B9"),
    ("E6 d=3/4 slurEnd=true", "Emaj9"),
    ("D#6 d=1/2; C#6 d=1/4", "B7"),
    ("C#6 d=3/4", "C#m7"),
    ("B5 d=1/2 slurStart=true; A5 d=1/4", "Amaj7"),
    ("G#5 d=1/2; F#5 d=1/4", "F#m7"),
    ("E5 d=1/2; D#5 d=1/4", "B7"),
    ("D#5 d=3/4 slurEnd=true phrase=true", "B7"),
], _surge3)

# ---------------------------------------------------------------- Coda（105–112）

_CODA = _bars([
    ("G#5 d=1/2 slurStart=true; A#5 d=1/4", "Elyd"),
    ("B5 d=3/4 slurEnd=true", "Emaj7"),
    ("F#5 d=1/2 slurStart=true; G#5 d=1/4", "Amaj7"),
    ("E5 d=3/4 slurEnd=true", "E/G#"),
    ("C#5 d=1/2 slurStart=true; B4 d=1/4", "F#m7"),
    ("A4 d=1/2; G#4 d=1/4 slurEnd=true", "Amaj7"),
    ("F#4 d=1/4; G#4 d=1/4; A#4 d=1/4", "F#7"),
    ("E5 d=3/4 phrase=true", "Emaj9"),
], _close3)

SECTIONS: list[Section] = [
    ("Intro", _INTRO), ("A", _A), ("A'", _A2), ("C", _C),
    ("B", _B), ("A''", _A3), ("Climax", _CLIMAX), ("Coda", _CODA),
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
        """把表情记号写到第 bar_no 小节（1 起）右手第一个事件上。"""
        si, bi = flat_index[bar_no - 1]
        rh, lh = sections[si][1][bi]
        sections[si][1][bi] = ([f"{rh[0]} {' '.join(flags)}", *rh[1:]], lh)

    at(1, "dyn=pp")
    at(7, "dyn=p")
    at(9, "dyn=mp")
    at(17, "cresc=true")
    at(24, "hairpinEnd=true", "dyn=mf")
    at(25, "dyn=mp")
    at(41, "dyn=mf")
    at(56, "dim=true")
    at(57, "hairpinEnd=true", "dyn=mp")
    at(65, "cresc=true")
    at(72, "hairpinEnd=true", "dyn=mf")
    at(76, "dim=true")
    at(77, "hairpinEnd=true", "dyn=mp")
    at(83, "dyn=mf", "cresc=true")
    at(92, "hairpinEnd=true", "dyn=f")
    at(93, "dyn=ff")
    at(99, "dim=true")
    at(101, "hairpinEnd=true", "dyn=mf")
    at(105, "dyn=p")
    at(109, "dim=true")
    at(112, "hairpinEnd=true", "dyn=pp")

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 琉璃（E 大调 · {total} 小节圆舞曲）",
        "# composer: ScoreIR AI",
        "# key: E Major",
        "# time: 3/4",
        "# tempo: Tempo di valse  ♩=68（演奏用 tempo map 见 corpus/performance/liuli-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro–A–A′–C（G 大调，半音中音）–B（C♯ 小调）–A″–Climax–Coda，"
        "演奏约 5 分钟。3/4 圆舞曲织体；最高音 E6 只在第 98 小节出现一次，"
        "由 A 主题头扩大时值后接 A 段邻音材料推上去。"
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


BUILDS = {"liuli.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

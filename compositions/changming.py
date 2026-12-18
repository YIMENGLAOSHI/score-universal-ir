"""《长明》—— 136 小节钢琴小品（F 小调 → F 大调 / 4/4，演奏约 5 分钟）。

曲式 **Exposition(60) – Development(28) – Recapitulation(36) – Coda(12)**，
奏鸣曲式：呈示部两个主题（F 小调 / A♭ 大调），展开部把主题拆开序进，
再现部第二主题回到 **F 大调**，尾声完成 F 小调 → F 大调的调式转换。

审美目标：**优雅华丽**。这一首是五首里的"奏鸣曲"：
* 拍号 **4/4**，但织体是**十六分琶音**（每小节 16 个十六分，跨两个八度），
  与《苔痕》《鎏光》的分解和弦不同；
* 调性 **F 小调**，第二主题在 **A♭ 大调**（关系大调），展开部走
  **B♭ 小调 / D♭ 大调 / G 小调**，再现部第二主题转 **F 大调**；
* 尾声把 F 小调的三音 A♭ 抬成 A♮，完成同主音大调的转换（"长明"）。

材料：
* M1「焰」：**F–A♭–C–B♭** 四音上行（第一主题头，四分音符）；
* M2「熄」：**C–B♭–A♭–G** 级进下行（第一主题尾句）；
* M3「续」：**F–G–A♭–B♭** 级进上行（第二主题头，长音起句）。

高潮（81–88，展开部末端）：把 M1 **扩大时值**（四分 → 二分）并向上模进，
**F6 只在第 86 小节出现一次**，是全曲最高音；左手从十六分琶音换成
八度和弦，靠织体加宽而不是加音符。

约束：
* 每小节两手各自恰好 16 个十六分（= 4/4 全音符），`_bar` 生成时自检；
* 踏板每小节换一次（`_attach_pedal(..., step=1)`），段末抬起；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/perform.py --time-signature 4/4` + `corpus/performance/changming-tempo.json`。

用法：
    python compositions/changming.py
    python -m scoreir.cli sem corpus/scores/piano/changming.txt
    python -m scoreir.cli structure corpus/scores/piano/changming.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 1.0            # 4/4：每小节 16 个十六分 = 4 个四分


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
        raise ValueError(f"右手时值不等于 4/4：{_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 4/4：{_beats(lh)} {lh}")
    return (rh, lh)


def _m(line: str) -> list[str]:
    return [s.strip() for s in line.split(";") if s.strip()]


# ---------------------------------------------------------------- 和声与织体

# (bass, fifth, octave, third, color, top)
CHORD: dict[str, tuple[str, ...]] = {
    "Fm":      ("F2", "C3", "F3", "Ab3", "C4", "F4"),
    "Fm7":     ("F2", "C3", "F3", "Ab3", "Eb4", "C4"),
    "Bbm":     ("Bb2", "F3", "Bb3", "Db4", "F4", "Bb4"),
    "Bbm7":    ("Bb2", "F3", "Bb3", "Db4", "Ab4", "F4"),
    "Eb7":     ("Eb2", "Bb2", "Eb3", "G3", "Db4", "Bb3"),
    "Eb":      ("Eb2", "Bb2", "Eb3", "G3", "Bb3", "Eb4"),
    "Ab":      ("Ab2", "Eb3", "Ab3", "C4", "Eb4", "Ab4"),
    "Abmaj7":  ("Ab2", "Eb3", "Ab3", "C4", "G4", "Eb4"),
    "Db":      ("Db2", "Ab2", "Db3", "F3", "Ab3", "Db4"),
    "Dbmaj7":  ("Db2", "Ab2", "Db3", "F3", "C4", "Ab3"),
    "Cm7":     ("C3", "G3", "C4", "Eb4", "Bb4", "G4"),
    "C7":      ("C3", "G3", "C4", "E4", "Bb4", "G4"),
    "Gm7b5":   ("G2", "Db3", "G3", "Bb3", "F4", "Db4"),
    "Gm7":     ("G2", "D3", "G3", "Bb3", "F4", "D4"),
    "Bb":      ("Bb2", "F3", "Bb3", "D4", "F4", "Bb4"),
    "F":       ("F2", "C3", "F3", "A3", "C4", "F4"),
    "Fmaj7":   ("F2", "C3", "F3", "A3", "E4", "C4"),
    "Dm7":     ("D3", "A3", "D4", "F4", "C5", "A4"),
    "Am7":     ("A2", "E3", "A3", "C4", "G4", "E4"),
    "C":       ("C3", "G3", "C4", "E4", "G4", "C5"),
}


def _arp16(name: str) -> list[str]:
    """第一主题：十六分琶音，跨两个八度，上行再落回。"""
    b, f, o, t, c, top = CHORD[name]
    seq = [b, o, f, t, c, top, c, t, f, o, f, t, c, top, c, t]
    return [_s(p) for p in seq]


def _wave16(name: str) -> list[str]:
    """展开部：同音域更宽的来回，像火舌翻卷。"""
    b, f, o, t, c, top = CHORD[name]
    seq = [b, f, o, c, top, c, o, f, t, f, o, c, top, c, t, f]
    return [_s(p) for p in seq]


def _arp8(name: str) -> list[str]:
    """第二主题：八分琶音，让旋律有呼吸。"""
    b, f, o, t, c, top = CHORD[name]
    return [_e(b), _e(f), _e(o), _e(t), _e(c), _e(top), _e(c), _e(t)]


def _oct4(name: str) -> list[str]:
    """高潮：八度低音 + 三个宽和弦。"""
    b, f, o, t, c, top = CHORD[name]
    return [_q(f"{b}+{o}"), _q(f"{f}+{t}"), _q(f"{c}+{top}"), _q(f"{o}+{c}")]


def _oct8(name: str) -> list[str]:
    """高潮：八分八度和弦，比 _oct4 更密，推响靠织体。"""
    b, f, o, t, c, top = CHORD[name]
    return [_e(f"{b}+{o}"), _e(f"{f}+{t}"), _e(f"{c}+{top}"), _e(f"{o}+{c}"),
            _e(f"{b}+{o}"), _e(f"{f}+{t}"), _e(f"{c}+{top}"), _e(f"{o}+{c}")]


def _close4(name: str) -> list[str]:
    """尾声：两个二分和弦。"""
    b, f, o, t, c, _top = CHORD[name]
    return [_h(f"{b}+{f}"), _h(f"{o}+{t}+{c}")]


def _bars(rows: list[tuple[str, str]], tex) -> list[Measure]:
    return [_bar(_m(m), tex(c)) for m, c in rows]


# ---------------------------------------------------------------- 呈示部（1–60）

# 第一主题（1–24，F 小调）
_T1 = _bars([
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Bb4 d=1/4", "Fm"),
    ("Ab4 d=1/2; G4 d=1/4; F4 d=1/4", "Fm"),
    ("C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4; G4 d=1/4", "Fm"),
    ("F4 d=1/2; C4 d=1/2", "Fm"),
    ("Ab4 d=1/4; C5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Fm"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Db"),
    ("G4 d=1/4; Bb4 d=1/4; Db5 d=1/4; C5 d=1/4", "Gm7b5"),
    ("C5 d=1/2; G4 d=1/2", "C7"),
    ("F5 d=1/4; Eb5 d=1/4; Db5 d=1/4; C5 d=1/4", "Fm"),
    ("Bb4 d=1/4; Ab4 d=1/4; G4 d=1/4; F4 d=1/4", "Bbm"),
    ("Eb4 d=1/4; G4 d=1/4; Bb4 d=1/4; Db5 d=1/4", "Eb7"),
    ("C5 d=1/2; G4 d=1/4; E4 d=1/4", "C7"),
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Bb4 d=1/4", "Fm"),
    ("Ab4 d=1/4; G4 d=1/4; F4 d=1/4; Eb4 d=1/4", "Db"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Bbm"),
    ("G4 d=1/4; Bb4 d=1/4; C5 d=1/4; E5 d=1/4", "C7"),
    ("F5 d=1/2; C5 d=1/4; Ab4 d=1/4", "Fm"),
    ("Bb4 d=1/4; Db5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Bbm7"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Dbmaj7"),
    ("G4 d=1/4; F4 d=1/4; Eb4 d=1/4; Db4 d=1/4", "Eb7"),
    ("C4 d=1/4; Eb4 d=1/4; G4 d=1/4; Bb4 d=1/4", "Ab"),
    ("Ab4 d=1/4; G4 d=1/4; F4 d=1/4; Eb4 d=1/4", "Db"),
    ("Db4 d=1/4; F4 d=1/4; Ab4 d=1/4; C5 d=1/4", "C7"),
    ("F4 d=1/2; C4 d=1/2", "Fm"),
], _arp16)

# 连接部（25–32）：F 小调 → A♭ 大调
_TRANS = _bars([
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Eb5 d=1/4", "Fm"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Bbm"),
    ("G4 d=1/4; Ab4 d=1/4; Bb4 d=1/4; C5 d=1/4", "Eb7"),
    ("Db5 d=1/2; Bb4 d=1/2", "Bbm7"),
    ("Eb5 d=1/4; F5 d=1/4; G5 d=1/4; F5 d=1/4", "Eb7"),
    ("Eb5 d=1/4; Db5 d=1/4; C5 d=1/4; Bb4 d=1/4", "Ab"),
    ("C5 d=1/4; Eb5 d=1/4; Ab5 d=1/4; G5 d=1/4", "Abmaj7"),
    ("F5 d=1/2; Eb5 d=1/4; C5 d=1/4", "Eb7"),
], _arp16)

# 第二主题（33–52，A♭ 大调）
_T2 = _bars([
    ("C5 d=1/2; Eb5 d=1/4; F5 d=1/4", "Ab"),
    ("Eb5 d=1/2; C5 d=1/2", "Abmaj7"),
    ("Bb4 d=1/4; Db5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Bbm"),
    ("C5 d=1/2; Ab4 d=1/2", "Db"),
    ("Ab4 d=1/4; C5 d=1/4; Eb5 d=1/4; F5 d=1/4", "Ab"),
    ("G5 d=1/2; F5 d=1/4; Eb5 d=1/4", "Eb7"),
    ("Db5 d=1/4; F5 d=1/4; Ab5 d=1/4; G5 d=1/4", "Dbmaj7"),
    ("Eb5 d=1/2; C5 d=1/2", "Ab"),
    ("C5 d=1/2; Eb5 d=1/4; Ab5 d=1/4", "Ab"),
    ("G5 d=1/2; F5 d=1/4; Eb5 d=1/4", "Eb7"),
    ("F5 d=1/4; Eb5 d=1/4; Db5 d=1/4; C5 d=1/4", "Db"),
    ("Bb4 d=1/2; Db5 d=1/2", "Bbm"),
    ("C5 d=1/4; Eb5 d=1/4; G5 d=1/4; F5 d=1/4", "Cm7"),
    ("Eb5 d=1/2; Db5 d=1/2", "Db"),
    ("C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4; Bb4 d=1/4", "Eb7"),
    ("C5 d=1/2; Ab4 d=1/2", "Ab"),
    ("Eb5 d=1/4; F5 d=1/4; G5 d=1/4; Ab5 d=1/4", "Ab"),
    ("C6 d=1/2; Ab5 d=1/4; F5 d=1/4", "Fm"),
    ("Eb5 d=1/4; Db5 d=1/4; C5 d=1/4; Bb4 d=1/4", "Db"),
    ("Ab4 d=1/2; Eb4 d=1/2", "Eb7"),
], _arp8)

# 结束部（53–60，A♭ 终止）
_CLOSE = _bars([
    ("Ab4 d=1/4; C5 d=1/4; Eb5 d=1/4; Ab5 d=1/4", "Ab"),
    ("G5 d=1/4; F5 d=1/4; Eb5 d=1/4; Db5 d=1/4", "Eb7"),
    ("C5 d=1/4; Eb5 d=1/4; Ab5 d=1/4; G5 d=1/4", "Abmaj7"),
    ("F5 d=1/2; Eb5 d=1/2", "Db"),
    ("Eb5 d=1/4; G5 d=1/4; Bb5 d=1/4; Ab5 d=1/4", "Eb7"),
    ("G5 d=1/2; Eb5 d=1/2", "Ab"),
    ("Ab5 d=1/4; G5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Db"),
    ("Eb5 d=1/2; C5 d=1/2", "Eb7"),
], _arp8)

# ---------------------------------------------------------------- 展开部（61–88）

_DEV1 = _bars([
    ("Bb4 d=1/4; Db5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Bbm"),
    ("Db5 d=1/2; C5 d=1/4; Bb4 d=1/4", "Bbm"),
    ("F5 d=1/4; Eb5 d=1/4; Db5 d=1/4; C5 d=1/4", "Eb7"),
    ("Bb4 d=1/2; F4 d=1/2", "Bbm"),
    ("Db5 d=1/4; F5 d=1/4; Ab5 d=1/4; G5 d=1/4", "Db"),
    ("F5 d=1/2; Eb5 d=1/4; Db5 d=1/4", "Dbmaj7"),
    ("C5 d=1/4; Eb5 d=1/4; G5 d=1/4; F5 d=1/4", "Eb7"),
    ("Db5 d=1/2; Ab4 d=1/2", "Db"),
], _wave16)

_DEV2 = _bars([
    ("G4 d=1/4; Bb4 d=1/4; Db5 d=1/4; C5 d=1/4", "Gm7b5"),
    ("Bb4 d=1/4; Db5 d=1/4; F5 d=1/4; E5 d=1/4", "C7"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Fm"),
    ("G4 d=1/2; C5 d=1/2", "C7"),
    ("F5 d=1/4; Ab5 d=1/4; C6 d=1/4; Bb5 d=1/4", "Fm"),
    ("Ab5 d=1/4; G5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Db"),
    ("F5 d=1/4; Ab5 d=1/4; C6 d=1/4; Eb6 d=1/4", "Bbm"),
    ("Db6 d=1/2; C6 d=1/4; Bb5 d=1/4", "Eb7"),
    ("C6 d=1/4; Bb5 d=1/4; Ab5 d=1/4; G5 d=1/4", "Ab"),
    ("Ab5 d=1/4; G5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Db"),
    ("F5 d=1/4; G5 d=1/4; Ab5 d=1/4; Bb5 d=1/4", "Gm7b5"),
    ("C6 d=1/2; G5 d=1/2", "C7"),
], _wave16)

# 高潮（81–88）：M1 扩大时值（四分 → 二分）后向上模进；F6 只在 86。
_CLIMAX = _bars([
    ("Ab4 d=1/2; C5 d=1/2", "Fm"),
    ("F5 d=1/2; Eb5 d=1/2", "Bbm"),
    ("Db5 d=1/2; F5 d=1/2", "Db"),
    ("Ab5 d=1/2; G5 d=1/2", "Eb7"),
    ("Ab5 d=1/2; C6 d=1/2", "Ab"),
    ("F6 d=1/2; C6 d=1/2", "Fm"),
    ("Eb6 d=1/2; C6 d=1/2", "Db"),
    ("Ab5 d=1/2; G5 d=1/2", "C7"),
], _oct8)

# ---------------------------------------------------------------- 再现部（89–124）

_R1 = _bars([
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Bb4 d=1/4", "Fm"),
    ("Ab4 d=1/2; G4 d=1/4; F4 d=1/4", "Fm"),
    ("C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4; G4 d=1/4", "Fm"),
    ("F4 d=1/2; C4 d=1/2", "Fm"),
    ("Ab4 d=1/4; C5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Fm"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Db"),
    ("G4 d=1/4; Bb4 d=1/4; Db5 d=1/4; C5 d=1/4", "Gm7b5"),
    ("C5 d=1/2; G4 d=1/2", "C7"),
    ("F5 d=1/4; Eb5 d=1/4; Db5 d=1/4; C5 d=1/4", "Fm"),
    ("Bb4 d=1/4; Ab4 d=1/4; G4 d=1/4; F4 d=1/4", "Bbm"),
    ("Eb4 d=1/4; G4 d=1/4; Bb4 d=1/4; Db5 d=1/4", "Eb7"),
    ("C5 d=1/2; G4 d=1/4; E4 d=1/4", "C7"),
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Bb4 d=1/4", "Fm"),
    ("Ab4 d=1/4; G4 d=1/4; F4 d=1/4; Eb4 d=1/4", "Db"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Bbm"),
    ("G4 d=1/4; Bb4 d=1/4; C5 d=1/4; E5 d=1/4", "C7"),
], _arp16)

_RTRANS = _bars([
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Eb5 d=1/4", "Fm"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4; Ab4 d=1/4", "Bbm"),
    ("G4 d=1/4; A4 d=1/4; Bb4 d=1/4; C5 d=1/4", "C7"),
    ("D5 d=1/2; Bb4 d=1/2", "C7"),
], _arp16)

# 第二主题再现（109–120，F 大调）
_R2 = _bars([
    ("A4 d=1/2; C5 d=1/4; D5 d=1/4", "F"),
    ("C5 d=1/2; A4 d=1/2", "Fmaj7"),
    ("G4 d=1/4; Bb4 d=1/4; D5 d=1/4; C5 d=1/4", "Gm7"),
    ("A4 d=1/2; F4 d=1/2", "Bb"),
    ("F4 d=1/4; A4 d=1/4; C5 d=1/4; D5 d=1/4", "F"),
    ("E5 d=1/2; D5 d=1/4; C5 d=1/4", "C7"),
    ("Bb4 d=1/4; D5 d=1/4; F5 d=1/4; E5 d=1/4", "Bb"),
    ("C5 d=1/2; A4 d=1/2", "F"),
    ("A4 d=1/2; C5 d=1/4; F5 d=1/4", "F"),
    ("E5 d=1/2; D5 d=1/4; C5 d=1/4", "C7"),
    ("D5 d=1/4; C5 d=1/4; Bb4 d=1/4; A4 d=1/4", "Bb"),
    ("G4 d=1/2; Bb4 d=1/2", "C7"),
], _arp8)

_RCLOSE = _bars([
    ("F4 d=1/4; A4 d=1/4; C5 d=1/4; F5 d=1/4", "F"),
    ("E5 d=1/4; D5 d=1/4; C5 d=1/4; Bb4 d=1/4", "C7"),
    ("A4 d=1/4; C5 d=1/4; F5 d=1/4; E5 d=1/4", "Fmaj7"),
    ("D5 d=1/2; Bb4 d=1/2", "C7"),
], _arp8)

# ---------------------------------------------------------------- 尾声（125–136）

_CODA = _bars([
    ("F4 d=1/4; Ab4 d=1/4; C5 d=1/4; Eb5 d=1/4", "Fm"),
    ("Db5 d=1/2; C5 d=1/2", "Db"),
    ("Bb4 d=1/4; Db5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Bbm"),
    ("C5 d=1/2; Ab4 d=1/2", "C7"),
    ("F4 d=1/4; A4 d=1/4; C5 d=1/4; F5 d=1/4", "F"),
    ("E5 d=1/2; C5 d=1/2", "C7"),
    ("F5 d=1/4; E5 d=1/4; D5 d=1/4; C5 d=1/4", "Bb"),
    ("A4 d=1/2; F4 d=1/2", "F"),
], _arp8)

_CODA2 = _bars([
    ("C5 d=1/4; F5 d=1/4; A5 d=1/4; G5 d=1/4", "F"),
    ("F5 d=1/2; C5 d=1/2", "Fmaj7"),
    ("A4 d=1/4; C5 d=1/4; F5 d=1/4; A5 d=1/4", "F"),
    ("F5 d=1/2; C5 d=1/2", "F"),
], _close4)

SECTIONS: list[Section] = [
    ("Expo", _T1 + _TRANS + _T2 + _CLOSE),
    ("Dev", _DEV1 + _DEV2 + _CLIMAX),
    ("Recap", _R1 + _RTRANS + _R2 + _RCLOSE),
    ("Coda", _CODA + _CODA2),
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
    sections = _attach_pedal(SECTIONS, step=1)

    for bar, flags in [
        (1, ("dyn=pp",)), (9, ("dyn=p",)), (13, ("cresc=true",)),
        (24, ("hairpinEnd=true", "dyn=f")), (25, ("dyn=mf",)),
        (32, ("hairpinEnd=true", "dyn=p")), (33, ("dyn=mp",)),
        (41, ("cresc=true",)), (52, ("hairpinEnd=true", "dyn=f")),
        (53, ("dyn=mf",)), (60, ("hairpinEnd=true", "dyn=p")),
        (61, ("dyn=mf",)), (69, ("cresc=true",)),
        (76, ("hairpinEnd=true", "dyn=f")), (81, ("dyn=ff",)),
        (88, ("dim=true",)), (89, ("hairpinEnd=true", "dyn=mf")),
        (97, ("cresc=true",)), (104, ("hairpinEnd=true", "dyn=f")),
        (105, ("dyn=mf",)), (108, ("hairpinEnd=true", "dyn=mp")),
        (113, ("cresc=true",)), (120, ("hairpinEnd=true", "dyn=f")),
        (121, ("dyn=mf",)), (124, ("hairpinEnd=true", "dyn=p")),
        (129, ("dyn=mf",)), (133, ("cresc=true",)),
        (136, ("hairpinEnd=true", "dyn=f")),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 长明（F 小调 → F 大调 · {total} 小节奏鸣曲）",
        "# composer: ScoreIR AI",
        "# key: F Minor",
        "# time: 4/4",
        "# tempo: Allegro moderato  ♩=104（演奏用 tempo map 见 corpus/performance/changming-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；呈示（F 小调 / A♭ 大调）–展开（B♭ 小调 / D♭ 大调 / G 小调）–"
        "再现（第二主题转 F 大调）–尾声（F 小调转 F 大调），演奏约 5 分钟。"
        "4/4 十六分琶音织体；最高音 F6 只在第 86 小节出现一次，"
        "由第一主题头 F–A♭–C–B♭ 扩大时值（四分→二分）后向上模进推到。"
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


BUILDS = {"changming.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

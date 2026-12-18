"""《云锦》—— 104 小节钢琴小品（A♭ 大调 / 6/8，演奏约 4 分 50 秒）。

曲式 **Intro(8) – Theme(20) – Var I(20) – Var II(16) – Var III(16) – Var IV(16) – Coda(8)**。

审美目标：**优雅华丽**。这是五首里的"变奏曲"：不换主题另起段落，
而是把同一支 20 小节的歌依次换织体、换调、换音区，最后用**扩大时值**推到顶。
与《苔痕》《鎏光》（4/4）、《琉璃》（3/4 圆舞曲）区分：

* 拍号 **6/8**，织体是**船歌**的摇橹：低音三拍 + 和弦三拍，
  变奏里换成六音琶音、合唱式、宽琶音、八度低音；
* 调性 **A♭ 大调**（四个降号），中段走 **F 小调**（关系小调）与
  **C 大调**（♭III 半音中音），不碰前三首的调；
* 曲式是**主题与变奏**，不是回旋、不是引子—发展—高潮。

材料：
* M1「织」：三音叹息 **E♭–D♭–C**（附点四分起），主题的每一句都用它收尾；
* M2「挑」：**A♭–C–E♭–F** 四音上行，第二句的抬头；
* M3「收」：**B♭–A♭** 的落尾，只出现在句末与尾声。

高潮（Var IV，81–96）：把主题头 **E♭–D♭–C–B♭ 扩大一倍时值**，
写成每小节一个长音；90 小节接主题第二句的上行；
**A♭6 只在第 95 小节出现一次**，是全曲最高音。
和声在属功能上加 **E♭9** 与 **E♭7sus**，比主题的七和弦多一层张力；
左手用 `_surge6` 的八度低音 + 宽和弦，靠织体加宽而不是加音符。

约束：
* 每小节两手各自恰好 6 个八分（= 3/4 全音符），`_bar` 生成时自检；
* 踏板每小节换一次（`_attach_pedal(..., step=1)`），段末抬起；
* 力度只在段首与发卡线端点写，避免 `dynamic_repeat`；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/perform.py --time-signature 6/8` + `corpus/performance/yunjin-tempo.json`。

用法：
    python compositions/yunjin.py
    python -m scoreir.cli sem corpus/scores/piano/yunjin.txt
    python -m scoreir.cli structure corpus/scores/piano/yunjin.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 3 / 4          # 6/8：每小节 6 个八分 = 3 个四分


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _e(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/8", *flags)


def _q(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/4", *flags)


def _h(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/2", *flags)


def _dq(pitch: str, *flags: str) -> str:
    return _n(pitch, "3/8", *flags)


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
        raise ValueError(f"右手时值不等于 6/8：{_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 6/8：{_beats(lh)} {lh}")
    return (rh, lh)


def _m(line: str) -> list[str]:
    return [s.strip() for s in line.split(";") if s.strip()]


# ---------------------------------------------------------------- 和声与织体

CHORD: dict[str, tuple[str, str, str, str, str]] = {
    "Ab":      ("Ab2", "Eb3", "Ab3", "C4", "Eb4"),
    "Abmaj7":  ("Ab2", "Eb3", "Ab3", "C4", "G4"),
    "Abmaj9":  ("Ab2", "Eb3", "Ab3", "C4", "Bb4"),
    "Db":      ("Db2", "Ab2", "Db3", "F3", "Ab3"),
    "Dbmaj7":  ("Db2", "Ab2", "Db3", "F3", "C4"),
    "Dbmaj9":  ("Db2", "Ab2", "Db3", "F3", "Eb4"),
    "Eb7":     ("Eb2", "Bb2", "Eb3", "G3", "Db4"),
    "Eb9":     ("Eb2", "Bb2", "Eb3", "G3", "F4"),
    "Eb7sus":  ("Eb2", "Bb2", "Eb3", "Ab3", "Db4"),
    "Fm7":     ("F2", "C3", "F3", "Ab3", "Eb4"),
    "Fm9":     ("F2", "C3", "F3", "Ab3", "G4"),
    "Bbm7":    ("Bb2", "F3", "Bb3", "Db4", "Ab4"),
    "Cm7":     ("C3", "G3", "C4", "Eb4", "Bb4"),
    "C7":      ("C3", "G3", "C4", "E4", "Bb4"),
    "C":       ("C3", "G3", "C4", "E4", "G4"),
    "Cmaj7":   ("C3", "G3", "C4", "E4", "B4"),
    "F":       ("F2", "C3", "F3", "A3", "C4"),
    "Fmaj7":   ("F2", "C3", "F3", "A3", "E4"),
    "Am7":     ("A2", "E3", "A3", "C4", "G4"),
    "G7":      ("G2", "D3", "G3", "B3", "F4"),
}


def _flow6(name: str) -> list[str]:
    """六音琶音：变奏 I 的摇橹。"""
    r, f, o, t, c = CHORD[name]
    return [_e(r), _e(f), _e(o), _e(t), _e(c), _e(f)]


def _rock6(name: str) -> list[str]:
    """主题：低音三拍 + 和弦三拍，最稳的船歌。"""
    r, f, o, t, c = CHORD[name]
    return [_dq(r), _dq(f"{o}+{t}+{c}")]


def _wave6(name: str) -> list[str]:
    """变奏 III：宽音程来回，像桨划开水面。"""
    r, f, o, t, c = CHORD[name]
    return [_e(r), _e(o), _e(f), _e(c), _e(t), _e(o)]


def _chorale6(name: str) -> list[str]:
    """变奏 II：二分 + 四分，收住摇橹，像合唱。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{f}"), _q(f"{o}+{t}+{c}")]


def _surge6(name: str) -> list[str]:
    """变奏 IV：八度低音 + 宽和弦。"""
    r, f, o, t, c = CHORD[name]
    return [_dq(f"{r}+{o}"), _dq(f"{f}+{t}+{c}")]


def _close6(name: str) -> list[str]:
    """尾声：三拍低音 + 三拍五音。"""
    r, f, o, t, c = CHORD[name]
    return [_dq(f"{r}+{f}"), _dq(f"{o}")]


def _bars(rows: list[tuple[str, str]], tex) -> list[Measure]:
    return [_bar(_m(m), tex(c)) for m, c in rows]


# ---------------------------------------------------------------- Intro（1–8）

_INTRO = _bars([
    ("Ab4 d=3/8; C5 d=3/8", "Abmaj7"),
    ("Eb5 d=3/8; Db5 d=1/8; C5 d=1/8; Bb4 d=1/8", "Dbmaj7"),
    ("C5 d=3/8; Eb5 d=3/8", "Fm7"),
    ("Db5 d=3/8; C5 d=3/8", "Eb7"),
    ("Eb5 d=3/8; G5 d=3/8", "Abmaj7"),
    ("Ab5 d=3/8; G5 d=1/8; F5 d=1/8; Eb5 d=1/8", "Dbmaj7"),
    ("Eb5 d=3/8; C5 d=3/8", "Eb7"),
    ("Bb4 d=3/8; Ab4 d=3/8", "Eb7sus"),
], _wave6)

# ---------------------------------------------------------------- Theme（9–28）

_THEME_ROWS: list[tuple[str, str]] = [
    ("Eb5 d=3/8; Db5 d=1/8; C5 d=1/8; Bb4 d=1/8", "Abmaj7"),
    ("C5 d=3/8; Eb5 d=1/8; F5 d=1/8; Eb5 d=1/8", "Fm7"),
    ("Db5 d=3/8; C5 d=3/8", "Dbmaj7"),
    ("Bb4 d=3/8; Ab4 d=3/8", "Eb7sus"),
    ("Ab4 d=3/8; C5 d=1/8; Eb5 d=1/8; F5 d=1/8", "Abmaj7"),
    ("Eb5 d=3/8; Db5 d=1/8; C5 d=1/8; Bb4 d=1/8", "Fm7"),
    ("C5 d=3/8; Eb5 d=1/8; G5 d=1/8; F5 d=1/8", "Dbmaj7"),
    ("Eb5 d=3/8; Db5 d=3/8", "Eb7"),
    ("Eb5 d=3/8; F5 d=1/8; G5 d=1/8; Ab5 d=1/8", "Abmaj7"),
    ("G5 d=3/8; F5 d=1/8; Eb5 d=1/8; Db5 d=1/8", "Cm7"),
    ("Eb5 d=3/8; F5 d=3/8", "Fm7"),
    ("Eb5 d=3/8; Db5 d=3/8", "Bbm7"),
    ("C5 d=3/8; Eb5 d=1/8; Ab5 d=1/8; G5 d=1/8", "Abmaj7"),
    ("F5 d=3/8; Eb5 d=1/8; Db5 d=1/8; C5 d=1/8", "Dbmaj7"),
    ("Db5 d=3/8; C5 d=1/8; Bb4 d=1/8; Ab4 d=1/8", "Eb7"),
    ("Bb4 d=3/8; Ab4 d=3/8", "Ab"),
    ("Ab4 d=3/8; C5 d=3/8", "Abmaj7"),
    ("Db5 d=3/8; F5 d=3/8", "Dbmaj7"),
    ("Eb5 d=3/8; G5 d=3/8", "Eb9"),
    ("Ab5 d=3/8; Eb5 d=3/8", "Abmaj9"),
]

_THEME = _bars(_THEME_ROWS, _rock6)

# ---------------------------------------------------------------- Var I（29–48）
#
# 同一支旋律，左手拆成六音琶音；句末长音加回音，像锦上添花。

_V1_ROWS: list[tuple[str, str]] = []
for _i, (_mel, _ch) in enumerate(_THEME_ROWS):
    if _i in (3, 7, 15, 19):
        _mel = _mel + " orn=turn"
    _V1_ROWS.append((_mel, _ch))

_V1 = _bars(_V1_ROWS, _flow6)

# ---------------------------------------------------------------- Var II（49–64，F 小调）
#
# 关系小调，旋律压低到 F4–F5，左手收成合唱式；叹息的方向改成上行。

_V2 = _bars([
    ("F4 d=3/8; Ab4 d=1/8; C5 d=1/8; Db5 d=1/8", "Fm7"),
    ("C5 d=3/8; Bb4 d=1/8; Ab4 d=1/8; G4 d=1/8", "C7"),
    ("Ab4 d=3/8; F4 d=3/8", "Fm7"),
    ("G4 d=3/8; F4 d=3/8", "C7"),
    ("C5 d=3/8; Db5 d=1/8; Eb5 d=1/8; F5 d=1/8", "Dbmaj7"),
    ("Eb5 d=3/8; Db5 d=1/8; C5 d=1/8; Bb4 d=1/8", "Bbm7"),
    ("Ab4 d=3/8; C5 d=3/8", "Fm7"),
    ("Bb4 d=3/8; Ab4 d=3/8", "Eb7"),
    ("F5 d=3/8; Eb5 d=1/8; Db5 d=1/8; C5 d=1/8", "Dbmaj7"),
    ("C5 d=3/8; Ab4 d=1/8; F4 d=1/8; Ab4 d=1/8", "Fm7"),
    ("Bb4 d=3/8; Db5 d=3/8", "Bbm7"),
    ("C5 d=3/8; E5 d=3/8", "C7"),
    ("F5 d=3/8; Eb5 d=1/8; Db5 d=1/8; C5 d=1/8", "Dbmaj7"),
    ("Db5 d=3/8; C5 d=1/8; Bb4 d=1/8; Ab4 d=1/8", "Bbm7"),
    ("G4 d=3/8; Bb4 d=3/8", "C7"),
    ("F4 d=3/8; Ab4 d=3/8", "Fm7"),
], _chorale6)

# ---------------------------------------------------------------- Var III（65–80，C 大调）
#
# ♭III 半音中音，全曲最亮：旋律加到八度，左手宽琶音。

_V3 = _bars([
    ("G5+G4 d=3/8; E5+E4 d=1/8; G5+G4 d=1/8; C6+C5 d=1/8", "C"),
    ("B5+B4 d=3/8; G5+G4 d=1/8; E5+E4 d=1/8; G5+G4 d=1/8", "Cmaj7"),
    ("A5+A4 d=3/8; C6+C5 d=3/8", "Am7"),
    ("F5+F4 d=3/8; A5+A4 d=3/8", "Fmaj7"),
    ("G5+G4 d=3/8; B5+B4 d=1/8; D6+D5 d=1/8; B5+B4 d=1/8", "G7"),
    ("E6+E5 d=3/8; D6+D5 d=1/8; B5+B4 d=1/8; G5+G4 d=1/8", "G7"),
    ("C6+C5 d=3/8; E6+E5 d=3/8", "C"),
    ("D6+D5 d=3/8; B5+B4 d=3/8", "G7"),
    ("E6+E5 d=3/8; G6+G5 d=1/8; F6+F5 d=1/8; E6+E5 d=1/8", "C"),
    ("D6+D5 d=3/8; C6+C5 d=1/8; B5+B4 d=1/8; G5+G4 d=1/8", "Am7"),
    ("A5+A4 d=3/8; C6+C5 d=3/8", "F"),
    ("B5+B4 d=3/8; D6+D5 d=3/8", "G7"),
    ("C6+C5 d=3/8; E6+E5 d=3/8", "C"),
    ("B5+B4 d=3/8; G5+G4 d=1/8; E5+E4 d=1/8; D5+D4 d=1/8", "G7"),
    ("C6+C5 d=3/8; E6+E5 d=3/8", "F"),
    ("D6+D5 d=3/8; B5+B4 d=3/8", "G7"),
], _wave6)

# ---------------------------------------------------------------- Var IV（81–96）
#
# 主题头扩大一倍时值；90 小节接主题第二句的上行；A♭6 只在第 95 小节出现一次。

_V4 = _bars([
    ("Eb5 d=3/4", "Abmaj9"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4", "Abmaj7"),
    ("C5 d=3/4", "Fm9"),
    ("Eb5 d=1/4; F5 d=1/4; Eb5 d=1/4", "Fm9"),
    ("Db5 d=3/4", "Dbmaj9"),
    ("C5 d=3/4", "Dbmaj7"),
    ("Bb4 d=3/4", "Eb7sus"),
    ("Ab4 d=3/4", "Eb9"),
    ("Ab4 d=3/4", "Abmaj9"),
    ("C5 d=1/4; Eb5 d=1/4; F5 d=1/4", "Abmaj7"),
    ("Eb5 d=3/4", "Fm9"),
    ("Db5 d=1/4; C5 d=1/4; Bb4 d=1/4", "Fm7"),
    ("C5 d=3/4", "Dbmaj9"),
    ("Eb5 d=1/4; G5 d=1/4; Ab5 d=1/4", "Dbmaj7"),
    ("Ab6 d=3/4", "Abmaj9"),
    ("Eb6 d=3/4", "Eb9"),
], _surge6)

# ---------------------------------------------------------------- Coda（97–104）

_CODA = _bars([
    ("Ab4 d=3/8; C5 d=3/8", "Abmaj7"),
    ("Eb5 d=3/8; Db5 d=1/8; C5 d=1/8; Bb4 d=1/8", "Dbmaj7"),
    ("C5 d=3/8; Eb5 d=3/8", "Fm7"),
    ("Db5 d=3/8; C5 d=3/8", "Eb7"),
    ("Ab4 d=3/8; C5 d=1/8; Eb5 d=1/8; F5 d=1/8", "Abmaj7"),
    ("Eb5 d=3/8; Db5 d=3/8", "Dbmaj7"),
    ("C5 d=3/8; Bb4 d=3/8", "Eb7sus"),
    ("Ab4 d=3/4", "Abmaj9"),
], _close6)

SECTIONS: list[Section] = [
    ("Intro", _INTRO), ("Theme", _THEME), ("VarI", _V1), ("VarII", _V2),
    ("VarIII", _V3), ("VarIV", _V4), ("Coda", _CODA),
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
    at(17, "cresc=true")
    at(24, "hairpinEnd=true", "dyn=f")
    at(29, "dyn=mf")
    at(37, "cresc=true")
    at(44, "hairpinEnd=true", "dyn=f")
    at(45, "dim=true")
    at(48, "hairpinEnd=true", "dyn=p")
    at(49, "dyn=mp")
    at(57, "cresc=true")
    at(64, "hairpinEnd=true", "dyn=mf")
    at(73, "cresc=true")
    at(80, "hairpinEnd=true", "dyn=f")
    at(81, "dyn=ff")
    at(89, "dim=true")
    at(96, "hairpinEnd=true", "dyn=f")
    at(97, "dyn=p")
    at(101, "dim=true")
    at(104, "hairpinEnd=true", "dyn=pp")

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 云锦（A♭ 大调 · {total} 小节变奏曲）",
        "# composer: ScoreIR AI",
        "# key: Ab Major",
        "# time: 6/8",
        "# tempo: Andante barcarola  ♩=66（演奏用 tempo map 见 corpus/performance/yunjin-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro–Theme–Var I–Var II（F 小调）–Var III（C 大调）–Var IV–Coda，"
        "演奏约 4 分 50 秒。6/8 船歌织体；最高音 A♭6 只在第 95 小节出现一次，"
        "由主题头扩大一倍时值后接主题第二句上行推到。"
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


BUILDS = {"yunjin.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

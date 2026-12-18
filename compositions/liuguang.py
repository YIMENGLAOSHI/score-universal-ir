"""《鎏光》—— 112 小节钢琴小品（D♭ 大调 / 4/4，演奏约 6 分 20 秒）。

曲式 **Intro(8) – A(16) – A′(16) – B(16) – Development(24) – Climax(12) – A″(12) – Coda(8)**。

审美目标：**优雅华丽**，不是炫技。手段是声乐化的长线条、延伸和弦与半音中音、
装饰音与宽琶音、内声部对位、宽阔的左手；不做 New Age 循环，也不靠连续轰炸。

材料（与《苔痕》无关，全部新写）：
* M1「鎏」：上行三度后回落（F–A♭–G♭），像光在金属上滑一下；
* M2「垂」：六度下行（A♭–C / B♭–D♭），负责句尾的落下；
* M3「绕」：回旋三音（B♭–A♭–G♭–A♭），只在中段与尾声做装饰性回旋。
  三音以不同织体重现，但每段只主打一个，避免互相打架。

调性弧：D♭ 大调（A / A′）→ B♭ 小调（B）→ G♭ 大调（发展段前半）
→ **B 大调**（第 61–64 小节，半音中音，全曲最亮的四小节）→ 回到 D♭（climax）
→ D♭（A″，加九音）→ D♭（Coda，pp）。
转调都走共同音或半音中音（B 是 D♭ 的下方小三度），不硬切。

高潮设计（不是加音量）：
* 和声升级：第 81 小节起改用 **D♭maj9 / G♭maj7 / A♭7** 的延伸和弦，
  左手全宽八度 + 五度，右手八度旋律；
* 织体升级：从发展段的四分八度推进，换成二分八度和弦（`_surge`）；
* 音区升级：全曲最高音 **F6 只在第 81 小节**出现一次，落在 72% 处；
* 之后 86–92 小节逐层退潮，A″ 用加九音的 D♭ 安静地回来说同一句话。

约束：
* 每小节两手各自恰好 1 个全音符（= 4 拍），`_bar` 生成时自检；
* 踏板每小节换一次（`_attach_pedal(..., step=1)`），段末抬起；
* 力度只在段首与发卡线端点写，避免 `dynamic_repeat`；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/perform.py` + `corpus/performance/liuguang-tempo.json`。
* 112 小节超出 `romantic-miniature`（1–16）的篇幅，故不声明 form-spec。

用法：
    python compositions/liuguang.py
    python -m scoreir.cli sem corpus/scores/piano/liuguang.txt
    python -m scoreir.cli structure corpus/scores/piano/liuguang.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 1.0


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
# 每个和弦五个位置：(低音, 五音/六音, 根音八度, 三音, 色彩音)。
# 色彩音放七音、九音或六音 —— 这是"延伸和弦"在织体上的落点。

CHORD: dict[str, tuple[str, str, str, str, str]] = {
    "Db":     ("Db2", "Ab2", "Db3", "F3", "Ab3"),
    "Dbmaj9": ("Db2", "Ab2", "Db3", "F3", "Eb4"),
    "Db/F":   ("F2", "Db3", "F3", "Ab3", "Db4"),
    "Bbm":    ("Bb2", "F3", "Bb3", "Db4", "F4"),
    "Bbm7":   ("Bb2", "F3", "Bb3", "Db4", "Ab4"),
    "Gb":     ("Gb2", "Db3", "Gb3", "Bb3", "Db4"),
    "Gbmaj7": ("Gb2", "Db3", "Gb3", "Bb3", "F4"),
    "Ab":     ("Ab2", "Eb3", "Ab3", "C4", "Eb4"),
    "Ab7":    ("Ab2", "Eb3", "Ab3", "C4", "Gb4"),
    "Ab7sus": ("Ab2", "Eb3", "Ab3", "Db4", "Gb4"),
    "Eb":     ("Eb2", "Bb2", "Eb3", "G3", "Bb3"),
    "Ebm7":   ("Eb2", "Bb2", "Eb3", "Gb3", "Db4"),
    "F7":     ("F2", "C3", "F3", "A3", "Eb4"),
    "Fm7":    ("F2", "C3", "F3", "Ab3", "Eb4"),
    "Bmaj7":  ("B2", "F#3", "B3", "D#4", "A#4"),
    "G#m7":   ("G#2", "D#3", "G#3", "B3", "F#4"),
    "F#7":    ("F#2", "C#3", "F#3", "A#3", "E4"),
}


def _roll(name: str) -> list[str]:
    """八分琶音，跨十度：A 段的主要织体。"""
    r, f, o, t, c = CHORD[name]
    return [_e(p) for p in (r, f, o, t, c, t, o, f)]


def _arp_high(name: str) -> list[str]:
    """从高音区落下的琶音：引子与尾声明亮而薄。"""
    r, f, o, t, c = CHORD[name]
    return [_e(p) for p in (o, t, c, t, o, f, r, f)]


def _roll_oct(name: str) -> list[str]:
    """八度低音 + 两个四分和弦：A′ 与 B 之后的宽织体。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{o}"), _q(f"{f}+{t}"), _q(f"{o}+{c}")]


def _chorale(name: str) -> list[str]:
    """两个二分和弦：B 段的合唱式推进。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{f}"), _h(f"{o}+{t}+{c}")]


def _oct_bass(name: str) -> list[str]:
    """四分八度低音 + 柱式：发展段中段的推进。"""
    r, f, o, t, c = CHORD[name]
    return [_q(f"{r}+{o}"), _q(f"{f}+{c}"), _q(f"{t}+{o}"), _q(f"{f}+{t}")]


def _surge(name: str) -> list[str]:
    """八度低音 + 八度和弦：climax 的全宽织体。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{o}+{f}"), _h(f"{o}+{t}+{c}")]


def _thick(name: str) -> list[str]:
    """低音二分 + 两个四分和弦：A″ 的加厚织体。"""
    r, f, o, t, c = CHORD[name]
    return [_h(f"{r}+{f}"), _q(f"{o}+{t}"), _q(f"{c}+{t}")]


def _close(name: str) -> list[str]:
    """收束：二分和弦 + 二分低音。"""
    r, f, o, _t, _c = CHORD[name]
    return [_h(f"{r}+{f}"), _h(f"{o}")]


# ---------------------------------------------------------------- Intro（1–8）

_INTRO: list[Measure] = [
    _bar([_q("Ab5"), _q("F5"), _q("Gb5"), _q("F5")], _arp_high("Db")),
    _bar([_h("Bb5"), _q("Ab5"), _q("F5")], _arp_high("Bbm7")),
    _bar([_q("Gb5"), _q("Ab5"), _h("Bb5")], _arp_high("Gb")),
    _bar([_h("Ab5"), _h("Gb5")], _arp_high("Ab7sus")),
    _bar([_q("Ab5"), _q("F5"), _q("Gb5"), _q("F5")], _arp_high("Db")),
    _bar([_h("Bb5"), _q("Ab5"), _q("Gb5")], _arp_high("Bbm7")),
    _bar([_q("F5"), _q("Eb5"), _h("Db5")], _arp_high("Eb")),
    _bar([_h("Eb5"), _q("C5"), _q("Eb5", "phrase=true")], _arp_high("Ab7")),
]

# ---------------------------------------------------------------- A（9–24，双乐句）

_A: list[Measure] = [
    _bar([_h("F5", "slurStart=true"), _q("Eb5"), _q("Db5")], _roll("Db")),
    _bar([_q("Db5"), _q("Eb5"), _h("F5", "slurEnd=true")], _roll("Bbm7")),
    _bar([_h("Gb5", "slurStart=true"), _q("F5"), _q("Eb5")], _roll("Gbmaj7")),
    _bar([_h("Eb5"), _q("Db5"), _q("C5", "slurEnd=true")], _roll("Ab7")),
    _bar([_h("Db5", "slurStart=true"), _q("F5"), _q("Ab5")], _roll("Db/F")),
    _bar([_h("Gb5"), _q("F5"), _q("Db5", "slurEnd=true")], _roll("Bbm7")),
    _bar([_q("Eb5"), _q("F5"), _q("Gb5"), _q("Ab5")], _roll("Ebm7")),
    _bar([_w("F5", "phrase=true")], _roll("Db")),
    _bar([_h("Ab5", "slurStart=true"), _q("Gb5"), _q("F5")], _roll("Db")),
    _bar([_q("Gb5"), _q("F5"), _h("Eb5", "slurEnd=true")], _roll("Bbm7")),
    _bar([_h("F5", "slurStart=true"), _q("Gb5"), _q("Ab5")], _roll("Gbmaj7")),
    _bar([_h("Bb5"), _q("Ab5"), _q("Gb5", "slurEnd=true")], _roll("Ab7")),
    _bar([_h("Ab5", "slurStart=true"), _q("F5"), _q("Db5")], _roll("Db/F")),
    _bar([_q("F5"), _q("Gb5"), _h("Ab5", "slurEnd=true")], _roll("Bbm7")),
    _bar([_q("Gb5"), _q("F5"), _q("Eb5"), _q("Db5")], _roll("Ebm7")),
    _bar([_w("Db5", "orn=turn", "phrase=true")], _roll("Db")),
]

# ---------------------------------------------------------------- A′（25–40）
#
# 前 8 小节主题原样，长音上加内声部（三度/六度）；33–40 是新续句，
# 在第 36 小节用 F7 的 A♮ 把色彩拧一下，再回到 B♭m。

_A2: list[Measure] = [
    _bar([_h("F5+Db5", "slurStart=true"), _q("Eb5"), _q("Db5")], _roll_oct("Db")),
    _bar([_q("Db5"), _q("Eb5"), _h("F5+Db5", "slurEnd=true")], _roll_oct("Bbm7")),
    _bar([_h("Gb5+Db5", "slurStart=true"), _q("F5"), _q("Eb5")], _roll_oct("Gbmaj7")),
    _bar([_h("Eb5+C5"), _q("Db5"), _q("C5", "slurEnd=true")], _roll_oct("Ab7")),
    _bar([_h("Db5+Ab4", "slurStart=true"), _q("F5"), _q("Ab5")], _roll_oct("Db/F")),
    _bar([_h("Gb5+Db5"), _q("F5"), _q("Db5", "slurEnd=true")], _roll_oct("Bbm7")),
    _bar([_q("Eb5"), _q("F5"), _q("Gb5"), _q("Ab5+Eb5")], _roll_oct("Ebm7")),
    _bar([_w("F5+Db5", "phrase=true")], _roll_oct("Db")),
    _bar([_h("Bb5", "slurStart=true"), _q("Ab5"), _q("Gb5")], _roll_oct("Gbmaj7")),
    _bar([_h("F5"), _q("Eb5"), _q("Db5", "slurEnd=true")], _roll_oct("Ab7")),
    _bar([_h("Db5", "slurStart=true"), _q("F5"), _q("Bb5")], _roll_oct("Bbm")),
    _bar([_h("C5"), _q("A5"), _q("F5", "slurEnd=true")], _roll_oct("F7")),
    _bar([_q("Gb5"), _q("Ab5"), _h("Bb5", "slurStart=true")], _roll_oct("Gbmaj7")),
    _bar([_h("Bb5"), _q("Ab5"), _q("F5", "slurEnd=true")], _roll_oct("Ab7")),
    _bar([_h("F5", "slurStart=true"), _q("Db5"), _q("Bb4")], _roll_oct("Bbm")),
    _bar([_h("C5"), _q("Eb5"), _q("F5", "slurEnd=true", "phrase=true")], _roll_oct("Ab7")),
]

# ---------------------------------------------------------------- B（41–56，B♭ 小调）
#
# 合唱式和弦，旋律压低到 F4–D♭5，长线条；49–56 逐步抬头，56 小节停在 F7。

_B: list[Measure] = [
    _bar([_h("F4", "slurStart=true"), _q("Ab4"), _q("Bb4")], _chorale("Bbm")),
    _bar([_h("Db5"), _q("C5"), _q("Bb4", "slurEnd=true")], _chorale("Gbmaj7")),
    _bar([_h("Bb4", "slurStart=true"), _q("Gb4"), _q("Eb4")], _chorale("Ebm7")),
    _bar([_h("F4"), _q("A4"), _q("C5", "slurEnd=true")], _chorale("F7")),
    _bar([_h("Db5", "slurStart=true"), _q("Bb4"), _q("F4")], _chorale("Bbm")),
    _bar([_h("Ab4"), _q("Gb4"), _q("F4", "slurEnd=true")], _chorale("Db/F")),
    _bar([_h("Gb4", "slurStart=true"), _q("Bb4"), _q("Db5")], _chorale("Gbmaj7")),
    _bar([_h("C5"), _q("A4"), _q("F4", "slurEnd=true", "phrase=true")], _chorale("F7")),
    _bar([_h("Bb4", "slurStart=true"), _q("Db5"), _q("F5")], _chorale("Bbm")),
    _bar([_h("Eb5"), _q("Db5"), _q("Bb4", "slurEnd=true")], _chorale("Ebm7")),
    _bar([_h("Bb4", "slurStart=true"), _q("Db5"), _q("Gb5")], _chorale("Gbmaj7")),
    _bar([_h("F5"), _q("Eb5"), _q("Db5", "slurEnd=true")], _chorale("Db")),
    _bar([_h("C5", "slurStart=true"), _q("Eb5"), _q("F5")], _chorale("F7")),
    _bar([_h("Db5"), _q("F5"), _q("Ab5", "slurEnd=true")], _chorale("Db")),
    _bar([_h("Gb5", "slurStart=true"), _q("F5"), _q("Eb5")], _chorale("Ebm7")),
    _bar([_w("F5", "slurEnd=true", "phrase=true")], _chorale("F7")),
]

# ---------------------------------------------------------------- Development（57–80）
#
# 57–64：G♭ 大调 → B 大调（半音中音，全曲最亮）→ B 大调主和弦；
# 65–72：E♭m7–Fm7–G♭–A♭ 的上升模进，左手八度四分推进；
# 73–80：织体加宽到八度和弦，79–80 停在 A♭ 属持续上。

_DEV: list[Measure] = [
    _bar([_h("Bb5", "slurStart=true"), _q("Ab5"), _q("Gb5")], _roll_oct("Gbmaj7")),
    _bar([_q("Gb5"), _q("F5"), _h("Eb5", "slurEnd=true")], _roll_oct("Ebm7")),
    _bar([_h("Eb5", "slurStart=true"), _q("F5"), _q("Gb5")], _roll_oct("Ab7")),
    _bar([_h("F5"), _q("Eb5"), _q("Db5", "slurEnd=true", "phrase=true")], _roll_oct("Db")),
    _bar([_h("F#5", "slurStart=true"), _q("E5"), _q("D#5")], _roll_oct("Bmaj7")),
    _bar([_q("D#5"), _q("E5"), _h("F#5", "slurEnd=true")], _roll_oct("G#m7")),
    _bar([_h("F#5", "slurStart=true"), _q("E5"), _q("C#5")], _roll_oct("F#7")),
    _bar([_w("D#5", "slurEnd=true", "phrase=true")], _roll_oct("Bmaj7")),
    _bar([_q("Gb5"), _q("Ab5"), _h("Bb5", "slurStart=true")], _oct_bass("Ebm7")),
    _bar([_q("Ab5"), _q("Bb5"), _h("Ab5", "slurEnd=true")], _oct_bass("Fm7")),
    _bar([_h("Bb5", "slurStart=true"), _q("Ab5"), _q("Gb5")], _oct_bass("Gbmaj7")),
    _bar([_q("Gb5"), _q("F5"), _h("Eb5", "slurEnd=true")], _oct_bass("Ab7")),
    _bar([_h("F5", "slurStart=true"), _q("Gb5"), _q("Ab5")], _oct_bass("Bbm")),
    _bar([_h("Bb5"), _q("Ab5"), _q("Gb5", "slurEnd=true")], _oct_bass("Ebm7")),
    _bar([_h("A5", "slurStart=true"), _q("F5"), _q("C5")], _oct_bass("F7")),
    _bar([_h("F5"), _q("Eb5"), _q("Db5", "slurEnd=true", "phrase=true")], _oct_bass("Ab7")),
    _bar([_q("Db5"), _q("F5"), _h("Ab5", "slurStart=true")], _surge("Db/F")),
    _bar([_h("Bb5"), _q("Ab5"), _q("Gb5", "slurEnd=true")], _surge("Gbmaj7")),
    _bar([_h("Ab5", "slurStart=true"), _q("Bb5"), _q("C6")], _surge("Ab7")),
    _bar([_h("Db6"), _q("C6"), _q("Bb5", "slurEnd=true")], _surge("Bbm")),
    _bar([_h("Bb5", "slurStart=true"), _q("Gb5"), _q("Eb5")], _surge("Ebm7")),
    _bar([_q("F5"), _q("A5"), _h("C6", "slurEnd=true")], _surge("F7")),
    _bar([_h("Db6", "slurStart=true"), _q("Bb5"), _q("Gb5")], _surge("Gbmaj7")),
    _bar([_w("Ab5", "slurEnd=true", "phrase=true")], _surge("Ab7")),
]

# ---------------------------------------------------------------- Climax（81–92）
#
# 延伸和弦 + 八度旋律 + 全宽左手；F6 只在第 81 小节出现一次。

_CLIMAX: list[Measure] = [
    _bar([_h("F6+F5", "slurStart=true"), _q("Eb6+Eb5"), _q("Db6+Db5")], _surge("Dbmaj9")),
    _bar([_h("Db6+Db5"), _q("Bb5+Bb4"), _q("Gb5+Gb4", "slurEnd=true")], _surge("Gbmaj7")),
    _bar([_h("Ab5+Ab4", "slurStart=true"), _q("Bb5+Bb4"), _q("C6+C5")], _surge("Ab7")),
    _bar([_w("Db6+Db5", "slurEnd=true")], _surge("Db")),
    _bar([_h("Db6+Db5", "slurStart=true"), _q("Bb5+Bb4"), _q("F5+F4")], _surge("Bbm7")),
    _bar([_h("Gb5+Gb4"), _q("Bb5+Bb4"), _q("Db6+Db5", "slurEnd=true")], _surge("Gbmaj7")),
    _bar([_h("C6+C5", "slurStart=true"), _q("Bb5+Bb4"), _q("Ab5+Ab4")], _surge("Ab7")),
    _bar([_w("F5+F4", "slurEnd=true", "phrase=true")], _surge("Db")),
    _bar([_h("Bb5+Bb4", "slurStart=true"), _q("Ab5+Ab4"), _q("Gb5+Gb4")], _surge("Gbmaj7")),
    _bar([_h("F5+F4"), _q("Eb5+Eb4"), _q("Db5+Db4", "slurEnd=true")], _surge("Ab7")),
    _bar([_h("Db5+Db4", "slurStart=true"), _q("F5+F4"), _q("Bb4+Bb3")], _surge("Bbm7")),
    _bar([_w("Db5+Db4", "slurEnd=true", "phrase=true")], _surge("Db")),
]

# ---------------------------------------------------------------- A″（93–104）

_A3: list[Measure] = [
    _bar([_h("F5", "slurStart=true"), _q("Eb5"), _q("Db5")], _thick("Dbmaj9")),
    _bar([_q("Db5"), _q("Eb5"), _h("F5", "slurEnd=true")], _thick("Bbm7")),
    _bar([_h("Gb5", "slurStart=true"), _q("F5"), _q("Eb5")], _thick("Gbmaj7")),
    _bar([_h("Eb5"), _q("Db5"), _q("C5", "slurEnd=true")], _thick("Ab7")),
    _bar([_h("Db5", "slurStart=true"), _q("F5"), _q("Ab5")], _thick("Db/F")),
    _bar([_h("Gb5"), _q("F5"), _q("Db5", "slurEnd=true")], _thick("Bbm7")),
    _bar([_q("Eb5"), _q("F5"), _h("Gb5", "slurStart=true")], _thick("Ebm7")),
    _bar([_w("F5", "slurEnd=true", "phrase=true")], _thick("Ab7")),
    _bar([_h("Ab5", "slurStart=true"), _q("Gb5"), _q("F5")], _thick("Db")),
    _bar([_h("Gb5"), _q("F5"), _q("Eb5", "slurEnd=true")], _thick("Gbmaj7")),
    _bar([_h("Eb5"), _q("Db5"), _q("C5")], _thick("Ab7")),
    _bar([_w("Db5", "orn=turn", "phrase=true")], _thick("Db")),
]

# ---------------------------------------------------------------- Coda（105–112）

_CODA: list[Measure] = [
    _bar([_q("F5"), _q("Ab5"), _h("Db6")], _close("Dbmaj9")),
    _bar([_h("Bb5"), _q("Ab5"), _q("F5")], _close("Bbm7")),
    _bar([_h("Gb5"), _q("Bb5"), _q("Db6")], _close("Gbmaj7")),
    _bar([_h("C6"), _q("Ab5"), _q("F5", "phrase=true")], _close("Ab7")),
    _bar([_h("F5"), _q("Db5"), _q("Ab4")], _close("Db")),
    _bar([_h("Db5"), _q("F5"), _q("Ab5")], _close("Bbm7")),
    _bar([_h("Eb5"), _q("C5"), _q("Eb5")], _close("Ab7")),
    _bar([_h("F5"), _q("Db5"), _q("Ab4")], _close("Db")),
    _bar([_w("F5+Db5", "phrase=true")], [_w("Db2+Ab2+Db3+F3")]),
]

SECTIONS: list[Section] = [
    ("Intro", _INTRO), ("A", _A), ("A'", _A2), ("B", _B),
    ("Dev", _DEV), ("Climax", _CLIMAX), ("A''", _A3), ("Coda", _CODA),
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
    at(9, "dyn=p")
    at(17, "dyn=mp")
    at(25, "dyn=mp")
    at(33, "dyn=mf")
    at(41, "dyn=mp")
    at(45, "dyn=mf")
    at(51, "cresc=true")
    at(56, "hairpinEnd=true", "dyn=f")
    at(57, "dim=true")
    at(61, "hairpinEnd=true", "dyn=mp")
    at(65, "cresc=true")
    at(73, "hairpinEnd=true", "dyn=mf")
    at(77, "cresc=true")
    at(81, "hairpinEnd=true", "dyn=ff")
    at(86, "dim=true")
    at(92, "hairpinEnd=true", "dyn=mf")
    at(93, "dyn=mp")
    at(97, "dim=true")
    at(101, "hairpinEnd=true", "dyn=p")
    at(105, "dim=true")
    at(113, "hairpinEnd=true", "dyn=pp")

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 鎏光（D♭ 大调 · {total} 小节小品）",
        "# composer: ScoreIR AI",
        "# key: Db Major",
        "# time: 4/4",
        "# tempo: Andante con moto  ♩=72（演奏用 tempo map 见 corpus/performance/liuguang-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；Intro–A–A′–B–Development–Climax–A″–Coda，演奏约 6:20。"
        "调性弧 D♭ → B♭m → G♭ → B（半音中音）→ D♭；最高音 F6 只在第 81 小节（climax）。"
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


BUILDS = {"liuguang.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

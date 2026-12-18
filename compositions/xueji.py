"""《雪霁》—— 232 小节钢琴小品（D 大调 / 2/4，演奏约 4 分 50 秒）。

曲式 **A(80) – Trio(64) – A′(72) – Coda(16)**，谐谑曲—三声中部—再现：
A 是断奏的跳跃，Trio 换成连奏的歌唱，A′ 把开头的材料加厚再收。

审美目标：**优雅华丽**。这一首是五首里的"谐谑曲"：
* 拍号 **2/4**，与《琉璃》3/4 圆舞曲、《云锦》6/8 船歌、《锦瑟》9/8 拱形都不同；
* 调性 **D 大调**，Trio 走 **G 大调 → C 大调 → D 大调**（下五度循环），
  不碰前四首的 A / D♭ / E / A♭ / B；
* 织体是**断奏和弦**：左手 `oom-pah` 的八分低音 + 八分和弦，右手连续跳音；
  Trio 换成连奏的分解和弦，A′ 换成八度低音 + 宽和弦。

材料：
* S1「跃」：**D–F♯–A–F♯** 四音跳音琶音（谐谑主题头）；
* S2「落」：**A–G–F♯–E** 级进下行（句末落尾）；
* S3「叩」：**D–E–D** 邻音回环（连接与低音）。

高潮（161–176）：把 S1 **扩大时值**（八分 → 四分）并按同一轮廓向上模进，
**F♯6 只在第 169 小节出现一次**，是全曲最高音；左手从 oom-pah 换成
八度低音 + 宽和弦，靠织体加宽而不是加音符。

约束：
* 每小节两手各自恰好 4 个八分（= 2/4 全音符），`_bar` 生成时自检；
* 断奏段用短时值 + 八分休止写出跳音，并在八分音上标 `artic=staccato`；
* 踏板只在 Trio 与 Coda 每小节换一次，谐谑段不踩，保住断奏的颗粒；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/perform.py --time-signature 2/4` + `corpus/performance/xueji-tempo.json`。

用法：
    python compositions/xueji.py
    python -m scoreir.cli sem corpus/scores/piano/xueji.txt
    python -m scoreir.cli structure corpus/scores/piano/xueji.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]
Section = tuple[str, list[Measure]]

WHOLE = 2 / 4          # 2/4：每小节 4 个八分 = 2 个四分
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
PC = {n: i for i, n in enumerate(NAMES)}

# (bass, fifth, octave, third, color)
CHORD: dict[str, tuple[str, ...]] = {
    "D":     ("D3", "A3", "D4", "F#4", "A4"),
    "D7":    ("D3", "A3", "D4", "F#4", "C5"),
    "D/F#":  ("F#2", "D3", "F#3", "A3", "D4"),
    "A":     ("A2", "E3", "A3", "C#4", "E4"),
    "A7":    ("A2", "E3", "A3", "C#4", "G4"),
    "Bm":    ("B2", "F#3", "B3", "D4", "F#4"),
    "G":     ("G2", "D3", "G3", "B3", "D4"),
    "G7":    ("G2", "D3", "G3", "B3", "F4"),
    "Gmaj7": ("G2", "D3", "G3", "B3", "F#4"),
    "Em":    ("E2", "B2", "E3", "G3", "B3"),
    "F#m":   ("F#2", "C#3", "F#3", "A3", "C#4"),
    "C":     ("C3", "G3", "C4", "E4", "G4"),
    "F":     ("F2", "C3", "F3", "A3", "C4"),
    "Am":    ("A2", "E3", "A3", "C4", "E4"),
    "Dm":    ("D3", "A3", "D4", "F4", "A4"),
}


# ---------------------------------------------------------------- 音高工具

def tr(pitch: str, n: int) -> str:
    """按半音移调，用升号拼写。pitch 可为 'D5'、'D5+F#5' 或 'R'。"""
    if pitch == "R" or not pitch:
        return pitch
    return "+".join(_tr1(p, n) for p in pitch.split("+"))


def _tr1(p: str, n: int) -> str:
    i = 0
    letter = p[i]
    i += 1
    acc = 0
    while i < len(p) and p[i] in "#b":
        acc += 1 if p[i] == "#" else -1
        i += 1
    octv = int(p[i:])
    midi = (octv + 1) * 12 + PC[letter] + acc + n
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


# 事件 = (pitch 或 R, 时值, 额外标记)

def _e(p, *flags):
    return (p, "1/8", " ".join(flags))


def _q(p, *flags):
    return (p, "1/4", " ".join(flags))


def _h(p, *flags):
    return (p, "1/2", " ".join(flags))


def _beats(events) -> float:
    total = 0.0
    for p, dur, _f in events:
        total += float(Fraction(dur))
    return total


# ---------------------------------------------------------------- 左手织体

def _oom2(v):
    b, f, _o, t, _c = v
    return [_e(b), _e("R"), _e(f"{f}+{t}"), _e("R")]


def _off2(v):
    b, f, o, t, _c = v
    return [_e("R"), _e(f"{f}+{t}"), _e("R"), _e(f"{o}+{t}")]


def _flow2(v):
    b, f, _o, t, _c = v
    return [_e(b), _e(f), _e(t), _e(f)]


def _surge2(v):
    b, f, o, t, _c = v
    return [_q(f"{b}+{o}"), _q(f"{f}+{t}")]


def _close2(v):
    b, f, _o, _t, _c = v
    return [_h(f"{b}+{f}")]


# ---------------------------------------------------------------- 主题（16 小节）

# S1 起句、S2 落句；每小节 4 个八分，断奏。
_THEME: list[tuple[list, str]] = [
    ([_e("D5"), _e("F#5"), _e("A5"), _e("F#5")], "D"),
    ([_e("A5"), _e("G5"), _e("F#5"), _e("E5")], "A"),
    ([_e("F#5"), _e("E5"), _e("D5"), _e("E5")], "Bm"),
    ([_q("F#5"), _q("D5")], "D"),
    ([_e("B4"), _e("D5"), _e("G5"), _e("F#5")], "G"),
    ([_e("E5"), _e("G5"), _e("B5"), _e("A5")], "Em"),
    ([_e("G5"), _e("F#5"), _e("E5"), _e("D5")], "A7"),
    ([_q("E5"), _q("C#5")], "A7"),
    ([_e("D5"), _e("F#5"), _e("A5"), _e("D6")], "D"),
    ([_e("C#6"), _e("B5"), _e("A5"), _e("F#5")], "A7"),
    ([_e("E5"), _e("F#5"), _e("G5"), _e("A5")], "G"),
    ([_q("B5"), _q("A5")], "D"),
    ([_e("E5"), _e("D5"), _e("C#5"), _e("D5")], "Em"),
    ([_e("E5"), _e("F#5"), _e("G5"), _e("E5")], "A7"),
    ([_e("F#5"), _e("E5"), _e("D5"), _e("C#5")], "D"),
    ([_q("D5"), _q("A4")], "D"),
]

# ---------------------------------------------------------------- 三声中部（16 小节，G 大调）

_TRIO: list[tuple[list, str]] = [
    ([_q("B4"), _e("D5"), _e("G5")], "G"),
    ([_q("F#5"), _e("E5"), _e("D5")], "D"),
    ([_q("G5"), _e("B5"), _e("A5")], "Em"),
    ([_h("G5")], "C"),
    ([_q("E5"), _e("G5"), _e("B5")], "G"),
    ([_q("A5"), _e("G5"), _e("F#5")], "D"),
    ([_q("E5"), _e("D5"), _e("B4")], "Em"),
    ([_h("A4")], "D"),
    ([_q("B4"), _e("D5"), _e("G5")], "G"),
    ([_q("A5"), _e("G5"), _e("F#5")], "D"),
    ([_q("G5"), _e("E5"), _e("D5")], "C"),
    ([_h("E5")], "G"),
    ([_q("D5"), _e("E5"), _e("F#5")], "Em"),
    ([_q("G5"), _e("A5"), _e("B5")], "C"),
    ([_q("A5"), _e("G5"), _e("F#5")], "D"),
    ([_h("G5")], "G"),
]


def _section(rows, shift=0, lh=_oom2, stacc=True, double=False,
             lh_shift=None) -> list[Measure]:
    out: list[Measure] = []
    for events, chord in rows:
        ev = []
        for p, dur, flags in events:
            q = tr(p, shift)
            if double and q != "R":
                q = f"{q}+{tr(q, -12)}"
            fl = flags
            if stacc and dur == "1/8" and "artic" not in fl:
                fl = (fl + " artic=staccato").strip()
            ev.append((q, dur, fl))
        v = [tr(x, shift if lh_shift is None else lh_shift) for x in CHORD[chord]]
        out.append((ev, lh(v)))
    return out


def _render_measure(ev, lh) -> Measure:
    rh_tok = [f"{p} d={d}" + (f" {f}" if f else "") for p, d, f in ev]
    lh_tok = [f"{p} d={d}" + (f" {f}" if f else "") for p, d, f in lh]
    if abs(_beats(ev) - WHOLE) > 1e-9:
        raise ValueError(f"右手时值不等于 2/4：{_beats(ev)} {ev}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 2/4：{_beats(lh)} {lh}")
    return (rh_tok, lh_tok)


def _mk(rows, **kw) -> list[Measure]:
    return [_render_measure(ev, lh) for ev, lh in _section(rows, **kw)]


# ---------------------------------------------------------------- A（1–80）

_A1 = _mk(_THEME, shift=0, lh=_oom2)             # 1–16
_A2 = _mk(_THEME, shift=0, lh=_off2)             # 17–32
_A3 = _mk(_THEME, shift=-5, lh=_oom2)            # 33–48，G 大调
_A4 = _mk(_THEME, shift=0, lh=_surge2)           # 49–64，加宽

# 65–80：属准备，收在 D7，接 G 大调 Trio。
_A5_ROWS = [
    ([_e("D5"), _e("F#5"), _e("A5"), _e("F#5")], "D"),
    ([_e("G5"), _e("F#5"), _e("E5"), _e("D5")], "G"),
    ([_e("E5"), _e("G5"), _e("B5"), _e("A5")], "Em"),
    ([_q("G5"), _q("F#5")], "A7"),
    ([_e("D5"), _e("F#5"), _e("A5"), _e("D6")], "D"),
    ([_e("C#6"), _e("B5"), _e("A5"), _e("G5")], "G"),
    ([_e("F#5"), _e("E5"), _e("D5"), _e("E5")], "Em"),
    ([_q("F#5"), _q("A5")], "A7"),
    ([_e("G5"), _e("A5"), _e("B5"), _e("A5")], "G"),
    ([_q("G5"), _q("F#5")], "D"),
    ([_e("E5"), _e("F#5"), _e("G5"), _e("A5")], "Em"),
    ([_q("B5"), _q("A5")], "A7"),
    ([_e("G5"), _e("F#5"), _e("E5"), _e("D5")], "G"),
    ([_q("C#5"), _q("D5")], "D"),
    ([_e("E5"), _e("F#5"), _e("G5"), _e("A5")], "A7"),
    ([_q("B5"), _q("F#5")], "D7"),
]
_A5 = _mk(_A5_ROWS, shift=0, lh=_oom2)

# ---------------------------------------------------------------- Trio（81–144）

_T1 = _mk(_TRIO, shift=0, lh=_flow2, stacc=False)          # 81–96，G
_T2 = _mk(_TRIO, shift=0, lh=_flow2, stacc=False, double=True)  # 97–112，G 加八度
_T3 = _mk(_TRIO, shift=5, lh=_flow2, stacc=False)          # 113–128，C
_T4 = _mk(_TRIO, shift=-5, lh=_flow2, stacc=False)         # 129–144，D

# ---------------------------------------------------------------- A′（145–216）

_A6 = _mk(_THEME, shift=0, lh=_oom2)              # 145–160，再现

# 161–176：S1 扩大时值（八分 → 四分），按同一轮廓模进；F♯6 只在 169。
_CLIMAX_ROWS = [
    ([_q("D5"), _q("F#5")], "D"),
    ([_q("A5"), _q("F#5")], "Bm"),
    ([_q("G5"), _q("B5")], "G"),
    ([_q("A5"), _q("C#6")], "A7"),
    ([_q("D6"), _q("E6")], "D"),
    ([_h("F#6")], "D"),
    ([_q("E6"), _q("D6")], "Bm"),
    ([_q("C#6"), _q("A5")], "G"),
    ([_q("B5"), _q("A5")], "Em"),
    ([_q("G5"), _q("B5")], "A7"),
    ([_q("A5"), _q("C#6")], "D"),
    ([_q("D6"), _q("A5")], "G"),
    ([_q("F#5"), _q("E5")], "Em"),
    ([_q("D5"), _q("C#5")], "Bm"),
    ([_q("B4"), _q("A4")], "G"),
    ([_h("F#4")], "A7"),
]
_CLIMAX = _mk(_CLIMAX_ROWS, shift=0, lh=_surge2, stacc=False)

# 177–192：S2 下行，回声。
_DESC_ROWS = [
    ([_e("D5"), _e("C#5"), _e("B4"), _e("A4")], "D"),
    ([_q("B4"), _q("G4")], "G"),
    ([_e("A4"), _e("B4"), _e("C#5"), _e("D5")], "D"),
    ([_q("E5"), _q("C#5")], "A7"),
    ([_e("D5"), _e("F#5"), _e("A5"), _e("F#5")], "D"),
    ([_e("E5"), _e("D5"), _e("C#5"), _e("B4")], "Bm"),
    ([_q("A4"), _q("C#5")], "Em"),
    ([_h("D5")], "A7"),
    ([_e("D5"), _e("E5"), _e("F#5"), _e("G5")], "G"),
    ([_q("F#5"), _q("E5")], "D"),
    ([_e("E5"), _e("D5"), _e("C#5"), _e("B4")], "Em"),
    ([_h("A4")], "A7"),
    ([_q("D5"), _q("A4")], "D"),
    ([_q("F#4"), _q("A4")], "Bm"),
    ([_q("G4"), _q("B4")], "Em"),
    ([_h("A4")], "A7"),
]
_DESC = _mk(_DESC_ROWS, shift=0, lh=_off2)

# 193–208：主题加八度、左手加宽，收束。
_A7 = _mk(_THEME, shift=0, lh=_surge2, double=True)

# 209–216：过渡。
_TRANS_ROWS = [
    ([_q("D5"), _q("F#5")], "D"),
    ([_q("E5"), _q("D5")], "Bm"),
    ([_q("C#5"), _q("B4")], "Em"),
    ([_h("A4")], "A7"),
    ([_q("D5"), _q("C#5")], "Bm"),
    ([_q("B4"), _q("A4")], "G"),
    ([_q("A4"), _q("G4")], "A7"),
    ([_h("F#4")], "A7"),
]
_TRANS = _mk(_TRANS_ROWS, shift=0, lh=_off2)

# ---------------------------------------------------------------- Coda（217–232）

_CODA_ROWS = [
    ([_q("D5"), _q("A4")], "D"),
    ([_q("F#5"), _q("D5")], "Bm"),
    ([_q("E5"), _q("C#5")], "Em"),
    ([_h("D5")], "A7"),
    ([_q("D5"), _q("C#5")], "Bm"),
    ([_q("B4"), _q("A4")], "G"),
    ([_q("A4"), _q("F#4")], "Em"),
    ([_h("E4")], "A7"),
    ([_q("D4"), _q("F#4")], "D"),
    ([_q("A4"), _q("D5")], "D"),
    ([_q("F#5"), _q("E5")], "Bm"),
    ([_h("D5")], "G"),
    ([_q("C#5"), _q("A4")], "Em"),
    ([_q("D5"), _q("E5")], "A7"),
    ([_q("F#4"), _q("A4")], "D"),
    ([_h("D4")], "D"),
]
_CODA = _mk(_CODA_ROWS, shift=0, lh=_close2, stacc=False)

SECTIONS: list[Section] = [
    ("A", _A1 + _A2 + _A3 + _A4 + _A5),
    ("Trio", _T1 + _T2 + _T3 + _T4),
    ("A2", _A6 + _CLIMAX + _DESC + _A7 + _TRANS),
    ("Coda", _CODA),
]


def _attach_pedal(sections: list[Section], steps: list[int]) -> list[Section]:
    """踏板：step=0 的段落不踩（保留断奏），其余段首踩下、每 step 小节换一次、段末抬起。"""
    flat: list[Measure] = [bar for _name, bars in sections for bar in bars]
    starts, k = [], 0
    for _name, bars in sections:
        starts.append((k, len(bars)))
        k += len(bars)
    for (s, n), step in zip(starts, steps):
        if step <= 0:
            continue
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
    sections = _attach_pedal(SECTIONS, [0, 1, 0, 1])

    for bar, flags in [
        (1, ("dyn=pp",)), (5, ("dyn=p",)), (17, ("dyn=mp",)),
        (33, ("dyn=mf",)), (41, ("dyn=p",)),
        (49, ("dyn=mf", "cresc=true")),
        (64, ("hairpinEnd=true", "dyn=f")), (65, ("dyn=mp",)),
        (80, ("dyn=p",)),
        (81, ("dyn=mp",)), (97, ("cresc=true",)),
        (112, ("hairpinEnd=true", "dyn=mf")), (113, ("dyn=mp",)),
        (129, ("dyn=p",)), (145, ("dyn=mf",)),
        (161, ("dyn=ff",)), (177, ("dyn=mf",)), (184, ("dyn=p",)),
        (193, ("dyn=mf",)), (202, ("dim=true",)),
        (208, ("hairpinEnd=true", "dyn=mp")), (209, ("dyn=p",)),
        (225, ("dim=true",)),
        (232, ("hairpinEnd=true", "dyn=pp")),
    ]:
        _mark(sections, bar, *flags)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 雪霁（D 大调 · {total} 小节谐谑曲）",
        "# composer: ScoreIR AI",
        "# key: D Major",
        "# time: 2/4",
        "# tempo: Allegro leggiero  ♩=100（演奏用 tempo map 见 corpus/performance/xueji-tempo.json）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；A（谐谑）–Trio（G→C→D 大调）–A′–Coda，"
        "演奏约 4 分 50 秒。2/4 断奏织体；最高音 F♯6 只在第 169 小节出现一次，"
        "由主题头 D–F♯–A–F♯ 扩大时值（八分→四分）后向上模进推到。"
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


BUILDS = {"xueji.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

"""两首"重写"曲共用的记谱工具（不做织体分层，只做乐句）。

与前两批的区别写在结构里：
* 和声按**乐句**换（2–4 小节），不是一小节一个方块；
* 左手只写"低音 + 内声部"，允许休止；不用整首机械分解和弦；
* 每个乐句单独指定力度与踏板变更点，靠乐句呼吸而不是织体堆叠。
"""

from __future__ import annotations

from fractions import Fraction

NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
SPELL = {
    "D": {10: "Bb"},
    "Bm": {},
    "Fm": {8: "Ab", 10: "Bb", 1: "Db", 3: "Eb"},
    "Ab": {8: "Ab", 10: "Bb", 1: "Db", 3: "Eb"},
    "Db": {1: "Db", 3: "Eb", 6: "Gb", 8: "Ab", 10: "Bb"},
    "F": {10: "Bb"},
}


def midi(pitch: str) -> int:
    return 12 * (int(pitch[-1]) + 1) + NAMES.index(pitch[:-1])


def ev(pitch: str, dur: str) -> str:
    return f"{pitch} d={dur}"


def rest(dur: str) -> str:
    return ev("r", dur)


def bar(rh, lh):
    """rh/lh: [(pitch, dur), ...]；返回 (events, events)，并自检 4 拍。"""
    for voice, notes in (("rh", rh), ("lh", lh)):
        total = sum((Fraction(d) for _p, d in notes), Fraction(0))
        if total != 1:
            raise ValueError(f"{voice} 小节时值 {total} != 1: {notes}")
    return ([ev(p, d) for p, d in rh], [ev(p, d) for p, d in lh])


#: 左手音型库。每条都是「一小节 4 拍」的一种写法，刻意让起音落在不同的拍点：
#: 有的晚进（late / stride），有的在第二拍后半（off），有的中间留空（gap）。
#: 同一段里轮换使用，避免整首都是「低音 + 五度」的方块。
REST = "r"

FIGS = {
    "hold": lambda c: [(c[0], "1")],
    "two": lambda c: [(c[0], "1/2"), (c[1], "1/2")],
    "late": lambda c: [(REST, "1/4"), (c[0], "3/4")],
    "off": lambda c: [(c[0], "1/2"), (REST, "1/8"), (c[1], "3/8")],
    "gap": lambda c: [(c[0], "1/2"), (REST, "1/4"), (c[1], "1/4")],
    "third": lambda c: [(c[0], "1/2"), (c[2], "1/2")],
    "dot": lambda c: [(c[0], "3/8"), (REST, "1/8"), (c[1], "1/2")],
    "stride": lambda c: [(REST, "1/2"), (c[0], "1/2")],
    "walk": lambda c: [(c[0], "1/4"), (c[1], "1/4"), (c[2], "1/2")],
    "arco": lambda c: [(c[0], "1/2"), (c[1], "1/4"), (c[2], "1/4")],
    "push": lambda c: [(c[0], "1/2"), (c[1], "1/4"), (REST, "1/8"), (c[2], "1/8")],
    "lean": lambda c: [(REST, "1/8"), (c[0], "3/8"), (c[1], "1/2")],
    "swing": lambda c: [(c[0], "1/4"), (REST, "1/8"), (c[1], "1/8"), (c[2], "1/2")],
    "empty": lambda c: [(REST, "1")],
}


def section(rows, chords, figs):
    """rows: 右手事件表；chords: 每小节（或每两小节）一个和弦；figs: 左手音型名。

    和弦表写满每小节时按小节取，写成一半长度时按两小节取 —— 和声本来
    就是乐句级的，个别终止处才一小节一换。
    """
    n = len(rows)
    if len(chords) == n:
        per_bar = list(chords)
    elif len(chords) * 2 == n:
        per_bar = [c for c in chords for _ in (0, 1)]
    else:
        raise ValueError(f"和弦表长度 {len(chords)} 对不上 {n} 小节")
    return [bar(rh, FIGS[figs[i % len(figs)]](per_bar[i])) for i, rh in enumerate(rows)]


def pedal(bars, changes, dyn=None, first=True):
    """changes: 需要换踏板的相对小节号集合（0 为踩下起点）。"""
    out = []
    for i, (rh, lh) in enumerate(bars):
        flags = []
        if i == 0:
            flags.append("ped=down" if first else "ped=change")
        elif i in changes:
            flags.append("ped=change")
        if dyn and i == 0:
            flags.append(dyn)
        out.append(([rh[0] + (" " + " ".join(flags) if flags else "")] + rh[1:], lh))
    return out


def last_up(bars):
    rh, lh = bars[-1]
    return bars[:-1] + [([*rh[:-1], rh[-1] + " ped=up"], lh)]


def render(head, sections) -> str:
    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _n, bars in sections)
    lines = [h.format(form=form, total=total) if "{" in h else h for h in head]
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for rh, lh in bars:
                lines.extend(rh if voice == "rh" else lh)
                lines.append("|")
    return "\n".join(lines) + "\n"

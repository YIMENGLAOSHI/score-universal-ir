"""轻快五首共用的记谱小工具：音名/MIDI 换算、小节时值自检、谱面拼装。

只做确定性字符串生成，不含任何渲染或音频逻辑；每首曲子仍是独立模块。
"""

from __future__ import annotations

from fractions import Fraction

NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
MAJOR = (0, 2, 4, 5, 7, 9, 11)
MINOR = (0, 2, 3, 5, 7, 8, 10)


def nm(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def deg_note(deg: int, base: int, scale=MAJOR) -> str:
    """音级（0=主音）→ 音名；deg 可越界，自动跨八度。"""
    return nm(base + scale[deg % 7] + 12 * (deg // 7))


def ev(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def chord(deg: int, base: int, scale=MAJOR, size: int = 3, shift: int = 0) -> str:
    return "+".join(deg_note(deg + 2 * i + shift, base, scale) for i in range(size))


def _dur(text: str) -> Fraction:
    for token in text.split():
        if token.startswith("d="):
            return Fraction(token[2:])
    return Fraction(1, 4)


def check_bar(events: list[str], beats: Fraction | int) -> None:
    total = sum((_dur(e) for e in events), Fraction(0))
    if total != Fraction(beats):
        raise ValueError(f"小节时值 {total} != {beats}: {events}")


def render(head: list[str], sections, beats, voices=("rh", "lh"), *, tail_comment: str = "") -> str:
    """sections: [(段名, [(voice1_events, voice2_events, ...), ...]), ...]

    Default 2 voices (rh, lh). Pass voices=("rh","ml","lh") for 3 voices.
    Each voice line group is checked against `beats` total duration.
    """

    for _name, bars in sections:
        for bar in bars:
            for evts in bar:
                check_bar(evts, beats)

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    lines = [h.format(form=form, total=total) if "{" in h else h for h in head]

    for vi, voice in enumerate(voices):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                evts = bar[vi] if vi < len(bar) else []
                lines.extend(evts)
                lines.append("|")
    return "\n".join(lines) + "\n"

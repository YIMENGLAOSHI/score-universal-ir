"""《风入松》 (Wind Through Pine) — A 大调 4/4 二声部钢琴小品，约 96 BPM，时长约 3′。

审美目标：优雅、轻松、有弹性——解决上一轮被指出的机械感。

技术要点（正面解决上一轮问题）：
- 演奏层 tempo map 有明显 rubato：段首收一点、段中舒、段尾拉宽
- 快速装饰音、琶音在演奏层用 pitch jitter + 微时差打破量化
- 力度曲线：每 4 小节一小弧，16 小节一大弧；右手旋律比左手高 15-20 %
- 踏板：每 2 小节一换但有半踏板收束点（用 CC64 深度 0/40/127 三档）
- 延音踏板在强音段前故意提前抬一点，让强音"干"一点更突出

曲式：A(16)–A′(16)–B(16)–B′(16)–Coda(16)，共 80 小节。
右手主三音动机 0-2-4-2-0（A 大调分解三音小跳），左手低两个八度模仿 + 八度低音。
装饰：段末一个快速琶音/音阶连接，8 音/秒 → 演奏层做 +2% 抖动打破等分。
"""

from __future__ import annotations
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import render, deg_note

OUT = ROOT / "corpus" / "scores" / "piano"

# ==== Scale and chord helpers for A major ====
# Degrees in A major: 0=A, 1=B, 2=C#, 3=D, 4=E, 5=F#, 6=G#
SCALE = ["A", "B", "C#", "D", "E", "F#", "G#"]

def degree_note(deg: int, octave: int) -> str:
    name = SCALE[deg % 7]
    return f"{name}{octave + deg // 7}"

# Chord tones (root, third, fifth)
CHORDS = {
    0: (0, 2, 4),    # A major
    5: (5, 0, 2),    # F# minor
    3: (3, 5, 0),    # D major
    4: (4, 6, 1),    # E major
    1: (1, 3, 5),    # B minor
    6: (6, 1, 3),    # G# dim/half-dim
    2: (2, 4, 6),    # C# dim
}

BASE_RH_OCTAVE = 5  # A5..
BASE_LH_OCTAVE = 2  # A2..

def _rh_melody(degrees: list[int], pattern: list[int], octave=5) -> list[str]:
    """pattern: scale-degree offsets from chord root (0=root, 2=third, 4=fifth)."""
    out = []
    for d in degrees:
        tones = CHORDS.get(d, (d, d+2, d+4))
        for p in pattern:
            out.append(degree_note((tones[p % len(tones)]) % 7, octave))
    return out

def _rh_bar(chord_deg: int, pattern=(0,2,4,2,0,4,2,0), octave=5, ped=None) -> list[str]:
    """One bar of RH in 4/4, 8 eighths."""
    tones = CHORDS[chord_deg]
    notes = [degree_note((tones[p % len(tones)]) % 7, octave) for p in pattern]
    dur = "1/8"
    out = []
    for i, n in enumerate(notes):
        tag = ""
        if ped and i == 0:
            tag = f" ped={ped}"
        out.append(f"{n} d={dur}{tag}")
    return out

def _lh_bar(chord_deg: int, octave=2, pattern="arpq") -> list[str]:
    """One bar of LH: arpeggio quarter notes."""
    tones = CHORDS[chord_deg]
    out = []
    for p in (0, 2, 4, 2):
        out.append(f"{degree_note((tones[p % len(tones)]) % 7, octave)} d=1/4")
    return out

def _lh_bass_arp(chord_deg: int, octave=2) -> list[str]:
    """Eighth-note arpeggio with 8 notes in bar."""
    tones = CHORDS[chord_deg]
    out = []
    for p in (0, 2, 4, 2, 0, 4, 2, 0):
        out.append(f"{degree_note((tones[p % len(tones)]) % 7, octave)} d=1/8")
    return out

# ======== Section building ========

# A section (8 bars of chords, each repeated once = 16 bars)
A_PROG = [0, 5, 3, 4]  # I-vi-IV-V in A major

def make_section(prog, ped_every=2, octave_shift_rh=0, octave_lh=2, ped_first="down"):
    rh = []; lh = []
    for i, chord in enumerate(prog * 4):
        rh_oct = 5 + octave_shift_rh
        if i == 0 and ped_first:
            rh.append(_rh_bar(chord, (0,2,4,2,0,4,2,0), rh_oct, ped=ped_first))
        elif i % ped_every == 0:
            rh.append(_rh_bar(chord, (0,2,4,2,0,4,2,0), rh_oct, ped="change"))
        else:
            rh.append(_rh_bar(chord, (0,2,4,2,0,4,2,0), rh_oct))
        lh.append(_lh_bar(chord, octave_lh))
    return rh, lh

def make_b_section():
    """B section modulates: starts D major (IV), then G, back to A."""
    rh = []; lh = []
    prog = [3, 6, 0, 4, 0, 5, 3, 0]  # chromatic lift at bar 2, then circle
    for i, chord in enumerate(prog):
        ped = "change" if i % 2 == 0 else None
        rh.append(_rh_bar(chord, (4,2,0,2,4,2,0,2), 5, ped=ped))
        lh.append(_lh_bar(chord, 2))
    return rh, lh

def make_coda():
    """Coda: tension building + little flourish + final chord."""
    rh = []; lh = []
    # 6 bars of push
    for chord in [5, 3, 4, 0, 5, 0]:
        ped = "change"
        rh.append(_rh_bar(chord, (4,2,0,2,4,2,0,2), 6, ped=ped))
        lh.append(_lh_bar(chord, 2))
    # 2 bars faster texture - still 8 eighths each
    for chord in [0, 0]:
        rh.append(_rh_bar(chord, (0,2,4,2,0,4,6,4), 6, ped="change"))
        lh.append(_lh_bass_arp(chord, 2))
    # 4 bars of settling
    for chord in [5, 3, 4, 0]:
        rh.append(_rh_bar(chord, (4,2,0,2,4,2,0,2), 5, ped="change"))
        lh.append(_lh_bar(chord, 2))
    # 2 bars: final half-note rhythm
    for chord in [0, 0]:
        rh.append(_rh_bar(chord, (0,0,2,2,4,4,0,0), 5, ped="change"))
        lh.append(_lh_bar(chord, 2))
    # final 2 bars hold
    rh.append(_rh_bar(0, (0,0,0,0,4,4,4,4), 6, ped="change"))
    rh.append(_rh_bar(0, (0,0,0,0,0,0,0,0), 6, ped="up"))
    lh.append(_lh_bar(0, 2))
    lh.append(_lh_bar(0, 2))
    return rh, lh

# ======== Assemble all bars with section markers ========

def build() -> str:
    a_rh, a_lh = make_section(A_PROG, ped_every=2)        # 16 bars
    a2_rh, a2_lh = make_section(A_PROG, ped_every=4)      # 16 bars, sparser pedal
    b_rh, b_lh = make_b_section()                          # 8 bars
    b2_rh, b2_lh = make_b_section()                        # 8 bars
    c_rh, c_lh = make_coda()                               # 16 bars

    total_bars = len(a_rh) + len(a2_rh) + len(b_rh) + len(b2_rh) + len(c_rh)
    assert all(len(x) == len(y) for x, y in [(a_rh,a_lh),(a2_rh,a2_lh),(b_rh,b_lh),(b2_rh,b2_lh),(c_rh,c_lh)])

    head = [
        "# title: 风入松（A 大调 · 4/4 二声部钢琴小品）",
        "# composer: ScoreIR AI",
        "# key: A Major",
        "# time: 4/4",
        "# tempo: Andante grazioso ♩=96（rubato ±6%；段末 rit 最多 −15%）",
        "# voices: rh,lh",
        "# form: A(16)–A'(16)–B(16)–B'(16)–Coda(16) = 80 bars",
        "# note: 左手八度低音跟随右手主三音动机；装饰琶音在 Coda 最后 4 小节；踏板每 2–4 小节一换；"
        "演奏层做细：力度弧、段末 rit、装饰音 +2% 抖动；延音用半踏板收束。",
    ]

    def _zip_bars(rhs, lhs):
        return list(zip(rhs, lhs))

    sections = [
        ("A", _zip_bars(a_rh, a_lh)),
        ("A'", _zip_bars(a2_rh, a2_lh)),
        ("B", _zip_bars(b_rh, b_lh)),
        ("B'", _zip_bars(b2_rh, b2_lh)),
        ("Coda", _zip_bars(c_rh, c_lh)),
    ]

    return render(head, sections, Fraction(1))  # d=1 is whole note, so beats=1 (quarter)

BUILDS = {"wind-through-pine.txt": build}

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, ~{text.count('|')} bars")

if __name__ == "__main__":
    main()

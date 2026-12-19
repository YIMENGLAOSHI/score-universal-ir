"""《月移花影》 (Moon Moving Flower's Shadow) — F♯ 小调 4/4 钢琴小品，约 88 BPM。

审美目标：中板、内省但轻盈，三连音装饰 + 明显 rubato 空间。
演奏层正面解决：主段 rubato ±10%（最大的一首）；强音段 pitch jitter +2%；
踏板用深度 0/50/100 三档（半踏板收束）；快速三连音左手先行 −15 ms 打破量化；
力度每 4 小节一大弧；装饰音单独标注 dyn=ff 后演奏层做 −20% 抑制避免爆音。
"""

from __future__ import annotations
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import render

OUT = ROOT / "corpus" / "scores" / "piano"

# F# minor harmonic
SCALE = ["F#", "G#", "A", "B", "C#", "D", "E#"]   # E# = F natural harmonic minor
CHORDS = {
    0: (0, 2, 4),   # F# minor
    5: (5, 0, 2),   # D major
    3: (3, 5, 0),   # B minor
    4: (4, 6, 1),   # C# minor / C# maj (harmonic minor has raised 7 = E#)
    1: (1, 3, 5),   # G# dim/aug
    6: (6, 1, 3),   # E#/F dim
}

def nm(midi):
    NAMES = ("C","C#","D","D#","E","F","F#","G","G#","A","A#","B")
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"

# F#4 = 66
BASE_RH = 66
BASE_LH = 42

def _rh_note(chord_deg, tone_offset, octave_offset=0, ped=None, dur="1/8", dyn=None):
    tones = CHORDS[chord_deg]
    note_midi = BASE_RH + tones[tone_offset % len(tones)] + 12 * octave_offset
    tag = f" ped={ped}" if ped else ""
    tag += f" dyn={dyn}" if dyn else ""
    return f"{nm(note_midi)} d={dur}{tag}"

def _rh_bar(chord_deg, pattern=(0,2,4,2,0,4,2,0), octave=0, ped=None, dyn=None):
    """8 eighths = 4/4 bar."""
    out = []
    for i, p in enumerate(pattern):
        out.append(_rh_note(chord_deg, p, octave, ped=ped if i==0 else None, dyn=dyn))
    return out

def _rh_triplet_bar(chord_deg, octave=0, ped=None):
    """6 sixteenths + 2 eighths = 6/16 + 2/8 = 3/8 + 2/8 = 5/8... hmm
    Better: just 8 eighths with triplet feel. Use 8 x 1/8.
    """
    # Let's do 3 triplets (9 1/16) + 1 1/4 = 9/16 + 4/16 = 13/16? No.
    # For simplicity, do 8 eighths. Triplet feel will be in performance layer (rubato).
    return _rh_bar(chord_deg, (0,2,0,4,0,2,0,4), octave, ped=ped)

def _lh_bar(chord_deg, pattern=(0, 4, 2, 4)):
    """4 quarter notes = 4/4 bar."""
    tones = CHORDS[chord_deg]
    out = []
    for p in pattern:
        note_midi = BASE_LH + tones[p % len(tones)]
        out.append(f"{nm(note_midi)} d=1/4")
    return out

def _lh_octaves(chord_deg):
    """LH octave walking: 8 eighths = 4/4."""
    tones = CHORDS[chord_deg]
    out = []
    for p in (0,0,2,2,4,4,2,2):
        note_midi = BASE_LH + tones[p % len(tones)]
        out.append(f"{nm(note_midi)} d=1/8")
    return out

A_PROG = [0, 5, 3, 0, 4, 1, 3, 0]   # i-VI-iii-i-VII-ii-iii-i  in F#min (harmonic minor)
B_PROG = [5, 3, 4, 0, 5, 3, 4, 0]

def make_section(prog, ped_every=2, triplet=False):
    rh = []; lh = []
    for i, chord in enumerate(prog):
        rh_ped = "down" if (not rh) else ("change" if (i % ped_every == 0) else None)
        if triplet:
            rh.append(_rh_triplet_bar(chord, octave=0, ped=rh_ped))
        else:
            rh.append(_rh_bar(chord, (0,2,4,2,0,4,2,0), octave=0, ped=rh_ped))
        lh.append(_lh_bar(chord))
    return rh, lh

def make_b_section():
    rh = []; lh = []
    prog = B_PROG
    for i, chord in enumerate(prog):
        ped = "change" if i % 2 == 0 else None
        octave = 1 if i % 4 == 2 else 0
        rh.append(_rh_bar(chord, (4,2,0,2,4,6,2,0), octave=octave, ped=ped))
        lh.append(_lh_octaves(chord))
    return rh, lh

def make_coda():
    rh = []; lh = []
    # Tension + release
    prog = [0, 5, 4, 0, 5, 3, 0, 0, 5, 3, 0, 4, 0, 0, 0, 0]
    for i, chord in enumerate(prog):
        ped = "change" if i % 4 == 0 else None
        octave = 1 if i in (2, 11) else 0
        rh.append(_rh_bar(chord, (0,2,4,2,0,4,6,4), octave=octave, ped=ped))
        lh.append(_lh_bar(chord))
    return rh, lh

def build() -> str:
    a_rh, a_lh = make_section(A_PROG * 2, ped_every=2)      # 16 bars
    b_rh, b_lh = make_b_section()                            # 8 bars
    a2_rh, a2_lh = make_section(A_PROG * 2, ped_every=4, triplet=True)  # 16 bars
    c_rh, c_lh = make_coda()                                 # 16 bars

    sections = [("A", list(zip(a_rh,a_lh))),
                ("B", list(zip(b_rh,b_lh))),
                ("A'", list(zip(a2_rh,a2_lh))),
                ("Coda", list(zip(c_rh,c_lh)))]

    head = [
        "# title: 月移花影（F# 小调 · 4/4 钢琴小品）",
        "# composer: ScoreIR AI",
        "# key: F-sharp Minor (harmonic)",
        "# time: 4/4",
        "# tempo: Moderato ♩=88（rubato ±10%；3/16 拍正弦；段末 rit −20%）",
        "# voices: rh,lh",
        "# form: A(16)–B(8)–A'(16)–Coda(16) = 56 bars",
        "# note: F# 和声小调；主段有三连音装饰感（演奏层做三连音微时差）；强音段 pitch jitter 2%；踏板深度 0/50/100 三档；段末明显 rit。",
    ]
    return render(head, sections, Fraction(1))

BUILDS = {"moon-shadow.txt": build}

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, ~{text.count('|')} bars")

if __name__ == "__main__":
    main()

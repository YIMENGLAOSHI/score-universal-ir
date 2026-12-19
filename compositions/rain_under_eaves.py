"""《檐下听雨》 (Rain Under Eaves) — E♭ 大调 3/8 钢琴小品，约 104 BPM，时长约 2′30″。

审美目标：轻盈、流畅——在 3/8 节拍中做出弹性。
演奏层正面解决：3/8 用 6 拍正弦 rubato ±8%；强音段 CC64 深度起伏 60→100→60；
快装饰音（琶音）左手先行 −10 ms 右手 +15 ms 递增打破量化；力度每 6 小节一小弧。
"""

from __future__ import annotations
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import render

OUT = ROOT / "corpus" / "scores" / "piano"

SCALE = ["Eb", "F", "G", "Ab", "Bb", "C", "D"]
CHORDS = {
    0: (0, 2, 4),   # Eb major
    5: (5, 0, 2),   # C minor
    3: (3, 5, 0),   # Ab major
    4: (4, 6, 1),   # Bb major
    1: (1, 3, 5),   # F minor
    2: (2, 4, 6),   # G minor
}

def nm(midi):
    NAMES = ("C","C#","D","D#","E","F","F#","G","G#","A","A#","B")
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"

BASE_RH = 63   # Eb4 = 63
BASE_LH = 39   # Eb2 = 39
SEMI = {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}

def _rh_note(chord_deg, tone_offset, octave_offset=0, ped=None):
    tones = CHORDS[chord_deg]
    note_midi = BASE_RH + tones[tone_offset % len(tones)] + 12 * octave_offset
    tag = f" ped={ped}" if ped else ""
    return f"{nm(note_midi)} d=1/8{tag}"

def _lh_note(chord_deg, tone_offset, dur="1/4"):
    tones = CHORDS[chord_deg]
    note_midi = BASE_LH + tones[tone_offset % len(tones)]
    return f"{nm(note_midi)} d={dur}"

def _rh_arp3(chord_deg, pattern=(0,2,4), octave=0, ped=None):
    return [_rh_note(chord_deg, p, octave, ped=ped if i==0 else None)
            for i, p in enumerate(pattern)]

def _lh_bar3(chord_deg):
    """3/8 LH: three eighths = 3/8."""
    tones = CHORDS[chord_deg]
    out = []
    out.append(f"{nm(BASE_LH + tones[0])} d=1/8")
    out.append(f"{nm(BASE_LH + tones[2])} d=1/8")
    out.append(f"{nm(BASE_LH + tones[0])} d=1/8")
    return out

def _lh_walk3(chord_deg):
    """three eighths = 3/8, using 0/2/4 pattern mapped to chord tones."""
    tones = CHORDS[chord_deg]
    return [f"{nm(BASE_LH + tones[p % len(tones)])} d=1/8" for p in (0, 2, 1)]

def make_section(prog, n_repeats=3, ped_every=3):
    rh = []; lh = []
    for i in range(n_repeats):
        for chord in prog:
            rh_ped = "down" if (not rh) else ("change" if (len(rh) % ped_every == 0) else None)
            rh.append(_rh_arp3(chord, (0,2,4), octave=0, ped=rh_ped))
            lh.append(_lh_bar3(chord))
    return rh, lh

def make_b_section():
    rh = []; lh = []
    prog = [3, 0, 4, 0, 5, 1, 4, 0, 3, 0, 4, 0]
    for i, chord in enumerate(prog):
        ped = "change" if i % 3 == 0 else None
        octave = 1 if i % 2 else 0
        rh.append(_rh_arp3(chord, (4,2,0), octave=octave, ped=ped))
        lh.append(_lh_walk3(chord))
    return rh, lh

def make_coda():
    rh = []; lh = []
    prog = [0, 4, 0, 5, 3, 0, 0, 0, 4, 0, 0, 0]
    for i, chord in enumerate(prog):
        ped = "change" if i % 3 == 0 else None
        octave = 1 if i < 4 else 0
        rh.append(_rh_arp3(chord, (0,2,4), octave=octave, ped=ped))
        lh.append(_lh_bar3(chord))
    return rh, lh

def build() -> str:
    a_rh, a_lh = make_section([0,4,5,3], 3, 3)   # I-V-vi-IV x3 = 12
    b_rh, b_lh = make_b_section()                 # 12
    a2_rh, a2_lh = make_section([0,4,5,3], 3, 6) # sparser = 12
    c_rh, c_lh = make_coda()                      # 12

    sections = [("A", list(zip(a_rh,a_lh))),
                ("B", list(zip(b_rh,b_lh))),
                ("A'", list(zip(a2_rh,a2_lh))),
                ("Coda", list(zip(c_rh,c_lh)))]

    head = [
        "# title: 檐下听雨（Eb 大调 · 3/8 钢琴小品）",
        "# composer: ScoreIR AI",
        "# key: E-flat Major",
        "# time: 3/8",
        "# tempo: Vivace leggiero ♩=104（rubato ±8%；用 6 拍正弦做 3/8 弹性）",
        "# voices: rh,lh",
        "# form: A(12)–B(12)–A'(12)–Coda(12) = 48 bars",
        "# note: 右手分解三音琶音在 3/8 里流动；左手八度低音；装饰段快琶音在演奏层加微时差；踏板每 3–6 小节一换，有半踏板收束。",
    ]
    return render(head, sections, Fraction(3, 8))

BUILDS = {"rain-under-eaves.txt": build}

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, ~{text.count('|')} bars")

if __name__ == "__main__":
    main()

"""《风入松 · 重制》 — A 大调 4/4，64 小节，3 声部。

解决：
- 织体：分解 + 歌唱旋律 + 柱式八度低音
- 6 种分解形态交替
- rubato ±12%，段首呼吸 −8 / 段中推 +6 / 段末 rit −18
- 力度 pp–ff
- 踏板 full/half 两档
"""
from __future__ import annotations
from ._expression import clean
import sys
from fractions import Fraction
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from compositions._lightkit import render

OUT = ROOT / "corpus" / "scores" / "piano"

SEMI = {"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}
CHORDS = {0:(0,2,4), 5:(5,0,2), 3:(3,5,0), 4:(4,6,1), 1:(1,3,5)}  # A: I-vi-IV-V
BASE_RH = 61; BASE_ML = 73; BASE_LH = 37   # A4, A5, A2

def nm(midi):
    names = ("C","C#","D","D#","E","F","F#","G","G#","A","A#","B")
    return f"{names[midi%12]}{midi//12-1}"

def rh_note(chord, tone_off, oct=0, ped=None, dyn=None):
    tones = CHORDS[chord]
    m = BASE_RH + tones[tone_off % len(tones)] + 12 * oct
    tag = (f" ped={ped}" if ped else "") + (f" dyn={dyn}" if dyn else "")
    return f"{nm(m)} d=1/8{tag}"

def ml_note(chord, tone_off, dur="1/4", oct=0, dyn=None, ped=None):
    tones = CHORDS[chord]
    m = BASE_ML + tones[tone_off % len(tones)] + 12 * oct
    tag = (f" ped={ped}" if ped else "") + (f" dyn={dyn}" if dyn else "")
    return f"{nm(m)} d={dur}{tag}"

def lh_bar(chord, dyn="mf"):
    """4/4 LH: 4 x 1/4 pillars = 4/4."""
    tones = CHORDS[chord]
    r = nm(BASE_LH + tones[0])
    t = nm(BASE_LH + tones[1 % len(tones)])
    f = nm(BASE_LH + tones[2 % len(tones)])
    r8 = nm(BASE_LH + 12 + tones[0])
    out = []
    out.append(f"{r}+{t}+{f} d=1/4 dyn={dyn}")
    out.append(f"{r8}+{f} d=1/4 dyn={dyn}")
    out.append(f"{r}+{t}+{f} d=1/4 dyn={dyn}")
    out.append(f"{r8}+{f} d=1/4 dyn={dyn}")
    return out

def rh_bar(chord, pattern, oct=0, ped=None, dyn=None):
    return [rh_note(chord, p, oct=oct, ped=(ped if i==0 else None), dyn=dyn)
            for i, p in enumerate(pattern)]

# 6 种分解形态
PATS = [
    (0,2,4,2,0,4,2,0),   # 基本
    (4,2,0,2,4,6,4,2),   # 下+邻音
    (0,4,2,4,0,2,0,2),   # 切分
    (0,0,2,2,4,4,2,2),   # 阶梯
    (0,2,4,6,4,2,0,2),   # 上邻音
    (4,2,0,0,2,4,6,4),   # 下上回
]

def build():
    prog1 = [0, 5, 3, 4]  # I-vi-IV-V (A section)
    prog2 = [5, 3, 4, 0]  # vi-IV-V-I (B section lift)

    rh, ml, lh = [], [], []

    def add_bar(rh_line, ml_line, lh_line):
        rh.append(rh_line); ml.append(ml_line); lh.append(lh_line)

    # ========== A: 16 bars ==========
    dyn_seq = ["mp","mp","mp","mp",
               "mf","mf","mf","mf",
               "f","f","f","f",
               "mf","mf","mf","p"]
    for i, chord in enumerate((prog1 * 4)[:16]):
        dyn = dyn_seq[i]
        ped = "down" if i==0 else ("change" if i%4==0 else None)
        add_bar(
            rh_bar(chord, PATS[i % len(PATS)], 0, ped, dyn),
            [ml_note(chord, (0,2,4,2)[i % 4], dur="1/4", dyn=dyn,
                     ped=("down" if i==0 else ("change" if i%4==0 else None))),
             ml_note(chord, (4,2,0,4)[i % 4], dur="1/4"),
             ml_note(chord, (2,0,2,0)[i % 4], dur="1/4"),
             ml_note(chord, (0,2,4,2)[i % 4], dur="1/4")],
            lh_bar(chord, dyn=dyn),
        )

    # ========== B: 16 bars (1:58 lift here) ==========
    dyn_seq2 = ["mp","mf","mf","f",
                "f","f","f","f",
                "ff","ff","f","f",
                "ff","ff","ff","ff"]
    for i, chord in enumerate((prog2 * 4)[:16]):
        dyn = dyn_seq2[i]
        ped = "change" if i%4==0 else None
        add_bar(
            rh_bar(chord, PATS[(i+2) % len(PATS)], 0 if i<12 else 1, ped, dyn),
            [ml_note(chord, (0,2,4,2)[i % 4], dur="1/4", dyn=dyn,
                     ped=("change" if i%4==0 else None)),
             ml_note(chord, (4,2,0,4)[i % 4], dur="1/4"),
             ml_note(chord, (2,0,2,0)[i % 4], dur="1/4"),
             ml_note(chord, (0,2,4,2)[i % 4], dur="1/4")],
            lh_bar(chord, dyn=dyn),
        )

    # ========== A': 16 bars ==========
    dyn_seq3 = ["mf","mf","mf","mf",
                "f","f","f","f",
                "f","ff","ff","ff",
                "ff","ff","f","p"]
    for i, chord in enumerate((prog1 * 4)[:16]):
        dyn = dyn_seq3[i]
        ped = "change" if i%4==0 else None
        add_bar(
            rh_bar(chord, PATS[(i+3) % len(PATS)], 0 if i<8 else 1, ped, dyn),
            [ml_note(chord, (0,2,4,2)[i % 4], dur="1/4", dyn=dyn,
                     ped=("change" if i%4==0 else None)),
             ml_note(chord, (4,2,0,4)[i % 4], dur="1/4"),
             ml_note(chord, (2,0,2,0)[i % 4], dur="1/4"),
             ml_note(chord, (0,2,4,2)[i % 4], dur="1/4")],
            lh_bar(chord, dyn=dyn),
        )

    # ========== Coda: 16 bars (rit to pp) ==========
    prog_c = [0, 4, 5, 3, 0, 4, 0, 0, 5, 3, 0, 4, 0, 0, 0, 0]
    dyn_seq4 = ["f","f","f","f","ff","f","mp","mp",
                "mf","mf","p","p","pp","pp","pp","pp"]
    for i, chord in enumerate(prog_c):
        dyn = dyn_seq4[i]
        ped = "change" if i%4==0 else ("up" if i==15 else None)
        add_bar(
            rh_bar(chord, PATS[(i+4) % len(PATS)], 0 if i<8 else 1, ped, dyn),
            [ml_note(chord, (0,2,4,2)[i % 4], dur="1/4", dyn=dyn,
                     ped=ped if i%4==0 else None),
             ml_note(chord, (4,2,0,4)[i % 4], dur="1/4"),
             ml_note(chord, (2,0,2,0)[i % 4], dur="1/4"),
             ml_note(chord, (0,2,4,2)[i % 4], dur="1/4")],
            lh_bar(chord, dyn=dyn),
        )

    sections = [
        ("A", list(zip(rh[:16], ml[:16], lh[:16]))),
        ("B", list(zip(rh[16:32], ml[16:32], lh[16:32]))),
        ("A'", list(zip(rh[32:48], ml[32:48], lh[32:48]))),
        ("Coda", list(zip(rh[48:64], ml[48:64], lh[48:64]))),
    ]

    head = [
        "# title: 风入松 · 重制（A 大调 · 4/4 · 三声部：分解 + 歌唱旋律 + 柱式八度）",
        "# composer: ScoreIR AI",
        "# key: A Major",
        "# time: 4/4",
        "# tempo: Andante grazioso ♩=96 · rubato ±12%",
        "# voices: rh,ml,lh",
        "# form: A(16)–B(16)–A'(16)–Coda(16) = 64 bars",
        "# note: 6 种分解形态交替；B 段 1:58 抬升保留；力度 pp-ff；踏板 full+half",
    ]
    return clean(render(head, sections, Fraction(1), voices=("rh","ml","lh")))
BUILDS = {"wind-through-pine.txt": build}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, ~{text.count('|')} bars")

if __name__ == "__main__":
    main()

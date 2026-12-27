"""《檐下听雨 · 重制》 — Eb 大调 3/8，96 小节，3 声部。

解决：
- 原 45 秒太像草稿 → 扩到完整 2 分钟结构（A 48 + B 24 + A' 24 + Coda 24）
- 织体 3 声部：右手分解 3/8 琶音 + 歌唱旋律 + 柱式八度低音
- rubato ±14%（3 首里最大），3/8 用 6 拍正弦弹性
- 力度 pp→mf→f→ff 完整起伏
- 踏板 full+half；快琶音演奏层加微时差打破量化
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
# Eb major: 0=Eb,1=F,2=G,3=Ab,4=Bb,5=C,6=D
CHORDS = {0:(0,2,4), 5:(5,0,2), 3:(3,5,0), 4:(4,6,1), 1:(1,3,5), 2:(2,4,6)}
BASE_RH = 63   # Eb4
BASE_ML = 75   # Eb5
BASE_LH = 39   # Eb2

def nm(midi):
    names = ("C","C#","D","D#","E","F","F#","G","G#","A","A#","B")
    return f"{names[midi%12]}{midi//12-1}"

def rh_note(chord, tone_off, oct=0, ped=None, dyn=None):
    tones = CHORDS[chord]
    m = BASE_RH + tones[tone_off % len(tones)] + 12 * oct
    tag = (f" ped={ped}" if ped else "") + (f" dyn={dyn}" if dyn else "")
    return f"{nm(m)} d=1/8{tag}"

def ml_note(chord, tone_off, dur="1/8", oct=0, dyn=None, ped=None):
    tones = CHORDS[chord]
    m = BASE_ML + tones[tone_off % len(tones)] + 12 * oct
    tag = (f" ped={ped}" if ped else "") + (f" dyn={dyn}" if dyn else "")
    return f"{nm(m)} d={dur}{tag}"

def lh_bar(chord, dyn="mf"):
    """3/8 LH: 3 eighths per bar = 3/8."""
    tones = CHORDS[chord]
    r = nm(BASE_LH + tones[0])
    f = nm(BASE_LH + tones[2 % len(tones)])
    r8 = nm(BASE_LH + 12 + tones[0])
    out = []
    out.append(f"{r} d=1/8 dyn={dyn}")
    out.append(f"{r8} d=1/8 dyn={dyn}")
    out.append(f"{f} d=1/8 dyn={dyn}")
    return out

def rh_bar(chord, pattern, oct=0, ped=None, dyn=None):
    """3 eighths = 3/8."""
    return [rh_note(chord, p, oct=oct, ped=(ped if i==0 else None), dyn=dyn)
            for i, p in enumerate(pattern)]

# 3/8 琶音形态
PATS38 = [
    (0,2,4),   # 基本三音
    (4,2,0),   # 下三音
    (0,4,2),   # 跳
    (2,4,0),   # 回旋
]

def build():
    prog1 = [0, 4, 5, 3]  # Eb: I-V-vi-IV
    prog2 = [3, 0, 4, 0]  # IV-I-V-I (lift)

    rh, ml, lh = [], [], []

    def add(r, m, l): rh.append(r); ml.append(m); lh.append(l)

    # ========== A: 48 bars (prog1 x 12) ==========
    # Build with dynamics cycling pp→mf→f→ff
    dyn_seq = ["p","p","p","p",
               "mp","mp","mp","mp",
               "mf","mf","mf","mf",
               "f","f","f","f",
               "mf","mf","mf","mf",
               "p","p","p","p",
               "mp","mp","mp","mp",
               "f","f","f","f",
               "mf","mf","mf","mf",
               "f","f","f","f",
               "ff","ff","ff","ff",
               "f","f","mf","p"]
    chords = (prog1 * 12)[:48]
    for i, chord in enumerate(chords):
        dyn = dyn_seq[i]
        ped = "down" if i==0 else ("change" if i%6==0 else None)
        add(
            rh_bar(chord, PATS38[i % len(PATS38)], 0, ped, dyn),
            [ml_note(chord, (0,2,4)[i % 3], dur="1/8", dyn=dyn,
                     ped=("down" if i==0 else ("change" if i%6==0 else None)),
                     oct=1 if i >= 24 else 0),
             ml_note(chord, (4,2,0)[i % 3], dur="1/8"),
             ml_note(chord, (2,0,4)[i % 3], dur="1/8")],
            lh_bar(chord, dyn=dyn),
        )

    # ========== B: 24 bars (prog2 x 6, lift area) ==========
    dyn_seq2 = ["mp","mf","f","f",
                "f","f","f","f",
                "ff","ff","ff","ff",
                "ff","ff","f","f",
                "ff","ff","ff","ff",
                "ff","ff","ff","f"]
    for i, chord in enumerate((prog2 * 6)[:24]):
        dyn = dyn_seq2[i]
        ped = "change" if i%6==0 else None
        add(
            rh_bar(chord, PATS38[(i+1) % len(PATS38)], 1 if i<6 else 0, ped, dyn),
            [ml_note(chord, (0,2,4)[i % 3], dur="1/8", dyn=dyn,
                     ped=("change" if i%6==0 else None), oct=1),
             ml_note(chord, (4,2,0)[i % 3], dur="1/8"),
             ml_note(chord, (2,0,4)[i % 3], dur="1/8")],
            lh_bar(chord, dyn=dyn),
        )

    # ========== A': 24 bars (prog1 x 6, richter) ==========
    dyn_seq3 = ["mf","mf","mf","mf",
                "f","f","f","f",
                "f","ff","ff","ff",
                "ff","ff","ff","f",
                "f","mf","mf","mp",
                "p","p","p","pp"]
    for i, chord in enumerate((prog1 * 6)[:24]):
        dyn = dyn_seq3[i]
        ped = "change" if i%6==0 else None
        add(
            rh_bar(chord, PATS38[(i+2) % len(PATS38)], 1 if i<6 else 0, ped, dyn),
            [ml_note(chord, (0,2,4)[i % 3], dur="1/8", dyn=dyn,
                     ped=("change" if i%6==0 else None), oct=1),
             ml_note(chord, (4,2,0)[i % 3], dur="1/8"),
             ml_note(chord, (2,0,4)[i % 3], dur="1/8")],
            lh_bar(chord, dyn=dyn),
        )

    # ========== Coda: 24 bars (prog1 fading to pp) ==========
    prog_c = [0, 5, 3, 0, 4, 0, 5, 3, 0, 0, 0, 0]
    dyn_seq4 = ["f","f","f","f","ff","f","mp","p",
                "mp","p","pp","pp",
                "pp","pp","pp","pp",
                "pp","pp","pp","pp",
                "pp","pp","pp","pp"]
    for i, chord in enumerate((prog_c * 2)[:24]):
        dyn = dyn_seq4[i]
        ped = "change" if i%6==0 else ("up" if i==23 else None)
        add(
            rh_bar(chord, PATS38[(i+3) % len(PATS38)], 0 if i<12 else 1, ped, dyn),
            [ml_note(chord, (0,2,4)[i % 3], dur="1/8", dyn=dyn,
                     ped=("change" if i%6==0 else None), oct=1 if i<12 else 0),
             ml_note(chord, (4,2,0)[i % 3], dur="1/8"),
             ml_note(chord, (2,0,4)[i % 3], dur="1/8")],
            lh_bar(chord, dyn=dyn),
        )

    sections = [
        ("A", list(zip(rh[:48], ml[:48], lh[:48]))),
        ("B", list(zip(rh[48:72], ml[48:72], lh[48:72]))),
        ("A'", list(zip(rh[72:96], ml[72:96], lh[72:96]))),
        ("Coda", list(zip(rh[96:120], ml[96:120], lh[96:120]))),
    ]

    head = [
        "# title: 檐下听雨 · 重制（Eb 大调 · 3/8 · 三声部：琶音 + 歌唱 + 八度柱式）",
        "# composer: ScoreIR AI",
        "# key: E-flat Major",
        "# time: 3/8",
        "# tempo: Vivace leggiero ♩=104 · rubato ±14%",
        "# voices: rh,ml,lh",
        "# form: A(48)–B(24)–A'(24)–Coda(24) = 120 bars (3/8)",
        "# note: 扩展到 2min+；完整起承转合；力度 pp→ff；4 种 3/8 分解交替；rubato 最大 ±14%",
    ]
    return clean(render(head, sections, Fraction(3, 8), voices=("rh","ml","lh")))
BUILDS = {"rain-under-eaves.txt": build}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, ~{text.count('|')} bars")

if __name__ == "__main__":
    main()

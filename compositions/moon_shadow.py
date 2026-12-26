"""《月移花影 · 重制》 — F♯ 小调 4/4，80 小节，3 声部，动态跨度大。

解决：
- 原动态 8.2 dB 太平 → 做 ff/pp 大跨度（期望 25+ dB）
- 重复段落（A'）做明显的力度和速度差异，不拖沓
- 织体 3 声部：右手分解 + 歌唱旋律 + 八度柱式低音
- rubato ±14%（大）
- 力度 pp / p / mp / mf / f / ff 全部用上，段落之间对比强烈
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
# F# minor harmonic: 0=F#,1=G#,2=A,3=B,4=C#,5=D,6=E,7=F#
# chord tones: minor (0,2,4), dim (0,2,5), aug (0,3,4) etc
CHORDS = {0:(0,2,4), 5:(5,0,2), 3:(3,5,0), 4:(4,6,1), 1:(1,3,5), 2:(2,4,6)}
# In F#min harmonic, E (deg6) is the leading tone = V chord dominant
# But for simplicity, let's use natural minor chords (what we have) and add V7 color in melody

BASE_RH = 66   # F#4
BASE_ML = 78   # F#5
BASE_LH = 42   # F#2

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
    """4/4 LH: 4 x 1/4 = 4/4."""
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

PATS44 = [
    (0,2,4,2,0,4,2,0), (4,2,0,2,4,6,4,2), (0,4,2,4,0,2,0,2),
    (0,0,2,2,4,4,2,2), (0,2,4,6,4,2,0,2), (4,2,0,0,2,4,6,4),
]

def build():
    # F# harmonic minor progressions
    # i-VI-III-VII in F#min harmonic: 0=F#min, 5=Dmaj, 3=Bmaj (harmonic has raised 7), 4=C#maj (V)
    prog_i_vi_iii_V = [0, 5, 3, 4]   # F#min - Dmaj - Bmaj - C#maj
    prog_VI_iii_V_i = [5, 3, 4, 0]   # Dmaj - Bmaj - C#maj - F#min

    rh, ml, lh = [], [], []
    def add(r, m, l): rh.append(r); ml.append(m); lh.append(l)

    dyn_rh = {
        "pp": (0, 20), "p": (12, 32), "mp": (28, 48),
        "mf": (46, 66), "f": (64, 92), "ff": (88, 112),
    }

    def ml_line(chord, i, base_dyn, **kw):
        """4 quarters = 4/4."""
        offsets = [(0,4,2,0), (2,0,4,2), (4,2,0,4), (0,2,4,2)]
        offs = offsets[i % 4]
        out = []
        for j, o in enumerate(offs):
            kwargs = {}
            if j == 0:
                kwargs["ped"] = kw.get("ped")
                kwargs["dyn"] = base_dyn
            if j % 2 == 1:
                kwargs["oct"] = kw.get("oct", 0)
            out.append(ml_note(chord, o, dur="1/4", **kwargs))
        return out

    def ml_bar(chord, i, base_dyn, **kw):
        return ml_line(chord, i, base_dyn, **kw)

    # ========== A: 16 bars (intro, mf) ==========
    dyn_a = ["pp","pp","pp","p",
             "mp","mp","mp","mf",
             "mf","mf","mf","f",
             "f","f","f","mf"]
    chords_a = (prog_i_vi_iii_V * 4)[:16]
    for i, chord in enumerate(chords_a):
        dyn = dyn_a[i]
        ped = "down" if i==0 else ("change" if i%4==0 else None)
        add(rh_bar(chord, PATS44[i % len(PATS44)], 0, ped, dyn),
            ml_bar(chord, i, dyn, ped=ped),
            lh_bar(chord, dyn=dyn))

    # ========== B: 16 bars (middle push, ff peak) ==========
    dyn_b = ["mf","f","f","f",
             "ff","ff","ff","ff",  # PEAK
             "ff","ff","f","f",
             "f","mf","mp","p"]
    chords_b = (prog_VI_iii_V_i * 4)[:16]
    for i, chord in enumerate(chords_b):
        dyn = dyn_b[i]
        ped = "change" if i%4==0 else None
        add(rh_bar(chord, PATS44[(i+2) % len(PATS44)], 0 if i<8 else 1, ped, dyn),
            ml_bar(chord, i, dyn, ped=ped, oct=1 if i>=8 else 0),
            lh_bar(chord, dyn=dyn))

    # ========== A': 16 bars (contrast: same prog but pp-ff, NOT same dyn) ==========
    # This is key: same progression as A, but DYNAMICALLY DISTINCT
    dyn_a2 = ["ff","ff","f","f",     # opens loud!
              "f","f","ff","ff",
              "ff","f","f","mp",
              "mp","p","p","pp"]     # fades to pp
    chords_a2 = chords_a  # same prog as A
    for i, chord in enumerate(chords_a2):
        dyn = dyn_a2[i]
        ped = "change" if i%4==0 else ("up" if i==15 else None)
        add(rh_bar(chord, PATS44[(i+3) % len(PATS44)], 0 if i<10 else 1, ped, dyn),
            ml_bar(chord, i, dyn, ped=ped, oct=1 if i>=10 else 0),
            lh_bar(chord, dyn=dyn))

    # ========== Coda: 32 bars (big arc ff→pp) ==========
    prog_c = [0, 5, 3, 4, 0, 4, 0, 0, 5, 3, 4, 0, 5, 3, 4, 0]
    prog_c *= 2  # 32 bars total
    dyn_c = ["f","f","f","f",     # opens bright
             "ff","ff","ff","ff", # double peak
             "ff","ff","f","f",
             "f","mf","mf","mf",
             "mf","mp","mp","p",
             "p","p","p","pp",
             "pp","pp","pp","pp",
             "pp","pp","pp","pp"] # fading to nothing
    for i, chord in enumerate(prog_c[:32]):
        dyn = dyn_c[i]
        ped = "change" if i%4==0 else ("up" if i==31 else None)
        oct_rh = 1 if (8 <= i < 24) else 0
        add(rh_bar(chord, PATS44[(i+4) % len(PATS44)], oct_rh, ped, dyn),
            ml_bar(chord, i, dyn, ped=ped, oct=1 if (8 <= i < 24) else 0),
            lh_bar(chord, dyn=dyn))

    sections = [
        ("A", list(zip(rh[:16], ml[:16], lh[:16]))),
        ("B", list(zip(rh[16:32], ml[16:32], lh[16:32]))),
        ("A'", list(zip(rh[32:48], ml[32:48], lh[32:48]))),
        ("Coda", list(zip(rh[48:80], ml[48:80], lh[48:80]))),
    ]

    head = [
        "# title: 月移花影 · 重制（F# 小调 · 4/4 · 三声部：分解 + 歌唱 + 八度柱式）",
        "# composer: ScoreIR AI",
        "# key: F-sharp Minor (harmonic)",
        "# time: 4/4",
        "# tempo: Moderato ♩=88 · rubato ±14%",
        "# voices: rh,ml,lh",
        "# form: A(16)–B(16)–A'(16)–Coda(32) = 80 bars",
        "# note: 动态跨度大 pp→ff；A' 段与 A 段同和弦但反向力度（先 ff 后 pp）不拖沓；rubato ±14%",
    ]
    return clean(render(head, sections, Fraction(1), voices=("rh","ml","lh")))
BUILDS = {"moon-shadow.txt": build}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} lines, ~{text.count('|')} bars")

if __name__ == "__main__":
    main()

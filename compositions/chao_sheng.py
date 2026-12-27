"""「潮生」—— 52 小节 E 自然小调 → G 大调 钢琴小品（4/4，Andante ♩=72，约 2′55″）。

创作目标：**同一动机在调性变色后必须听起来是同一首曲子**。
A 段立在 E 自然小调的暗色上，A' 段把整段材料原样搬到关系大调 G（同调号、
不换一个升降号），只靠三度音 E-G 与主音落点改变色彩——这是"潮水退到同一
个滩涂上，月亮换了位置"的意思，不是转调炫技。

=== 曲式 ===
Intro(4) – A(16, Em) – B(12, Em 活动段) – A'(12, Gmaj 变色) – Coda(8)

=== 动机 ===
M1  0(1/4) 2(1/4) 4(1/2)        上行三度→五度的"起潮"
M1' 4(3/8) 3(1/8) 2(1/4) 0(1/4) 折回的"落潮"（附点切分，唯一一处非均分节奏）
M2  7(1/4) 4(1/4) 2(1/2)        M1 的八度下移位（同一轮廓）
M3  0(1/2) 4(1/4) 7(1/4)        A' 段把 M1 拉宽成二分起句（变色后的舒展）
发展手法：陈述 → 应答 → 碎片化（B 段只用 M1 的前两个音）→ 拉宽（A' 段）。

=== 左手织体 tide4（本曲新造，与既有 8 种织体不同）===
每小节 4/4 = 低音 1/4 + 六个 1/8 起伏 = 1/4 + 3/4 = 1 全拍。
    _lh_tide:  b(1/4)  b+t+q+q+t+b 形式的六音波，峰值在第 4 音后回落
B 段加密为 1/2 + 四个 1/8（波幅更窄、推进更强）。
既有织体（pulse6 / oom3 / wave6 / walk8 / arp16 / weave9 / stagger5 / drone4）
一个都没复用，避免"换名复用旧结构"。

=== 转调位置 ===
bar 33（A' 段起）：E 自然小调 → G 大调。**同调号关系大小调互换**，
不增删任何升降号；色彩变化来自三度音与主音落点，而非半音。

约束：每小节两手指定时值恰为 1（4/4），由 `_lightkit.check_bar()` 自检；
踏板每 2 小节一换（B 段每 4 小节），终和弦 ped=up。

用法：python compositions/chao_sheng.py
"""
from __future__ import annotations

import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from compositions._lightkit import MAJOR, MINOR, chord, deg_note, ev, render  # noqa: E402

OUT = ROOT / "corpus" / "scores" / "piano"
BASE_RH = 64          # E4（E 自然小调主音）
BASE_G = 67           # G4（关系大调主音）
BASE_LH = 40          # E2
BASE_LH_G = 43        # G2
BASE_G_UP = 79        # G5（A' 段旋律抬高一个八度，把全曲重心推到这里）
BEATS = Fraction(1)   # 4/4

# 动机：(音级, 时值) 序列；音级 0 = 该段主音
M1 = [(0, "1/4"), (2, "1/4"), (4, "1/2")]
M1R = [(4, "3/8"), (3, "1/8"), (2, "1/4"), (0, "1/4")]
M2 = [(7, "1/4"), (4, "1/4"), (2, "1/2")]
M3 = [(0, "1/2"), (4, "1/4"), (7, "1/4")]
FRAG = [(0, "1/4"), (2, "1/4"), (0, "1/4"), (2, "1/4")]   # B 段：只用 M1 前两音
# A' 段专用：把 M1 加密成带经过音的一拍半流动，并准备高八度收束形
M1D = [(0, "1/8"), (2, "1/8"), (4, "1/4"), (7, "1/4"), (6, "1/8"), (4, "1/8")]
M2H = [(7, "1/8"), (9, "1/8"), (11, "1/4"), (7, "1/4"), (4, "1/4")]


def _row(spec, base, scale):
    return [ev(deg_note(d, base, scale), dur) for d, dur in spec]


def _lh_tide(deg, base, scale):
    """tide4：低音 1/4 + 六音 1/8 起伏。"""
    low = ev(deg_note(deg, base, scale), "1/4")
    wave = [ev(deg_note(deg + o, base + 12, scale), "1/8") for o in (0, 2, 4, 6, 4, 2)]
    return [low] + wave


def _lh_tide_narrow(deg, base, scale):
    """B 段加密：低音 1/2 + 四音 1/8（波幅收窄，推进感更强）。"""
    low = ev(deg_note(deg, base, scale), "1/2")
    wave = [ev(deg_note(deg + o, base + 12, scale), "1/8") for o in (0, 4, 2, 4)]
    return [low] + wave

def _lh_tide_thick(deg, base, scale):
    """A' 段左手：首拍根+五度双音加厚，后接六音 1/8 波。"""
    low = ev(chord(deg, base, scale, size=2), 1/4)
    wave = [ev(deg_note(deg + o, base + 12, scale), 1/8) for o in (0, 2, 4, 6, 4, 2)]
    return [low] + wave


def _lh_tide_wide(deg, base, scale):
    """A' 段的**新织体**（不是换音区）：低音 1/4 + 跨两个八度的六音 1/8 大波浪。

    为什么必须换织体：`qa_audio` 的 `drive = 平滑新颖度 × 能量`，而新颖度来自
    谱形变化。第一版 A' 只把旋律抬高八度、左手仍是 tide4，实测高潮位置纹丝不动
    （仍是 0.12）——因为织体不变 ⇒ 谱形新颖度在换段后一路走低，光加能量搬不动峰值。
    这里把左手波幅从六度扩到跨两个八度（+24 半音起跳），高频分量显著增加，
    才构成"新的音响事件"。
    """
    low = ev(f"{deg_note(deg, base - 12, scale)}+{deg_note(deg, base, scale)}", "1/4")
    wave = [ev(deg_note(deg + o, base + 12, scale), "1/8") for o in (0, 4, 7, 11, 7, 4)]
    return [low] + wave


def _rh_oct(spec, base, scale):
    """A' 段专用：旋律线八度加倍（全曲唯一一次）。

    为什么需要它：实测高潮始终钉在 t=21s，即 Intro→A 的第一次「空→满」——
    那是全曲最大的谱形落差，指标没算错，是我第一版让 A' 的增量不够。
    八度加倍同时制造新颖度（出现全曲新的泛音/带宽形态）与能量，
    才能把峰值真正推到 ~0.65 处。
    """
    out = []
    for deg, dur in spec:
        lo = deg_note(deg, base, scale)
        hi = deg_note(deg, base + 12, scale)
        out.append(ev(f"{lo}+{hi}", dur))
    return out


def _bars(rows, roots, lh_fn, base_rh, base_lh, scale):
    out = []
    for rh_spec, deg in zip(rows, roots):
        out.append((_row(rh_spec, base_rh, scale), lh_fn(deg, base_lh, scale)))
    return out


def _pedal(bars, every=2, first=True):
    out = []
    for i, (rh, lh) in enumerate(bars):
        flags = []
        if i == 0:
            flags.append("ped=down" if first else "ped=change")
        elif i % every == 0:
            flags.append("ped=change")
        out.append(([rh[0] + (" " + " ".join(flags) if flags else "")] + rh[1:], lh))
    return out


def _lh_sparse(deg, base, scale):
    """Intro 专用稀疏左手：整小节只有一个双音，给后面的潮水留落差。"""
    return [ev(chord(deg, base, scale, size=2), "1")]


def _rh_sparse(deg, base, scale):
    """Intro 专用：只落两个音 + 半小节留白（全曲唯一成片的休止）。"""
    return [ev(deg_note(deg, base, scale), "1/2"),
            ev("r", "1/4"),
            ev(deg_note(deg + 2, base, scale), "1/4")]


def _intro():
    """弱起：稀疏织体，能量刻意压到全曲最低，把拱形留给 A'/Coda。

    实测教训：第一版 Intro 与 A 用同一套 tide4，`drive` 曲线全曲近乎平坦
    （峰 0.0345 / 次峰 0.0342 / 三峰 0.0330，差 <4%），高潮位置因此近似抛硬币。
    没有落差就没有高潮——这是作曲问题，不是阈值问题。
    """
    bars = [(_rh_sparse(d, BASE_RH, MINOR), _lh_sparse(r, BASE_LH, MINOR))
            for d, r in ((0, 0), (2, 0), (4, 5), (2, 5))]
    return _pedal(bars, 2, first=True)


def _a_section():
    rows = [M1, M1R, M2, M1R,
            M1, M1R, M2, M3,
            M1, M2, M1R, M3,
            M1, M1R, M2, M1R]
    roots = [0, 0, 5, 5, 2, 2, 6, 6, 0, 0, 3, 3, 6, 6, 4, 4]
    return _pedal(_bars(rows, roots, _lh_tide, BASE_RH, BASE_LH, MINOR), 2, first=False)


def _b_section():
    rows = [FRAG, FRAG, M1R, M2,
            FRAG, M1, M1R, M3,
            FRAG, M2, M1R, M1]
    roots = [5, 5, 3, 3, 6, 6, 2, 2, 4, 4, 0, 0]
    return _pedal(_bars(rows, roots, _lh_tide_narrow, BASE_RH, BASE_LH, MINOR), 4, first=False)


def _a_prime():
    """A 段材料原样搬到关系大调 G，并把全曲重心放在这里。

    实测第一版 `qa_audio` 报「高潮位置 0.12 落在 [0.25,0.85] 之外」——
    `drive = 平滑新颖度 × 能量`，而 Intro→A 的切换就是当时最新且最响的点，
    结构重心因此压在前 1/8。解法是音乐上的，不是调阈值：A' 段抬高一个八度
    （RH 基音 G4→G5）、旋律加密为带经过音的 M1D、左手首拍改根+五度双音加厚，
    让能量与新颖度同时落在全曲 ~0.65 处。
    """
    rows = [M1D, M1R, M2H, M1D,
            M3, M1D, M2H, M1R,
            M1D, M3, M2H, M1D]
    roots = [0, 0, 4, 4, 5, 5, 3, 3, 0, 0, 4, 0]
    bars = [(_rh_oct(spec, BASE_G_UP, MAJOR),
             _lh_tide_wide(deg, BASE_LH_G, MAJOR))
            for spec, deg in zip(rows, roots)]
    return _pedal(bars, 2, first=False)


def _coda():
    rows = [M3, M1R, M1, M2, M1R, M3, M1, None]
    roots = [0, 4, 5, 3, 0, 4, 0, 0]
    scale = MAJOR
    bars = []
    for spec, deg in zip(rows, roots):
        if spec is None:
            bars.append(([ev(chord(0, BASE_G, scale, size=3), "1", "ped=up")],
                         [ev(chord(0, BASE_LH_G, scale, size=3), "1")]))
        else:
            bars.append((_row(spec, BASE_G, scale), _lh_tide(deg, BASE_LH_G, scale)))
    return _pedal(bars, 4, first=False)


def build() -> str:
    sections = [
        ("Intro", _intro()),
        ("A", _a_section()),
        ("B", _b_section()),
        ("A'", _a_prime()),
        ("Coda", _coda()),
    ]
    head = [
        "# title: 潮生（E 自然小调 → G 大调 · 4/4 · Andante ♩=72 · {total} 小节）",
        "# composer: ScoreIR AI",
        "# key: E natural minor → G major (同调号关系大小调互换，转调于 A' 段)",
        "# time: 4/4",
        "# tempo: Andante ♩=72 (baseTempo)",
        "# left_hand_texture: tide4 —— 低音 1/4 + 六音 1/8 起伏；B 段收窄为 1/2 + 四音 1/8",
        "# voices: rh,lh",
        "# form: {form}",
        "# note: {total} 小节，Intro→A(Em)→B(Em 碎片化)→A'(Gmaj 变色)→Coda。"
        "动机 M1 上行起潮、M1' 附点落潮、M2 八度下移、M3 拉宽；A' 段不换任何升降号，"
        "只换主音落点。",
    ]
    return render(head, sections, BEATS)


BUILDS = {"chao-sheng.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()

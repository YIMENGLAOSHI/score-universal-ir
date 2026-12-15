# -*- coding: utf-8 -*-
"""《未定域》（Undetermined Domain）—— 结构负责收敛，功能负责发散。

立意
----
**零模型**：一条固定的低音/和声基线（A 商调式五声，8 小节一循环）贯穿全曲，
每次出现都逐音相同。它是"结构"：不发展、不变形，只负责把一切收回到同一处。
**变奏**：基线之上逐层叠加 —— 主题（半音符）→ 对位（八分音符）→ 脉冲与打击乐
（四分音符）→ 高区碎屑（十六分音符）。每多一层，偏离基线的音就多一分，
这是"功能"：负责发散。
**残差**：中段把基线整个抽走。留下的不是"随便写"，而是**变奏减去基线**：
同一小节位置上，变奏层里与基线和声重合的音（和弦音）全部消失，
只剩非和弦音，再按固定种子抽成 1~3 个音的碎片，密度逐小节衰减。
只用和弦音写成的声部，在这一段一个字都不剩。
**不解决**：结尾基线原样回来，主题的"答句"却被换回"问句"；
最后一小节该落回主音商（A）的地方停在羽（E）上，叠成 E-A-B-D 的四度叠置，
悬而不决 —— 结构收回了，功能却没有再交出答案。

结构（4/4，♩=72，120 小节 = 400 秒；每段都是 8 小节的整数倍）

    Z0  16  零模型：只有基线
    V1  16  + 主题层
    V2  16  + 对位层
    V3  16  + 脉冲层与打击乐
    V4  16  + 高区碎屑层（全曲最复杂）
    R   24  抽走基线：残差与碎片
    C   16  回到基线，但不再解决

确定性
------
全部音高由本文件的常量与公式算出；随机只用在残差段的碎片抽取上，
随机源是 `random.Random(SEED)`，按「块 → 声部 → 小节」的固定次序调用。
同一份代码永远写出同一份 `artifacts/weiding/score.txt`。

运行：python compositions/weiding.py
"""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "compositions"))

from scoreir import gen_orch as G                      # noqa: E402
from scoreir import instruments as I                   # noqa: E402
from scoreir import work_plan as W                     # noqa: E402

# ---------------------------------------------------------------------------
# 固定参数：改任何一个都会改谱面，可复现靠的就是这些常量 + SEED
# ---------------------------------------------------------------------------

SEED = 20261215
TITLE = "未定域"
TONIC, MODE = "A", "shang"            # A 商 = G 宫五声（G A B D E），主音 A
TIME_SIG, TEMPO = "4/4", "♩=72"
BLOCK_BARS = 8

SECTIONS: tuple[tuple[str, int], ...] = (
    ("Z0", 16),      # 零模型：只有基线
    ("V1", 16),      # + 主题层
    ("V2", 16),      # + 对位层
    ("V3", 16),      # + 脉冲层与打击乐
    ("V4", 16),      # + 高区碎屑层（全曲最复杂）
    ("R", 24),       # 抽走基线：残差与碎片
    ("C", 16),       # 回到基线，但不再解决
)
TOTAL_BARS = sum(n for _label, n in SECTIONS)        # 120 小节 × 4 拍 ÷ 72 = 400 秒

# 基线（零模型）8 小节循环的根音级数：0=宫 1=商 2=角 3=徵 4=羽
# 商 商 羽 羽 徵 徵 宫 商 —— 第 8 小节落回商（A）是这条基线唯一的"解决"。
LOOP_DEGREES: tuple[int, ...] = (1, 1, 4, 4, 3, 3, 0, 1)

SECTION_START: dict[str, int] = {}
_cursor = 0
for _label, _n in SECTIONS:
    SECTION_START[_label] = _cursor
    _cursor += _n

# ---------------------------------------------------------------------------
# 编制分层：60 个声部各归一层（与 work_plan.FORCES 的 60 个 part 一一对应）
# ---------------------------------------------------------------------------

BASS = ("cb", "vc", "cfg", "tba", "timp", "fg4")                     # 基线低音
PAD = ("hn1", "hn2", "hn3", "hn4", "va", "bcl", "fg1", "fg2")        # 基线和声
THEME = ("fl1", "ob1", "cl1", "vn1", "sop", "alt", "ten", "bs")       # 主题层
COUNTER = ("cl2", "cl3", "fg3", "vn2", "tp1", "eg")                   # 对位层
PULSE = ("fl2", "fl3", "ob2", "ob3", "ob4", "cl4", "tp2", "tp3", "tp4",
         "tbn1", "tbn2", "tbn3", "ep", "ro", "eb", "mar", "vib")      # 脉冲层
PERC = ("sd", "bd", "cym", "tri", "tam", "tb")                        # 打击乐
HIGH = ("pic1", "fl4", "eh", "ebcl", "glock", "xylo", "cel", "tqp", "hp")   # 高区碎屑

_LAYERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("bass", BASS), ("pad", PAD), ("theme", THEME), ("counter", COUNTER),
    ("pulse", PULSE), ("perc", PERC), ("high", HIGH),
)
LAYER_OF: dict[str, str] = {pid: name for name, group in _LAYERS for pid in group}

# 每一层在各自音域里的落点（占舒适音域的比例）。低音压低、高区抬高的目的只有一个：
# 让同一个音级在不同层里落在不同八度，叠起来是八度齐奏而不是同度堆叠。
_CENTER_FRACTION = {"bass": 0.30, "pad": 0.45, "theme": 0.60, "counter": 0.55,
                    "pulse": 0.50, "perc": 0.50, "high": 0.65}
# 个别乐器单独给：低音大管与大号的羽（E）落在 E1 时，低音谱表下要挂 4 根加线；
# 钟琴实音比记谱高两个八度，中心压回记谱的谱表内。
_CENTER_OVERRIDE = {"cfg": 0.36, "tba": 0.36, "glock": 0.30}

# ---------------------------------------------------------------------------
# 各层进入的段与段内偏移（逐层进入，不是齐进）
# ---------------------------------------------------------------------------


def _entry_table() -> dict[str, tuple[str, int]]:
    table: dict[str, tuple[str, int]] = {}
    for i, pid in enumerate(THEME):
        table[pid] = ("V1" if i < 4 else "V2", (i % 4) * 2)
    for i, pid in enumerate(COUNTER):
        table[pid] = ("V2", (i % 4) * 2)
    for i, pid in enumerate(PULSE):
        table[pid] = ("V3", i % 9)
    table.update({"bd": ("V3", 0), "tb": ("V3", 0), "sd": ("V3", 2),
                  "tri": ("V3", 4), "cym": ("V3", 6), "tam": ("V3", 8)})
    for i, pid in enumerate(HIGH):
        table[pid] = ("V4", i)
    return table


ENTRY = _entry_table()
CODA_THEME = THEME[:4]                 # 结尾只回来四件乐器的主题

# 段 → 层 → 力度（块首标一次；块内不重复）
DYN: dict[str, dict[str, str]] = {
    "Z0": {"bass": "p", "pad": "p"},
    "V1": {"bass": "p", "pad": "p", "theme": "mp"},
    "V2": {"bass": "mp", "pad": "mp", "theme": "mf", "counter": "mp"},
    "V3": {"bass": "mf", "pad": "mf", "theme": "f", "counter": "mf",
           "pulse": "mp", "perc": "mp"},
    "V4": {"bass": "f", "pad": "f", "theme": "ff", "counter": "f",
           "pulse": "mf", "perc": "f", "high": "mf"},
    "R": {"theme": "pp", "counter": "pp", "pulse": "pp", "perc": "pp", "high": "pp"},
    "C": {"bass": "p", "pad": "p", "theme": "p"},
}

# ---------------------------------------------------------------------------
# 音高工具
# ---------------------------------------------------------------------------

_NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

SCALE = W.scale_of(TONIC, MODE)                                   # ['G', 'A', 'B', 'D', 'E']
SCALE_PC: tuple[int, ...] = tuple(I.name_to_midi(f"{n}4") % 12 for n in SCALE)


def _name(midi: int) -> str:
    """MIDI → 谱面音名（ASCII 升降号；`instruments.midi_name` 用的是 Unicode，不能进谱面）。"""
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def chord_pcs(deg: int) -> tuple[int, int, int]:
    """五声音级 → 和弦音（按音级叠置：根音 + 隔一级 + 再隔一级），全部在调内。"""
    return (SCALE_PC[deg % 5], SCALE_PC[(deg + 2) % 5], SCALE_PC[(deg + 4) % 5])


# 最后一小节的和声：停在羽（E）上而不是落回商（A）—— 圆号三把再叠一个角（B），
# 合起来是 E-A-B-D 的四度叠置，没有三度，没有答案。
FINAL_CHORD = chord_pcs(4)


def _band(pid: str, part) -> tuple[int, int]:
    inst = I.BY_KEY[part.instrument]
    return inst.low, inst.high


def _center(pid: str, part) -> float:
    lo, hi = _band(pid, part)
    fraction = _CENTER_OVERRIDE.get(pid, _CENTER_FRACTION[LAYER_OF[pid]])
    return lo + (hi - lo) * fraction


def _nearest(pc: int, center: float, lo: int, hi: int) -> int:
    """带内离 center 最近的、给定音级的音。带内一个都没有时夹到带边。"""
    best, best_d = None, None
    for octave in range(-1, 10):
        midi = 12 * (octave + 1) + pc
        if lo <= midi <= hi:
            d = abs(midi - center)
            if best_d is None or d < best_d:
                best, best_d = midi, d
    if best is None:
        best = int(min(hi, max(lo, round(center))))
    return best


def _window(pool: list[int], center: float, n: int) -> list[int]:
    """从升序音池里取连续 n 个，使它们的平均音高离 center 最近。"""
    if len(pool) < n:
        raise ValueError(f"音域里只有 {len(pool)} 个可用音，取不到 {n} 个")
    best, best_d = None, None
    for i in range(len(pool) - n + 1):
        win = pool[i:i + n]
        d = abs(sum(win) / n - center)
        if best_d is None or d < best_d:
            best, best_d = win, d
    return list(best)


def _ladder(pcs: tuple[int, ...], center: float, lo: int, hi: int, n: int) -> list[int]:
    """带内给定音级的升序阶梯（n 个），窗口中心对准 center。"""
    pool = [m for m in range(lo, hi + 1) if m % 12 in pcs]
    return _window(pool, center, n)


def _fit_octaves(ref: tuple[int, ...], center: float, lo: int, hi: int) -> int:
    """把一条参考旋律整体移八度，移进带内且平均音高离 center 最近。

    整条移而不是逐音就近取八度：逐音取八度会把"下行"折成"上行"（低音区尤其明显）。
    """
    best, best_d = None, None
    for shift in range(-60, 61, 12):
        notes = [m + shift for m in ref]
        if min(notes) < lo or max(notes) > hi:
            continue
        d = abs(sum(notes) / len(notes) - center)
        if best_d is None or d < best_d:
            best, best_d = shift, d
    if best is None:
        raise ValueError(f"音域 {lo}–{hi} 放不下这条旋律")
    return best


# ---------------------------------------------------------------------------
# 动机：问句与答句（半音符，4 个音一细胞，2 小节）
# ---------------------------------------------------------------------------

Q_CELL = (69, 76, 74, 76)      # A4 E5 D5 E5 —— 问：停在羽（E），开放
A_CELL = (76, 74, 71, 69)      # E5 D5 B4 A4 —— 答：落回商（A），收束
THEME_8 = Q_CELL + Q_CELL + A_CELL + A_CELL      # 8 小节：问 问 答 答
THEME_OPEN = Q_CELL * 4                          # 8 小节：问 问 问 问（不再给答案）

# ---------------------------------------------------------------------------
# 各层的写法：输入小节位置与和弦，输出 [(拍, MIDI)]，事件持续到下一个事件或小节末
# ---------------------------------------------------------------------------

PAD_TONE = {"hn1": 0, "hn2": 1, "hn3": 2, "hn4": 0, "va": 2, "bcl": 0, "fg1": 1, "fg2": 2}
FINAL_PAD_TONE = {"hn3": 2}          # 最后一小节：圆号三把改奏角（B），叠出 E-A-B-D

COUNTER_PATTERNS = (
    (0, 2, 4, 2, 0, 2, 4, 2),        # 只有和弦音
    (0, 1, 2, 1, 0, 1, 2, 1),        # 带经过音
    (2, 4, 5, 4, 2, 4, 5, 4),        # 只有和弦音
    (4, 3, 2, 3, 4, 3, 2, 3),        # 带经过音
    (0, 2, 1, 3, 2, 4, 3, 5),        # 混合
    (5, 4, 3, 4, 5, 4, 3, 4),        # 混合
)

PULSE_PATTERNS = (
    (0, 0, 0, 0),                    # 根音同音反复（只有和弦音）
    (0, 2, 0, 2),                    # 根音—三音（只有和弦音）
    (0, 1, 0, 1),                    # 根音—经过音
    (2, 3, 2, 3),                    # 三音—经过音
)

HIGH_PATTERNS = (
    (0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1, 0, 1),
    (4, 5, 6, 7, 6, 5, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5),
    (0, 2, 4, 6, 4, 2, 0, 2, 4, 6, 4, 2, 0, 2, 4, 6),
    (7, 6, 5, 4, 3, 2, 1, 0, 1, 2, 3, 4, 5, 6, 7, 6),
)
HIGH_LADDER = 8                     # 下标 0..7；再宽的阶梯窄音域乐器放不下

PERC_PITCH = {"bd": 53, "sd": 60, "tri": 76, "cym": 69, "tam": 62}   # 无音高：谱表位置


def baseline_events(pid: str, part, chord: tuple[int, ...], final: bool) -> list[tuple[float, int]]:
    """基线：每小节一个全音符。低音奏根音，和声层各守一个和弦音。"""
    lo, hi = _band(pid, part)
    center = _center(pid, part)
    if pid in BASS:
        pc = chord[0]
    else:
        pc = chord[PAD_TONE[pid]]
        if final and pid in FINAL_PAD_TONE:
            pc = SCALE_PC[FINAL_PAD_TONE[pid]]
    return [(0.0, _nearest(pc, center, lo, hi))]


def theme_events(pid: str, part, loop_pos: int, unresolved: bool) -> list[tuple[float, int]]:
    ref = THEME_OPEN if unresolved else THEME_8
    lo, hi = _band(pid, part)
    shift = _fit_octaves(ref, _center(pid, part), lo, hi)
    return [(0.0, ref[2 * loop_pos] + shift), (2.0, ref[2 * loop_pos + 1] + shift)]


def _scale_ladder_from(chord: tuple[int, ...], center: float, lo: int, hi: int, n: int) -> list[int]:
    """从和弦根音起、沿五声音阶向上的 n 个音：下标 0/2/4/5/7/9 是和弦音，其余是经过音。

    起点必须是根音（否则"第 0 格是和弦音"这条约定就断了），在带内所有可行的
    根音起点里取平均音高离 center 最近的那个。
    """
    pool = [m for m in range(lo, hi + 1) if m % 12 in SCALE_PC]
    starts = [i for i, m in enumerate(pool) if m % 12 == chord[0] and i + n <= len(pool)]
    if not starts:
        raise ValueError(f"音域 {lo}–{hi} 里放不下从根音起的 {n} 个五声音")
    best = min(starts, key=lambda i: abs(sum(pool[i:i + n]) / n - center))
    return pool[best:best + n]


def counter_events(pid: str, part, chord: tuple[int, ...]) -> list[tuple[float, int]]:
    lo, hi = _band(pid, part)
    ladder = _scale_ladder_from(chord, _center(pid, part), lo, hi, 6)
    pattern = COUNTER_PATTERNS[COUNTER.index(pid) % len(COUNTER_PATTERNS)]
    return [(i * 0.5, ladder[pattern[i]]) for i in range(8)]


def pulse_events(pid: str, part, chord: tuple[int, ...], loop_pos: int) -> list[tuple[float, int]]:
    lo, hi = _band(pid, part)
    ladder = _scale_ladder_from(chord, _center(pid, part), lo, hi, 4)
    pattern = PULSE_PATTERNS[(PULSE.index(pid) + loop_pos) % len(PULSE_PATTERNS)]
    return [(float(i), ladder[pattern[i]]) for i in range(4)]


def high_events(pid: str, part, chord: tuple[int, ...], loop_pos: int) -> list[tuple[float, int]]:
    lo, hi = _band(pid, part)
    ladder = _scale_ladder_from(chord, _center(pid, part), lo, hi, HIGH_LADDER)
    pattern = HIGH_PATTERNS[HIGH.index(pid) % len(HIGH_PATTERNS)]
    return [(i * 0.25, ladder[pattern[(i + loop_pos) % 16]]) for i in range(16)]


def perc_events(pid: str, part, chord: tuple[int, ...], loop_pos: int) -> list[tuple[float, int]]:
    if pid == "bd":
        return [(0.0, PERC_PITCH["bd"]), (2.0, PERC_PITCH["bd"])]
    if pid == "sd":
        return [(1.0, PERC_PITCH["sd"]), (3.0, PERC_PITCH["sd"])]
    if pid == "tri":
        return [(b, PERC_PITCH["tri"]) for b in (0.5, 1.5, 2.5, 3.5)]
    if pid == "cym":
        return [(0.0, PERC_PITCH["cym"])] if loop_pos == 0 else []
    if pid == "tam":
        return [(0.0, PERC_PITCH["tam"])] if loop_pos == 7 else []
    if pid == "tb":                                   # 管钟：有音高，每轮循环敲一次根音
        lo, hi = _band(pid, part)
        return [(0.0, _nearest(chord[0], _center(pid, part), lo, hi))] if loop_pos == 0 else []
    raise KeyError(pid)


def voice_events(pid: str, part, chord: tuple[int, ...], loop_pos: int,
                 unresolved: bool = False) -> list[tuple[float, int]]:
    """变奏层在"全开"状态（V4）下这一小节会写什么。残差段也从这里取料。"""
    layer = LAYER_OF[pid]
    if layer == "theme":
        return theme_events(pid, part, loop_pos, unresolved)
    if layer == "counter":
        return counter_events(pid, part, chord)
    if layer == "pulse":
        return pulse_events(pid, part, chord, loop_pos)
    if layer == "high":
        return high_events(pid, part, chord, loop_pos)
    if layer == "perc":
        return perc_events(pid, part, chord, loop_pos)
    raise KeyError(pid)


# ---------------------------------------------------------------------------
# 残差：变奏减去基线，再抽成碎片
# ---------------------------------------------------------------------------

UNPITCHED = ("sd", "bd", "cym", "tri", "tam")
MAX_FRAGMENT = 3


R_BARS = dict(SECTIONS)["R"]


def residual_density(bar_in_section: int) -> float:
    """残差段的保留概率：0.54 起步，逐小节衰减到 0.04 左右。"""
    return round(0.50 * (1.0 - bar_in_section / R_BARS) ** 1.5 + 0.04, 4)


def residual_events(pid: str, part, chord: tuple[int, ...], loop_pos: int,
                    density: float, rng: random.Random) -> tuple[list[tuple[float, int]], int]:
    """返回 (保留的事件, 候选碎片数)。

    残差 = 变奏层在同一小节位置的音里，**不**属于基线和弦的音（无音高打击乐
    没有和弦音概念，整击都算残差）。相邻（间隔 ≤ 1 拍）的残差音归成一片，
    每片按 density 抽留，最多留 MAX_FRAGMENT 个音 —— 留下的是碎片，不是句子。
    """
    full = voice_events(pid, part, chord, loop_pos)
    if pid in UNPITCHED:
        cand = list(full)
    else:
        cand = [(beat, midi) for beat, midi in full if midi % 12 not in chord]
    fragments: list[list[tuple[float, int]]] = []
    for beat, midi in cand:
        if fragments and beat - fragments[-1][-1][0] <= 1.0:
            fragments[-1].append((beat, midi))
        else:
            fragments.append([(beat, midi)])
    kept: list[tuple[float, int]] = []
    for frag in fragments:
        if rng.random() < density:
            kept.extend(frag[:MAX_FRAGMENT])
    return kept, len(fragments)


# ---------------------------------------------------------------------------
# 原始文本 → conform
# ---------------------------------------------------------------------------


def render_raw(bars: list[list[tuple[float, int]]], slots: int) -> str:
    """每格一行：有事件写音名，接着响的写 `~`，前面没有音的写 `R`。"""
    lines: list[str] = []
    for events in bars:
        by_slot: dict[int, list[int]] = {}
        for beat, midi in events:
            by_slot.setdefault(int(round(beat * slots / 4)), []).append(midi)
        sounding = False
        for slot in range(slots):
            if slot in by_slot:
                lines.append(_name(by_slot[slot][0]))
                sounding = True
            elif sounding:
                lines.append("~")
            else:
                lines.append("R")
        lines.append("|")
    return "\n".join(lines) + "\n"


def section_of(bar: int) -> tuple[str, int]:
    for label, n in SECTIONS:
        start = SECTION_START[label]
        if start <= bar < start + n:
            return label, bar - start
    raise ValueError(bar)


def bar_chord(bar: int) -> tuple[int, int, int]:
    return chord_pcs(LOOP_DEGREES[bar % len(LOOP_DEGREES)])


def bar_events(pid: str, part, bar: int, rng: random.Random) -> tuple[list[tuple[float, int]], int]:
    """这一小节这个声部写什么。返回 (事件, 候选碎片数)。"""
    label, offset = section_of(bar)
    loop_pos = bar % len(LOOP_DEGREES)
    chord = bar_chord(bar)
    layer = LAYER_OF[pid]

    if label == "R":                                   # 抽走基线
        if layer in ("bass", "pad"):
            return [], 0
        return residual_events(pid, part, chord, loop_pos,
                               residual_density(offset), rng)

    final_bar = bar == TOTAL_BARS - 1
    if layer in ("bass", "pad"):                       # 基线：每一轮都逐音相同
        if final_bar:
            # 最后一小节：基线本该落回商（A），这里停在羽（E）上 —— 不再解决。
            chord = FINAL_CHORD
        return baseline_events(pid, part, chord, final_bar), 0

    if label == "C":                                   # 结尾：只回来四件乐器的主题
        if pid not in CODA_THEME:
            return [], 0
        return theme_events(pid, part, loop_pos, unresolved=offset >= BLOCK_BARS), 0

    enter = SECTION_START[ENTRY[pid][0]] + ENTRY[pid][1]
    if bar < enter:
        return [], 0
    return voice_events(pid, part, chord, loop_pos), 0


def grid_density(label: str) -> str:
    """V4 与残差段用十六分音符网格（高区碎屑是十六分音符），其余用八分音符网格。"""
    return "dense" if label in ("V4", "R") else "normal"


def compose_weiding(out_dir: str = "artifacts/weiding") -> dict:
    out = REPO / out_dir
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    started = time.time()

    parts = W.part_plans()
    roster = [p.id for p in parts]
    missing = sorted(set(roster) - set(LAYER_OF))
    extra = sorted(set(LAYER_OF) - set(roster))
    if missing or extra:
        raise ValueError(f"分层与编制对不上：缺 {missing}，多 {extra}")

    plan = G.Plan(title=TITLE, composer="ScoreIR")
    plan.parts = parts
    plan.form_sections = list(SECTIONS)
    plan.movement_meta = [(1, TITLE, 0, f"{TONIC} {MODE}", TIME_SIG, TEMPO)]
    index = 0
    for label, n in SECTIONS:
        for off in range(0, n, BLOCK_BARS):
            index += 1
            span = min(BLOCK_BARS, n - off)
            start = SECTION_START[label] + off
            plan.blocks.append(G.Block(
                index=index, movement=1, section=label,
                start_bar=start, end_bar=start + span,
                key=f"{TONIC} {MODE}", time=TIME_SIG,
                chords=["-".join(_NAMES[pc] for pc in bar_chord(b))
                        for b in range(start, start + span)],
                texture=grid_density(label), active=list(roster),
                section_bars=n, section_offset=off, role=label))

    fills: dict[str, dict[int, str]] = {}
    stats = {"notes_by_section": {label: 0 for label, _n in SECTIONS},
             "notes_by_layer": {name: 0 for name, _g in _LAYERS},
             "residual_fragments": 0, "residual_kept": 0}
    for block in plan.blocks:
        grid = G.grid_for(block.time, block.texture)
        for part in parts:
            bars: list[list[tuple[float, int]]] = []
            fragments = 0
            for bar in range(block.start_bar, block.end_bar):
                events, cand = bar_events(part.id, part, bar, rng)
                bars.append(events)
                fragments += cand
                label, _offset = section_of(bar)
                stats["notes_by_section"][label] += len(events)
                stats["notes_by_layer"][LAYER_OF[part.id]] += len(events)
            if block.section == "R":
                stats["residual_fragments"] += fragments
                stats["residual_kept"] += sum(len(b) for b in bars)
            dyn_table = DYN[block.section]
            dyn = dyn_table.get(LAYER_OF[part.id], "")
            if block.section == "R" and block.section_offset >= BLOCK_BARS:
                dyn = "ppp"
            first = next((i for i, b in enumerate(bars) if b), None)
            dynamics = [dyn if i == first else "" for i in range(block.bars)] if first is not None else None
            fills.setdefault(part.id, {})[block.index] = G.conform(
                render_raw(bars, len(grid)), grid, block.bars, part.id, dynamics=dynamics)

    text = G.render_score(plan, fills)
    (out / "score.txt").write_text(text, encoding="utf-8")

    seconds = round(TOTAL_BARS * 4 * 60 / 72, 3)
    report = {
        "title": TITLE,
        "seed": SEED,
        "tonality": f"{TONIC} {MODE}（{' '.join(SCALE)}）",
        "meter": TIME_SIG, "tempo": TEMPO,
        "bars": TOTAL_BARS, "seconds": seconds,
        "sections": [{"label": label, "bars": n, "start_bar": SECTION_START[label]}
                     for label, n in SECTIONS],
        "baseline_loop_degrees": list(LOOP_DEGREES),
        "parts": len(parts),
        "notes": sum(stats["notes_by_section"].values()),
        "notes_by_section": stats["notes_by_section"],
        "notes_by_layer": stats["notes_by_layer"],
        "residual": {"candidate_fragments": stats["residual_fragments"],
                     "kept_notes": stats["residual_kept"]},
        "build_seconds": round(time.time() - started, 2),
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    r = compose_weiding()
    print("WEIDING seed=%d bars=%d seconds=%.1f notes=%d parts=%d build=%.1fs" % (
        r["seed"], r["bars"], r["seconds"], r["notes"], r["parts"], r["build_seconds"]))
    print("sections:", json.dumps(r["notes_by_section"], ensure_ascii=False))
    print("layers:", json.dumps(r["notes_by_layer"], ensure_ascii=False))
    print("residual:", json.dumps(r["residual"], ensure_ascii=False))

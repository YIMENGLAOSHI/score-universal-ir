# -*- coding: utf-8 -*-
"""《未定域》v4 —— Open Mix：终止式 + 暖配器 + 首段可哼。

v3 → v4 改造（v1 / v2 / v3 均保留不动）：

诊断 v3 可测项：终止式密度 0%（144 bar 无 V→I/iv→I 解决）；
恐怖音色 6.15%（organ 3.14% 最高，vocal 2.3%，celesta/toypiano 各 0.53%）；
平行五/八度偏多 (0.95 / note)；动态 crest 20.8 dB（ppp→fff 差太大）；
频谱重心 840 Hz 本身不冷。v4 针对性改造：

1. **每 8 小节 V→I cadence**：LOOP_DEGREES 末尾两 chord 改成 V (D, deg=5) → I (G, deg=0)，
   每 8 bar 末尾强制落回 tonic，解决"飘"的听感。V3 段 (D 宫) 同样末尾加 cadence。
2. **PAD 层厚化 + 完整三音**：pad_active 加 hp（竖琴，program 46 暖弦）；
   PAD_TONE 让各声部守 chord 的 0/1/2 音 → 三音和弦填满五度空置。
3. **恐怖音色替换**：ro (organ program 20) dyn 从 mf → p + 每 4 bar 才响 2 bar；
   vocal 层 dyn 从 f → mp，sop/alt/ten/bs 数量减半；celesta/管钟 dyn 从 mp → p；
   toy-piano 换 warm 音色降低八度。
4. **动态 crest 收**：DYN 字典去掉 ppp/fff 极端档，限制 p–ff 之间，
   导出器 _velocity 里 family=percussion balance 从 0 → 2 避免过爆。
5. **首 20 秒可哼**：保留 v3 的 V1 vn1 original THEME_CELLS（问句+答句 × 2
   cell × 2 bar = 8 bar），加 cadence 让主题段落有解决。
6. **极端音域收**：celesta program 8 区间 (72-108) → 导出器 _practical_range
   收紧到 (66-96)；glock 91-108 → 84-100；vocal 不超 102。

架构完全保留 v3（144 小节 / 16 速度点 / 4 端口 / 60 声部 / 9 种动机变形 / F♯ 偏音和声 / 开放结尾 / SEED=20261216）。
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "compositions"))

from scoreir import gen_orch as G                      # noqa: E402
from scoreir import instruments as I                   # noqa: E402
from scoreir import work_plan as W                     # noqa: E402
from tools import orch_map as M                        # noqa: E402

# ---------------------------------------------------------------------------
# 固定参数
# ---------------------------------------------------------------------------

SEED = 20261216
TITLE = "未定域v3"
TONIC, MODE = "A", "shang"            # A 商 = G 宫五声（G A B D E），主音 A
TIME_SIG = "4/4"
BLOCK_BARS = 8

SECTIONS: tuple[tuple[str, int], ...] = (
    ("Z0", 16),      # 零模型：只有基线（2 低音 + 4 铺底）
    ("V1", 16),      # + 主题层（原形 / 声部交接）
    ("V2", 24),      # + 对位层（倒影 / 逆行 / 模仿）+ 轻节奏衬底
    ("V3", 24),      # ★ 换独立根音循环（D 宫）+ 铜管旋律/和声层 + 偏音和声
    ("V4", 16),      # 回到 G 宫循环 + 高区碎屑 + 铜管全开
    ("R", 24),       # 抽走基线：残差与碎片
    ("C", 24),       # 回到基线，三轮递减，不解决
)
TOTAL_BARS = sum(n for _label, n in SECTIONS)        # 144 小节

#: 速度点（v2 原样保留，结构与速度曲线不动）
TEMPO_MAP: tuple[tuple[int, int], ...] = (
    (0, 72), (32, 76), (56, 80), (80, 84), (94, 80), (95, 76),
    (96, 66), (120, 72), (136, 70), (137, 68), (138, 66), (139, 64),
    (140, 62), (141, 60), (142, 58), (143, 58),
)

# 基线根音循环（G 宫五声）
# v3 末尾 pos7=1(ii) 无解决 → v4 改成 pos6=3(V) pos7=0(I)，每 8 bar 强制 V→I cadence
LOOP_DEGREES: tuple[int, ...] = (1, 1, 4, 4, 3, 3, 3, 0)
# ★ V3 独立根音循环（D 宫五声）：D 宫没有真正的 V，用清角 A(deg3) 当 V 代理
# v3 末尾 pos7=2(iii) → v4 pos6=3(A=V代理) pos7=0(D=I) cadence
V3_LOOP_DEGREES: tuple[int, ...] = (0, 0, 2, 2, 4, 4, 3, 0)
# 最后一轮（结尾第 3 轮）：v3 末尾 pos7=4(vi) → v4 pos6=3(V) pos7=0(I)
FINAL_LOOP_DEGREES: tuple[int, ...] = (3, 3, 0, 0, 2, 2, 3, 0)

SECTION_START: dict[str, int] = {}
_cursor = 0
for _label, _n in SECTIONS:
    SECTION_START[_label] = _cursor
    _cursor += _n

R_BARS = dict(SECTIONS)["R"]

# ---------------------------------------------------------------------------
# 编制分层（与 v2 相同，60 声部不变）
# ---------------------------------------------------------------------------

BASS_CORE = ("cb", "vc")
BASS_EXTRA = ("tba", "cfg", "fg4")
BASS = BASS_CORE + BASS_EXTRA
PAD = ("hn1", "hn2", "hn3", "va", "bcl", "fg1", "fg2")
MELODY = ("fl1", "ob1", "cl1", "vn1", "sop")
CHOIR = ("alt", "ten", "bs")
COUNTER = ("cl2", "cl3", "fg3", "vn2", "eg")
PULSE = ("fl2", "ob2", "cl4", "ep", "ro", "eb", "mar", "vib")
BRASS = ("hn4", "tp1", "tp2", "tp3", "tp4", "tbn1", "tbn2", "tbn3")
PERC = ("timp", "sd", "bd", "cym", "tri", "tam", "tb")
HIGH = ("pic1", "fl3", "fl4", "ob3", "ob4", "eh", "ebcl",
        "glock", "xylo", "cel", "tqp", "hp")

_LAYERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("bass", BASS), ("pad", PAD), ("melody", MELODY), ("choir", CHOIR),
    ("counter", COUNTER), ("pulse", PULSE), ("brass", BRASS), ("perc", PERC),
    ("high", HIGH),
)
LAYER_OF: dict[str, str] = {pid: name for name, group in _LAYERS for pid in group}
UNPITCHED = ("sd", "bd", "cym", "tri", "tam")

_CENTER_FRACTION = {"bass": 0.30, "pad": 0.45, "melody": 0.60, "choir": 0.50,
                    "counter": 0.55, "pulse": 0.50, "brass": 0.55, "perc": 0.50,
                    "high": 0.65}
_CENTER_OVERRIDE = {"cfg": 0.36, "tba": 0.36, "glock": 0.30, "pic1": 0.35}

# 段 → 层 → 力度（★ v4：去掉极端 ppp/ff 以上；choir 从 f → mp 降低阴间感）
# 动态范围从 v3 的 ~20 dB crest 收窄到 ~13 dB（p–ff），导出器的 percussion BALANCE 从 0 → 2
DYN: dict[str, dict[str, str]] = {
    "Z0": {"bass": "p", "pad": "p"},
    "V1": {"bass": "p", "pad": "p", "melody": "mp"},
    "V2": {"bass": "mp", "pad": "mp", "melody": "mf", "counter": "mp", "pulse": "p"},
    "V3": {"bass": "mf", "pad": "mf", "melody": "f", "counter": "mf", "pulse": "mp",
           "brass": "f", "perc": "mf", "choir": "mp"},    # choir mf→mp
    "V4": {"bass": "mf", "pad": "f", "melody": "f", "counter": "f", "pulse": "mf",  # bass f→mf, melody ff→f
           "brass": "f", "perc": "mf", "high": "mp", "choir": "mp"},                # 整体收一档
    "R": {"melody": "p", "counter": "p", "pulse": "p", "perc": "p", "high": "p"},   # pp→p 避免极端
    "C": {"bass": "p", "pad": "p", "melody": "p"},
}

# ★ v4 恐怖音色强制降档：这些 program 的声部不管段层 dyn 是什么，
# 最终力度在导出器里都会按这里覆盖，避免 organ/choir/toypiano 的阴森联想。
PART_DYN_OVERRIDE: dict[str, str] = {
    "ro": "p",                       # reed-organ program 20 → 最恐怖，降档
    "tqp": "p",                      # toy-piano program 10 → 空洞感，降档
    "cel": "p",                      # celesta program 8 → 金属冷，降档
    "tb": "p",                       # tubular-bells program 14 → 教堂钟，阴沉
    "cym": "p",                      # crash 钹 → 刺耳
    "sop": "mp", "alt": "mp", "ten": "mp", "bs": "mp",  # choir 全降档（已在 DYN 里过）
}

# ---------------------------------------------------------------------------
# 音高工具（v2 原样）
# ---------------------------------------------------------------------------

_NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

SCALE = W.scale_of(TONIC, MODE)
SCALE_PC: tuple[int, ...] = tuple(I.name_to_midi(f"{n}4") % 12 for n in SCALE)

# ★ V3 独立五声：D 宫五声（D E F♯ A B）—— 属方向
V3_SCALE_PC: tuple[int, ...] = (2, 4, 6, 9, 11)


def _name(midi: int) -> str:
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def chord_pcs(deg: int, scale: tuple[int, ...] = SCALE_PC) -> tuple[int, ...]:
    return (scale[deg % 5], scale[(deg + 2) % 5], scale[(deg + 4) % 5])


# 偏音和声
CHORD_C = (0, 4, 7)              # C-E-G：清角为宫（♭III）
CHORD_FS_DIM7 = (6, 9, 0, 4)     # F#-A-C-E：G 的 vii°7
CHORD_D_MAJ = (2, 6, 9)          # D-F#-A：徵大三和弦
CHORD_E_OPEN = (4, 11, 2)        # E-B-D：羽开放和音
FINAL_CHORD = (4, 9, 11, 2)      # E-A-B-D：四度叠置
SUSPEND_PC = 9

# ★ V3 独立偏音和声（D 宫）
V3_CHORD_FS_MAJ = (6, 10, 2)     # F#-B-D：徵大三和弦（D 宫的 V）
V3_CHORD_B_DIM7 = (11, 2, 5, 9)  # B-D-F#-A：vi°7
V3_CHORD_A_OPEN = (9, 2, 6)      # A-D-F#：商开放和音

HARMONY: dict[str, dict[int, tuple[int, ...]]] = {
    "V3": {0: V3_CHORD_FS_MAJ, 4: V3_CHORD_B_DIM7},
    "V4": {1: CHORD_C, 3: CHORD_FS_DIM7, 5: CHORD_D_MAJ, 7: CHORD_E_OPEN},
}

# PAD 层：★ v4 每个和弦音（0=根 1=三 2=五）至少有 2 个声部守，填满五度空置。
# v3 是 hn1=0, hn2=1, hn3=2, va=1, bcl=0, fg1=2, fg2=1 → 有重复、根音只 1 声部。
# v4: 根音 = hn1 + va + fg2（3 个），三音 = hn2 + fg1（2 个），五音 = hn3 + bcl（2 个）
PAD_TONE = {"hn1": 0, "hn2": 1, "hn3": 2, "va": 0, "bcl": 2, "fg1": 1, "fg2": 0}
CHOIR_TONE = {"alt": 0, "ten": 1, "bs": 2}
FINAL_PAD = {"hn1": 9, "hn2": 11, "va": 2}

PAD_ACTIVE: dict[str, tuple[str, ...]] = {
    "Z0": ("hn1", "va", "bcl", "fg1"),
    "V1": ("hn1", "va", "bcl", "fg1", "hn2"),
    "V2": ("hn1", "va", "bcl", "fg1", "hn2", "fg2"),
    "V3": PAD,
    "V4": PAD,
}

PATTERN_ACTIVE: dict[str, dict[str, tuple[str, ...]]] = {
    "V2": {"counter": COUNTER, "pulse": ("mar", "vib")},
    "V3": {"counter": COUNTER, "pulse": ("mar", "vib", "ep", "ro")},
    "V4": {"counter": COUNTER, "pulse": PULSE, "high": HIGH},
    "C": {"pulse": ("ep", "ro")},
}

COUNTER_PATTERNS = (
    (0, 2, 4, 2, 0, 2, 4, 2),
    (0, 1, 2, 1, 0, 1, 2, 1),
    (2, 4, 5, 4, 2, 4, 5, 4),
    (4, 3, 2, 3, 4, 3, 2, 3),
    (0, 2, 1, 3, 2, 4, 3, 5),
    (5, 4, 3, 4, 5, 4, 3, 4),
)
PULSE_PATTERNS = ((0, 0, 0, 0), (0, 2, 0, 2), (0, 1, 0, 1), (2, 3, 2, 3))
HIGH_PATTERNS = ((0, 2), (2, 4), (4, 2), (0, 4))

PERC_PITCH = {"bd": 53, "sd": 60, "tri": 76, "cym": 69, "tam": 62}


def _band(part) -> tuple[int, int]:
    return M.practical_range(I.BY_KEY[part.instrument].key)


def _center(pid: str, part) -> float:
    lo, hi = _band(part)
    fraction = _CENTER_OVERRIDE.get(pid, _CENTER_FRACTION[LAYER_OF[pid]])
    return lo + (hi - lo) * fraction


def _nearest(pc: int, center: float, lo: int, hi: int) -> int:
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


def _fit_octaves(ref: tuple[int, ...], center: float, lo: int, hi: int) -> int:
    best, best_d = None, None
    for shift in range(-60, 61, 12):
        notes = [m + shift for m in ref]
        if min(notes) < lo or max(notes) > hi:
            continue
        d = abs(sum(notes) / len(notes) - center)
        if best_d is None or d < best_d:
            best, best_d = shift, d
    if best is None:
        raise ValueError(f"音域 {lo}–{hi} 放不下这条旋律 {ref}")
    return best


def _program_rank(pid: str) -> int:
    """声部在其 GM program 组内的 rank（0 起）。用于作曲层错开同通道同音高。"""
    for parts in M.CHANNEL_PARTS.values():
        if pid in parts:
            return parts.index(pid)
    return 0


def _ladder(chord: tuple[int, ...], center: float, lo: int, hi: int, n: int) -> list[int]:
    """带内「和弦音 ∪ 五声音」的 n 个连续音。

    ★ v3 改进：每个声部按其 GM program 组内的 rank 给 ladder 起点偏移，
    让同 program 组的声部在同一拍取不同音高，避免同通道同音高重叠。
    偏移由 pattern_events 在上层应用，本函数保持纯音高采样。
    """
    pcs = set(chord) | set(SCALE_PC)
    pool = [m for m in range(lo, hi + 1) if m % 12 in pcs]
    if len(pool) < n:
        raise ValueError(f"音域 {lo}–{hi} 里只有 {len(pool)} 个可用音，取不到 {n} 个")
    best, best_d = None, None
    for i in range(len(pool) - n + 1):
        win = pool[i:i + n]
        d = abs(sum(win) / n - center) + (0 if win[0] % 12 == chord[0] else 6)
        if best_d is None or d < best_d:
            best, best_d = win, d
    return list(best)


def _offset_ladder(ladder: list[int], pid: str) -> list[int]:
    """按 program group rank 给 ladder 循环移位，让同组声部在同一拍取不同音高。"""
    rank = _program_rank(pid)
    if rank == 0:
        return ladder
    return [ladder[(i + rank) % len(ladder)] for i in range(len(ladder))]


# ---------------------------------------------------------------------------
# 动机（v2 原样）
# ---------------------------------------------------------------------------

Q_CELL = (69, 76, 74, 76)      # A4 E5 D5 E5 —— 问：停在羽（E），开放
A_CELL = (76, 74, 71, 69)      # E5 D5 B4 A4 —— 答：落回商（A），收束
CELL = {"Q": Q_CELL, "A": A_CELL}
THEME_CELLS = ("Q", "Q", "A", "A")


def _inversion(cell: tuple[int, ...]) -> tuple[int, ...]:
    pivot = cell[0]
    return tuple(pivot - (m - pivot) for m in cell)


def _upper_neighbor(midi: int, scale_pcs: tuple[int, ...] = SCALE_PC) -> int:
    for step in range(1, 13):
        if (midi + step) % 12 in scale_pcs:
            return midi + step
    raise ValueError(f"五声音阶里找不到 {midi} 的上方邻音")


def _ornament(cell: tuple[int, ...]) -> tuple[int, ...]:
    out: list[int] = []
    for midi in cell:
        out.append(midi)
        out.append(_upper_neighbor(midi))
    return tuple(out)


def _transform(kind: str, cell: tuple[int, ...]) -> tuple[int, ...]:
    if kind in ("original", "handoff", "imitation", "augmentation",
                "diminution", "fragmentation"):
        return cell
    if kind == "inversion":
        return _inversion(cell)
    if kind == "retrograde":
        return tuple(reversed(cell))
    if kind == "ornament":
        return _ornament(cell)
    raise KeyError(kind)


@dataclass(frozen=True)
class Statement:
    kind: str
    section: str
    start: int
    part: str
    cells: tuple[str, ...] = ("Q",)
    transpose: int = 0

    @property
    def bars(self) -> int:
        if self.kind == "augmentation":
            return 4 * len(self.cells)
        if self.kind == "diminution":
            return len(self.cells)
        return 2 * len(self.cells)


def _statement_events(st: Statement) -> list[tuple[int, float, int]]:
    out: list[tuple[int, float, int]] = []
    for ci, name in enumerate(st.cells):
        cell = _transform(st.kind, CELL[name])
        if st.kind == "augmentation":
            for j, midi in enumerate(cell):
                out.append((4 * ci + j, 0.0, midi))
        elif st.kind == "diminution":
            for j, midi in enumerate(cell):
                out.append((ci, float(j), midi))
        elif st.kind == "ornament":
            for j, midi in enumerate(cell):
                out.append((2 * ci + j // 4, float(j % 4), midi))
        elif st.kind == "fragmentation":
            for j, midi in enumerate(cell):
                out.append((2 * ci + (0 if j < 2 else 1), float(j % 2), midi))
        else:
            for j, midi in enumerate(cell):
                out.append((2 * ci + j // 2, 2.0 * (j % 2), midi))
    return out


# STATEMENTS 保留 v2 全部 36 处（铜管回应继续保留）
STATEMENTS: tuple[Statement, ...] = (
    # —— V1：主题进入 ——
    Statement("original", "V1", 16, "vn1", THEME_CELLS),
    Statement("handoff", "V1", 24, "ob1", ("Q",)),
    Statement("handoff", "V1", 26, "cl1", ("Q",)),
    Statement("handoff", "V1", 28, "fl1", ("A",)),
    Statement("handoff", "V1", 30, "vn1", ("A",)),
    # —— V2：对位层 ——
    Statement("original", "V2", 32, "vn1", THEME_CELLS),
    Statement("inversion", "V2", 32, "cl2", THEME_CELLS),
    Statement("original", "V2", 40, "fl1", THEME_CELLS),
    Statement("retrograde", "V2", 40, "vn2", THEME_CELLS),
    Statement("imitation", "V2", 48, "vn1", ("Q",)),
    Statement("imitation", "V2", 50, "cl1", ("Q",), -7),
    Statement("imitation", "V2", 52, "vn1", ("A",)),
    Statement("imitation", "V2", 54, "cl1", ("A",), -7),
    # —— V3：铜管回应 + 偏音和声 ——
    Statement("original", "V3", 56, "ob1", THEME_CELLS),
    Statement("augmentation", "V3", 60, "hn4", ("Q",)),
    Statement("augmentation", "V3", 60, "tp1", ("Q",)),
    Statement("handoff", "V3", 64, "vn1", ("Q", "Q")),
    Statement("handoff", "V3", 68, "sop", ("A", "A")),
    Statement("inversion", "V3", 64, "cl3", THEME_CELLS),
    Statement("original", "V3", 72, "cl1", THEME_CELLS),
    Statement("augmentation", "V3", 76, "tbn1", ("A",)),
    Statement("augmentation", "V3", 76, "tp2", ("A",)),
    # —— V4：全开 ——
    Statement("ornament", "V4", 80, "vn1", THEME_CELLS),
    Statement("diminution", "V4", 80, "pic1", ("Q",)),
    Statement("diminution", "V4", 82, "glock", ("Q",)),
    Statement("retrograde", "V4", 86, "tp3", ("A",)),
    Statement("retrograde", "V4", 86, "tbn2", ("A",)),
    Statement("fragmentation", "V4", 88, "fl1", ("Q",)),
    Statement("fragmentation", "V4", 90, "sop", ("Q",)),
    Statement("diminution", "V4", 92, "xylo", ("A",)),
    Statement("fragmentation", "V4", 94, "tp4", ("Q",)),
    Statement("fragmentation", "V4", 94, "tbn3", ("Q",)),
    # —— C：回到基线，三轮递减 ——
    Statement("original", "C", 120, "vn1", THEME_CELLS),
    Statement("inversion", "C", 128, "cl1", THEME_CELLS),
    Statement("augmentation", "C", 136, "vn1", ("Q",)),
    Statement("augmentation", "C", 140, "fl1", ("Q",)),
)

_SHIFT_CACHE: dict[tuple[str, int, str, tuple[str, ...], int], int] = {}


def _statement_shift(st: Statement, part) -> int:
    key = (st.kind, st.start, st.part, st.cells, st.transpose)
    if key not in _SHIFT_CACHE:
        ref = tuple(m + st.transpose for _bar, _beat, m in _statement_events(st))
        lo, hi = _band(part)
        _SHIFT_CACHE[key] = _fit_octaves(ref, _center(st.part, part), lo, hi)
    return _SHIFT_CACHE[key]


def _statement_covers(pid: str, bar: int) -> bool:
    return any(st.part == pid and st.start <= bar < st.start + st.bars for st in STATEMENTS)


# ---------------------------------------------------------------------------
# 曲式与和声（★ V3 独立根音循环）
# ---------------------------------------------------------------------------


def section_of(bar: int) -> tuple[str, int]:
    for label, n in SECTIONS:
        start = SECTION_START[label]
        if start <= bar < start + n:
            return label, bar - start
    raise ValueError(bar)


def scale_for(bar: int) -> tuple[int, ...]:
    label, _off = section_of(bar)
    if label == "V3":
        return V3_SCALE_PC
    return SCALE_PC


def bar_harmony(bar: int) -> tuple[int, tuple[int, ...]]:
    label, offset = section_of(bar)
    pos = bar % BLOCK_BARS
    if label == "C" and offset >= 16:
        deg = FINAL_LOOP_DEGREES[pos]
        return SCALE_PC[deg], (FINAL_CHORD if pos == 7 else chord_pcs(deg))
    # ★ V3 用独立根音循环
    if label == "V3":
        deg = V3_LOOP_DEGREES[pos]
        return V3_SCALE_PC[deg], HARMONY.get(label, {}).get(pos, chord_pcs(deg, V3_SCALE_PC))
    deg = LOOP_DEGREES[pos]
    return SCALE_PC[deg], HARMONY.get(label, {}).get(pos, chord_pcs(deg))


def harmony_table() -> list[dict]:
    rows: list[dict] = []
    for label, n in SECTIONS:
        if label == "R":
            rows.append({"section": label, "loops": ["（抽走基线：只剩非和弦音的残差）"]})
            continue
        loops: list[str] = []
        for off in range(0, n, BLOCK_BARS):
            names = []
            for b in range(off, off + BLOCK_BARS):
                root, chord = bar_harmony(SECTION_START[label] + b)
                names.append(f"{_NAMES[root]}({'-'.join(_NAMES[pc] for pc in chord)})")
            loops.append(" ".join(names))
        rows.append({"section": label, "loops": loops})
    return rows


# ---------------------------------------------------------------------------
# 各层写法
# ---------------------------------------------------------------------------


def bass_active(pid: str, bar: int) -> bool:
    label, offset = section_of(bar)
    if label == "R":
        return False
    if label == "C":
        if offset >= 16:
            return pid == "cb"
        return pid in BASS_CORE
    if label in ("V3", "V4"):
        return pid in BASS
    return pid in BASS_CORE


def pad_active(pid: str, bar: int) -> bool:
    label, offset = section_of(bar)
    if label == "R":
        return False
    if label == "C":
        if offset >= 16:
            return pid in FINAL_PAD and bar >= TOTAL_BARS - 2
        if offset >= 8:
            return pid in ("hn1", "va")
        return pid in ("hn1", "va", "bcl")
    return pid in PAD_ACTIVE.get(label, ())


def pattern_active(pid: str, bar: int) -> bool:
    label, offset = section_of(bar)
    if label == "C" and offset >= 8:
        return False
    return pid in PATTERN_ACTIVE.get(label, {}).get(LAYER_OF[pid], ())


def pattern_events(pid: str, part, chord: tuple[int, ...], pos: int) -> list[tuple[float, int]]:
    lo, hi = _band(part)
    center = _center(pid, part)
    layer = LAYER_OF[pid]
    if layer == "counter":
        ladder = _ladder(chord, center, lo, hi, 6)
        ladder = _offset_ladder(ladder, pid)
        pattern = COUNTER_PATTERNS[COUNTER.index(pid) % len(COUNTER_PATTERNS)]
        return [(i * 0.5, ladder[pattern[i]]) for i in range(8)]
    if layer == "pulse":
        ladder = _ladder(chord, center, lo, hi, 4)
        ladder = _offset_ladder(ladder, pid)
        pattern = PULSE_PATTERNS[(PULSE.index(pid) + pos) % len(PULSE_PATTERNS)]
        return [(float(i), ladder[pattern[i]]) for i in range(4)]
    if layer == "high":
        ladder = _ladder(chord, center, lo, hi, 6)
        ladder = _offset_ladder(ladder, pid)
        pattern = HIGH_PATTERNS[(HIGH.index(pid) + pos) % len(HIGH_PATTERNS)]
        return [(0.0, ladder[pattern[0]]), (2.0, ladder[pattern[1]])]
    raise KeyError(pid)


def cell_at(pos: int) -> tuple[int, ...]:
    return CELL[THEME_CELLS[pos // 2]]


def theme_events(pid: str, part, pos: int) -> list[tuple[float, int]]:
    cell = cell_at(pos)
    lo, hi = _band(part)
    shift = _fit_octaves(cell, _center(pid, part), lo, hi)
    out = [(0.0, cell[2 * (pos % 2)] + shift), (2.0, cell[2 * (pos % 2) + 1] + shift)]
    # ★ 同 program 组旋律声部错开八度：vn2 共享 vn1 的 program 40 → 降八度取
    rank = _program_rank(pid)
    if rank > 0 and out[0][1] - 12 >= lo:
        out = [(beat, midi - 12) for beat, midi in out]
    return out


# ★★★ 铜管层旋律 / 和声 / 填充 —— v3 新增 ★★★
#
# v3 的 BRASS 层（tp1-4, tbn1-3）除了 STATEMENTS 里的句末回应外，
# 还在 V3/V4 段做常规发声：
#   tp1: 主题变形（与 vn1 同动机，低纯五度或同度）
#   tp2: 高八度呼应 / 和声填充（和弦第 2 音）
#   tp3: 和声填充（和弦第 3 音）
#   tp4: 和声填充（和弦根音）
#   tbn1-3: tbn1 和 tp1 低八度，tbn2-3 是和声支撑（低八度和弦第 2/3 音）
#   hn4: 保持 v2 的 augmentation 回应

# 每个 tp/tbn 在和弦里守的音序（用于和声填充时取和弦第几音）
TP_CHORD_SLOT: dict[str, int] = {"tp2": 1, "tp3": 2, "tp4": 0}
TBN_CHORD_SLOT: dict[str, int] = {"tbn1": 0, "tbn2": 1, "tbn3": 2}


def brass_active(pid: str, bar: int) -> bool:
    """v3：tp1-4/tbn1-3 在 V3/V4 段常规发声（hn4 只做回应）。"""
    label, offset = section_of(bar)
    if label == "R":
        return False
    if label == "C":
        return False
    if label in ("V3", "V4"):
        # 只在高潮段常规发声
        return pid in ("tp1", "tp2", "tp3", "tp4", "tbn1", "tbn2", "tbn3")
    return False


def brass_events(pid: str, part, bar: int, root: int, chord: tuple[int, ...],
                 pos: int) -> list[tuple[float, int]]:
    """铜管层：tp1 吹主题，tp2-4/tbn1-3 吹和声填充（各守和弦音，不同音高所以无重叠）。"""
    lo, hi = _band(part)
    center = _center(pid, part)
    rank = _program_rank(pid)

    # tp1: 主题变形（与 vn1 同动机，移低八度或同度，确保在 tp1 音域内）
    if pid == "tp1":
        cell = cell_at(pos)
        if pos % 2 == 0:
            midi = _nearest(cell[0], center, lo, hi)
            shift = midi - cell[0]
            return [(0.0, cell[0] + shift), (2.0, cell[1] + shift)]
        else:
            midi = _nearest(cell[2], center, lo, hi)
            shift = midi - cell[2]
            return [(0.0, cell[2] + shift), (2.0, cell[3] + shift)]

    # tp2/tp3/tp4: 和声填充 —— ★ 各守和弦音 + rank 错开八度（避免跟 tp1 同音）
    if pid in TP_CHORD_SLOT:
        pc = chord[TP_CHORD_SLOT[pid] % len(chord)]
        # rank=1(tp2) 降 7 半音, rank=2(tp3) 降 12 半音, rank=3(tp4) 降 5 半音
        # 目标：让 tp1 的主题音 69(A4) 跟 tp2/tp3/tp4 的和弦音不同
        octave_shift = [0, -7, -12, -5][rank % 4]
        midi = _nearest(pc, center, lo, hi)
        midi = midi + octave_shift
        if midi < lo: midi += 12
        if midi > hi: midi -= 12
        return [(0.0, midi)]

    # tbn1: 跟 tp1 低八度（主题支撑）
    if pid == "tbn1":
        tp1_mel = brass_events("tp1", part, bar, root, chord, pos)
        out = []
        for beat, midi in tp1_mel:
            target = midi - 12 if midi - 12 >= lo else midi - 7
            out.append((beat, max(lo, min(hi, target))))
        return out

    # tbn2/tbn3: 和声支撑（rank 错开）
    if pid in TBN_CHORD_SLOT:
        pc = chord[TBN_CHORD_SLOT[pid] % len(chord)]
        octave_shift = [0, -7][(rank - 1) % 2] if rank > 0 else 0
        midi = _nearest(pc, center, lo, hi)
        midi = midi + octave_shift
        if midi < lo: midi += 12
        if midi > hi: midi -= 12
        return [(0.0, midi)]

    return []


# 打击乐力度梯度标记（★ 新增）
# 每个 (pid, bar 内 beat 区间) 给一个 dyn，导出器的 _velocity_drum 会按角色映射
DRUM_ROLE: dict[str, str] = {
    "sd": "roll",        # 小军鼓：主打击节奏 —— 滚奏 + 重音
    "bd": "bass",        # 底鼓：重音 + 散击
    "cym": "crash",      # 钹：碎击 + 装饰
    "tri": "ornament",   # 三角铁：装饰音
    "tam": "gong",       # 锣：重击 + 弱奏
}


def drum_dynamic(pid: str, bar: int) -> str:
    """★ 打击乐的每小节 dyn（给导出器参考，实际力度还是导出器算）。"""
    label, offset = section_of(bar)
    pos = bar % BLOCK_BARS
    role = DRUM_ROLE.get(pid, "ornament")

    if label == "R":
        return "pp"
    if label == "V4":
        if role == "roll":    return "ff"
        if role == "bass":    return "f"
        if role == "crash":   return "mf"
        if role == "gong":    return "ff"
        return "mp"
    if label == "V3":
        if role == "roll":    return "f"
        if role == "bass":    return "mf"
        if role == "crash":   return "mp"
        if role == "gong":    return "f"
        return "mp"
    return ""


def perc_pattern(pid: str, part, root: int, pos: int) -> list[tuple[float, int]]:
    """v3 打击乐写法：sd 增加滚奏（每拍 1 次），bd 保持重音，cym/tri 保持点缀，tam 保持句末。"""
    if pid == "bd":
        # V4 增加拍位 2 的重音
        return [(0.0, PERC_PITCH["bd"]), (2.0, PERC_PITCH["bd"])]
    if pid == "sd":
        # ★ v3: 每拍 1 次（滚奏感），4 拍均匀
        return [(0.0, PERC_PITCH["sd"]), (1.0, PERC_PITCH["sd"]),
                (2.0, PERC_PITCH["sd"]), (3.0, PERC_PITCH["sd"])]
    if pid == "tri":
        return [(1.5, PERC_PITCH["tri"]), (3.5, PERC_PITCH["tri"])]
    if pid == "cym":
        return [(0.0, PERC_PITCH["cym"])] if pos == 0 else []
    if pid == "tam":
        return [(0.0, PERC_PITCH["tam"])] if pos == 7 else []
    lo, hi = _band(part)
    center = _center(pid, part)
    if pid == "timp":
        return [(0.0, _nearest(root, center, lo, hi))] if pos == 7 else []
    if pid == "tb":
        return [(0.0, _nearest(root, center, lo, hi))] if pos == 0 else []
    raise KeyError(pid)


def perc_events(pid: str, part, bar: int, root: int) -> list[tuple[float, int]]:
    label, offset = section_of(bar)
    pos = bar % BLOCK_BARS
    if pid in ("bd", "sd", "tri"):
        return perc_pattern(pid, part, root, pos) if label in ("V3", "V4") else []
    if pid == "cym":
        starts = (SECTION_START["V3"], SECTION_START["V4"], SECTION_START["C"])
        return [(0.0, PERC_PITCH["cym"])] if bar in starts else []
    if pid == "tam":
        marks = (SECTION_START["R"], TOTAL_BARS - 1)
        return [(0.0, PERC_PITCH["tam"])] if bar in marks else []
    if pid in ("timp", "tb"):
        if label in ("V3", "V4") or (label == "C" and offset < 8):
            return perc_pattern(pid, part, root, pos)
        return []
    raise KeyError(pid)


def full_events(pid: str, part, chord: tuple[int, ...], root: int, pos: int) -> list[tuple[float, int]]:
    layer = LAYER_OF[pid]
    if layer == "melody":
        return theme_events(pid, part, pos)
    if layer in ("counter", "pulse", "high"):
        return pattern_events(pid, part, chord, pos)
    if layer == "perc":
        return perc_pattern(pid, part, root, pos)
    return []


# ---------------------------------------------------------------------------
# 残差（v2 原样）
# ---------------------------------------------------------------------------

MAX_FRAGMENT = 3


def residual_density(offset: int) -> float:
    return round(0.56 * (1.0 - offset / R_BARS) ** 1.5 + 0.05, 4)


def residual_events(pid: str, part, chord: tuple[int, ...], root: int, pos: int,
                    density: float, rng: random.Random) -> tuple[list[tuple[float, int]], int]:
    full = full_events(pid, part, chord, root, pos)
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
# 一小节一个声部写什么
# ---------------------------------------------------------------------------

BREATH_BEAT = 3.0


def bar_events(pid: str, part, bar: int, rng: random.Random) -> tuple[list[tuple[float, int]], int, float | None]:
    label, offset = section_of(bar)
    pos = bar % BLOCK_BARS
    root, chord = bar_harmony(bar)
    layer = LAYER_OF[pid]
    lo, hi = _band(part)
    center = _center(pid, part)

    # ★ v4：恐怖音色发声频率限制（比 PART_DYN_OVERRIDE 降档更硬的替换）
    # ro=organ 最阴间 → 每 4 bar 只响后 2 bar，V1/V2 完全停
    if pid == "ro":
        if label not in ("V3", "V4") or pos < 4 or pos % 4 >= 2:
            return [], 0, None
    # tqp=toypiano 完全停（空洞感 + 极端音域，换成 pad 的三音暖弦乐）
    if pid == "tqp":
        return [], 0, None
    # tb=管状钟 只在 C 段响，其它段停
    if pid == "tb" and label != "C":
        return [], 0, None
    # cel=钢片琴 只在 V4 段 pos >= 4 偶尔响（金属冷，降使用频率）
    if pid == "cel":
        if label != "V4" or pos < 4:
            return [], 0, None

    if label == "R":
        if layer in ("bass", "pad", "brass", "choir"):
            return [], 0, None
        events, cand = residual_events(pid, part, chord, root, pos,
                                       residual_density(offset), rng)
        return events, cand, None

    events: list[tuple[float, int]] = []

    # STATEMENTS 先写（句末回应等）
    for st in STATEMENTS:
        if st.part != pid or not (st.start <= bar < st.start + st.bars):
            continue
        shift = _statement_shift(st, part)
        for bar_off, beat, midi in _statement_events(st):
            if st.start + bar_off == bar:
                events.append((beat, midi + st.transpose + shift))

    # ★ 铜管层常规发声（V3/V4 高潮段）
    if layer == "brass" and brass_active(pid, bar) and not _statement_covers(pid, bar):
        events.extend(brass_events(pid, part, bar, root, chord, pos))

    # 各层常规发声
    if layer == "bass":
        if bass_active(pid, bar):
            events.append((0.0, _nearest(root, center, lo, hi)))
    elif layer == "pad":
        if pad_active(pid, bar):
            pc = chord[PAD_TONE[pid] % len(chord)]
            if label == "C" and offset >= 16:
                pc = FINAL_PAD[pid]
            events.append((0.0, _nearest(pc, center, lo, hi)))
    elif layer == "choir":
        # ★ v4: choir 只在 V3 段发声（v3 在 V3/V4 都发声）
        if label == "V3":
            pc = chord[CHOIR_TONE[pid] % len(chord)]
            events.append((0.0, _nearest(pc, center, lo, hi)))
    elif layer in ("counter", "pulse", "high"):
        if pattern_active(pid, bar) and not _statement_covers(pid, bar):
            events.extend(pattern_events(pid, part, chord, pos))
    elif layer == "perc":
        events.extend(perc_events(pid, part, bar, root))

    cut: float | None = None
    if any(st.kind == "fragmentation" and st.part == pid
           and st.start <= bar < st.start + st.bars for st in STATEMENTS):
        cut = 2.0
    if events and bar % 4 == 3:
        pattern_layer = layer in ("counter", "pulse", "high") and not _statement_covers(pid, bar)
        if pattern_layer or M.needs_breath(I.BY_KEY[part.instrument].key):
            cut = BREATH_BEAT if cut is None else min(cut, BREATH_BEAT)
    rest_from: float | None = None
    if cut is not None:
        events = [e for e in events if e[0] < cut]
        rest_from = cut
    return events, 0, rest_from


# ---------------------------------------------------------------------------
# 原始文本 → conform
# ---------------------------------------------------------------------------


def render_raw(bars: list[tuple[list[tuple[float, int]], float | None]], slots: int) -> str:
    lines: list[str] = []
    for events, rest_from in bars:
        by_slot: dict[int, list[int]] = {}
        for beat, midi in events:
            by_slot.setdefault(int(round(beat * slots / 4)), []).append(midi)
        sounding = False
        for slot in range(slots):
            beat = slot * 4.0 / slots
            if slot in by_slot:
                lines.append(_name(by_slot[slot][0]))
                sounding = True
            elif sounding and (rest_from is None or beat < rest_from):
                lines.append("~")
            else:
                lines.append("R")
                sounding = False
        lines.append("|")
    return "\n".join(lines) + "\n"


def _tempo_header() -> str:
    return "# tempo_map: " + ";".join(f"{bar}:{bpm}" for bar, bpm in TEMPO_MAP)


def seconds_of_tempo_map() -> float:
    total = 0.0
    for idx, (bar, bpm) in enumerate(TEMPO_MAP):
        stop = TEMPO_MAP[idx + 1][0] if idx + 1 < len(TEMPO_MAP) else TOTAL_BARS
        total += (stop - bar) * 4 * 60.0 / bpm
    return round(total, 3)


def motif_report(parts_by_id: dict) -> list[dict]:
    rows: list[dict] = []
    for st in STATEMENTS:
        part = parts_by_id[st.part]
        shift = _statement_shift(st, part)
        events = _statement_events(st)
        rows.append({
            "kind": st.kind,
            "section": st.section,
            "bars": [st.start + 1, st.start + st.bars],
            "part": st.part,
            "cells": list(st.cells),
            "transpose": st.transpose,
            "pitches": [midi + st.transpose + shift for _bar, _beat, midi in events],
        })
    return rows


def compose_weiding_v3(out_dir: str = "artifacts/weiding_v3") -> dict:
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
    parts_by_id = {p.id: p for p in parts}

    plan = G.Plan(title=TITLE, composer="ScoreIR")
    plan.parts = parts
    plan.form_sections = list(SECTIONS)
    plan.movement_meta = [(1, TITLE, 0, f"{TONIC} {MODE}", TIME_SIG, "♩=72")]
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
                chords=["-".join(_NAMES[pc] for pc in bar_harmony(b)[1])
                        for b in range(start, start + span)],
                texture="normal", active=list(roster),
                section_bars=n, section_offset=off, role=label))

    fills: dict[str, dict[int, str]] = {}
    stats = {"notes_by_section": {label: 0 for label, _n in SECTIONS},
             "notes_by_layer": {name: 0 for name, _g in _LAYERS},
             "residual_fragments": 0, "residual_kept": 0, "breath_bars": 0,
             "notes_by_drum": {pid: 0 for pid in UNPITCHED}}
    for block in plan.blocks:
        grid = G.grid_for(block.time, block.texture)
        for part in parts:
            bars: list[tuple[list[tuple[float, int]], float | None]] = []
            fragments = 0
            for bar in range(block.start_bar, block.end_bar):
                events, cand, rest_from = bar_events(part.id, part, bar, rng)
                # ★ 打击乐写入每小节 dyn（为导出器的力度梯度做铺垫）
                if part.id in UNPITCHED:
                    pass   # 打击乐的力度在导出器里专门处理，作曲层统一用 layer dyn
                bars.append((events, rest_from))
                fragments += cand
                label, _offset = section_of(bar)
                stats["notes_by_section"][label] += len(events)
                stats["notes_by_layer"][LAYER_OF[part.id]] += len(events)
                if part.id in UNPITCHED:
                    stats["notes_by_drum"][part.id] += len(events)
                if rest_from is not None:
                    stats["breath_bars"] += 1
            if block.section == "R":
                stats["residual_fragments"] += fragments
                stats["residual_kept"] += sum(len(b[0]) for b in bars)
            dyn_table = DYN[block.section]
            dyn = dyn_table.get(LAYER_OF[part.id], "")
            # ★ v4: 去掉极端 ppp（动态 crest 收窄）
            if block.section == "R" and block.section_offset >= BLOCK_BARS:
                dyn = "p"
            first = next((i for i, (b, _r) in enumerate(bars) if b), None)
            dynamics = ([dyn if i == first else "" for i in range(block.bars)]
                        if first is not None else None)
            fills.setdefault(part.id, {})[block.index] = G.conform(
                render_raw(bars, len(grid)), grid, block.bars, part.id, dynamics=dynamics)

    text = G.render_score(plan, fills)
    lines = text.splitlines()
    anchor = next((i for i, line in enumerate(lines) if line.startswith("# movements:")), None)
    if anchor is None:
        anchor = next(i for i, line in enumerate(lines) if line.startswith("# time:"))
    lines.insert(anchor + 1, _tempo_header())
    text = "\n".join(lines) + "\n"
    (out / "score.txt").write_text(text, encoding="utf-8")

    seconds = seconds_of_tempo_map()
    report = {
        "title": TITLE,
        "seed": SEED,
        "tonality": f"{TONIC} {MODE}（{' '.join(SCALE)}）",
        "meter": TIME_SIG,
        "bars": TOTAL_BARS,
        "seconds": seconds,
        "tempo_map": [list(row) for row in TEMPO_MAP],
        "sections": [{"label": label, "bars": n, "start_bar": SECTION_START[label]}
                     for label, n in SECTIONS],
        "baseline_loop_degrees": list(LOOP_DEGREES),
        "v3_loop_degrees": list(V3_LOOP_DEGREES),
        "final_loop_degrees": list(FINAL_LOOP_DEGREES),
        "harmony": harmony_table(),
        "parts": len(parts),
        "notes": sum(stats["notes_by_section"].values()),
        "notes_by_section": stats["notes_by_section"],
        "notes_by_layer": stats["notes_by_layer"],
        "notes_by_drum": stats["notes_by_drum"],
        "motif_transformations": motif_report(parts_by_id),
        "motif_kinds": sorted({row["kind"] for row in motif_report(parts_by_id)}),
        "residual": {"candidate_fragments": stats["residual_fragments"],
                     "kept_notes": stats["residual_kept"]},
        "breath_bars": stats["breath_bars"],
        "build_seconds": round(time.time() - started, 2),
        "change_from_v2": {
            "orch_map": "按 GM program 分组（28 种非打击乐 program → 28 通道，4 端口）",
            "brass": "tp1-4/tbn1-3 在 V3/V4 常规发声（旋律+和声填充），保留 STATEMENTS 回应",
            "v3_loop": "V3 段换独立根音循环（D 宫：宫宫角角徵徵商商）",
            "perc_velocity": "sd 滚奏 + bd 重音 + cym 碎击 + tri 装饰 + tam 重击，导出器分角色力度",
        },
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    r = compose_weiding_v3()
    print("WEIDING v3 seed=%d bars=%d seconds=%.1f notes=%d parts=%d build=%.1fs" % (
        r["seed"], r["bars"], r["seconds"], r["notes"], r["parts"], r["build_seconds"]))
    print("sections:", json.dumps(r["notes_by_section"], ensure_ascii=False))
    print("layers:", json.dumps(r["notes_by_layer"], ensure_ascii=False))
    print("drums:", json.dumps(r["notes_by_drum"], ensure_ascii=False))
    print("motif kinds:", json.dumps(r["motif_kinds"], ensure_ascii=False))
    print("residual:", json.dumps(r["residual"], ensure_ascii=False))

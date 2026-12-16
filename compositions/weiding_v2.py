# -*- coding: utf-8 -*-
"""《未定域》v2 —— 先验真、再改进（v1 保持不动，作为对照）。

v1 的立意（零模型基线 + 逐层变奏 + 抽走基线的残差中段 + 不解决的结尾）全部保留；
v2 改的是「能不能被演奏、被定位、被讨论」这三件事：

1. **动机变形矩阵**：问句 Q(A4 E5 D5 E5) / 答句 A(E5 D5 B4 A4) 两个细胞，
   在曲中以 9 种变形出现（原形、倒影、逆行、扩大、缩小、拆分、加花、模仿、声部交接），
   每一处都记在 `report.json` 的 `motif_transformations` 里，段 / 小节 / 声部可定位。
2. **和声骨架**：基线的**根音进行**（商 商 羽 羽 徵 徵 宫 商）每一轮都不变 —— 零模型不变；
   变的是根音上方的和声色彩：V3 引入清角为宫（C-E-G）与 G 的 vii°7（F#-A-C-E），
   V4 引入徵大三和弦（D-F#-A，属方向）与羽开放和音（E-B-D，半终止）。
3. **配器分工**：旋律 1–2 个声部（其余休止）、对位 2–5 个、节奏衬底 2–8 个、
   铜管只在句末做回应（每 8 小节 2 小节），低音核心只有 2 个声部（高潮才加到 5 个）。
   木管 / 铜管 / 人声每 4 小节留 1 拍换气。
4. **结尾**：保留开放（停在羽 E 的四度叠置上），但给出结构支撑 ——
   最后一轮把基线本该有的收束（宫→商）换成宫→羽，低音三轮递减到只剩 1 个声部，
   问句以扩大时值再现，最后 8 小节渐慢到 ♩=58。

工程口径：谱面一律写实音；音域用 `tools/orch_map.py` 的实用音域（比乐器表更严的两处
按真实乐器收紧）；速度用 `# tempo_map:` 头逐点写出，导出器据此写速度元事件。

确定性：全部音高由本文件的常量与公式算出；随机只用在残差段的碎片抽取上，
随机源是 `random.Random(SEED)`，按「块 → 声部 → 小节」的固定次序调用。

运行：python compositions/weiding_v2.py
"""

from __future__ import annotations

import json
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
TITLE = "未定域v2"                 # 与 dist manifest 的套件名一致
TONIC, MODE = "A", "shang"            # A 商 = G 宫五声（G A B D E），主音 A
TIME_SIG = "4/4"
BLOCK_BARS = 8

SECTIONS: tuple[tuple[str, int], ...] = (
    ("Z0", 16),      # 零模型：只有基线（2 低音 + 4 铺底）
    ("V1", 16),      # + 主题层（原形 / 声部交接）
    ("V2", 24),      # + 对位层（倒影 / 逆行 / 模仿）+ 轻节奏衬底
    ("V3", 24),      # + 打击乐 + 铜管回应（扩大）+ 偏音和声
    ("V4", 16),      # + 高区碎屑（缩小 / 拆分 / 加花），全曲最复杂
    ("R", 24),       # 抽走基线：残差与碎片
    ("C", 24),       # 回到基线，三轮递减，不解决
)
TOTAL_BARS = sum(n for _label, n in SECTIONS)        # 144 小节

#: 速度点 (小节 0 起, BPM)。V4 末两小节渐慢进 R，R 回到原速后结尾再渐慢。
TEMPO_MAP: tuple[tuple[int, int], ...] = (
    (0, 72), (32, 76), (56, 80), (80, 84), (94, 80), (95, 76),
    (96, 66), (120, 72), (136, 70), (137, 68), (138, 66), (139, 64),
    (140, 62), (141, 60), (142, 58), (143, 58),
)

# 基线（零模型）8 小节循环的根音级数：0=宫 1=商 2=角 3=徵 4=羽
LOOP_DEGREES: tuple[int, ...] = (1, 1, 4, 4, 3, 3, 0, 1)
# 最后一轮（结尾第 3 轮）把「宫→商」的收束换成「宫→羽」：徵 徵 宫 宫 角 角 宫 羽
FINAL_LOOP_DEGREES: tuple[int, ...] = (3, 3, 0, 0, 2, 2, 0, 4)

SECTION_START: dict[str, int] = {}
_cursor = 0
for _label, _n in SECTIONS:
    SECTION_START[_label] = _cursor
    _cursor += _n

R_BARS = dict(SECTIONS)["R"]

# ---------------------------------------------------------------------------
# 编制分层：60 个声部各归一层（与 work_plan.FORCES 的 60 个 part 一一对应）
# ---------------------------------------------------------------------------

BASS_CORE = ("cb", "vc")                       # 零模型的根音，每一轮都响
BASS_EXTRA = ("tba", "cfg", "fg4")             # 只在 V3 / V4 加入
BASS = BASS_CORE + BASS_EXTRA
PAD = ("hn1", "hn2", "hn3", "va", "bcl", "fg1", "fg2")
MELODY = ("fl1", "ob1", "cl1", "vn1", "sop")
CHOIR = ("alt", "ten", "bs")                    # 合唱铺底：只在高潮段（V3 / V4）出现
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

# 段 → 层 → 力度（块首标一次）
DYN: dict[str, dict[str, str]] = {
    "Z0": {"bass": "p", "pad": "p"},
    "V1": {"bass": "p", "pad": "p", "melody": "mp"},
    "V2": {"bass": "mp", "pad": "mp", "melody": "mf", "counter": "mp", "pulse": "p"},
    "V3": {"bass": "mf", "pad": "mf", "melody": "f", "counter": "mf", "pulse": "mp",
           "brass": "f", "perc": "mp", "choir": "mf"},
    "V4": {"bass": "f", "pad": "f", "melody": "ff", "counter": "f", "pulse": "mf",
           "brass": "ff", "perc": "f", "high": "mf", "choir": "f"},
    "R": {"melody": "pp", "counter": "pp", "pulse": "pp", "perc": "pp", "high": "pp"},
    "C": {"bass": "p", "pad": "p", "melody": "p"},
}

# ---------------------------------------------------------------------------
# 音高工具
# ---------------------------------------------------------------------------

_NAMES = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

SCALE = W.scale_of(TONIC, MODE)                                   # ['G', 'A', 'B', 'D', 'E']
SCALE_PC: tuple[int, ...] = tuple(I.name_to_midi(f"{n}4") % 12 for n in SCALE)


def _name(midi: int) -> str:
    """MIDI → 谱面音名（ASCII 升降号；`instruments.midi_name` 用 Unicode，不能进谱面）。"""
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def chord_pcs(deg: int) -> tuple[int, ...]:
    """五声音级 → 和弦音（按音级叠置，全部在调内）。"""
    return (SCALE_PC[deg % 5], SCALE_PC[(deg + 2) % 5], SCALE_PC[(deg + 4) % 5])


# 偏音和声：只在关键段落盖在基线根音之上
CHORD_C = (0, 4, 7)              # C-E-G：清角为宫（♭III）
CHORD_FS_DIM7 = (6, 9, 0, 4)     # F#-A-C-E：G 的 vii°7
CHORD_D_MAJ = (2, 6, 9)          # D-F#-A：徵大三和弦，属方向
CHORD_E_OPEN = (4, 11, 2)        # E-B-D：羽开放和音，属方向半终止
FINAL_CHORD = (4, 9, 11, 2)      # E-A-B-D：四度叠置，不解决
SUSPEND_PC = 9                   # 结尾的挂留四度（A 叠在低音 E 上）

HARMONY: dict[str, dict[int, tuple[int, ...]]] = {
    "V3": {2: CHORD_C, 6: CHORD_FS_DIM7},
    "V4": {1: CHORD_C, 3: CHORD_FS_DIM7, 5: CHORD_D_MAJ, 7: CHORD_E_OPEN},
}

PAD_TONE = {"hn1": 0, "hn2": 1, "hn3": 2, "va": 1, "bcl": 0, "fg1": 2, "fg2": 1}
CHOIR_TONE = {"alt": 0, "ten": 1, "bs": 2}       # 合唱铺底各守一个和弦音
FINAL_PAD = {"hn1": 9, "hn2": 11, "va": 2}       # 最后两小节：A / B / D 叠在低音 E 上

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

PERC_PITCH = {"bd": 53, "sd": 60, "tri": 76, "cym": 69, "tam": 62}   # 无音高：谱表位置


def _band(part) -> tuple[int, int]:
    return M.practical_range(I.BY_KEY[part.instrument].key)


def _center(pid: str, part) -> float:
    lo, hi = _band(part)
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


def _fit_octaves(ref: tuple[int, ...], center: float, lo: int, hi: int) -> int:
    """把一条参考旋律整体移八度，移进带内且平均音高离 center 最近。

    整条移而不是逐音就近取八度：逐音取八度会把「下行」折成「上行」。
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
        raise ValueError(f"音域 {lo}–{hi} 放不下这条旋律 {ref}")
    return best


def _ladder(chord: tuple[int, ...], center: float, lo: int, hi: int, n: int) -> list[int]:
    """带内「和弦音 ∪ 五声音」的 n 个连续音，起点优先落在和弦根音上。"""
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


# ---------------------------------------------------------------------------
# 动机：问句与答句（半音符，4 个音一细胞，2 小节）
# ---------------------------------------------------------------------------

Q_CELL = (69, 76, 74, 76)      # A4 E5 D5 E5 —— 问：停在羽（E），开放
A_CELL = (76, 74, 71, 69)      # E5 D5 B4 A4 —— 答：落回商（A），收束
CELL = {"Q": Q_CELL, "A": A_CELL}
THEME_CELLS = ("Q", "Q", "A", "A")          # 8 小节主题：问 问 答 答


def _inversion(cell: tuple[int, ...]) -> tuple[int, ...]:
    """倒影：以首音为轴，音程取反。答句倒影带出 F#（变宫）。"""
    pivot = cell[0]
    return tuple(pivot - (m - pivot) for m in cell)


def _upper_neighbor(midi: int) -> int:
    for step in range(1, 13):
        if (midi + step) % 12 in SCALE_PC:
            return midi + step
    raise ValueError(f"五声音阶里找不到 {midi} 的上方邻音")


def _ornament(cell: tuple[int, ...]) -> tuple[int, ...]:
    """加花：每个音后面跟一个上方邻音（时值减半）。"""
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
    """一处可定位的动机陈述。"""

    kind: str                      # 变形种类
    section: str
    start: int                     # 起始小节（0 起）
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
    """→ [(小节偏移, 拍, 音高)]，音高尚未移八度。"""
    out: list[tuple[int, float, int]] = []
    for ci, name in enumerate(st.cells):
        cell = _transform(st.kind, CELL[name])
        if st.kind == "augmentation":                       # 全音符：4 小节
            for j, midi in enumerate(cell):
                out.append((4 * ci + j, 0.0, midi))
        elif st.kind == "diminution":                       # 四分音符：1 小节
            for j, midi in enumerate(cell):
                out.append((ci, float(j), midi))
        elif st.kind == "ornament":                         # 四分音符：2 小节
            for j, midi in enumerate(cell):
                out.append((2 * ci + j // 4, float(j % 4), midi))
        elif st.kind == "fragmentation":                    # 头两音 + 尾两音，中间留白
            for j, midi in enumerate(cell):
                out.append((2 * ci + (0 if j < 2 else 1), float(j % 2), midi))
        else:                                               # 半音符：2 小节
            for j, midi in enumerate(cell):
                out.append((2 * ci + j // 2, 2.0 * (j % 2), midi))
    return out


STATEMENTS: tuple[Statement, ...] = (
    # —— V1：主题进入 ——
    Statement("original", "V1", 16, "vn1", THEME_CELLS),
    Statement("handoff", "V1", 24, "ob1", ("Q",)),      # 声部交接：问 → 问 → 答 → 答
    Statement("handoff", "V1", 26, "cl1", ("Q",)),
    Statement("handoff", "V1", 28, "fl1", ("A",)),
    Statement("handoff", "V1", 30, "vn1", ("A",)),
    # —— V2：对位层 ——
    Statement("original", "V2", 32, "vn1", THEME_CELLS),
    Statement("inversion", "V2", 32, "cl2", THEME_CELLS),    # 倒影对位
    Statement("original", "V2", 40, "fl1", THEME_CELLS),
    Statement("retrograde", "V2", 40, "vn2", THEME_CELLS),   # 逆行对位
    Statement("imitation", "V2", 48, "vn1", ("Q",)),         # 模仿：cl1 两小节后低五度应答
    Statement("imitation", "V2", 50, "cl1", ("Q",), -7),
    Statement("imitation", "V2", 52, "vn1", ("A",)),
    Statement("imitation", "V2", 54, "cl1", ("A",), -7),
    # —— V3：铜管回应 + 偏音和声 ——
    Statement("original", "V3", 56, "ob1", THEME_CELLS),
    Statement("augmentation", "V3", 60, "hn4", ("Q",)),      # 扩大：句末回应
    Statement("augmentation", "V3", 60, "tp1", ("Q",)),
    Statement("handoff", "V3", 64, "vn1", ("Q", "Q")),       # 交接：vn1 问 → sop 答
    Statement("handoff", "V3", 68, "sop", ("A", "A")),
    Statement("inversion", "V3", 64, "cl3", THEME_CELLS),
    Statement("original", "V3", 72, "cl1", THEME_CELLS),
    Statement("augmentation", "V3", 76, "tbn1", ("A",)),
    Statement("augmentation", "V3", 76, "tp2", ("A",)),
    # —— V4：全开 ——
    Statement("ornament", "V4", 80, "vn1", THEME_CELLS),     # 加花变奏
    Statement("diminution", "V4", 80, "pic1", ("Q",)),      # 缩小：高区
    Statement("diminution", "V4", 82, "glock", ("Q",)),
    Statement("retrograde", "V4", 86, "tp3", ("A",)),        # 铜管回应：逆行
    Statement("retrograde", "V4", 86, "tbn2", ("A",)),
    Statement("fragmentation", "V4", 88, "fl1", ("Q",)),     # 拆分：头尾分开
    Statement("fragmentation", "V4", 90, "sop", ("Q",)),
    Statement("diminution", "V4", 92, "xylo", ("A",)),
    Statement("fragmentation", "V4", 94, "tp4", ("Q",)),
    Statement("fragmentation", "V4", 94, "tbn3", ("Q",)),
    # —— C：回到基线，三轮递减 ——
    Statement("original", "C", 120, "vn1", THEME_CELLS),
    Statement("inversion", "C", 128, "cl1", THEME_CELLS),    # 倒影再现（带出 F#）
    Statement("augmentation", "C", 136, "vn1", ("Q",)),      # 问句扩大：不再给答案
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
# 曲式与和声
# ---------------------------------------------------------------------------


def section_of(bar: int) -> tuple[str, int]:
    for label, n in SECTIONS:
        start = SECTION_START[label]
        if start <= bar < start + n:
            return label, bar - start
    raise ValueError(bar)


def bar_harmony(bar: int) -> tuple[int, tuple[int, ...]]:
    """这一小节的 (低音根音, 和弦音)。根音在每一轮都相同（零模型），和弦音可换。"""
    label, offset = section_of(bar)
    pos = bar % BLOCK_BARS
    if label == "C" and offset >= 16:                 # 最后一轮：换掉收束
        deg = FINAL_LOOP_DEGREES[pos]
        return SCALE_PC[deg], (FINAL_CHORD if pos == 7 else chord_pcs(deg))
    deg = LOOP_DEGREES[pos]
    return SCALE_PC[deg], HARMONY.get(label, {}).get(pos, chord_pcs(deg))


def harmony_table() -> list[dict]:
    """和声骨架表（写进 report.json，文档与测试都读它）。"""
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
    """节奏衬底 / 对位 / 高区：按和弦阶梯取音。"""
    lo, hi = _band(part)
    center = _center(pid, part)
    layer = LAYER_OF[pid]
    if layer == "counter":
        ladder = _ladder(chord, center, lo, hi, 6)
        pattern = COUNTER_PATTERNS[COUNTER.index(pid) % len(COUNTER_PATTERNS)]
        return [(i * 0.5, ladder[pattern[i]]) for i in range(8)]
    if layer == "pulse":
        ladder = _ladder(chord, center, lo, hi, 4)
        pattern = PULSE_PATTERNS[(PULSE.index(pid) + pos) % len(PULSE_PATTERNS)]
        return [(float(i), ladder[pattern[i]]) for i in range(4)]
    if layer == "high":
        ladder = _ladder(chord, center, lo, hi, 6)
        pattern = HIGH_PATTERNS[(HIGH.index(pid) + pos) % len(HIGH_PATTERNS)]
        return [(0.0, ladder[pattern[0]]), (2.0, ladder[pattern[1]])]
    raise KeyError(pid)


def cell_at(pos: int) -> tuple[int, ...]:
    """8 小节主题在第 pos 小节的细胞：问 问 答 答。"""
    return CELL[THEME_CELLS[pos // 2]]


def theme_events(pid: str, part, pos: int) -> list[tuple[float, int]]:
    cell = cell_at(pos)
    lo, hi = _band(part)
    shift = _fit_octaves(cell, _center(pid, part), lo, hi)
    return [(0.0, cell[2 * (pos % 2)] + shift), (2.0, cell[2 * (pos % 2) + 1] + shift)]


def perc_pattern(pid: str, part, root: int, pos: int) -> list[tuple[float, int]]:
    """V4 状态下第 pos 小节的打击乐写法（残差段也用它当候选材料）。"""
    if pid == "bd":
        return [(0.0, PERC_PITCH["bd"]), (2.0, PERC_PITCH["bd"])]
    if pid == "sd":
        return [(1.0, PERC_PITCH["sd"]), (3.0, PERC_PITCH["sd"])]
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
    """变奏层「全开」时这一小节会写什么 —— 残差段从这里取料。"""
    layer = LAYER_OF[pid]
    if layer == "melody":
        return theme_events(pid, part, pos)
    if layer in ("counter", "pulse", "high"):
        return pattern_events(pid, part, chord, pos)
    if layer == "perc":
        return perc_pattern(pid, part, root, pos)
    return []


# ---------------------------------------------------------------------------
# 残差：变奏减去基线，再抽成碎片
# ---------------------------------------------------------------------------

MAX_FRAGMENT = 3


def residual_density(offset: int) -> float:
    """残差段的保留概率：0.61 起步，逐小节衰减到 0.05 左右。"""
    return round(0.56 * (1.0 - offset / R_BARS) ** 1.5 + 0.05, 4)


def residual_events(pid: str, part, chord: tuple[int, ...], root: int, pos: int,
                    density: float, rng: random.Random) -> tuple[list[tuple[float, int]], int]:
    """返回 (保留的事件, 候选碎片数)。

    残差 = 变奏层在同一小节位置的音里，**不**属于基线和弦的音。相邻（间隔 ≤ 1 拍）
    的残差音归成一片，每片按 density 抽留，最多留 MAX_FRAGMENT 个音。
    """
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

BREATH_BEAT = 3.0          # 换气小节的休止起点（留 1 拍）


def bar_events(pid: str, part, bar: int, rng: random.Random) -> tuple[list[tuple[float, int]], int, float | None]:
    """返回 (事件 [(拍, MIDI)], 候选碎片数, 换气休止起点)。"""
    label, offset = section_of(bar)
    pos = bar % BLOCK_BARS
    root, chord = bar_harmony(bar)
    layer = LAYER_OF[pid]
    lo, hi = _band(part)
    center = _center(pid, part)

    if label == "R":
        if layer in ("bass", "pad", "brass", "choir"):
            return [], 0, None
        events, cand = residual_events(pid, part, chord, root, pos,
                                       residual_density(offset), rng)
        return events, cand, None

    events: list[tuple[float, int]] = []
    for st in STATEMENTS:
        if st.part != pid or not (st.start <= bar < st.start + st.bars):
            continue
        shift = _statement_shift(st, part)
        for bar_off, beat, midi in _statement_events(st):
            if st.start + bar_off == bar:
                events.append((beat, midi + st.transpose + shift))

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
        if label in ("V3", "V4"):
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
        cut = 2.0                       # 拆分：头两音之后留白，尾两音另起一小节
    if events and bar % 4 == 3:
        # 木管 / 铜管 / 人声必须换气；节奏层（对位 / 脉冲 / 高区）同样每 4 小节留一拍，
        # 免得出现 v1 那种「一个声部连续几十小节八分音符」的机械铺底。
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
    """每格一行：有事件写音名，接着响的写 `~`，休止写 `R`。"""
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
            "bars": [st.start + 1, st.start + st.bars],       # 1 起，闭区间
            "part": st.part,
            "cells": list(st.cells),
            "transpose": st.transpose,
            "pitches": [midi + st.transpose + shift for _bar, _beat, midi in events],
        })
    return rows


def compose_weiding_v2(out_dir: str = "artifacts/weiding_v2") -> dict:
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
             "residual_fragments": 0, "residual_kept": 0, "breath_bars": 0}
    for block in plan.blocks:
        grid = G.grid_for(block.time, block.texture)
        for part in parts:
            bars: list[tuple[list[tuple[float, int]], float | None]] = []
            fragments = 0
            for bar in range(block.start_bar, block.end_bar):
                events, cand, rest_from = bar_events(part.id, part, bar, rng)
                bars.append((events, rest_from))
                fragments += cand
                label, _offset = section_of(bar)
                stats["notes_by_section"][label] += len(events)
                stats["notes_by_layer"][LAYER_OF[part.id]] += len(events)
                if rest_from is not None:
                    stats["breath_bars"] += 1
            if block.section == "R":
                stats["residual_fragments"] += fragments
                stats["residual_kept"] += sum(len(b[0]) for b in bars)
            dyn_table = DYN[block.section]
            dyn = dyn_table.get(LAYER_OF[part.id], "")
            if block.section == "R" and block.section_offset >= BLOCK_BARS:
                dyn = "ppp"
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
        "final_loop_degrees": list(FINAL_LOOP_DEGREES),
        "harmony": harmony_table(),
        "parts": len(parts),
        "notes": sum(stats["notes_by_section"].values()),
        "notes_by_section": stats["notes_by_section"],
        "notes_by_layer": stats["notes_by_layer"],
        "motif_transformations": motif_report(parts_by_id),
        "motif_kinds": sorted({row["kind"] for row in motif_report(parts_by_id)}),
        "residual": {"candidate_fragments": stats["residual_fragments"],
                     "kept_notes": stats["residual_kept"]},
        "breath_bars": stats["breath_bars"],
        "build_seconds": round(time.time() - started, 2),
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    r = compose_weiding_v2()
    print("WEIDING v2 seed=%d bars=%d seconds=%.1f notes=%d parts=%d build=%.1fs" % (
        r["seed"], r["bars"], r["seconds"], r["notes"], r["parts"], r["build_seconds"]))
    print("sections:", json.dumps(r["notes_by_section"], ensure_ascii=False))
    print("layers:", json.dumps(r["notes_by_layer"], ensure_ascii=False))
    print("motif kinds:", json.dumps(r["motif_kinds"], ensure_ascii=False))
    print("residual:", json.dumps(r["residual"], ensure_ascii=False))

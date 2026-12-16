# -*- coding: utf-8 -*-
"""管弦乐 MIDI 导出与体检共用的**唯一事实源**：GM program、鼓映射、实用音域、端口/通道、CC 档案。

为什么单独一个模块
------------------
v1《未定域》的 `weiding.mid` 暴露的问题都来自同一类病因 —— 同一件事在两处各写一套：

* 导出器按**声部名前缀**猜 program（`tb` 命中 trombone），而编制表里 `tb` 是管钟；
* 通道按 **program** 分配，于是 28 个声部挤在 Channel 1，同通道同音高重叠 1994 处；
* 打击乐与有音高乐器混在普通通道里，既没有 Channel 10，也没有鼓映射。

所以这里把「一个声部该用什么音色、落在哪个端口哪个通道、音符该在什么音域里、
表情控制器给多少」全部写成一张表，导出器（`midi_orchestra.py`）与体检
（`midi_orch_qa.py`）都只读它，不各自推断 —— 产物与判据用同一份事实，
「体检不过」才真的等于「导出错了」。

音域口径
--------
实用音域默认取 `scoreir.instruments` 的**舒适区**（那张表是既有 14 套的唯一事实源，
不改它）。只有两处按真实乐器收紧，写在 `PRACTICAL_OVERRIDE`：

* 短笛：表里 `low=74` 是**记谱**下限 D5；实音下限是 D6（86）。
* 钟琴：表里 `high=127`（G8）高于标准钟琴的实音上限 C8（108）。

谱面一律写实音，导出的 MIDI 也是实音，所以这两处直接按实音 MIDI 判。

端口口径
--------
SMF 的端口元事件（0xFF 0x21）把 60 个声部摊到 4 个端口，每端口 16 个通道：
每个**有音高**声部独占一个 (端口, 通道)，5 件无音高打击乐共用端口 1 的
Channel 10（0-based 9）。不支持多端口的播放器会忽略端口元事件，把 4 个端口
叠进同一组 16 通道 —— 那时用同目录的 `*.stems/portN.mid` 分端口文件。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir import instruments as I  # noqa: E402

PPQ = 480

# ---------------------------------------------------------------------------
# GM program（0-based），按**乐器 key**，不按声部名
# ---------------------------------------------------------------------------

GM_PROGRAM: dict[str, int] = {
    # 木管
    "piccolo": 72, "flute": 73, "oboe": 68, "english-horn": 69,
    "eb-clarinet": 71, "clarinet": 71, "bass-clarinet": 71,
    "bassoon": 70, "contrabassoon": 70,
    # 铜管
    "horn": 60, "trumpet": 56, "trombone": 57, "bass-trombone": 57,
    "cimbasso": 58, "ophicleide": 58, "tuba": 58,
    # 有音高打击乐
    "timpani": 47, "glockenspiel": 9, "xylophone": 13, "tubular-bells": 14,
    "vibraphone": 11, "marimba": 12, "crotales": 9,
    # 键盘与竖琴
    "harp": 46, "celesta": 8, "electric-piano": 4, "electric-guitar": 27,
    "electric-bass": 33, "reed-organ": 20, "toy-piano": 10,
    "piano": 0, "organ": 19, "harpsichord": 6,
    # 人声（GM 没有合唱音色，用 Choir Aahs 52）
    "soprano": 52, "alto": 52, "tenor": 52, "bass-voice": 52,
    # 弦乐
    "violin": 40, "viola": 41, "cello": 42, "contrabass": 43,
}

# ---------------------------------------------------------------------------
# 无音高打击乐 → GM 鼓音高（Channel 10）
# ---------------------------------------------------------------------------

DRUM_NOTE: dict[str, int] = {
    "bass-drum": 36,      # Bass Drum 1
    "snare": 38,          # Acoustic Snare
    "cymbals": 49,        # Crash Cymbal 1
    "triangle": 81,       # Open Triangle
    "tam-tam": 52,        # Chinese Cymbal（GM 里最接近大锣的音色）
    "tambourine": 54,     # Tambourine
    "castanets": 85,      # Castanets
    "percussion": 38,
}

# ---------------------------------------------------------------------------
# 实用音域（实音 MIDI）：默认取乐器表舒适区，两处按真实乐器收紧
# ---------------------------------------------------------------------------

PRACTICAL_OVERRIDE: dict[str, tuple[int, int]] = {
    "piccolo": (86, 108),        # 实音 D6–C8（记谱 D5–C7）
    "glockenspiel": (91, 108),   # 实音 G6–C8（标准钟琴上限 C8）
}


def practical_range(key: str) -> tuple[int, int]:
    """乐器 key → 实用音域 (low, high)，单位是实音 MIDI。

    收紧后的区间必须落在乐器表舒适区内，否则本模块自相矛盾 —— 这里直接断言，
    不靠人眼核对。
    """
    inst = I.BY_KEY.get(key) or I.get(key)
    if inst is None:
        raise KeyError(f"未知乐器：{key}")
    lo, hi = PRACTICAL_OVERRIDE.get(inst.key, (inst.low, inst.high))
    if not (inst.low <= lo <= hi <= inst.high):
        raise AssertionError(f"{inst.key} 的实用音域 {lo}–{hi} 不在舒适区 "
                             f"{inst.low}–{inst.high} 内")
    return lo, hi


# ---------------------------------------------------------------------------
# 端口 / 通道：60 声部 → 4 端口
# ---------------------------------------------------------------------------

PORT_PLAN: tuple[tuple[int, str, tuple[str, ...]], ...] = (
    (1, "弦乐 + 木管 I", (
        "vn1", "vn2", "va", "vc", "cb",
        "pic1", "fl1", "fl2", "fl3", "fl4", "ob1", "ob2", "ob3", "ob4", "eh")),
    (2, "木管 II + 圆号", (
        "cl1", "cl2", "cl3", "cl4", "ebcl", "bcl", "fg1", "fg2", "fg3", "fg4", "cfg",
        "hn1", "hn2", "hn3", "hn4")),
    (3, "铜管 II + 有音高打击乐与竖琴", (
        "tp1", "tp2", "tp3", "tp4", "tbn1", "tbn2", "tbn3", "tba",
        "timp", "glock", "xylo", "tb", "vib", "mar", "hp")),
    (4, "键盘 / 电子 + 人声", (
        "cel", "ep", "eg", "eb", "ro", "tqp",
        "sop", "alt", "ten", "bs")),
)

DRUM_PARTS: tuple[str, ...] = ("sd", "bd", "cym", "tri", "tam")
DRUM_PORT = 1
DRUM_CHANNEL = 9                     # 0-based；MIDI 文档里写作 Channel 10

#: 端口内可用的旋律通道（0-based，跳过 9）
MELODIC_CHANNELS: tuple[int, ...] = tuple(c for c in range(16) if c != DRUM_CHANNEL)


def _build_assignment() -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    for port, _label, parts in PORT_PLAN:
        free = list(MELODIC_CHANNELS)
        for pid in parts:
            if not free:
                raise AssertionError(f"端口 {port} 只有 {len(MELODIC_CHANNELS)} 个旋律通道，"
                                     f"装不下 {len(parts)} 个声部")
            out[pid] = (port, free.pop(0))
    for pid in DRUM_PARTS:
        out[pid] = (DRUM_PORT, DRUM_CHANNEL)
    return out


ASSIGNMENT: dict[str, tuple[int, int]] = _build_assignment()


def assign(part_id: str, instrument_key: str = "") -> tuple[int, int]:
    """声部 id → (端口号 1 起, 通道 0 起)。认不出的声部直接报错，不静默塞进钢琴。"""
    if part_id in ASSIGNMENT:
        return ASSIGNMENT[part_id]
    raise KeyError(f"声部 {part_id!r}（乐器 {instrument_key!r}）不在端口映射表里")


def port_label(port: int) -> str:
    for number, label, _parts in PORT_PLAN:
        if number == port:
            return label
    return f"端口 {port}"


# ---------------------------------------------------------------------------
# 力度与表情档案
# ---------------------------------------------------------------------------

#: dyn → 力度基准（v1 只有 8 个固定值；v2 在基准上叠加重音 / 乐句拱 / 轮廓 / 抖动）
DYN_BASE: dict[str, int] = {
    "ppp": 26, "pp": 38, "p": 50, "mp": 62, "mf": 76,
    "f": 90, "ff": 104, "fff": 116, "sfz": 108,
}

#: 家族 → 声部平衡偏移（让旋律族略靠前、键盘略退后）
BALANCE: dict[str, int] = {
    "strings": 0, "woodwind": 0, "brass": 2,
    "percussion": 4, "keyboard": -4, "voice": 2,
}

#: 家族 → 表情档案：CC11 基准与拱幅、CC1 颤音深度
EXPRESSION: dict[str, dict[str, int]] = {
    "strings": {"cc11_base": 88, "cc11_amp": 22, "cc1_depth": 56},
    "woodwind": {"cc11_base": 86, "cc11_amp": 20, "cc1_depth": 44},
    "brass": {"cc11_base": 84, "cc11_amp": 24, "cc1_depth": 20},
    "voice": {"cc11_base": 86, "cc11_amp": 20, "cc1_depth": 48},
    "keyboard": {"cc11_base": 90, "cc11_amp": 14, "cc1_depth": 24},
    "percussion": {"cc11_base": 92, "cc11_amp": 10, "cc1_depth": 0},
}

#: 家族 → CC7 音量初值
CC7_VOLUME: dict[str, int] = {
    "strings": 104, "woodwind": 100, "brass": 106,
    "percussion": 110, "keyboard": 92, "voice": 104,
}

#: 声部 → 声像（0–127，64 居中）：按常见交响座位排
PAN: dict[str, int] = {
    "vn1": 38, "vn2": 46, "va": 58, "vc": 76, "cb": 88,
    "pic1": 52, "fl1": 54, "fl2": 56, "fl3": 58, "fl4": 60,
    "ob1": 62, "ob2": 64, "ob3": 66, "ob4": 68, "eh": 70,
    "cl1": 44, "cl2": 48, "cl3": 50, "cl4": 52, "ebcl": 46, "bcl": 40,
    "fg1": 72, "fg2": 74, "fg3": 76, "fg4": 78, "cfg": 80,
    "hn1": 34, "hn2": 36, "hn3": 38, "hn4": 40,
    "tp1": 50, "tp2": 52, "tp3": 54, "tp4": 56,
    "tbn1": 82, "tbn2": 84, "tbn3": 86, "tba": 88,
    "timp": 64, "sd": 70, "bd": 74, "cym": 78, "tri": 82, "tam": 86,
    "glock": 90, "xylo": 92, "tb": 94, "vib": 96, "mar": 98, "hp": 30,
    "cel": 100, "ep": 102, "eg": 104, "eb": 106, "ro": 108, "tqp": 110,
    "sop": 60, "alt": 62, "ten": 66, "bs": 68,
}

#: 需要换气的家族（木管 / 铜管 / 人声）；弦乐靠换弓、打击乐与键盘不适用
BREATH_FAMILIES: tuple[str, ...] = ("woodwind", "brass", "voice")


def instrument_of(part_id: str, header: str = "") -> I.Instrument:
    """声部 → 乐器。显式 `# instrument:` 优先，其次按 id 前缀，再退回编制表；认不出报错。"""
    inst = I.resolve(part_id, header)
    if inst is None:
        key = _forces().get(part_id)
        if key:
            inst = I.BY_KEY.get(key)
    if inst is None:
        raise KeyError(f"认不出声部 {part_id!r} 的乐器（instrument={header!r}）")
    return inst


def _forces() -> dict[str, str]:
    """编制表（`scoreir.work_plan.FORCES`）的声部 → 乐器映射。

    延迟导入：`work_plan` 会连带拉起生成与审计模块，而本模块只想查一张表。
    """
    from scoreir import work_plan
    return {pid: key for pid, key, _role in work_plan.FORCES}


def gm_program(key: str) -> int:
    if key not in GM_PROGRAM:
        raise KeyError(f"乐器 {key!r} 没有 GM program 映射")
    return GM_PROGRAM[key]


def program_for(key: str) -> int:
    """导出用：有无音高乐器在 Channel 10 上统一用 0 号鼓组（Standard Kit）。"""
    if drum_note(key) is not None:
        return 0
    return gm_program(key)


def drum_note(key: str) -> int | None:
    """无音高乐器 → GM 鼓音高；有音高乐器返回 None。"""
    inst = I.BY_KEY.get(key) or I.get(key)
    if inst is None or not inst.unpitched:
        return None
    if key not in DRUM_NOTE:
        raise KeyError(f"无音高乐器 {key!r} 没有鼓映射")
    return DRUM_NOTE[key]


def pan_of(part_id: str, family: str) -> int:
    return PAN.get(part_id, 64 if family in ("strings", "voice") else 70)


def needs_breath(key: str) -> bool:
    inst = I.BY_KEY.get(key) or I.get(key)
    return bool(inst and inst.family in BREATH_FAMILIES)


def describe() -> str:
    """人类可读的映射表（文档与 CLI 用）。"""
    lines = ["端口 / 通道映射（唯一事实源：tools/orch_map.py）", ""]
    for port, label, parts in PORT_PLAN:
        lines.append(f"【端口 {port}】{label}")
        for pid in parts:
            number, channel = ASSIGNMENT[pid]
            inst = instrument_of(pid)
            lo, hi = practical_range(inst.key)
            lines.append(f"  {pid:6s} {inst.name:12s} Ch{channel + 1:<2d} "
                         f"program {gm_program(inst.key):3d}  实用音域 {lo}–{hi}")
        lines.append("")
    lines.append(f"【端口 {DRUM_PORT}】Channel 10 打击乐（GM 鼓映射）")
    for pid in DRUM_PARTS:
        inst = instrument_of(pid)
        lines.append(f"  {pid:6s} {inst.name:12s} note {drum_note(inst.key)}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(describe())

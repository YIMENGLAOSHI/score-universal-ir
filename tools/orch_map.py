# -*- coding: utf-8 -*-
"""管弦乐 MIDI 导出与体检共用的**唯一事实源**：GM program、鼓映射、实用音域、端口/通道、CC 档案。

为什么单独一个模块
------------------
v1《未定域》的 `weiding.mid` 暴露的问题都来自同一类病因 —— 同一件事在两处各写一套：

* 导出器按**声部名前缀**猜 program（`tb` 命中 trombone），而编制表里 `tb` 是管钟；
* 通道按 **program** 分配，于是 28 个声部挤在 Channel 1，同通道同音高重叠 1994 处；
* 打击乐与有音高乐器混在普通通道里，既没有 Channel 10，也没有鼓映射。

v2 改了"每个声部独占 (port, channel)"，解决了端口冲突，但副作用是：
* 端口规划被声部数绑死（v2 的 PORT_PLAN 是按声部列，每个端口 15 个旋律通道）；
* 不支持多端口的播放器把 4 端口叠进 16 通道时，还是会 program 冲突。

v3 进一步改成**按 GM program 分组**：同音色的多声部共享一个 (port, channel)，
28 种非打击乐音色各占一个通道 + 1 个 Ch10 打击乐通道 = 29 通道分布在 4 端口。
好处：
* 端口规划只跟音色种类有关，不跟声部数绑死；
* 不支持多端口的播放器看到的是 29 个 program change（每个端口不超过 16），
  不会出现 program 冲突；
* 导出器仍为每个声部写独立 track（带 program change + CC + 独立 note 起止），
  所以同 program 多声部的同音高重叠概率 = 作曲时的刻意安排（v3 的铜管旋律 / 和声是分声部的，
  同音高同时奏不会频繁出现）。

端口口径
--------
SMF 的端口元事件（0xFF 0x21）把 60 声部按 program 组摊到 4 端口。

* 端口 1：弦乐组 + 打击乐（Ch10） + 有音高打击乐 + 竖琴
* 端口 2：木管组
* 端口 3：铜管组
* 端口 4：键盘 / 电子 / 人声

每端口最多 16 通道，v3 实际用：port1=12（Ch9 打击乐），port2=6，port3=4，port4=8。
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
    # ★ v4 Open Mix：恐怖联想音色收窄极端音域（作曲层内部用，不影响 v3 已导出产物）
    "celesta": (72, 96),         # 钢片琴 72-108 → 上限 96，避免金属冷极端
    "toy-piano": (72, 96),       # 玩具钢琴 72-108 → 上限 96
    "tubular-bells": (48, 76),   # 管钟 48-84 → 上限 76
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
# 端口 / 通道：按 GM program 分组
# ---------------------------------------------------------------------------

#: 按 program 分组的声部 id 列表（同一组共享一个 (port, channel)）。
#: key = port（1 起）, value = [(channel_0based, program, [part_ids...]), ...]
#: 一个端口里 channel 不能重复，program 也不能重复（那就是分两个 program 组了）。
PORT_PLAN: dict[int, list[tuple[int, int, tuple[str, ...]]]] = {
    # ---- 端口 1：弦乐 + 打击乐（Ch9） + 有音高打击乐 + 竖琴 ----
    1: [
        (0,  40, ("vn1", "vn2")),          # Violin
        (1,  41, ("va",)),                  # Viola
        (2,  42, ("vc",)),                  # Cello
        (3,  43, ("cb",)),                  # Contrabass
        # Ch9 (0-based)：打击乐 DRUM_CHANNEL
        (10, 47, ("timp",)),                # Timpani
        (11,  9,  ("glock",)),              # Glockenspiel (GM 9)
        (12, 13,  ("xylo",)),               # Xylophone
        (13, 14,  ("tb",)),                 # Tubular Bells
        (14, 11,  ("vib",)),                # Vibraphone
        (15, 12,  ("mar",)),                # Marimba
        (4,  46,  ("hp",)),                 # Harp
    ],
    # ---- 端口 2：木管 ----
    2: [
        (0,  72, ("pic1",)),                # Piccolo
        (1,  73, ("fl1", "fl2", "fl3", "fl4")),  # Flute
        (2,  68, ("ob1", "ob2", "ob3", "ob4")),  # Oboe
        (3,  69, ("eh",)),                  # English Horn
        (4,  71, ("cl1", "cl2", "cl3", "cl4", "ebcl", "bcl")),  # Clarinet family
        (5,  70, ("fg1", "fg2", "fg3", "fg4", "cfg")),          # Bassoon family
    ],
    # ---- 端口 3：铜管 ----
    3: [
        (0,  60, ("hn1", "hn2", "hn3", "hn4")),          # Horn
        (1,  56, ("tp1", "tp2", "tp3", "tp4")),          # Trumpet
        (2,  57, ("tbn1", "tbn2", "tbn3")),              # Trombone
        (3,  58, ("tba",)),                              # Tuba family
    ],
    # ---- 端口 4：键盘 / 电子 / 人声 ----
    4: [
        (0,   8, ("cel",)),                # Celesta
        (1,   4, ("ep",)),                 # Electric Piano
        (2,  27, ("eg",)),                 # Electric Guitar
        (3,  33, ("eb",)),                 # Electric Bass
        (4,  20, ("ro",)),                 # Reed Organ
        (5,  10, ("tqp",)),                # Toy Piano
        (6,  52, ("sop", "alt", "ten", "bs")),  # Choir Aahs
    ],
}

#: 端口 1 的通道标签（用于 describe 输出）
_PORT_LABEL: dict[int, str] = {
    1: "弦乐 + 打击乐（Ch10）+ 有音高打击乐 + 竖琴",
    2: "木管组",
    3: "铜管组",
    4: "键盘 / 电子 / 人声",
}

DRUM_PARTS: tuple[str, ...] = ("sd", "bd", "cym", "tri", "tam")
DRUM_PORT = 1
DRUM_CHANNEL = 9                     # 0-based；MIDI 文档里写作 Channel 10


def _validate_port_plan() -> None:
    """PORT_PLAN 自校验：通道 / program 不重复，所有声部都在里面。"""
    for port, groups in PORT_PLAN.items():
        channels = [g[0] for g in groups]
        progs = [g[1] for g in groups]
        assert len(channels) == len(set(channels)), f"端口 {port} 通道重复：{channels}"
        assert len(progs) == len(set(progs)), f"端口 {port} program 重复：{progs}"
        for ch in channels:
            assert 0 <= ch < 16, f"端口 {port} 通道 {ch} 越界"
    from scoreir import work_plan
    all_pids = {pid for pid, _key, _role in work_plan.FORCES}
    covered = set()
    for groups in PORT_PLAN.values():
        for _ch, _prog, pids in groups:
            covered.update(pids)
    covered.update(DRUM_PARTS)
    missing = sorted(all_pids - covered)
    extra = sorted(covered - all_pids)
    assert not missing, f"PORT_PLAN 缺声部：{missing}"
    assert not extra, f"PORT_PLAN 多声部：{extra}"
    # 打击乐通道冲突校验
    assert DRUM_CHANNEL not in [g[0] for g in PORT_PLAN.get(DRUM_PORT, [])], \
        f"端口 {DRUM_PORT} 的 Ch{DRUM_CHANNEL} 被 melody group 占用"


_validate_port_plan()


def _build_assignment() -> tuple[dict[str, tuple[int, int]], dict[tuple[int, int], int],
                                  dict[tuple[int, int], list[str]]]:
    """返回 (声部 → (port, channel), (port, channel) → program, (port, channel) → [声部])。"""
    part_owner: dict[str, tuple[int, int]] = {}
    chan_prog: dict[tuple[int, int], int] = {}
    chan_parts: dict[tuple[int, int], list[str]] = {}
    for port, groups in PORT_PLAN.items():
        for channel, program, pids in groups:
            chan_prog[(port, channel)] = program
            chan_parts[(port, channel)] = list(pids)
            for pid in pids:
                part_owner[pid] = (port, channel)
    for pid in DRUM_PARTS:
        part_owner[pid] = (DRUM_PORT, DRUM_CHANNEL)
    return part_owner, chan_prog, chan_parts


ASSIGNMENT, CHANNEL_PROGRAM, CHANNEL_PARTS = _build_assignment()


def assign(part_id: str, instrument_key: str = "") -> tuple[int, int]:
    """声部 id → (端口号 1 起, 通道 0 起)。认不出的声部直接报错，不静默塞进钢琴。"""
    if part_id in ASSIGNMENT:
        return ASSIGNMENT[part_id]
    raise KeyError(f"声部 {part_id!r}（乐器 {instrument_key!r}）不在端口映射表里")


def channel_program(port: int, channel: int) -> int | None:
    """(port, channel) → GM program；打击乐通道返回 None（鼓组是 program 0，由导出器特判）。"""
    if port == DRUM_PORT and channel == DRUM_CHANNEL:
        return None
    return CHANNEL_PROGRAM.get((port, channel))


def port_label(port: int) -> str:
    return _PORT_LABEL.get(port, f"端口 {port}")


# ---------------------------------------------------------------------------
# 力度与表情档案
# ---------------------------------------------------------------------------

#: dyn → 力度基准（v1 只有 8 个固定值；v2 在基准上叠加重音 / 乐句拱 / 轮廓 / 抖动）
DYN_BASE: dict[str, int] = {
    "ppp": 26, "pp": 38, "p": 50, "mp": 62, "mf": 76,
    "f": 90, "ff": 104, "fff": 116, "sfz": 108,
}

#: 家族 → 声部平衡偏移（让旋律族略靠前、键盘略退后）
#: ★ v3 percussion 从 +4 降到 0：避免打击乐整体偏高（contour 修复后）。
#: ★ v4 Open Mix percussion 从 0 → 2：给温暖基调加一点厚度。
BALANCE: dict[str, int] = {
    "strings": 0, "woodwind": 0, "brass": 2,
    "percussion": 2, "keyboard": -4, "voice": 2,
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

#: ★ v3 打击乐力度角色 bonus：让滚奏 / 重音 / 碎击 / 装饰 / 重击拉开梯度
#: 加到 _velocity 的最终值（在 clip 1-127 之前）。
DRUM_VEL_BONUS: dict[str, int] = {
    "sd": 10,    # 小军鼓：滚奏感（v3 每拍 1 次）+10 → f 段可达 110
    "bd": 8,     # 底鼓：重音 +8
    "cym": -8,   # 钹：碎击装饰 -8 → 不抢主旋律
    "tri": -12,  # 三角铁：装饰音 -12
    "tam": 12,   # 锣：重击句末 +12
}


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
    """人类可读的映射表（按 program 组，标注共享通道的声部）。"""
    lines = [
        "端口 / 通道 / program 映射（v3 按 program 分组，同音色多声部共享通道）",
        "",
        "规则：",
        "  · 同 (port, channel) 所有声部的 GM program 相同（不支持多端口的播放器不会 program 冲突）",
        "  · 打击乐：端口 1 Channel 10（0-based 9），GM Standard Kit，按 GM 鼓音高映射",
        "  · 每个 program 组内声部同音高同时奏 0 重叠（由作曲保证，导出器不处理）",
        "",
    ]
    for port in sorted(PORT_PLAN):
        lines.append(f"【端口 {port}】{port_label(port)}")
        lines.append(f"  Ch{DRUM_CHANNEL + 1:2d}：打击乐 GM Standard Kit ({DRUM_PORT}/{DRUM_CHANNEL})")
        lines.append("")
        for channel, program, pids in PORT_PLAN[port]:
            inst_names = []
            for pid in pids:
                inst = instrument_of(pid)
                lo, hi = practical_range(inst.key)
                inst_names.append(f"{inst.name}({lo}-{hi})")
            pids_str = ", ".join(pids)
            inst_str = " / ".join(inst_names)
            lines.append(f"  Ch{channel + 1:2d}  program {program:3d}  "
                         f"声部: {pids_str}")
            lines.append(f"         乐器: {inst_str}")
        lines.append("")
    # 打击乐
    lines.append(f"【端口 {DRUM_PORT} Ch{DRUM_CHANNEL + 1}】打击乐（GM 鼓映射）")
    for pid in DRUM_PARTS:
        inst = instrument_of(pid)
        lines.append(f"  {pid:6s} {inst.name:12s} GM note {drum_note(inst.key)}")
    lines.append("")
    lines.append(f"非打击乐 program 种类数: {len(CHANNEL_PROGRAM)}")
    for (port, channel), prog in sorted(CHANNEL_PROGRAM.items()):
        pids = CHANNEL_PARTS[(port, channel)]
        lines.append(f"  Port{port}/Ch{channel + 1}: prog {prog} ← {len(pids)} 声部 ({', '.join(pids)})")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 通道冲突校验
# ---------------------------------------------------------------------------

def verify_assignment(allow_shared_channel: bool = True) -> list[str]:
    """返回 ASSIGNMENT 的校验错误列表（空列表 = 通过）。

    v3 允许同 (port, channel) 有多个声部（同音色共享），但必须：
    1. 所有声部的 GM program 相同；
    2. 不能有 program 跟通道预设不一致。
    调用方可以传入 MIDI 轨道的 program 来校验（见 midi_orch_qa.py）。
    """
    errs: list[str] = []
    for (port, channel), pids in CHANNEL_PARTS.items():
        expected = CHANNEL_PROGRAM.get((port, channel))
        if expected is None:
            # 打击乐通道
            continue
        for pid in pids:
            inst = instrument_of(pid)
            actual = gm_program(inst.key)
            if actual != expected:
                errs.append(f"Port{port}/Ch{channel + 1} program 预设 {expected}，"
                            f"但声部 {pid}({inst.name}) 实际 program {actual}")
    return errs


if __name__ == "__main__":
    print(describe())
    errs = verify_assignment()
    if errs:
        print("\n=== 校验失败 ===")
        for e in errs:
            print(f"  {e}")
        raise SystemExit(1)
    print("\n=== 端口/通道/Program 映射校验通过 ===")

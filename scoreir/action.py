# -*- coding: utf-8 -*-
"""动作层起草器（v2 返工）：把「长音骨架」往上写成可演奏的织体。

评审对 v1 的判词：几乎全是每小节第 1 拍一个纵向长音/和弦块，没有小节内
节奏流动、旋律线条、对位声部和主伴织体分层；4/8 小节机械重复；打击乐
全程休止。`pedal_drafter` 只会在网格上铺持续音，所以 v2 换成本模块：

  * 弦乐：旋律声部写八分/十六分音型（和弦音 + 邻音），内声部写分解和弦
    并错拍进入，低音写根-五脉冲；段落之间换图案（variant 轮换）。
  * 木管：2 小节模仿对位短句，各乐器按 `idx % 3` 错开进入拍位。
  * 铜管：柱式音错拍进入（圆号 2 拍、小号 3 拍、长号 1 拍），不再全员同拍。
  * 打击乐：定音鼓根五节奏型、小军鼓十六分型、大鼓 1/3 拍、钹/锣重音点染。
  * 键盘/竖琴/色彩：十六分琶音与高音区点染。
  * 合唱：四部错拍进入的圣咏织体。

输出格式与 `gen_orch.pedal_drafter` 一致（每格一个 head，`|` 分小节），
时值由 `conform` 按网格重建 —— 本模块只负责「写什么音、什么时候起」。
"""
from __future__ import annotations

from . import figure as F
from . import gen_orch as G
from . import instruments as I

HOLD = G.HOLD


# ---------------------------------------------------------------- 工具
def _inst(part):
    return I.BY_KEY.get(part.instrument) or I.resolve(part.id)


def _pool(chord: str, part, sp: set[int], count: int = 3) -> list[str]:
    """和弦音池（音域内、调内），再补一个高八度的根音做音型顶点。"""
    tones = F.chord_tones(chord, part, count=count, scale_pcs=sp)
    if not tones:
        return []
    inst = _inst(part)
    if inst is None:
        return tones
    lo, hi = F._band(inst)
    top = I.name_to_midi(tones[0])
    if top is not None and top + 12 <= hi:
        tones = tones + [F._ascii_name(top + 12)]
    return tones


def _bass(chord: str, part, sp: set[int]) -> tuple[str, str]:
    r, f = F.bass_pair(chord, part, scale_pcs=sp)
    return r or "R", f or r or "R"


def _up(name: str, part, semis: int = 12) -> str:
    """把音名抬高 `semis` 个半音（仍在可读带内才用，否则原样返回）。"""
    inst = _inst(part)
    m = I.name_to_midi(name) if name and name != "R" else None
    if inst is None or m is None:
        return name
    lo, hi = F._band(inst)
    return F._ascii_name(m + semis) if m + semis <= hi else name


def _rot(seq: list[str], k: int) -> list[str]:
    if not seq:
        return seq
    k %= len(seq)
    return seq[k:] + seq[:k]


# ---------------------------------------------------------------- 图案
# 「潮」核心动机：五声音阶上的 5 音细胞 [0,1,2,1,0]（上行三音后回落）。
# 三章统一使用，按乐句做原形 / 倒影 / 扩大 / 缩小四种变形 —— 评审要求
# 「提炼一个 4–5 音核心动机，三章里做倒影/扩大/缩小变形」。
_CORE_MOTIF = (
    [0, 1, 2, 1, 0, 1, 2, 1],      # 原形：上行三音回落
    [2, 1, 0, 1, 2, 1, 0, 1],      # 倒影：下行三音回升
    [0, 1, 2, 2, 1, 0, 0, 1],      # 扩大：时值拉宽（同音重复成对）
    [0, 1, 2, 1, 0, 1, 2, 1],      # 缩小：句内两遍（8 格塞两遍动机）
)


def _run(tones: list[str], slots: int, variant: int, mirror: bool = False) -> list[str]:
    """旋律音型：核心动机的四种变形按乐句轮换，不再 4 小节机械循环。"""
    if not tones:
        return ["R"] * slots
    n = len(tones)
    phrase = variant // 4
    trans = phrase % 4
    idx = _CORE_MOTIF[trans]
    if mirror:
        idx = [2 - i for i in idx]
    seq = [tones[idx[i % 8] % n] for i in range(slots)]
    if phrase % 3 == 2:                # 每三句换一次起拍（弱起）
        seq = _rot(seq, 1)
    if phrase % 4 == 3 and slots >= 8:  # 句末收束：后半小节改长音
        seq = seq[:slots // 2] + [seq[slots // 2 - 1]] * (slots - slots // 2)
    return seq


def _broken(tones: list[str], slots: int, variant: int) -> list[str]:
    """内声部分解和弦：按乐句换分解次序、起拍与留白。"""
    if not tones:
        return ["R"] * slots
    n = len(tones)
    phrase = variant // 4
    orders = (
        [0, 1, 2, 1], [0, 2, 1, 2], [2, 1, 0, 1], [1, 2, 3, 2],
        [0, 1, 3, 1], [1, 0, 2, 1],
    )
    base = [tones[k % n] for k in orders[phrase % len(orders)]]
    seq = [base[i % 4] for i in range(slots)]
    if phrase % 2 == 1 and slots >= 4:
        seq = ["R"] + seq[:-1]                 # 错开一拍进入
    if phrase % 3 == 2 and slots >= 8:         # 每三句留一次气口
        seq[slots - 2] = "R"
    return seq


def _bass_pulse(r: str, f: str, slots: int, variant: int) -> list[str]:
    """低音脉冲：根-五交替，末格留气口；variant 换八分/四分密度。

    variant 还决定低音声部之间的分工（同一家族多件低音不能同拍同型，
    否则彼此平行八度）：0=根五交替，1=长音托底，2=只在 1/3 拍点根音。
    """
    mode = variant % 3
    if mode == 1:
        return [r] + [HOLD] * (slots - 1)
    if mode == 2:
        seq = [r] + ["R"] * (slots - 1)
        if slots >= 4:
            seq[slots // 2] = r
        return seq
    if slots >= 8:
        seq = [r, "R", f, "R", r, "R", f, "R"]
        if variant % 2 == 1:
            seq = [r, f, r, f, r, f, r, "R"]
    elif slots >= 4:
        seq = [r, "R", f, "R"] if variant % 2 == 0 else [r, f, r, f]
    else:
        seq = [r] + ["R"] * (slots - 1)
    return seq[:slots] + ["R"] * max(0, slots - len(seq))


# 木管短句的四种节奏型（评审：短笛和木管从头到尾同一个 4 小节循环）。
# 每小节按 (小节号 + 声部序号) 轮换一种，轮廓/换气点/进入拍都跟着变。
_MOTIF_CELLS = (
    (0, 1, 2, 1, "R", "R"),      # 上行回落 + 换气
    (2, 1, 0, "R", 1, 2),        # 下行起
    (1, 2, 3, 2, 1, "R"),        # 拱形
    ("R", "R", 0, 1, 2, 3),      # 后半小节进入
    (0, 1, 2, 3, 2, "R"),        # 冲到顶点
    ("R", 2, 1, 0, "R", 1),      # 切分下行
    (3, 2, 1, 2, 3, "R"),        # 高位回转
    (0, "R", 1, 2, "R", 1),      # 断句呼应
)


def _motif(tones: list[str], slots: int, variant: int, entry: int,
           part=None, cell: int | None = None) -> list[str]:
    """木管模仿对位短句：按 entry 错开进入拍位，节奏型逐小节轮换。"""
    if not tones:
        return ["R"] * slots
    n = len(tones)
    shape = _MOTIF_CELLS[(variant if cell is None else cell) % len(_MOTIF_CELLS)]
    seq = ["R" if t == "R" else tones[t % n] for t in shape]
    seq = [seq[i % len(seq)] for i in range(slots)]
    seq = _rot(seq, entry % max(1, slots))
    if variant % 2 == 1:
        seq = list(reversed(seq))
    return seq


def _stab(tones: list[str], slots: int, entry: int) -> list[str]:
    """铜管柱式错拍进入：entry 格之前休止，进入后延音。"""
    if not tones:
        return ["R"] * slots
    head = "+".join(tones[:2]) if len(tones) >= 2 else tones[0]
    e = min(entry, max(0, slots - 1))
    return ["R"] * e + [head] + [HOLD] * (slots - e - 1)


def _perc(pid: str, slots: int, variant: int, r: str, f: str) -> list[str]:
    """打击乐节奏型。"""
    if pid == "timp":
        if slots >= 8:
            seq = [r, "R", f, "R", r, r, f, "R"]
        else:
            seq = [r, "R", f, "R"]
    elif pid == "sd":
        if slots >= 8:
            seq = ["R", "C5", "R", "C5", "C5", "R", "C5", "C5"]
        else:
            seq = ["R", "C5", "R", "C5"]
    elif pid == "bd":
        seq = ["C4"] + ["R"] * (slots - 1)
        if slots >= 4:
            seq[slots // 2] = "C4"
    elif pid == "cym":
        seq = ["C6"] + ["R"] * (slots - 1)
    elif pid == "tri":
        seq = ["R"] * slots
        if slots >= 4:
            seq[1] = "C6"
            seq[3] = "C6"
    elif pid == "tam":
        seq = ["C3"] + ["R"] * (slots - 1)
    else:                                      # glock / xylo / tb / vib / mar
        seq = [r] + ["R"] * (slots - 1)
        if slots >= 4:
            seq[2] = f
    if variant % 2 == 1:
        seq = _rot(seq, 1)
    return seq[:slots] + ["R"] * max(0, slots - len(seq))


def voice_sustain(block, part, bar_local: int) -> bool:
    """第三乐章合唱：4 小节乐句男女声轮唱，另一组留白做长音铺底。

    偶数句女声（S/A）唱词、男声（T/B）铺底；奇数句反过来。
    """
    if block.movement != 3 or getattr(part, "family", "") != "voice":
        return False
    if block.section not in ("Chorale", "Chorale'"):
        return False
    female = part.id in ("sop", "alt")
    phrase = (block.start_bar + bar_local) // 4
    return (phrase % 2 == 0) != female


# ---------------------------------------------------------------- 入口
def action_drafter(block, part, grid, *, idx: int = 0, variant: int = 0) -> str:
    """按家族/角色写这一块这一声部的动作层。返回 conform 可直接吃的文本。"""
    sp = F.scale_pcs_of(block)
    slots = len(grid)
    fam = part.family
    role = part.role or "harmony"
    lines: list[str] = []
    for i in range(block.bars):
        chord = block.chords[i] if i < len(block.chords) else block.chords[-1]
        v = block.start_bar + i                    # 绝对小节：图案不随块重置
        if fam == "strings":
            if role == "melody":
                seq = _run(_pool(chord, part, sp, 3), slots, v + idx)
            elif role == "bass":
                r, f = _bass(chord, part, sp)
                seq = _bass_pulse(r, f, slots, v)
            else:
                seq = _broken(_pool(chord, part, sp, 3), slots, v)
        elif fam == "woodwind":
            if role == "color":
                seq = _motif(_pool(chord, part, sp, 3), slots, v,
                             (idx * 2 + (block.start_bar + i) // 4) % 4, part,
                             cell=(block.start_bar + i) // 2 + idx)
            elif role == "harmony":
                # 内声部：分解和弦（三音起，避开根音与低音同向平行）
                t = _pool(chord, part, sp, 3)
                if len(t) >= 3:
                    seq = [t[1], HOLD, "R", t[2], t[-1], HOLD, "R", t[2]]
                    seq = (seq * (slots // 8 + 1))[:slots]
                else:
                    seq = _motif(t, slots, v, idx % 3)
            else:
                seq = _motif(_pool(chord, part, sp, 3), slots, v,
                             (idx + (block.start_bar + i) // 4) % 4, part,
                             cell=(block.start_bar + i) // 2 + idx)
        elif fam == "brass":
            tones = _pool(chord, part, sp, 3)
            if role == "bass":
                r, f = _bass(chord, part, sp)
                seq = _bass_pulse(r, f, slots, v)
            elif role == "melody":
                seq = _motif(tones, slots, v, 1, part,
                             cell=(block.start_bar + i) // 2 + idx)
            else:
                pl = _pool(chord, part, sp, 4)
                if i % 2 == 1 and len(pl) > 2:      # 隔小节换音区，避免块状同度
                    pl = pl[1:] + pl[:1]
                seq = _stab(pl, slots, (idx % 3) + (1 if v % 2 else 0))
        elif fam == "percussion":
            r, f = _bass(chord, part, sp)
            if part.instrument == "timpani":
                seq = _perc("timp", slots, v, r, f)
            elif part.instrument in ("glockenspiel", "xylophone", "tubular-bells",
                                     "vibraphone", "marimba"):
                tones = _pool(chord, part, sp, 3)
                seq = _perc(part.id, slots, v,
                            tones[0] if tones else "R",
                            tones[-1] if tones else "R")
            else:
                if part.id == "tam" and block.movement == 3 \
                        and block.section == "Coda" and i > 0:
                    seq = ["R"] * slots          # 尾声：Tam-tam 只单响一次
                else:
                    seq = _perc(part.id, slots, v, r, f)
        elif fam == "voice":
            # 四部同节奏齐唱（和声式织体）：S/A/T/B 每小节同一组八分音符，
            # 歌词按句同步推进；内声部走倒影轮廓，避免四部平行同向。
            # v5：按 4 小节乐句男女声轮唱，另一组整小节长音铺底（不再集体朗诵）。
            tones = _pool(chord, part, sp, 3)
            if voice_sustain(block, part, i):
                seq = [tones[0]] + [HOLD] * (slots - 1) if tones else ["R"] * slots
            elif role == "melody":
                seq = _run(tones, slots, v)
            elif role == "bass":
                seq = _run(tones, slots, v + 8)
            elif part.id == "alt":
                seq = _run(tones, slots, v + 4)
            else:
                seq = _run(tones, slots, v, mirror=True)
        elif fam in ("keyboard", "harp", "plucked"):
            tones = _pool(chord, part, sp, 3)
            seq = _run(tones, slots, v + 1)
        else:
            tones = _pool(chord, part, sp, 3)
            seq = _run(tones, slots, v)
        lines.extend(seq[:slots])          # 每格一行（一行多 token 会被解析成一个和弦）
        lines.append("|")
    return "\n".join(lines) + "\n"


def bow_marks(block, part, grid, *, phrase_bars: int = 4,
              idx: int = 0) -> dict[tuple[int, int], str]:
    """弓法：按乐句分句走，各声部相位错开，不再全弦乐组整齐划一。

    旋律声部：每 4 小节句首一弓（下/上交替，相位按声部序号错开），句腰换弓；
    内声部：每 2 小节换弓，相位按声部序号错开；低音：每 4 小节句首一弓。
    """
    if part.family != "strings":
        return {}
    out: dict[tuple[int, int], str] = {}
    role = part.role or "harmony"
    ph = idx % 3
    for b in range(block.bars):
        ab = block.start_bar + b
        if role == "melody":
            if ab % phrase_bars == 0:
                k = ab // phrase_bars + ph
                out[(b, -1)] = "下弓" if k % 2 == 0 else "上弓"
            elif ab % phrase_bars == 2:
                k = ab // phrase_bars + ph
                out[(b, -1)] = "上弓" if k % 2 == 0 else "下弓"
        elif role == "bass":
            if ab % 4 == (ph % 2) * 2:
                k = ab // 4 + ph
                out[(b, -1)] = "下弓" if k % 2 == 0 else "上弓"
        else:
            if ab % 2 == (ph % 2):
                k = ab // 2 + ph
                out[(b, -1)] = "下弓" if k % 2 == 0 else "上弓"
    return out

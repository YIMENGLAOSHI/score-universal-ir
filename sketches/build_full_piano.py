#!/usr/bin/env python3
"""完整钢琴独奏曲《秋日独白》—— D 自然小调 / rubato / 4/4。

84 小节完整结构：Intro – A – A' – B – B' – A'' – Coda。
左手织体：十度低音 → 柱式 → 八分分解 → 整小节柱式 → 阿尔贝蒂 → 柱式。
rubato 通过 # tempo_map 每 2 小节一个速度点实现（72–82 BPM 波动）。
力度分层从 ppp 到 ff，每 4 小节一处 V→I / ii→V→I / vi→IV→V 终止式。
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKETCHES_DIR = ROOT / "sketches"


# ---------------------------------------------------------------------------
# 曲式表（小节 → 调性 → 材料 → 织体）
# ---------------------------------------------------------------------------
# Intro   1–8    Dm        主题动机（D-F-A-B♭ 起） + 十度低音，p → mp
# A       9–24   Dm → F    完整主题陈述（8+8 小节，ii-V-I 终止），mp → f
# A'      25–36  F → Dm    主题分裂 + 模进发展 + 留白，f → p
# B       37–52  F 大调    关系大调对比段 + 新材料（反向 G-F-E♭-D），mf
# B'      53–60  G 大调    下属调性游移 + 简化主题，p → mp
# A''     61–76  Dm        主题重组 + 高潮（阿尔贝蒂低音 + f/ff），f → ff
# Coda    77–84  Dm        V7→I 强终止 + 延音踏板收束，ff → pp → ppp
# ---------------------------------------------------------------------------

# 每小节 4 拍，四分音符 = 1。
# tempo_map: 每 2 小节一个速度，基准 76 BPM，rubato 在 72–82 波动。

TEMPO_MAP = (
    # Intro: 开头稍紧 → 中段松一点 → 引入 A
    (1, 80), (3, 74), (5, 76), (7, 78),
    # A 段: 陈述节奏稳
    (9, 76), (11, 76), (13, 78), (15, 74), (17, 76), (19, 76), (21, 78), (23, 74),
    # A': 发展段节奏略松
    (25, 72), (27, 72), (29, 74), (31, 72), (33, 74), (35, 76),
    # B 段: 关系大调，节奏明快
    (37, 78), (39, 78), (41, 80), (43, 76), (45, 78), (47, 80), (49, 76), (51, 78),
    # B': 下属游移，松一点
    (53, 74), (55, 72), (57, 74), (59, 76),
    # A'': 高潮，从松到紧推向 ff
    (61, 72), (63, 74), (65, 76), (67, 78), (69, 80), (71, 80), (73, 82), (75, 82),
    # Coda: 速度稍拉宽
    (77, 76), (79, 72), (81, 74), (83, 70),
)


def _tempo_str() -> str:
    return ";".join(f"{bar}:{bpm}" for bar, bpm in TEMPO_MAP)


# ---------------------------------------------------------------------------
# 左手织体生成器
# ---------------------------------------------------------------------------
def tenbass(root: str, third: str = None, oct_variation: str = "wide") -> str:
    """十度低音：根音 + 八度 + 三度。D2 D3 F3。"""
    return f"{root}2 d=1/2 {root}3+{third}3 d=1/2"


def block(*notes: str) -> str:
    """整小节柱式和弦。"""
    return ("+".join(notes)) + " d=1"


def block_half(*notes: str) -> str:
    """半小节柱式 + 半小节。"""
    return ("+".join(notes)) + " d=1/2 " + ("+".join(notes)) + " d=1/2"


def alberti(root: str, fifth: str, third: str, top_fifth: str = None) -> str:
    """阿尔贝蒂低音（十六分音符 1-5-3-5 循环，8 个音填满两拍，重复 2 次填满 4 拍）。
    D 小调：D A F A
    """
    f5 = top_fifth if top_fifth else fifth
    seq = f"{root}2 d=1/16 {fifth}3 d=1/16 {third}3 d=1/16 {fifth}3 d=1/16 "
    return seq * 4   # 两拍一轮 × 2 × 2 小节... 不，我们的 alberti 是每小节：
    # 实际每小节 4 拍，每拍 4 个十六分，所以 16 个十六分。用 4 拍一组。


def alberti_bar(root: str, fifth: str, third: str, top_fifth: str = None) -> str:
    """整小节阿尔贝蒂。"""
    f5 = top_fifth or fifth
    # 4 组 × (1/16, 1/16, 1/16, 1/16) = 一拍一组（根-五-三-五）
    one_group = f"{root}2 d=1/16 {f5}3 d=1/16 {third}3 d=1/16 {f5}3 d=1/16 "
    return one_group * 4


def arpeggio_eight(root: str, third: str, fifth: str) -> str:
    """八分分解和弦（4 个八度的琶音，向上+向下填满 4 拍 = 8 个八分）。
    F 大调：F3 A3 C4 F4 A4 F4 C4 A4
    """
    seq = (f"{root}3 d=1/8 {third}3 d=1/8 {fifth}4 d=1/8 {third}4 d=1/8 "
           f"{fifth}4 d=1/8 {third}4 d=1/8 {root}3 d=1/8 {third}3 d=1/8")
    return seq


# ---------------------------------------------------------------------------
# 完整右手 / 左手谱面（每小节 = 4 拍 = 4 × 1/4 音符）
# ---------------------------------------------------------------------------

# —— Intro 1–8（Dm，十度低音，p→mp，主题动机出现）——
intro_rh = [
    "R d=1 R d=1 R d=1 R d=1",             # 1 空拍，引入用左手先行
    "R d=1 R d=1 R d=1 R d=1",             # 2
    "D4 d=1/4 F4 d=1/4 A4 d=1/4 Bb4 d=1/4 dyn=p",   # 3 主题动机首次亮相
    "A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4",          # 4
    "A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 dyn=mp",  # 5
    "F5 d=1/4 E5 d=1/4 D5 d=1/4 A4 d=1/4",           # 6
    "Bb4 d=1/4 D5 d=1/4 F5 d=1/4 E5 d=1/4",          # 7
    "D5 d=1/2 R d=1/2",                               # 8 半终止，留白
]

intro_lh = [
    tenbass("D", "F"),    # 1
    tenbass("Bb", "D"),   # 2
    tenbass("D", "F"),    # 3
    tenbass("Bb", "D"),   # 4
    tenbass("F", "A"),    # 5
    tenbass("A", "C"),    # 6
    tenbass("Bb", "D"),   # 7
    "A2 d=1/2 D3 d=1/2",  # 8 属准备
]

# —— A 9–24（Dm→F，完整主题陈述，mp→f）——
a_rh = [
    # 9–16 第一主题组
    "D5 d=1/4 F5 d=1/4 A5 d=1/4 F5 d=1/4 dyn=mp",   # 9
    "E5 d=1/4 D5 d=1/4 Bb4 d=1/4 A4 d=1/4",           # 10
    "A4 d=1/4 F4 d=1/4 Bb4 d=1/4 A4 d=1/4",           # 11
    "G4 d=1/4 Bb4 d=1/4 D5 d=1/2",                     # 12 V 半终止
    "A4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 dyn=mf",   # 13
    "A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4",           # 14
    "A4 d=1/4 F4 d=1/4 D4 d=1/4 R d=1/4",              # 15 留白
    "F4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4",           # 16
    # 17–24 展开（主题变奏 + 乐句推进）
    "D5 d=1/4 F5 d=1/4 A5 d=1/4 F5 d=1/4 dyn=f",     # 17
    "Bb5 d=1/4 A5 d=1/4 G5 d=1/4 F5 d=1/4",           # 18
    "A4 d=1/4 F4 d=1/4 Bb4 d=1/4 A4 d=1/4",           # 19
    "G4 d=1/4 Bb4 d=1/4 D5 d=1/2",                     # 20 半终止
    "F5 d=1/4 E5 d=1/4 D5 d=1/4 C5 d=1/4 dyn=mf",     # 21
    "Bb4 d=1/4 A4 d=1/4 G4 d=1/4 F4 d=1/4",           # 22
    "F4 d=1/4 A4 d=1/4 D5 d=1/4 A5 d=1/4",             # 23
    "D6 d=1/2 R d=1/2",                                 # 24 I 强终止
]

a_lh = [
    tenbass("D", "F"), tenbass("Bb", "D"), tenbass("F", "A"), tenbass("A", "C"),  # 9-12
    tenbass("D", "F"), tenbass("Bb", "D"), tenbass("G", "B"), tenbass("A", "C"),  # 13-16
    tenbass("D", "F"), tenbass("Bb", "D"), tenbass("F", "A"), tenbass("A", "C"),  # 17-20
    tenbass("F", "A"), tenbass("G", "B"), tenbass("A", "C"), "D2+A2+D3+F3 d=1",   # 21-24
]

# —— A' 25–36（F→Dm，主题分裂 + 模进 + 留白，f→p）——
a_prime_rh = [
    # 25-30 动机分裂（只写主题前半 D-F-A 碎片，向下模进）
    "A5 d=1/8 F5 d=1/8 A5 d=1/8 F5 d=1/8 D5 d=1/8 F5 d=1/8 D5 d=1/8 dyn=f",  # 25 紧凑
    "Bb4 d=1/8 D5 d=1/8 F5 d=1/8 D5 d=1/8 Bb4 d=1/8 F5 d=1/8 Bb4 d=1/8",     # 26 下移
    "G4 d=1/4 Bb4 d=1/4 D5 d=1/4 F5 d=1/4 dyn=mf",                             # 27 松散
    "F5 d=1/4 E5 d=1/4 D5 d=1/4 C5 d=1/4",                                      # 28 继续下行
    "R d=1/2 Bb4 d=1/4 A4 d=1/4 dyn=mp",                                        # 29 留白引入对比
    "A4 d=1/4 F4 d=1/4 Bb4 d=1/4 A4 d=1/4",                                     # 30
    # 31-36 回收 Dm
    "G4 d=1/4 A4 d=1/4 Bb4 d=1/4 D5 d=1/4 dyn=p",                               # 31 柔和
    "Bb4 d=1/4 A4 d=1/4 G4 d=1/4 F4 d=1/4",                                      # 32
    "F4 d=1/4 A4 d=1/4 D5 d=1/4 R d=1/4",                                        # 33 留白
    "D5 d=1/4 F5 d=1/4 A5 d=1/4 D6 d=1/4 dyn=mp",                                # 34 进入 B
    "A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4",                                       # 35
    "A4 d=1/2 R d=1/2",                                                           # 36 V→I 收束引子 B
]

a_prime_lh = [
    # 柱式 + 休止（A' 段织体切换）
    block_half("F3", "A3", "C4"),  # 25
    block_half("Bb2", "D3", "F3"), # 26
    block_half("D3", "F3", "A3"),  # 27
    block_half("G2", "Bb2", "D3"), # 28
    "A2 d=1/2 A3 d=1/2",           # 29
    block_half("D3", "F3", "A3"),  # 30
    block_half("F3", "A3", "C4"),  # 31
    block_half("Bb2", "D3", "F3"), # 32
    "A2 d=1/2 D3 d=1/2",           # 33
    block_half("D3", "F3", "A3"),  # 34
    block_half("Bb2", "D3", "F3"), # 35
    "A2 d=1/2 D3 d=1/2",           # 36
]

# —— B 37–52（F 大调，关系大调，新材料，mf）——
# 新材料：反向（G-F-E♭-D 下行）+ F 大调明亮分解和弦织体
b_rh = [
    # 37-44 F 大调主歌（新材料 + 对位）
    "F4 d=1/4 A4 d=1/4 C5 d=1/4 F5 d=1/4 dyn=mf",    # 37 F 大调开场
    "G5 d=1/4 F5 d=1/4 Eb5 d=1/4 D5 d=1/4",            # 38 新材料：G-F-Eb-D 下行
    "F5 d=1/4 A5 d=1/4 C6 d=1/4 A5 d=1/4",              # 39 上行
    "G5 d=1/4 F5 d=1/4 Eb5 d=1/4 D5 d=1/4",            # 40 新材料重复
    "F5 d=1/4 A5 d=1/4 C6 d=1/4 F6 d=1/4 dyn=f",       # 41 推向高点
    "Eb6 d=1/4 D6 d=1/4 C6 d=1/4 Bb5 d=1/4",            # 42 下行
    "A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4 dyn=mp",     # 43 回落
    "C5 d=1/2 R d=1/2",                                  # 44 IV→V→I 收束
    # 45-52 新材料发展（B 段第二组）
    "F5 d=1/4 A5 d=1/4 C6 d=1/4 F6 d=1/4 dyn=mf",      # 45
    "Eb5 d=1/4 D5 d=1/4 C5 d=1/4 Bb4 d=1/4",            # 46
    "A4 d=1/4 F4 d=1/4 D4 d=1/4 Bb3 d=1/4 dyn=mp",     # 47 低八度柔和
    "F4 d=1/4 A4 d=1/4 C5 d=1/4 F5 d=1/4",              # 48
    "F5 d=1/8 G5 d=1/8 F5 d=1/8 A5 d=1/8 C6 d=1/8 A5 d=1/8 F5 d=1/8 dyn=f",  # 49 紧凑
    "Eb5 d=1/4 D5 d=1/4 C5 d=1/4 Bb4 d=1/4",            # 50
    "A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4 dyn=mf",      # 51
    "F5 d=1/2 R d=1/2",                                  # 52 B 段收束，准备 B'
]

b_lh = [
    # F 大调八分分解：F-A-C-A 循环（琶音）
    arpeggio_eight("F", "A", "C"),  # 37
    arpeggio_eight("F", "A", "C"),  # 38
    arpeggio_eight("Bb", "D", "F"), # 39
    arpeggio_eight("C", "E", "G"),  # 40
    arpeggio_eight("F", "A", "C"),  # 41
    arpeggio_eight("D", "F", "A"),  # 42
    arpeggio_eight("Eb", "G", "Bb"),# 43
    arpeggio_eight("C", "E", "G"),  # 44 终止属
    arpeggio_eight("F", "A", "C"),  # 45
    arpeggio_eight("Bb", "D", "F"), # 46
    arpeggio_eight("D", "F", "A"),  # 47
    arpeggio_eight("C", "E", "G"),  # 48
    arpeggio_eight("F", "A", "C"),  # 49
    arpeggio_eight("Eb", "G", "Bb"),# 50
    arpeggio_eight("C", "E", "G"),  # 51
    arpeggio_eight("F", "A", "C"),  # 52
]

# —— B' 53–60（G 大调，下属游移，简化主题，p→mp）——
b_prime_rh = [
    # G 调简化主题：G-B-D（对应 Dm 的 D-F-A）+ 留白
    "G4 d=1/4 B4 d=1/4 D5 d=1/4 G5 d=1/4 dyn=p",       # 53 柔和进入 G
    "F#5 d=1/4 D5 d=1/4 B4 d=1/4 A4 d=1/4",              # 54
    "G4 d=1/4 B4 d=1/4 D5 d=1/4 G5 d=1/4 dyn=mp",       # 55 重复但稍强
    "C6 d=1/4 B5 d=1/4 A5 d=1/4 G5 d=1/4",               # 56
    "F#5 d=1/4 D5 d=1/4 B4 d=1/4 A4 d=1/4 dyn=p",        # 57 回落
    "G4 d=1/4 B4 d=1/4 D5 d=1/4 R d=1/4",                 # 58 留白
    "F5 d=1/4 A5 d=1/4 D6 d=1/4 A6 d=1/4 dyn=mf",        # 59 升高引入 A''
    "D7 d=1/2 R d=1/2",                                   # 60 过渡
]

b_prime_lh = [
    # G 大调整小节柱式（B' 织体切换）
    block("G2", "B2", "D3"),   # 53
    block("F#2", "A2", "C3"),  # 54
    block("G2", "B2", "D3"),   # 55
    block("C2", "E2", "G2"),   # 56
    block("F#2", "A2", "C3"),  # 57
    block("D2", "F2", "A2"),   # 58 准备回 Dm
    block("A2", "C3", "E3"),   # 59 属预备
    block("D2", "F2", "A2"),   # 60
]

# —— A'' 61–76（Dm，主题重组 + 高潮，f→ff）——
a_doubleprime_rh = [
    # 61-68 主题重组（完整但节奏密集）
    "D6 d=1/4 F6 d=1/4 A6 d=1/4 F6 d=1/4 dyn=f",           # 61 高八度进场
    "E6 d=1/4 D6 d=1/4 Bb5 d=1/4 A5 d=1/4",                  # 62
    "A5 d=1/4 F5 d=1/4 Bb5 d=1/4 A5 d=1/4",                  # 63
    "G5 d=1/4 Bb5 d=1/4 D6 d=1/2",                            # 64
    "D6 d=1/4 F6 d=1/4 A6 d=1/4 F6 d=1/4 dyn=ff",           # 65 推向 ff
    "Bb6 d=1/4 A6 d=1/4 G6 d=1/4 F6 d=1/4",                  # 66
    "A5 d=1/4 F5 d=1/4 Bb5 d=1/4 A5 d=1/4",                  # 67
    "G5 d=1/4 Bb5 d=1/4 D6 d=1/2",                            # 68
    # 69-76 最密集的高潮（右手琶音式 + 八度落）
    "D6+F6+A6 d=1/8 Bb6 d=1/8 A6 d=1/8 F6 d=1/8 D6 d=1/8 F6 d=1/8 A6 d=1/8 dyn=ff",  # 69 分解柱式
    "Bb5 d=1/4 A5 d=1/4 G5 d=1/4 F5 d=1/4",                  # 70
    "F5 d=1/4 A5 d=1/4 D6 d=1/4 A6 d=1/4",                    # 71
    "Bb6 d=1/2 R d=1/2",                                       # 72 半终止
    "D6 d=1/8 F6 d=1/8 A6 d=1/8 F6 d=1/8 D6 d=1/8 F6 d=1/8 A6 d=1/8 dyn=ff",  # 73 密集
    "Bb5 d=1/4 A5 d=1/4 G5 d=1/4 F5 d=1/4",                  # 74
    "F5 d=1/4 A5 d=1/4 D6 d=1/4 A6 d=1/4",                    # 75
    "D7 d=1/2 R d=1/2",                                        # 76 强终止
]

a_doubleprime_lh = [
    # 阿尔贝蒂低音（十六分音符，1-5-3-5 循环）
    alberti_bar("D", "A", "F"),    # 61 Dm
    alberti_bar("D", "A", "F"),    # 62
    alberti_bar("F", "C", "A"),    # 63 F
    alberti_bar("A", "E", "C"),    # 64 A
    alberti_bar("D", "A", "F"),    # 65
    alberti_bar("Bb", "F", "D"),   # 66 Bb
    alberti_bar("F", "C", "A"),    # 67
    alberti_bar("A", "E", "C"),    # 68 A 属
    alberti_bar("D", "A", "F"),    # 69
    alberti_bar("D", "A", "F"),    # 70
    alberti_bar("Bb", "F", "D"),   # 71
    alberti_bar("A", "E", "C"),    # 72 A
    alberti_bar("D", "A", "F"),    # 73
    alberti_bar("F", "C", "A"),    # 74
    alberti_bar("Bb", "F", "D"),   # 75
    alberti_bar("A", "E", "C"),    # 76 A 属，准备 Coda
]

# —— Coda 77–84（Dm，V7→I + 延音踏板，ff→pp→ppp）——
coda_rh = [
    "D7+F7+A7+D8 d=1 dyn=ff",                              # 77 最高音域强和弦
    "R d=1 R d=1 R d=1 R d=1",                             # 78 整小节留白，让和弦自然衰减
    "A5 d=1/2 F5 d=1/2 dyn=mp",                            # 79 稍低柔和的和声
    "D5 d=1/4 F5 d=1/4 A5 d=1/4 D6 d=1/4 dyn=mf",         # 80 展开主题最后一次
    "Bb4 d=1/4 A4 d=1/4 G4 d=1/4 F4 d=1/4 dyn=p",          # 81 回落
    "D4 d=1/4 F4 d=1/4 A4 d=1/4 D5 d=1/4 dyn=pp",          # 82 柔和
    "D4+F4+A4 d=1/2 R d=1/2 dyn=ppp",                       # 83 加九度主和弦
    "D3+F3+A3 d=1",                                          # 84 低音域主和弦收尾
]

coda_lh = [
    block("A2", "C3", "E3", "G3"),   # 77 V7 强
    "A2 d=1/2 E3 d=1/2",             # 78 留白（延音踏板让和弦自然衰减）
    block_half("D2", "F2", "A2"),    # 79
    block_half("D2", "F2", "A2"),    # 80
    block_half("D2", "F2", "A2"),    # 81
    block_half("D2", "F2", "A2"),    # 82
    block_half("D2", "F2", "A2"),    # 83
    block("D2", "F2", "A2"),         # 84 强主
]


# ---------------------------------------------------------------------------
# 打包成完整 orchestra 规则谱面文本
# ---------------------------------------------------------------------------
def build_full_piano_text() -> str:
    all_rh = intro_rh + a_rh + a_prime_rh + b_rh + b_prime_rh + a_doubleprime_rh + coda_rh
    all_lh = intro_lh + a_lh + a_prime_lh + b_lh + b_prime_lh + a_doubleprime_lh + coda_lh

    assert len(all_rh) == 84, f"right hand has {len(all_rh)} bars, need 84"
    assert len(all_lh) == 84, f"left hand has {len(all_lh)} bars, need 84"

    lines = [
        "# title: Autumn Monologue",
        "# composer: ScoreIR AI",
        "# key: D minor",
        "# time: 4/4",
        "# tempo_map: " + _tempo_str(),
        "# part: hp",
        "# instrument: piano",
    ]
    for i, bar in enumerate(all_rh, start=1):
        lines.append(bar)
        lines.append("|")

    lines.append("# part: cel")
    lines.append("# instrument: piano")
    for bar in all_lh:
        lines.append(bar)
        lines.append("|")

    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = build_full_piano_text()
    out = SKETCHES_DIR / "autumn_monologue.txt"
    out.write_text(text, encoding="utf-8")
    print(f"谱面文本: {out}  ({len(text.splitlines())} 行, 84 小节 × 2 parts)")

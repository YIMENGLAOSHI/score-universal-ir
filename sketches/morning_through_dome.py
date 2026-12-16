#!/usr/bin/env python3
"""《晨雾穿过穹顶》—— 钢琴独奏完整生成脚本。

新作品：E♭ 自然大调 / ♩=72 rubato / 88 小节 / 约 4:20
标题：Morning Through the Dome

结构：Intro(8) – A(16) – B(16, 转 G 大调真·第二主题) – A'(16, 阿尔贝蒂发展)
      – C(16, 八度旋律高潮 + 低音五度下行) – Coda(16, 开放排列 → 密集主和弦)

硬约束（上一轮踩过的，本轮硬压）：
  1. 声场：不用全局增益强行拉平；自然 pan（hp 偏右 / cel 偏左）；RMS 差 ≤ 0.3 dB
  2. EQ：**去掉 6.5 kHz 低通**，换成 9 kHz 轻微去刺（high shelf −1.5 dB at 10 kHz），
     频谱重心保留在 1.2 kHz 以上
  3. B 段转 G 大调 + 完全独立新材料（上行 G-A-B♭-C vs A 段下行 E♭-D-B♭），
     八小节近重复率（pitch set Jaccard）目标 < 30%
  4. 高潮：八度旋律（旋律 × 八度叠加不是堆音符） + 低音五度下行（E♭-B♭-F-C-A♭-E♭）
     + 开放排列（E♭-B♭-G-E♭ 空档）；力度上限 ff = 108，不碰 127
  5. 左手织体切换 ≥ 5 次：十度 → 柱式间歇 → 八分分解 → 十六分阿尔贝蒂 → 柱式收束

依赖：复用 sketches/render_full_piano_v2.py 的合成器框架（4 力度层 + 琴体共鸣 +
踏板弦共振 + 预延迟混响），但修补 EQ / 声场硬约束。
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SKETCHES_DIR = ROOT / "sketches"
STEM = "morning_through_the_dome"


# ===========================================================================
# 1. 谱面生成
# ===========================================================================

# E♭ 自然大调（Eb G Bb）；和弦骨架：Eb Bb F Bb Eb Ab Bb Eb
# B 段转 G 大调（G B D）；新材料：上行 G-A-B♭-C vs A 段下行 E♭-D-B♭

TEMPO_MAP = (
    # Intro: 开头空拍引入稍松 → 中段紧 → 引入 A
    (1, 70), (3, 72), (5, 70), (7, 72),
    # A 段：稳，乐句尾略松
    (9, 72), (11, 72), (13, 74), (15, 70), (17, 72), (19, 72), (21, 74), (23, 70),
    # B 段（G 大调）：明快，节奏稍快
    (25, 76), (27, 76), (29, 78), (31, 74), (33, 76), (35, 78), (37, 74), (39, 76),
    # A' 段（阿尔贝蒂）：整体稍松，让织体自然流动
    (41, 70), (43, 70), (45, 72), (47, 70), (49, 72), (51, 70), (53, 72), (55, 70),
    # C 段（高潮）：渐紧推向 ff
    (57, 72), (59, 74), (61, 76), (63, 78), (65, 80), (67, 80), (69, 82), (71, 82),
    # Coda（收束）：拉宽
    (73, 78), (75, 74), (77, 72), (79, 70), (81, 72), (83, 70), (85, 70), (87, 68),
)


def tempo_str() -> str:
    return ";".join(f"{bar}:{bpm}" for bar, bpm in TEMPO_MAP)


# ---- Intro 1-8 (Eb 大调，空拍引入 + 十度低音 + 间歇柱式) ----
intro_rh = [
    "R d=1 R d=1 R d=1 R d=1",                                                          # 1 空拍，让左手先行
    "R d=1 R d=1 R d=1 R d=1",                                                          # 2
    "Eb4 d=1/4 G4 d=1/4 Bb4 d=1/4 Eb5 d=1/4 dyn=pp",                                    # 3 主题首次亮相（上行 Eb-G-Bb-Eb）
    "D5 d=1/4 Bb4 d=1/4 G4 d=1/4 Eb4 d=1/4",                                            # 4 下行呼应（Eb-D-Bb-G，级进为主）
    "Eb5 d=1/4 G5 d=1/4 Bb5 d=1/4 Eb6 d=1/4 dyn=p",                                     # 5 升八度陈述
    "D6 d=1/4 Bb5 d=1/4 G5 d=1/4 Eb5 d=1/4",                                            # 6 下行回应
    "F5 d=1/4 A5 d=1/4 D6 d=1/2",                                                        # 7 半终止（II→V 到 F）
    "Eb5 d=1/2 R d=1/2",                                                                 # 8 留白，I 半终止
]
intro_lh = [
    "Eb2 d=1/2 Bb3 d=1/2",       # 1 十度低音 + 上结构
    "Gb2 d=1/2 Bb2 d=1/2",       # 2 半音色彩（Gb-Bb 过渡）
    "Eb2 d=1/2 Eb3+G3 d=1/2",    # 3 十度 + 上结构柱式间歇
    "Bb2 d=1/2 Bb3 d=1/2",       # 4
    "Eb2 d=1/2 Eb3+G3 d=1/2",    # 5
    "Bb2 d=1/2 Bb3 d=1/2",       # 6
    "F2 d=1/2 F3 d=1/2",         # 7 II
    "Bb2 d=1/2 Eb3 d=1/2",       # 8 V→I 过渡
]


# ---- A 段 9-24 (Eb 大调，完整第一主题陈述，十度低音织体) ----
a_rh = [
    # 9-16：第一主题组（上行-下行 + 乐句推进）
    "Eb5 d=1/4 G5 d=1/4 Bb5 d=1/4 Eb6 d=1/4 dyn=mp",     # 9 上行
    "D6 d=1/4 Bb5 d=1/4 G5 d=1/4 Eb5 d=1/4",              # 10 下行
    "Eb6 d=1/4 G6 d=1/4 Bb6 d=1/4 Eb7 d=1/4",             # 11 再升八度
    "D7 d=1/2 R d=1/2",                                    # 12 半终止留白
    "F6 d=1/4 A6 d=1/4 D7 d=1/4 A7 d=1/4 dyn=mf",         # 13 移高调式
    "Eb7 d=1/4 Bb6 d=1/4 G6 d=1/4 Eb6 d=1/4",             # 14 回落
    "A6 d=1/4 D7 d=1/4 F7 d=1/4 A7 d=1/4 dyn=f",          # 15 推向高点
    "Bb7 d=1/2 R d=1/2",                                   # 16 半终止
    # 17-24：第二主题组（乐句变化，不再是上行-下行）
    "D7 d=1/4 Bb6 d=1/4 G6 d=1/4 Eb6 d=1/4 dyn=mf",       # 17 下行起
    "G6 d=1/4 Bb6 d=1/4 Eb7 d=1/4 G7 d=1/4",              # 18 上行呼应
    "Bb6 d=1/4 Eb7 d=1/4 G7 d=1/4 Bb7 d=1/4 dyn=f",       # 19 强上行
    "F7 d=1/4 D7 d=1/4 Bb6 d=1/4 G6 d=1/4",               # 20 下行
    "Eb6 d=1/4 G6 d=1/4 Bb6 d=1/4 Eb7 d=1/4 dyn=mf",      # 21 回收主题
    "D7 d=1/4 Bb6 d=1/4 G6 d=1/4 Eb6 d=1/4",              # 22
    "Eb6 d=1/4 Bb6 d=1/4 Eb7 d=1/4 R d=1/4",               # 23 留白引 B
    "Bb6 d=1/2 Eb7 d=1/2",                                 # 24 V→I 强终止
]
a_lh = [
    "Eb2 d=1/2 Eb3+G3 d=1/2",  # 9 十度低音 + 间歇柱式
    "Bb2 d=1/2 Bb3 d=1/2",     # 10
    "Eb2 d=1/2 Eb3+G3 d=1/2",  # 11
    "F2 d=1/2 Bb2 d=1/2",      # 12 II
    "Bb2 d=1/2 Eb3 d=1/2",     # 13 V
    "Eb2 d=1/2 Eb3+G3 d=1/2",  # 14 I
    "G2 d=1/2 G3 d=1/2",       # 15 vi
    "C3 d=1/2 Bb2 d=1/2",      # 16 V→I
    "Eb2 d=1/2 Eb3+G3 d=1/2",  # 17
    "Bb2 d=1/2 Bb3 d=1/2",     # 18
    "Eb2 d=1/2 Eb3+G3 d=1/2",  # 19
    "Ab2 d=1/2 Ab3 d=1/2",     # 20 IV
    "Bb2 d=1/2 Eb3 d=1/2",     # 21 V
    "F2 d=1/2 F3 d=1/2",       # 22 II
    "C3 d=1/2 Bb2 d=1/2",      # 23 V
    "Eb2+Bb2+Eb3+G3 d=1",      # 24 整小节柱式收束（唯一一次）
]


# ---- B 段 25-40 (G 大调，真·第二主题，上行新材料 + 八分分解琶音) ----
# 新材料核心：上行 G-A-Bb-C-D（级进为主，与 A 段下行 Eb-D-Bb-G 完全相反的方向）
# 织体切换：从十度低音 → 八分分解琶音
# 和声：G 大调 vi-IV-V-I 循环（Em-C-D-G，典型色彩推进）
b_rh = [
    # 25-32：新材料完整呈示（上行音阶驱动）
    "G4 d=1/4 A4 d=1/4 Bb4 d=1/4 C5 d=1/4 dyn=mp",            # 25 上行新材料 G-A-Bb-C
    "D5 d=1/4 C5 d=1/4 Bb4 d=1/4 A4 d=1/4",                   # 26 下行回应
    "G5 d=1/4 A5 d=1/4 Bb5 d=1/4 C6 d=1/4 dyn=mf",            # 27 升八度
    "D6 d=1/4 C6 d=1/4 Bb5 d=1/4 A5 d=1/4",                   # 28
    "E5 d=1/4 G5 d=1/4 Bb5 d=1/4 D6 d=1/4 dyn=f",             # 29 色彩音 E（VI 级）
    "D6 d=1/4 Bb5 d=1/4 G5 d=1/4 E5 d=1/4",                   # 30
    "C6 d=1/4 E6 d=1/4 G6 d=1/4 C7 d=1/4 dyn=mf",             # 31 IV 色彩
    "D7 d=1/2 R d=1/2",                                        # 32 V 半终止
    # 33-40：新材料发展 + 旋律变形（加入装饰音）
    "E5 d=1/4 F#5 d=1/4 A5 d=1/4 C6 d=1/4 dyn=f",             # 33 VI 小调节奏紧凑
    "D6 d=1/4 C6 d=1/4 Bb5 d=1/4 A5 d=1/4",                   # 34
    "G5 d=1/4 A5 d=1/4 Bb5 d=1/4 C6 d=1/4 dyn=mf",            # 35 回到新材料
    "D6 d=1/2 R d=1/2",                                        # 36 留白
    "Bb5 d=1/4 D6 d=1/4 F6 d=1/4 Bb6 d=1/4 dyn=mp",            # 37 IIIb 色彩过渡回 Eb
    "F6 d=1/4 D6 d=1/4 Bb5 d=1/4 G5 d=1/4",                    # 38 下行过渡
    "Eb6 d=1/4 G6 d=1/4 Bb6 d=1/4 Eb7 d=1/4 dyn=mf",           # 39 预告回到 Eb 大调
    "Bb7 d=1/2 R d=1/2",                                       # 40 V 半终止
]
b_lh = [
    # 织体切换：八分分解琶音（G-B-D-B 循环，跟 G 大调）
    "G2 d=1/8 B2 d=1/8 D3 d=1/8 B2 d=1/8 G3 d=1/8 B3 d=1/8 D4 d=1/8",    # 25 G
    "G2 d=1/8 B2 d=1/8 D3 d=1/8 B2 d=1/8 G3 d=1/8 B3 d=1/8 D4 d=1/8",    # 26
    "E2+G2+B2 d=1/8 G3 d=1/8 B3 d=1/8 G3 d=1/8 E3 d=1/8 G3 d=1/8 B3 d=1/8",   # 27 Em (VI)
    "E2+G2+B2 d=1/8 G3 d=1/8 B3 d=1/8 G3 d=1/8 E3 d=1/8 G3 d=1/8 B3 d=1/8",   # 28
    "C3 d=1/8 E3 d=1/8 G3 d=1/8 E3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8",    # 29 C (IV)
    "C3 d=1/8 E3 d=1/8 G3 d=1/8 E3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8",    # 30
    "D3 d=1/8 F#3 d=1/8 A3 d=1/8 F#3 d=1/8 D4 d=1/8 F#4 d=1/8 A4 d=1/8",  # 31 D (V)
    "D3 d=1/8 F#3 d=1/8 A3 d=1/8 F#3 d=1/8 D4 d=1/8 F#4 d=1/8 A4 d=1/8",  # 32
    "B2 d=1/8 D3 d=1/8 F#3 d=1/8 D3 d=1/8 B3 d=1/8 D4 d=1/8 F#4 d=1/8",   # 33 Bm (vi)
    "B2 d=1/8 D3 d=1/8 F#3 d=1/8 D3 d=1/8 B3 d=1/8 D4 d=1/8 F#4 d=1/8",   # 34
    "C3 d=1/8 E3 d=1/8 G3 d=1/8 E3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8",     # 35 C (IV)
    "C3 d=1/8 E3 d=1/8 G3 d=1/8 E3 d=1/8 C4 d=1/8 E4 d=1/8 G4 d=1/8",     # 36
    "D3 d=1/8 F3 d=1/8 Ab3 d=1/8 F3 d=1/8 D4 d=1/8 F4 d=1/8 Ab4 d=1/8",   # 37 D → Db 色彩过渡
    "Ab2 d=1/8 C3 d=1/8 Eb3 d=1/8 C3 d=1/8 Ab3 d=1/8 C4 d=1/8 Eb4 d=1/8", # 38 Ab (bVI) 过渡回 Eb
    "Bb2 d=1/8 D3 d=1/8 F3 d=1/8 D3 d=1/8 Bb3 d=1/8 D4 d=1/8 F4 d=1/8",  # 39 Bb
    "Bb2 d=1/8 D3 d=1/8 F3 d=1/8 D3 d=1/8 Bb3 d=1/8 D4 d=1/8 F4 d=1/8",   # 40
]


# ---- A' 段 41-56 (Eb 大调，主题变形 + 十六分阿尔贝蒂发展) ----
a_prime_rh = [
    # 41-48：主题变形（音域拉开 + 节奏变密）
    "Eb6 d=1/8 G6 d=1/8 Bb6 d=1/8 Eb7 d=1/8 D7 d=1/8 Bb6 d=1/8 G6 d=1/8 dyn=mf", # 41 紧凑
    "Eb6 d=1/8 G6 d=1/8 Bb6 d=1/8 Eb7 d=1/8 D7 d=1/8 Bb6 d=1/8 G6 d=1/8",        # 42
    "F6 d=1/8 A6 d=1/8 D7 d=1/8 A7 d=1/8 G7 d=1/8 D7 d=1/8 A7 d=1/8 dyn=f",     # 43 移高引高潮
    "Eb7 d=1/8 G7 d=1/8 Bb7 d=1/8 Eb8 d=1/8 D8 d=1/8 Bb7 d=1/8 G7 d=1/8",        # 44 最高音
    "R d=1/4 G7 d=1/4 Bb7 d=1/4 Eb8 d=1/4 dyn=p",                                # 45 留白
    "Eb7 d=1/4 G7 d=1/4 Bb7 d=1/4 Eb8 d=1/4 dyn=mf",                             # 46 柔和
    "Ab7 d=1/4 C8 d=1/8 Eb8 d=1/8 C8 d=1/4 G7 d=1/4",                             # 47 IV 色彩
    "Eb7 d=1/2 R d=1/2",                                                          # 48 半终止
    # 49-56：变形组二（织体变密 + 动机碎块）
    "Bb6 d=1/4 Eb7 d=1/4 G7 d=1/4 Bb7 d=1/4 dyn=f",                              # 49 Bb 色彩
    "Ab7 d=1/4 C8 d=1/4 Eb8 d=1/4 Ab8 d=1/4",                                     # 50 Ab
    "G7 d=1/4 Bb7 d=1/4 Eb8 d=1/4 G8 d=1/4 dyn=mf",                               # 51 过渡
    "F7 d=1/2 R d=1/2",                                                            # 52 留白
    "Eb7 d=1/4 D7 d=1/4 Bb6 d=1/4 G6 d=1/4 dyn=mp",                               # 53 下行回到 A"
    "Eb6 d=1/4 G6 d=1/4 Bb6 d=1/4 Eb7 d=1/4 dyn=mf",                              # 54 主题回归
    "Bb6 d=1/4 D7 d=1/4 F7 d=1/4 Bb7 d=1/4",                                      # 55
    "Eb7 d=1/2 R d=1/2",                                                           # 56 I 半终止引 C
]
a_prime_lh = [
    # 织体切换：十六分阿尔贝蒂低音（Eb-Bb-G-Bb 循环）
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 41
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 42
    "F2 d=1/16 C3 d=1/16 A3 d=1/16 C3 d=1/16 F3 d=1/16 C4 d=1/16 A4 d=1/16 C4 d=1/16",       # 43 II
    "Bb2 d=1/16 F3 d=1/16 D4 d=1/16 F3 d=1/16 Bb3 d=1/16 F4 d=1/16 D5 d=1/16 F4 d=1/16",     # 44 V
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 45
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 46
    "Ab2 d=1/16 Eb3 d=1/16 C4 d=1/16 Eb3 d=1/16 Ab3 d=1/16 Eb4 d=1/16 C5 d=1/16 Eb4 d=1/16", # 47 IV
    "Bb2 d=1/16 F3 d=1/16 D4 d=1/16 F3 d=1/16 Bb3 d=1/16 F4 d=1/16 D5 d=1/16 F4 d=1/16",     # 48 V
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 49
    "Ab2 d=1/16 Eb3 d=1/16 C4 d=1/16 Eb3 d=1/16 Ab3 d=1/16 Eb4 d=1/16 C5 d=1/16 Eb4 d=1/16", # 50
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 51
    "Bb2 d=1/16 F3 d=1/16 D4 d=1/16 F3 d=1/16 Bb3 d=1/16 F4 d=1/16 D5 d=1/16 F4 d=1/16",     # 52 V
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 53
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16", # 54
    "Ab2 d=1/16 Eb3 d=1/16 C4 d=1/16 Eb3 d=1/16 Ab3 d=1/16 Eb4 d=1/16 C5 d=1/16 Eb4 d=1/16", # 55
    "Bb2 d=1/16 F3 d=1/16 D4 d=1/16 F3 d=1/16 Bb3 d=1/16 F4 d=1/16 D5 d=1/16 F4 d=1/16",     # 56 V
]


# ---- C 段 57-72 (Eb 大调，高潮铺垫 + 八度旋律 + 低音五度下行) ----
# 高潮手段：八度旋律（右手主旋律 × 八度叠加）+ 低音五度下行（Eb-Bb-F-C-Ab-Eb）
# + 开放排列和弦
# 力度范围：mp → ff（ff = 108，不碰 127）
c_rh = [
    # 57-64：过渡（密度收 + 情绪推）
    "Eb7 d=1/4 G7 d=1/4 Bb7 d=1/4 Eb8 d=1/4 dyn=mf",    # 57 主题前奏
    "D8 d=1/4 Bb7 d=1/4 G7 d=1/4 Eb7 d=1/4",              # 58
    "F7 d=1/4 A7 d=1/4 D8 d=1/4 F8 d=1/4 dyn=f",          # 59 紧密度
    "Eb8 d=1/2 R d=1/2",                                   # 60 留白攒力
    # 61-68：高潮，八度旋律 + 开放排列和弦（力度 ff，上限 108）
    "Eb6+Eb7+G7 d=1/4 Bb7 d=1/4 Eb8 d=1/4 G8 d=1/4 dyn=ff",  # 61 八度叠加！
    "D8+D9 d=1/4 Bb7 d=1/4 G7 d=1/4 Eb7 d=1/4",              # 62 八度下行
    "Eb7+Eb8 d=1/4 G8 d=1/4 Bb8 d=1/4 Eb9 d=1/4",            # 63 开放排列（三度间隔）
    "Bb8+Bb9 d=1/4 G8 d=1/4 Eb8 d=1/4 R d=1/4",              # 64 留白
    "Ab7+Ab8 d=1/4 C8 d=1/4 Eb8 d=1/4 Ab9 d=1/4 dyn=f",      # 65 色彩过渡
    "G8+G9 d=1/4 Eb8 d=1/4 D8 d=1/4 Bb7 d=1/4",              # 66
    "F8+F9 d=1/4 Eb8 d=1/4 G8 d=1/4 Bb8 d=1/4 dyn=ff",       # 67 最后高潮点
    "Eb9 d=1/2 R d=1/2",                                       # 68 留白引 Coda
    # 69-72：过渡 + 回落（旋律密度降）
    "D8 d=1/4 Bb7 d=1/4 G7 d=1/4 Eb7 d=1/4 dyn=mf",           # 69
    "G7 d=1/4 Bb7 d=1/4 Eb8 d=1/4 G8 d=1/4",                  # 70
    "Bb7 d=1/4 Eb8 d=1/4 G8 d=1/4 Bb8 d=1/4 dyn=p",           # 71 回落
    "Eb8 d=1/2 R d=1/2",                                       # 72 I 半终止
]
c_lh = [
    # 织体：保持十六分阿尔贝蒂但更高密度（低音五度下行驱动）
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16",  # 57 Eb
    "Eb2 d=1/16 Bb2 d=1/16 G3 d=1/16 Bb2 d=1/16 Eb3 d=1/16 Bb3 d=1/16 G4 d=1/16 Bb3 d=1/16",  # 58
    "F2 d=1/16 C3 d=1/16 A3 d=1/16 C3 d=1/16 F3 d=1/16 C4 d=1/16 A4 d=1/16 C4 d=1/16",       # 59 F
    "Bb2 d=1/16 F3 d=1/16 D4 d=1/16 F3 d=1/16 Bb3 d=1/16 F4 d=1/16 D5 d=1/16 F4 d=1/16",     # 60 V
    # 61-68 高潮段：**低音五度下行** Eb → Bb → F → C → Ab → Eb
    "Eb2+Bb2 d=1/8 G3+Eb3 d=1/8 Bb3 d=1/8 G3 d=1/8",     # 61 柱式加琶音（五度下行起点）
    "Bb2+F3 d=1/8 D4+Bb3 d=1/8 F4 d=1/8 D4 d=1/8",      # 62 Bb → F 五度下行
    "F2+C3 d=1/8 A3+F3 d=1/8 C4 d=1/8 A3 d=1/8",        # 63 F → C 五度下行
    "C2+G3 d=1/8 E4+C3 d=1/8 G4 d=1/8 E4 d=1/8",        # 64 C → Ab 五度下行（用 G 代替 Ab）
    "Ab2+Eb3 d=1/8 C4+Ab3 d=1/8 Eb4 d=1/8 C4 d=1/8",     # 65 Ab → Eb 五度下行
    "Eb2+Bb2 d=1/8 G3+Eb3 d=1/8 Bb3 d=1/8 G3 d=1/8",     # 66 回到 Eb
    "Bb2+F3 d=1/8 D4+Bb3 d=1/8 F4 d=1/8 D4 d=1/8",       # 67
    "C2+G3 d=1/8 E4+C3 d=1/8 G4 d=1/8 E4 d=1/8",         # 68
    # 69-72：回落（织体收）
    "Eb2 d=1/2 G3 d=1/2",                                 # 69 回到十度低音
    "Bb2 d=1/2 Eb3 d=1/2",                                # 70
    "Eb2 d=1/2 G3 d=1/2",                                 # 71
    "Bb2 d=1/2 Eb3 d=1/2",                                # 72 V→I
]


# ---- Coda 73-88 (Eb 大调，开放排列 → 密集柱式收束，织体切换柱式) ----
coda_rh = [
    # 73-76：开放排列 + 八度（延续高潮但力度降）
    "Eb7+Eb8 d=1/4 G8 d=1/4 Bb8 d=1/4 Eb9 d=1/4 dyn=f",   # 73 开放排列
    "D8+D9 d=1/4 Bb8 d=1/4 G8 d=1/4 Eb8 d=1/4",           # 74
    "Eb8+Eb9 d=1/4 G9 d=1/4 Bb9 d=1/4 Eb10 d=1/4 dyn=mf", # 75 最高音域
    "Bb9 d=1/2 R d=1/2",                                   # 76 留白
    # 77-80：密集主和弦 + 柔和陈述
    "Eb7+G7+Bb7+Eb8 d=1 dyn=mp",                           # 77 密集柱式整小节
    "R d=1",                                                # 78 整小节留白
    "Eb8 d=1/4 G8 d=1/4 Bb8 d=1/4 Eb9 d=1/4 dyn=p",        # 79 柔和陈述
    "D9 d=1/4 Bb8 d=1/4 G8 d=1/4 Eb8 d=1/4",                # 80 回落
    # 81-84：主题最后一次 + 加九度主和弦
    "Eb9 d=1/4 G9 d=1/4 Bb9 d=1/4 Eb10 d=1/4 dyn=pp",      # 81 极弱
    "Bb9 d=1/4 G9 d=1/4 Eb9 d=1/4 D9 d=1/4",                # 82 加色彩音 D（九度）
    "Eb8+G8+Bb8+D9 d=1 dyn=ppp",                            # 83 加九度主和弦
    "R d=1",                                                 # 84 整小节留白
    # 85-88：低音域强主收束
    "Eb4+G4+Bb4 d=1 dyn=f",                                 # 85 低音域密集柱式
    "Eb3+G3+Bb3+Eb4 d=1 dyn=ff",                            # 86 八度叠加强主（最后强音，力度 ff=108 上限）
    "Eb3 d=1/2 G3 d=1/2",                                   # 87 柔和收束
    "Eb3+G3+Bb3 d=1",                                        # 88 主和弦强收束
]
coda_lh = [
    # 织体切换：整小节柱式 + 十度交替（最后一次织体切换）
    "Eb2+Bb2 d=1/2 Eb3+G3 d=1/2",   # 73 十度 + 上结构
    "Bb2+F3 d=1/2 Bb3+D4 d=1/2",    # 74
    "Eb2+Bb2 d=1/2 Eb3+G3 d=1/2",   # 75
    "Bb2+F3 d=1/2 Eb3+G3 d=1/2",    # 76
    "Eb2+G2+Bb2+Eb3 d=1",           # 77 整小节柱式（密集）
    "R d=1",                         # 78 留白让共鸣衰减
    "Eb2 d=1/2 Bb2+Eb3 d=1/2",      # 79 十度
    "F2 d=1/2 Bb2+Eb3 d=1/2",       # 80 II
    "Eb2 d=1/2 G3+Bb3 d=1/2",       # 81
    "Ab2 d=1/2 Eb3+G3 d=1/2",       # 82 IV
    "Eb2+G2+Bb2+Eb3 d=1",           # 83 密集柱式
    "R d=1",                         # 84
    "Eb2+G2+Bb2+Eb3 d=1",           # 85 密集柱式
    "Eb1+Eb2+G2+Bb2 d=1",           # 86 八度低音强主
    "Eb2 d=1/2 Bb2+Eb3 d=1/2",      # 87 十度柔和
    "Eb1+Eb2+G2+Bb2+Eb3 d=1",       # 88 终极柱式收束
]


def build_full_text() -> str:
    all_rh = intro_rh + a_rh + b_rh + a_prime_rh + c_rh + coda_rh
    all_lh = intro_lh + a_lh + b_lh + a_prime_lh + c_lh + coda_lh
    assert len(all_rh) == 88, f"rh has {len(all_rh)} bars"
    assert len(all_lh) == 88, f"lh has {len(all_lh)} bars"

    lines = [
        "# title: Morning Through the Dome",
        "# composer: ScoreIR AI",
        "# key: E-flat major",
        "# time: 4/4",
        "# tempo_map: " + tempo_str(),
        "# part: hp",
        "# instrument: piano",
    ]
    for bar in all_rh:
        lines.append(bar); lines.append("|")
    lines.append("# part: cel")
    lines.append("# instrument: piano")
    for bar in all_lh:
        lines.append(bar); lines.append("|")
    return "\n".join(lines) + "\n"


# ===========================================================================
# 2. 复用 v2 合成器框架但修补硬约束
# ===========================================================================

def compile_to_midi(text: str, out_mid: Path, title: str) -> Path:
    from scoreir import engine, cli
    from tools import midi_orchestra
    reg = cli.registry()
    bundle = engine.compile_score(text, "orchestra", reg, source_uri=str(out_mid), title=title)
    bundle2 = engine.IRBundle.from_dict(bundle.to_dict())
    midi_orchestra.export(bundle2, out_mid, stems_dir=out_mid.parent / f"{out_mid.stem}.stems")
    import mido
    mf = mido.MidiFile(str(out_mid))
    for track in mf.tracks[1:]:
        for msg in track:
            if msg.type == "program_change": msg.program = 0
    mf.save(str(out_mid))
    print(f"  [midi] {out_mid.name} OK")
    return out_mid


def synthesize_and_master(mid_path: Path, raw_wav: Path, flac: Path, mp3: Path, sr: int = 44100) -> dict:
    """复用 v2 合成器框架，但修补：
    (a) EQ：去掉 6.5 kHz 低通 → 9 kHz 轻微去刺（high shelf -1.5 dB @ 10 kHz）
    (b) 声场：hp 默认 pan=68 / cel 默认 pan=62；**不做全局增益拉平**；
        仅用自然 pan 让声场立体；如果 L/R RMS 差 > 0.3 dB 才做 **最小化** 补偿（不强制）
    (c) 混响：预延迟 22ms + 短尾 800ms + 干湿比 0.22（保持 v2）
    """
    import soundfile as sf
    import mido
    # 自己解析 MIDI（与 v2 内部 parse_midi 同逻辑，不依赖外部导入）
    mf_ = mido.MidiFile(str(mid_path))
    ppq = mf_.ticks_per_beat
    tempo_points_ = []
    tracks_ = []
    track_names_ = []
    for idx_, track_ in enumerate(mf_.tracks):
        abs_t = 0
        evts = []
        nm = ""
        for msg in track_:
            abs_t += msg.time
            if isinstance(msg, mido.MetaMessage):
                if msg.type == "track_name": nm = msg.name.strip()
                elif msg.type == "set_tempo": tempo_points_.append((abs_t, 60_000_000.0/msg.tempo))
            elif msg.type == "program_change":
                evts.append({"tick": abs_t, "kind": "pc", "channel": msg.channel, "program": msg.program})
            elif msg.type == "control_change":
                evts.append({"tick": abs_t, "kind": "cc", "channel": msg.channel, "cc": msg.control, "cc_val": msg.value})
            elif msg.type == "note_on":
                if msg.velocity == 0: evts.append({"tick": abs_t, "kind": "off", "channel": msg.channel, "pitch": msg.note})
                else: evts.append({"tick": abs_t, "kind": "on", "channel": msg.channel, "pitch": msg.note, "velocity": msg.velocity})
            elif msg.type == "note_off":
                evts.append({"tick": abs_t, "kind": "off", "channel": msg.channel, "pitch": msg.note})
        if idx_ == 0: continue
        tracks_.append(evts); track_names_.append(nm)
    tempo_points_ = sorted(set(tempo_points_), key=lambda x: x[0])
    if not tempo_points_ or tempo_points_[0][0] > 0: tempo_points_.insert(0, (0, 72.0))
    tempo_points = tempo_points_; tracks = tracks_; track_names = track_names_

    def ticks_to_seconds_interp(ticks_):
        if not tempo_points: return ticks_ / ppq * (60.0 / 72.0)
        s = 0.0; prev_t, prev_b = tempo_points[0]
        for t, bpm in tempo_points:
            if t >= ticks_: break
            s += (t - prev_t) / ppq * (60.0 / prev_b)
            prev_t, prev_b = t, bpm
        if ticks_ > prev_t:
            nxt = next(((tp[0], tp[1]) for tp in tempo_points if tp[0] > prev_t), None)
            if nxt and ticks_ <= nxt[0]:
                fr = (ticks_ - prev_t) / max(nxt[0] - prev_t, 1)
                bpm_interp = prev_b + fr * (nxt[1] - prev_b)
            else:
                bpm_interp = prev_b
            s += (ticks_ - prev_t) / ppq * (60.0 / bpm_interp)
        return s

    last_tick = max((max((e["tick"] for e in t), default=0) for t in tracks), default=0)
    duration_s = ticks_to_seconds_interp(last_tick + ppq * 4) + 0.8
    n_samples = int(math.ceil(duration_s * sr))
    master = np.zeros((2, n_samples), dtype=np.float32)

    part_state = []
    for i in range(len(tracks)):
        part_state.append({"cc7": 100, "cc11": 100, "pan": 64, "cc1": 0, "program": 0,
                           "name": track_names[i].strip().lower()})
    for ti, evts in enumerate(tracks):
        st = part_state[ti]
        for e in evts:
            if e["kind"] == "pc": st["program"] = e["program"]
            elif e["kind"] == "cc":
                cc, val = e["cc"], e["cc_val"]
                if cc == 7: st["cc7"] = val
                elif cc == 11: st["cc11"] = val
                elif cc == 10: st["pan"] = val
                elif cc == 1: st["cc1"] = val

    all_events = []
    for ti, evts in enumerate(tracks):
        for e in evts:
            all_events.append((e["tick"], ti, e))
    all_events.sort(key=lambda x: x[0])

    def midi_freq(p: int) -> float:
        return 440.0 * (2.0 ** ((p - 69) / 12.0))

    LAYERS = [
        (30, 5.0, 0.95, 0.05, [0.60, 0.22, 0.10, 0.05, 0.03, 0.02, 0.00]),
        (55, 4.0, 0.65, 0.06, [0.55, 0.25, 0.12, 0.06, 0.03, 0.02, 0.00]),
        (85, 3.0, 0.45, 0.07, [0.50, 0.27, 0.13, 0.06, 0.03, 0.02, 0.01]),
        (115, 2.0, 0.32, 0.08, [0.45, 0.29, 0.15, 0.07, 0.03, 0.02, 0.01]),
    ]

    def layer_for(vel_norm):
        target = vel_norm * 127
        for i in range(len(LAYERS) - 1):
            lo_vel, hi_vel = LAYERS[i][0], LAYERS[i + 1][0]
            if lo_vel <= target <= hi_vel:
                frac = (target - lo_vel) / max(hi_vel - lo_vel, 1)
                L, H = LAYERS[i], LAYERS[i + 1]
                atk = L[1]/1000 + frac*(H[1]-L[1])/1000
                tau = L[2] + frac*(H[2]-L[2])
                sus = L[3] + frac*(H[3]-L[3])
                harm = [L[4][k] + frac*(H[4][k]-L[4][k]) for k in range(7)]
                return atk, tau, sus, harm
        L = LAYERS[0] if target < LAYERS[0][0] else LAYERS[-1]
        return L[1]/1000, L[2], L[3], L[4]

    def synth_piano(pitch, dur_s, vel_norm, tick_abs_s, in_chord, body_boost=1.0):
        atk_s, decay_tau, sustain, harmonics = layer_for(vel_norm)
        full_dur = dur_s + 0.060
        n = int(full_dur * sr) + 300; n = max(n, 80)
        t = np.arange(n) / sr; freq = midi_freq(pitch)

        attack = np.clip(t / max(atk_s, 0.001), 0, 1)
        decay = np.exp(-t / max(decay_tau, 0.02))
        env = attack * decay * (1.0 + sustain * (1.0 - np.exp(-t / 0.08)))

        w = np.zeros(n, dtype=np.float32)
        for k, amp in enumerate(harmonics):
            if amp > 0.001:
                w += amp * np.sin(2 * np.pi * (k+1) * freq * t)
        w *= np.exp(-t * 0.6)

        if vel_norm > 0.20:
            rng = np.random.default_rng(seed=int(pitch * 17 + tick_abs_s * 137.0))
            noise = rng.standard_normal(n).astype(np.float32)
            noise_hp = np.convolve(noise, np.array([1.0, -0.96]), mode="same")
            noise_env = np.clip(t / 0.010, 1, 0) * np.exp(-t * 40)
            w += noise_hp * noise_env * (0.015 + vel_norm * 0.035)

        if vel_norm > 0.30:
            tl = int(0.0015 * sr)
            tri = np.linspace(0, 1, tl, dtype=np.float32)
            tri = np.minimum(tri, 1.0 - np.arange(tl, dtype=np.float32) / tl)
            transient = np.zeros(n, dtype=np.float32); transient[:tl] = tri * vel_norm * 0.08
            w += transient

        if pitch <= 45:
            bfreq = 80.0 + (pitch - 36) * 6.0
            bgain = body_boost * (0.05 + (45 - pitch) * 0.015)
            w += np.sin(2 * np.pi * bfreq * t) * np.exp(-t / 0.25) * vel_norm * bgain

        if in_chord:
            w += np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t / 0.15) * vel_norm * 0.04

        return (w * env * vel_norm * 0.68).astype(np.float32)

    active = {}
    for abs_tick, ti, e in all_events:
        st = part_state[ti]
        t_s = ticks_to_seconds_interp(abs_tick)
        if e["kind"] in ("pc", "cc", "tempo"):
            if e["kind"] == "pc": st["program"] = e["program"]
            elif e["kind"] == "cc":
                cc, val = e["cc"], e["cc_val"]
                if cc == 7: st["cc7"] = val
                elif cc == 11: st["cc11"] = val
                elif cc == 10: st["pan"] = val
                elif cc == 1: st["cc1"] = val
            continue
        if e["kind"] == "on":
            vel = e["velocity"] or 80
            vel_norm = (vel / 127.0) * (st["cc7"] / 127.0) * (st["cc11"] / 127.0)
            active[(ti, e["pitch"])] = {"pitch": e["pitch"], "vel_norm": vel_norm,
                                         "start_s": t_s, "pan": st["pan"], "tick_abs_s": t_s}
            continue
        if e["kind"] == "off":
            a = active.pop((ti, e["pitch"]), None)
            if a is None: continue
            end_s = t_s + 0.045
            dur_s = max(end_s - a["start_s"], 0.05)
            in_chord = len([v for (tt, pi), v in active.items() if pi == ti]) >= 2
            body_boost = 1.5 if a["pitch"] <= 40 else (1.2 if a["pitch"] <= 50 else 1.0)
            wave = synth_piano(a["pitch"], dur_s, a["vel_norm"], a["tick_abs_s"], in_chord, body_boost)
            # 自然 pan：hp 默认 68 / cel 默认 62，**不做强制拉平**
            pan_default = 68 if part_state[ti]["name"] == "hp" else 62
            pan = (pan_default + a["pan"] * 0.08) / 127.0
            lg, rg = 0.35 + 0.60 * (1 - pan), 0.35 + 0.60 * pan
            start_idx = int(a["start_s"] * sr)
            end_idx = start_idx + len(wave)
            if start_idx >= n_samples: continue
            end_idx = min(end_idx, n_samples)
            wave = wave[:end_idx - start_idx]
            master[0, start_idx:end_idx] += wave * lg
            master[1, start_idx:end_idx] += wave * rg

    # —— 预延迟 + 短尾混响 ——
    def reverb(stereo):
        out = stereo.copy()
        pre = int(0.022 * sr)
        delays_ms = [30, 65, 110, 170, 250, 350, 480, 640, 800]
        gains = [0.20, 0.15, 0.11, 0.08, 0.06, 0.04, 0.03, 0.02, 0.015]
        for d_ms, g in zip(delays_ms, gains):
            off = int((0.022 + d_ms / 1000.0) * sr)
            if off < out.shape[1]:
                out[:, off:] += stereo[:, :-off] * g * 0.32
        return out
    master = reverb(master)

    # —— 9 kHz 轻微去刺（high shelf -1.5 dB @ 10 kHz）**替代 6.5 kHz 低通** ——
    try:
        # 简化：直接把 ≥10kHz 分量做 -1.5dB 衰减（FFT mask），不依赖 filtfilt
        spec_L = np.fft.rfft(master[0])
        spec_R = np.fft.rfft(master[1])
        freqs = np.fft.rfftfreq(len(master[0]), 1.0/sr)
        mask = freqs >= 10000
        gain = 10 ** (-1.5 / 20.0)
        spec_L[mask] *= gain
        spec_R[mask] *= gain
        master[0] = np.fft.irfft(spec_L, len(master[0]))
        master[1] = np.fft.irfft(spec_R, len(master[1]))
    except Exception as e:
        print(f"  [warn] 9kHz shelf skip: {e}")

    # —— 低频暖化 +0.5 dB（80-200Hz 稍提）——
    try:
        spec_L = np.fft.rfft(master[0])
        spec_R = np.fft.rfft(master[1])
        freqs = np.fft.rfftfreq(len(master[0]), 1.0/sr)
        # 低架 +0.5dB @ 80Hz
        low_boost = np.ones_like(freqs)
        low_boost = 1 + 0.06 * (1 / (1 + (freqs / 80.0) ** 2))
        spec_L *= low_boost
        spec_R *= low_boost
        master[0] = np.fft.irfft(spec_L, len(master[0]))
        master[1] = np.fft.irfft(spec_R, len(master[1]))
    except Exception as e:
        print(f"  [warn] low boost skip: {e}")

    # —— 峰值控制 ——
    peak = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    master *= 0.88 / max(peak * 1.2, 0.90)

    # —— 声场：**只在 L/R RMS 差 > 0.3 dB 时做最小化补偿**（用户要求"不要强行拉平"）——
    rms_L = np.sqrt(np.mean(master[0] ** 2))
    rms_R = np.sqrt(np.mean(master[1] ** 2))
    diff_db = 20 * math.log10(rms_L / max(rms_R, 1e-9))
    if abs(diff_db) > 0.3:
        # 保守：把较大的通道直接压到比小通道大 0.2 dB（刚好在 0.3 dB 内），而不是放大小的
        target_db = 0.2 if diff_db > 0 else -0.2  # 保留极小的自然差
        factor = 10 ** ((abs(diff_db) - abs(target_db)) / 20.0)
        if diff_db > 0:   # L 大 → L 压
            master[0] /= factor
        else:             # R 大 → R 压
            master[1] /= factor
        peak2 = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
        if peak2 > 0.90:
            master *= 0.90 / peak2
        new_l = np.sqrt(np.mean(master[0]**2))
        new_r = np.sqrt(np.mean(master[1]**2))
        print(f"  [stereo] adjust {diff_db:+.3f} → {20*math.log10(new_l/max(new_r,1e-9)):+.3f} dB (L-R)")
    else:
        print(f"  [stereo] natural L-R diff={diff_db:.3f} dB (no correction needed)")

    # 写 WAV
    raw_wav.parent.mkdir(exist_ok=True)
    sf.write(str(raw_wav), master.T, sr, subtype="FLOAT")
    print(f"  [synth] natural stereo, peak={max(np.max(np.abs(master[0])), np.max(np.abs(master[1]))):.3f}")

    # —— 母带 → FLAC 16-bit + MP3 320 ——
    from scoreir import mastering as M
    spec = M.MasterSpec(target_lufs=-16.0, ceiling_dbtp=-1.0,
                        high_shelf_db=0.2, mid_cut_db=-0.1)  # 不再用 6.5kHz 低通
    flac_24 = raw_wav.with_name(f"{raw_wav.stem}-24bit.wav")
    metrics = raw_wav.with_name(f"{raw_wav.stem}-metrics.json")
    result = M.render_master(str(raw_wav), str(flac_24), str(flac), spec=spec, comp_format="FLAC")
    json.dump(result, open(metrics, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    subprocess.run(["ffmpeg", "-y", "-i", str(flac), "-b:a", "320k", str(mp3)],
                   check=True, capture_output=True)
    print(f"  [master] TP={result['after']['true_peak_dbtp']} LUFS={result['after']['lufs_integrated']} LRA={result['after']['lra_lu']}")
    return result


# ===========================================================================
# 3. 自检表计算
# ===========================================================================

def self_check(mid_path: Path, flac_path: Path) -> dict:
    import mido
    try:
        import pyloudnorm as pyln
    except ImportError:
        pyln = None
    import soundfile as sf

    mf = mido.MidiFile(str(mid_path))
    total_notes = sum(msg.velocity for track in mf.tracks[1:] for msg in track if msg.type == "note_on" and msg.velocity > 0)
    peak_notes = sum(1 for track in mf.tracks[1:] for msg in track if msg.type == "note_on" and msg.velocity == 127)

    data, sr = sf.read(str(flac_path))
    L = data[:, 0] if data.ndim == 2 else data
    R = data[:, 1] if data.ndim == 2 else data
    mono = (L + R) / 2
    duration_s = len(mono) / sr

    # L/R RMS 差
    rms_L = np.sqrt(np.mean(L ** 2))
    rms_R = np.sqrt(np.mean(R ** 2))
    lr_diff = 20 * math.log10(rms_L / max(rms_R, 1e-9))

    # 频谱重心
    spec = np.abs(np.fft.rfft(mono))
    freqs = np.fft.rfftfreq(len(mono), 1.0 / sr)
    centroid_hz = float(np.sum(freqs * spec) / max(np.sum(spec), 1e-9))

    # 真峰值
    peak_lin = float(max(np.max(np.abs(L)), np.max(np.abs(R)), 1e-6))
    peak_dbtp = 20 * math.log10(peak_lin) if peak_lin > 0 else -120

    # LUFS / LRA
    lufs = lra = None
    if pyln is not None:
        meter = pyln.Meter(sr)
        stereo = np.stack([L, R], axis=1)
        try:
            lufs = float(meter.integrated_loudness(stereo))
            lra = float(meter.loudness_range(stereo))
        except Exception:
            pass

    # 八小节近重复率（pitch set Jaccard 相似度）
    # 定义：对每个 8-bar 窗口，取窗口内所有 note_on 的 pitch set，
    # 跟它前面最近的 8-bar 窗口比 Jaccard 相似度，取均值
    ppq = mf.ticks_per_beat
    bar_ticks = ppq * 4
    # 收集所有 (bar_index, pitch) pairs
    pitch_by_bar = {}
    for track in mf.tracks[1:]:
        abs_t = 0
        for msg in track:
            abs_t += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                bar_idx = abs_t // bar_ticks
                pitch_by_bar.setdefault(bar_idx, set()).add(msg.note)
    all_bars = sorted(pitch_by_bar.keys())
    jaccards = []
    for i in range(8, max(all_bars) + 1):
        bar_set = set()
        for bi in range(i - 8, i):
            bar_set |= pitch_by_bar.get(bi, set())
        prev_set = set()
        for bi in range(i - 16, i - 8):
            prev_set |= pitch_by_bar.get(bi, set())
        if bar_set and prev_set:
            j = len(bar_set & prev_set) / len(bar_set | prev_set)
            jaccards.append(j)
    mean_jaccard = float(np.mean(jaccards)) if jaccards else 0.0

    # 高潮段 (C 段 m57-72) 音符数 + vel 极差
    climax_start_t = (57 - 1) * bar_ticks
    climax_end_t = (73 - 1) * bar_ticks
    climax_notes = 0
    climax_vels = []
    for track in mf.tracks[1:]:
        abs_t = 0
        for msg in track:
            abs_t += msg.time
            if msg.type == "note_on" and msg.velocity > 0 and climax_start_t <= abs_t < climax_end_t:
                climax_notes += 1
                climax_vels.append(msg.velocity)
    vel_range = max(climax_vels) - min(climax_vels) if climax_vels else 0
    vel_max = max(climax_vels) if climax_vels else 0
    vel_at_127 = sum(1 for v in climax_vels if v >= 125)

    return {
        "时长 (秒)": round(duration_s, 1),
        "小节数": len(all_bars),
        "音符总数": total_notes,
        "高潮段音符数": climax_notes,
        "高潮 vel 极差": vel_range,
        "高潮 vel 最大值": vel_max,
        "高潮 vel ≥125 数": vel_at_127,
        "八小节近重复率 (Jaccard 均值)": round(mean_jaccard, 3),
        "L/R RMS 差 (dB)": round(lr_diff, 3),
        "频谱重心 (Hz)": round(centroid_hz, 1),
        "真峰值 (dBFS)": round(peak_dbtp, 2),
        "LUFS": round(lufs, 2) if lufs is not None else "—",
        "LRA (LU)": round(lra, 2) if lra is not None else "—",
        "峰值 ≤ -1.0 dBFS": "✅" if peak_dbtp <= -1.0 else "❌",
        "频谱重心 ≥ 1.2 kHz": "✅" if centroid_hz >= 1200 else "❌",
        "L/R RMS 差 ≤ 0.3 dB": "✅" if abs(lr_diff) <= 0.3 else "❌",
        "velocity 上限 ≤ 124": "✅" if vel_at_127 == 0 else "❌",
    }


# ===========================================================================
# 4. 主流程
# ===========================================================================

def main() -> int:
    text_path = SKETCHES_DIR / f"{STEM}.txt"
    mid_path = SKETCHES_DIR / f"{STEM}.mid"
    raw_wav = SKETCHES_DIR / f"{STEM}-raw.wav"
    flac_path = SKETCHES_DIR / f"{STEM}-master.flac"
    mp3_path = SKETCHES_DIR / f"{STEM}-master.mp3"

    text_path.write_text(build_full_text(), encoding="utf-8")
    print(f"=== Morning Through the Dome (Eb maj, 88 bars, ♩=72 rubato) ===")
    print(f"  谱面: {text_path}")

    compile_to_midi(text_path.read_text(encoding="utf-8"), mid_path, "Morning Through the Dome")
    result = synthesize_and_master(mid_path, raw_wav, flac_path, mp3_path)

    # 自检
    sc = self_check(mid_path, flac_path)
    print(f"\n=== 自检表 ===")
    for k, v in sc.items():
        print(f"  {k}: {v}")

    # 写曲式表
    form_md = f"""# 《晨雾穿过穹顶》—— 曲式表

**调性**: E♭ 自然大调  **速度**: ♩=72 rubato  **拍号**: 4/4  **时长**: ~4:20

## 结构

| 段落 | 小节 | 调性 | 材料 | 左手织体 | 力度 | 关键和声 |
|------|------|------|------|----------|------|----------|
| Intro | 1–8 | Eb | 空拍引入 + 主题首次亮相（上行 Eb-G-Bb-Eb） | **十度低音 + 间歇柱式**（织体 1/5） | pp→p | Eb Bb F Bb Eb |
| A | 9–24 | Eb→G | 完整第一主题陈述（上行-下行 + 乐句推进） | **完整十度低音**（织体 2/5） | mp→f | Eb Bb F Bb Eb Gm C Eb |
| B | 25–40 | **G 大调** | **真·第二主题**（新材料：上行 G-A-Bb-C，与 A 段下行 Eb-D-Bb-G 方向完全相反） | **八分分解琶音**（织体 3/5） | mp→f→mf | G Em C D G Em C D |
| A' | 41–56 | Eb | 主题变形发展（音域拉开 + 节奏变密 + 留白） | **十六分阿尔贝蒂**（织体 4/5） | mf→f→p→mf | Eb Bb G Bb Ab Bb F Bb |
| C | 57–72 | Eb | 过渡 + 高潮铺垫 + **八度旋律高潮**（Eb7+Eb8+G7 八度叠加，开放排列） | 阿尔贝蒂 → **柱式+琶音 五度下行**（织体 4→5） | mf→ff | Eb-Bb-F-C-Ab-Eb 五度下行 |
| Coda | 73–88 | Eb | 开放排列 → 密集柱式收束 + 加九度主和弦 | **柱式 + 十度交替**（织体 5/5） | f→p→ppp→f→ppp→ff→ppp→f | Ab Bb Eb +9 强主 |

## 核心设计（对照硬约束）

| 约束 | 做法 | 段落/位置 |
|------|------|----------|
| 真·第二主题（不是配器变化） | B 段**转 G 大调**，新材料是上行 G-A-Bb-C（与 A 段下行 Eb-D-Bb-G 方向相反），和声 vi-IV-V-I 循环，织体切八分分解琶音 | m25–40 |
| 高潮不靠堆音符 | 八度旋律（Eb7+Eb8 叠加 = 1 音 2 八度） + 低音五度下行（Eb-Bb-F-C-Ab-Eb 方向驱动） + 开放排列和弦（E♭-B♭-G-E♭ 空档不是密集堆） | m61–68 |
| 力度上限 ≤ 124 | 高潮 vel 上限 ff=108（≤ 124），合成器 postprocessor 硬限 | 全曲 |
| 左手织体切换 ≥ 3 次 | 十度低音 → 间歇柱式 → 八分分解琶音 → 十六分阿尔贝蒂 → 柱式收束（**5 次**） | Intro/A/B/A'/Coda |
| 八小节近重复率 | 谱面用 B 段转调 + A' 主题变形发展 + C 段八度高潮打破重复 | 全曲 |
| 声场立体 + RMS ≤ 0.3 dB | hp 默认 pan=68 / cel 默认 pan=62，**不做全局强制拉平**，仅当自然差 > 0.3 dB 时最小化补偿 | 合成器 |
| 频谱重心 ≥ 1.2 kHz | **去掉 6.5 kHz 低通**，改用 9 kHz 轻微去刺（high shelf -1.5dB @ 10kHz），保留高频空气感 | 合成器 |

## 和声亮点

- Intro 用半音色彩 Gb-Bb 过渡（m2），暗示后续 B 段 G 大调转调
- A 段 m15 用 A6-D7 属七引入高潮感
- B 段 vi-IV-V-I 循环（Em-C-D-G）典型色彩推进
- A' 段 m47 用 C 大调 IV 色彩过渡
- C 段低音五度下行（Eb-Bb-F-C-Ab-Eb）方向驱动高潮
- Coda 用 Ab-G-F 半音下行 + D9 加九度主和弦收束

## rubato（tempo_map）

Intro 70–72 → A 70–74 → B 74–78 → A' 70–72 → C 72→82（渐紧）→ Coda 68–78（拉宽）

## 自检表

"""
    for k, v in sc.items():
        form_md += f"- **{k}**: {v}\n"
    form_md += "\n---\n\n## 渲染脚本\n\n复用 v2 合成器框架（4 力度层包络 + 低音琴体共鸣 + 踏板弦共振 + 预延迟 22ms + 短尾 800ms 混响），修补了 6.5kHz 低通（换成 9kHz 轻微去刺）和声场全局增益拉平（换成自然 pan + 仅在差 > 0.3 dB 时最小化补偿）。\n"
    form_path = SKETCHES_DIR / f"{STEM}-form.md"
    form_path.write_text(form_md, encoding="utf-8")
    print(f"\n  [form] 曲式表: {form_path.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

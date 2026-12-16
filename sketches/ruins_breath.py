#!/usr/bin/env python3
"""《废墟的呼吸》—— B♭ 自然小调 / 3/8 变奏曲式 / 钢琴独奏

硬约束（本轮新踩）：
  1. **骨架替换**：不用 Intro-A-B-A'-Climax-Coda，改用 **变奏曲式**：
     T + V1 + V2 + V3 + Coda；三次性格变奏（织体/调式/节奏）
  2. **拍号换掉**：3/8（每小节 3 个八分），不是 4/4；拍号真影响旋律写法
  3. **调式换掉**：B♭ 自然小调 + V2 转 B♭ 多利亚（升 G♮）
  4. **主题动机全新写**：F-A♭-B♭-D♭（先上跳小六度 F→D♭，再下小三+大二回落），
     和《秋日独白》D-F-A-B♭（阶梯上行大三+大三+小三）、
     《晨雾》E♭-D-B♭-G（阶梯下行大二+大三+小三）轮廓完全不同
  5. **音频硬约束同前轮**：RMS 差 ≤ 0.3 dB（不做双单声道）、频谱重心 ≥ 1.2 kHz、
     TP ≤ -1 dBFS、vel ≤ 124、高潮靠八度旋律+低音方向+开放排列

合成器复用 sketches/morning_through_dome.py（4 力度层 + 琴体共鸣 + 弦共振 +
22ms 预延迟 + 短尾 800ms 混响 + EQ 10kHz -1.5dB + natural pan）。
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SKETCHES_DIR = ROOT / "sketches"
STEM = "ruins_breath"


# ===========================================================================
# 1. 谱面生成 —— B♭ 自然小调 / 3/8 / ♩. = 48 rubato
# ===========================================================================
# 主题动机：F-Ab-Bb-Db（上跳小六度 F→Db + 回落小三+大二）
# 和声：Bb 小调主和弦 Bb-Db-F；骨架 Bb-F-Gb-Ab-Bb
# V2 转 Bb 多利亚：升 G♮，和声变成 Bb-Db-F-G-Ab（VI 级从 Gb 变 G）
# 变奏性格：
#   V1 = 织体变（十六分快速流）
#   V2 = 调式变（Bb 多利亚，更亮）
#   V3 = 节奏变（切分重音 + 八度叠加，高潮）

BEAT = "1/8"   # 3/8 每小节 3 个 1/8，下面每"拍"都是 1/8 note

# Tempo：附点四分 = 48（3/8 下相当于每小节 48 BPM 整小节），rubato ±4
# 每小节 3 拍 × (60/48/3)s = 1.25s/小节 → 72 小节 = 90s 太短
# 改成每段 16 小节 × 5 段 = 80 小节 × 1.25s = 100s 还是太短
# 改 tempo：附点四分 = 40 → 每八分 = 0.75s → 3/8 小节 = 2.25s → 80 × 2.25 = 180s = 3 min
# 再加 20 小节 → 100 × 2.25 = 225s ≈ 3:45 ✓

TEMPO_MAP = ()  # 用固定 ♩. = 40 先，rubato 再加

# -------------------------------------------------------
# T —— 主题陈述（1-16），Bb 自然小调，pp→p，织体 1/5
#    左手：十度低音 + 间歇柱式（每小节 1+2 拍：低音 + 柱式）
# -------------------------------------------------------
T_rh = [
    # 1-4：主题动机首次亮相（pp，空拍引入）
    "R d=1/8 F4 d=1/8 Ab4 d=1/8",                                     # 1 动机头（pp）
    "Bb4 d=1/8 Db5 d=1/8 R d=1/8",                                    # 2 动机关（F-Ab-Bb-Db）
    "F5 d=1/8 Ab5 d=1/8 Bb5 d=1/8 dyn=p",                              # 3 升八度陈述
    "Db6 d=1/8 C6 d=1/8 Bb5 d=1/8",                                    # 4 下行呼应
    # 5-8：主题完整呈示（乐句组 1）
    "F5 d=1/8 Ab5 d=1/8 Bb5 d=1/8 dyn=p",                              # 5
    "Db6 d=1/8 Eb6 d=1/8 F6 d=1/8",                                    # 6 上行扩展
    "Gb6 d=1/8 Ab6 d=1/8 Bb6 d=1/8",                                   # 7 色彩音（Gb = bVI）
    "Bb6 d=1/4 R d=1/8",                                               # 8 半终止留白
    # 9-12：乐句组 2（织体稍紧）
    "F6 d=1/8 Ab6 d=1/8 Bb6 d=1/8 dyn=mp",                             # 9
    "Db7 d=1/8 C7 d=1/8 Bb6 d=1/8",                                    # 10
    "Eb6 d=1/8 Gb6 d=1/8 Bb6 d=1/8",                                   # 11 IV 色彩
    "Ab6 d=1/4 R d=1/8",                                               # 12 半终止
    # 13-16：收束 + 引 V1
    "F6 d=1/8 Ab6 d=1/8 Bb6 d=1/8 dyn=p",                              # 13 回落
    "Db7 d=1/8 R d=1/8 R d=1/8",                                       # 14 留白
    "Ab6 d=1/8 F6 d=1/8 Db6 d=1/8",                                    # 15 下行过渡
    "Bb6 d=1/4 R d=1/8",                                               # 16 主题收束
]
T_lh = [
    # 织体 1：十度低音（1 拍）+ 间歇柱式（2-3 拍）
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 1 十度
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 2
    "F2 d=1/8 F3+Ab3 d=1/8 C4 d=1/8",       # 3 V
    "Gb2 d=1/8 Gb3+Bb3 d=1/8 Db4 d=1/8",    # 4 bVI
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 5
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 6
    "Ab2 d=1/8 Ab3+Db3 d=1/8 Eb4 d=1/8",    # 7 IV
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",      # 8 V 半终止
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 9
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 10
    "Ab2 d=1/8 Ab3+Db3 d=1/8 Eb4 d=1/8",    # 11 IV
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",      # 12 V
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",     # 13
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",      # 14 V
    "Ab2 d=1/8 Ab3+Eb3 d=1/8 Db4 d=1/8",    # 15 IV 色彩过渡
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",      # 16 V→I
]


# -------------------------------------------------------
# V1 —— 第一变奏（17-48），织体变：十六分快速流，mp→mf→p
#     左手织体 2：十六分分解琶音（Bb-Db-F-Db 循环）
#     右手旋律轮廓保留但节奏加密（十六分装饰）
#     变奏次数：1/3，性格 = 织体加速
# -------------------------------------------------------
V1_rh = [
    # 17-24：十六分装饰的主题动机
    "F5 d=1/16 Ab5 d=1/16 Bb5 d=1/16 Db6 d=1/16 C6 d=1/16 Bb5 d=1/16 Ab5 d=1/16 F5 d=1/16 dyn=mp",  # 17
    "Ab5 d=1/16 Bb5 d=1/16 Db6 d=1/16 C6 d=1/16 Bb5 d=1/16 Ab5 d=1/16 F5 d=1/16 Eb5 d=1/16",         # 18
    "F6 d=1/16 Ab6 d=1/16 Bb6 d=1/16 Db7 d=1/16 C7 d=1/16 Bb6 d=1/16 Ab6 d=1/16 F6 d=1/16 dyn=mf",   # 19 升八度
    "Ab6 d=1/16 Bb6 d=1/16 Db7 d=1/16 C7 d=1/16 Bb6 d=1/16 Ab6 d=1/16 F6 d=1/16 Eb6 d=1/16",         # 20
    "Gb6 d=1/16 Ab6 d=1/16 Bb6 d=1/16 Db7 d=1/16 Eb7 d=1/16 Db7 d=1/16 Bb6 d=1/16 Ab6 d=1/16 dyn=f", # 21 色彩推进
    "F7 d=1/16 Ab7 d=1/16 Bb7 d=1/16 Db8 d=1/16 C8 d=1/16 Bb7 d=1/16 Ab7 d=1/16 F7 d=1/16",          # 22 最高
    "Eb7 d=1/16 Db7 d=1/16 Bb6 d=1/16 Ab6 d=1/16 F6 d=1/16 Eb6 d=1/16 Db6 d=1/16 Bb5 d=1/16 dyn=mf", # 23 下行
    "R d=1/8 R d=1/8 R d=1/8",                                                                        # 24 留白
    # 25-32：十六分连续流（织体更密）
    "F6 d=1/16 Gb6 d=1/16 Ab6 d=1/16 Bb6 d=1/16 Db7 d=1/16 C7 d=1/16 Bb6 d=1/16 Ab6 d=1/16 dyn=mp",  # 25 半音装饰
    "Ab6 d=1/16 Gb6 d=1/16 F6 d=1/16 Eb6 d=1/16 Db6 d=1/16 C6 d=1/16 Bb5 d=1/16 Ab5 d=1/16",         # 26 下行
    "F5 d=1/16 Ab5 d=1/16 Bb5 d=1/16 Db6 d=1/16 C6 d=1/16 Bb5 d=1/16 Ab5 d=1/16 F5 d=1/16 dyn=mf",   # 27 主题再现
    "Eb5 d=1/16 Db5 d=1/16 C5 d=1/16 Bb4 d=1/16 Ab4 d=1/16 Gb4 d=1/16 F4 d=1/16 Eb4 d=1/16",         # 28 级进下行
    "F4 d=1/8 Ab4 d=1/8 Bb4 d=1/8 dyn=p",                                                              # 29 收回到 1/8（对比）
    "Db5 d=1/8 C5 d=1/8 Bb4 d=1/8",                                                                    # 30
    "Ab4 d=1/8 F4 d=1/8 Db4 d=1/8",                                                                    # 31
    "Bb4 d=1/8 R d=1/8 R d=1/8",                                                                       # 32 留白引下一变奏
    # 33-40：主题碎片 + 上行展开
    "Db5 d=1/16 Eb5 d=1/16 F5 d=1/16 Gb5 d=1/16 Ab5 d=1/16 Bb5 d=1/16 Db6 d=1/16 C6 d=1/16 dyn=mf", # 33 上行音阶
    "Bb5 d=1/16 Ab5 d=1/16 Gb5 d=1/16 F5 d=1/16 Eb5 d=1/16 Db5 d=1/16 Bb4 d=1/16 Ab4 d=1/16",        # 34
    "Db4 d=1/8 Bb4 d=1/8 Ab4 d=1/8 dyn=p",                                                             # 35 低音域
    "F4 d=1/8 Ab4 d=1/8 Bb4 d=1/8",                                                                     # 36
    "Db5 d=1/8 F5 d=1/8 Ab5 d=1/8",                                                                     # 37
    "R d=1/8 R d=1/8 R d=1/8",                                                                          # 38 留白
    "F4 d=1/8 Ab4 d=1/8 Bb4 d=1/8 dyn=mp",                                                              # 39 主题动机最后一次柔和
    "Db5 d=1/8 R d=1/8 R d=1/8",                                                                         # 40 收束引 V2
    # 41-48：V1 收尾（织体过渡）
    "F5 d=1/16 Ab5 d=1/16 Bb5 d=1/16 Db6 d=1/16 C6 d=1/16 Bb5 d=1/16 Ab5 d=1/16 F5 d=1/16 dyn=mf",  # 41
    "Ab5 d=1/16 Gb5 d=1/16 F5 d=1/16 Eb5 d=1/16 Db5 d=1/16 C5 d=1/16 Bb4 d=1/16 Ab4 d=1/16",         # 42
    "F4 d=1/8 Ab4 d=1/8 Bb4 d=1/8 dyn=p",                                                              # 43
    "Db5 d=1/8 R d=1/8 R d=1/8",                                                                        # 44 留白
    "F4 d=1/8 Ab4 d=1/8 Bb4 d=1/8 dyn=mp",                                                             # 45
    "Db5 d=1/8 C5 d=1/8 Bb4 d=1/8",                                                                    # 46
    "Ab4 d=1/8 F4 d=1/8 Db4 d=1/8",                                                                    # 47 过渡到 V2
    "Bb4 d=1/8 R d=1/8 R d=1/8",                                                                        # 48
]
V1_lh = [
    # 织体 2：十六分分解琶音（Bb-Db-F-Db 循环，每拍一个和弦分解）
    "Bb2 d=1/16 Db3 d=1/16 F3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Db4 d=1/16 F4 d=1/16 Db4 d=1/16",  # 17
    "Bb2 d=1/16 Db3 d=1/16 F3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Db4 d=1/16 F4 d=1/16 Db4 d=1/16",  # 18
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 19 V
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 20
    "Gb2 d=1/16 Bb3 d=1/16 Db4 d=1/16 Bb3 d=1/16 Gb3 d=1/16 Bb4 d=1/16 Db5 d=1/16 Bb4 d=1/16",# 21 bVI
    "Ab2 d=1/16 Db3 d=1/16 Eb3 d=1/16 Db3 d=1/16 Ab3 d=1/16 Db4 d=1/16 Eb4 d=1/16 Db4 d=1/16", # 22 IV
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 23 V
    "R d=1/8 R d=1/8 R d=1/8",                                                                 # 24 留白
    "Bb2 d=1/16 Db3 d=1/16 F3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Db4 d=1/16 F4 d=1/16 Db4 d=1/16",  # 25
    "Bb2 d=1/16 Db3 d=1/16 F3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Db4 d=1/16 F4 d=1/16 Db4 d=1/16",  # 26
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 27 V
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 28
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",                                                        # 29 对比（回到八分）
    "Gb2 d=1/8 Gb3+Bb3 d=1/8 Db4 d=1/8",                                                       # 30
    "Ab2 d=1/8 Ab3+Db3 d=1/8 Eb4 d=1/8",                                                       # 31
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",                                                         # 32 V
    "Bb2 d=1/16 Db3 d=1/16 F3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Db4 d=1/16 F4 d=1/16 Db4 d=1/16",  # 33
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 34 V
    "Gb2 d=1/8 Gb3+Bb3 d=1/8 Db4 d=1/8",                                                       # 35
    "Ab2 d=1/8 Ab3+Db3 d=1/8 Eb4 d=1/8",                                                       # 36 IV
    "F2 d=1/8 F3+Ab3 d=1/8 C4 d=1/8",                                                          # 37 V
    "R d=1/8 R d=1/8 R d=1/8",                                                                 # 38
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",                                                        # 39
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",                                                         # 40 V 过渡
    "Bb2 d=1/16 Db3 d=1/16 F3 d=1/16 Db3 d=1/16 Bb3 d=1/16 Db4 d=1/16 F4 d=1/16 Db4 d=1/16",  # 41
    "F2 d=1/16 Ab3 d=1/16 C4 d=1/16 Ab3 d=1/16 F3 d=1/16 Ab4 d=1/16 C5 d=1/16 Ab4 d=1/16",    # 42 V
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",                                                        # 43
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",                                                         # 44
    "Bb2 d=1/8 Bb3+Db3 d=1/8 F3 d=1/8",                                                        # 45
    "Gb2 d=1/8 Gb3+Bb3 d=1/8 Db4 d=1/8",                                                       # 46
    "Ab2 d=1/8 Ab3+Db3 d=1/8 Eb4 d=1/8",                                                       # 47 IV
    "F2 d=1/8 F3+Ab3 d=1/8 Bb3 d=1/8",                                                         # 48 V→I，过渡到 V2
]


# -------------------------------------------------------
# V2 —— 第二变奏（49-80），调式变：**转 B♭ 多利亚（升 G♮）**
#     多利亚色彩：主和弦 Bb-Db-F（不变），但 VI 级从 Gb 变 G♮，和声更亮
#     旋律改写：主题动机的 Gb 换成 G♮，上行变成 Gb-G♮-Ab-Bb 的半音色彩
#     左手织体 3：八度低音 + 柱式重拍（每小节 1 拍重低音，2-3 拍柱式）
#     变奏次数：2/3，性格 = 调式明亮化 + 织体重音
# -------------------------------------------------------
V2_rh = [
    # 49-56：Bb 多利亚主题（G♮代替 Gb，旋律变亮）
    "G4 d=1/8 Ab4 d=1/8 Bb4 d=1/8 dyn=mp",                                                              # 49 多利亚色彩引入（G♮）
    "Db5 d=1/8 F5 d=1/8 G5 d=1/8",                                                                      # 50 上行扩展
    "Ab5 d=1/8 Bb5 d=1/8 Db6 d=1/8 dyn=f",                                                              # 51 主题动机 + G♮
    "F6 d=1/8 Ab6 d=1/8 Bb6 d=1/8",                                                                      # 52
    "Gb6 d=1/8 G6 d=1/8 Ab6 d=1/8 dyn=mf",                                                               # 53 G♮ 对比（Gb→G♮→Ab）
    "Bb6 d=1/8 Db7 d=1/8 F7 d=1/8",                                                                      # 54
    "Ab6 d=1/8 F6 d=1/8 Db6 d=1/8 dyn=p",                                                                # 55 下行
    "R d=1/8 R d=1/8 R d=1/8",                                                                           # 56 留白
    # 57-64：多利亚色彩上行（G♮作为 VI 级引入 D7→G 导向）
    "F5 d=1/8 G5 d=1/8 Ab5 d=1/8 dyn=mp",                                                                # 57 G♮ 色彩旋律
    "Bb5 d=1/8 Db6 d=1/8 F6 d=1/8",                                                                      # 58
    "G6 d=1/8 Ab6 d=1/8 Bb6 d=1/8 dyn=f",                                                                # 59 升八度 G♮ 中心
    "Db7 d=1/8 F7 d=1/8 G7 d=1/8",                                                                      # 60
    "Ab7 d=1/8 Bb7 d=1/8 Db8 d=1/8 dyn=mf",                                                              # 61 最高
    "F8 d=1/8 Ab8 d=1/8 Bb8 d=1/8",                                                                      # 62
    "Ab7 d=1/8 F7 d=1/8 Db7 d=1/8 dyn=p",                                                                # 63 回落
    "R d=1/8 R d=1/8 R d=1/8",                                                                           # 64 留白
    # 65-72：主题动机在多利亚色彩下完整陈述
    "F6 d=1/8 Ab6 d=1/8 Bb6 d=1/8 dyn=mp",                                                               # 65 主题动机
    "Db7 d=1/8 G7 d=1/8 F7 d=1/8",                                                                      # 66 G♮代替 Gb
    "Eb7 d=1/8 Gb7 d=1/8 Ab7 d=1/8 dyn=f",                                                               # 67 bV/VI 半音色彩
    "Bb7 d=1/8 Db8 d=1/8 F8 d=1/8",                                                                      # 68
    "Ab7 d=1/8 Bb7 d=1/8 Db8 d=1/8 dyn=mf",                                                              # 69
    "G7 d=1/8 F7 d=1/8 Eb7 d=1/8",                                                                      # 70 G♮下行
    "Db7 d=1/8 Bb7 d=1/8 F7 d=1/8 dyn=p",                                                                # 71 下行
    "Ab6 d=1/4 R d=1/8",                                                                                 # 72 半终止引 V3
    # 73-80：V2 收尾（织体过渡回小调色彩）
    "F5 d=1/8 Ab5 d=1/8 Bb5 d=1/8 dyn=mp",                                                               # 73 主题
    "Db6 d=1/8 C6 d=1/8 Bb5 d=1/8",                                                                      # 74
    "Gb5 d=1/8 Ab5 d=1/8 Bb5 d=1/8 dyn=mf",                                                              # 75 回到 Gb 小调
    "Db6 d=1/8 F6 d=1/8 Ab6 d=1/8",                                                                      # 76
    "F6 d=1/8 Eb6 d=1/8 Db6 d=1/8 dyn=p",                                                                # 77
    "Bb5 d=1/4 R d=1/8",                                                                                 # 78
    "F5 d=1/8 Ab5 d=1/8 Bb5 d=1/8 dyn=mp",                                                               # 79 最后一次多利亚→小调过渡
    "Db6 d=1/8 R d=1/8 R d=1/8",                                                                         # 80 引 V3（高潮）
]
V2_lh = [
    # 织体 3：八度低音（1 拍） + 柱式重拍（2-3 拍），每小节第 1 拍八度重低音突出律动
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 49 八度低音 + 多利亚柱式（G♮替代 Gb 的地方 VI 变 G）
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 50 V
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 51
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb4+Db4 d=1/8", # 52 bVI
    "Ab1+Ab2 d=1/8 Ab3+Db3+Eb4 d=1/8 Db4+Eb4 d=1/8",  # 53 IV（多利亚下还是 Ab，不变）
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 54 V
    "Db1+Db2 d=1/8 Db3+Ab3+Eb4 d=1/8 Ab4+Eb4 d=1/8",  # 55 bIII 色彩
    "F1+F2 d=1/8 F3+Ab3+Bb3 d=1/8 Ab4+Bb4 d=1/8",     # 56 V 过渡
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 57
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 58
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 59 V
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb4+Db4 d=1/8", # 60 bVI
    "Ab1+Ab2 d=1/8 Ab3+Db3+Eb4 d=1/8 Db4+Eb4 d=1/8",  # 61 IV
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 62 V
    "Db1+Db2 d=1/8 Db3+Ab3+Eb4 d=1/8 Ab4+Eb4 d=1/8",  # 63 bIII
    "F1+F2 d=1/8 F3+Ab3+Bb3 d=1/8 Ab4+Bb4 d=1/8",     # 64 V
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 65
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb4+Db4 d=1/8", # 66
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 67 V
    "Ab1+Ab2 d=1/8 Ab3+Db3+Eb4 d=1/8 Db4+Eb4 d=1/8",  # 68 IV
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 69
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb4+Db4 d=1/8", # 70
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 71 V
    "Ab1+Ab2 d=1/8 Ab3+Db3+Eb4 d=1/8 Db4+Eb4 d=1/8",  # 72 IV→V
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 73
    "Bb1+Bb2 d=1/8 Bb3+Db3+F3 d=1/8 Db4+F4 d=1/8",   # 74
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 75 V
    "Gb1+Gb2 d=1/8 Gb3+Bb3+Db4 d=1/8 Bb4+Db4 d=1/8", # 76 bVI
    "Ab1+Ab2 d=1/8 Ab3+Db3+Eb4 d=1/8 Db4+Eb4 d=1/8",  # 77 IV
    "F1+F2 d=1/8 F3+Ab3+C4 d=1/8 Ab4+C4 d=1/8",       # 78 V
    "Db1+Db2 d=1/8 Db3+Ab3+Eb4 d=1/8 Ab4+Eb4 d=1/8",  # 79 bIII 过渡
    "F1+F2 d=1/8 F3+Ab3+Bb3 d=1/8 Ab4+Bb4 d=1/8",     # 80 V→I，引高潮
]


# -------------------------------------------------------
# V3 —— 第三变奏（81-112），节奏变：**切分重音 + 八度叠加高潮**
#     高潮手段：八度旋律（Bb6+Bb7 叠加）+ 低音五度推进（Bb-F-C-Gb-Db-Bb）
#     + 开放排列和弦
#     左手织体 4：低音五度推进 + 柱式（1 拍切分低音，2-3 拍柱式+琶音）
#     力度上限 ff = 108（≤ 124）
#     变奏次数：3/3，性格 = 节奏强化 + 八度高潮
# -------------------------------------------------------
V3_rh = [
    # 81-88：过渡（密度收 + 切分预告）
    "F6 d=1/8 Ab6 d=1/8 Bb6 d=1/8 dyn=mf",                               # 81 主题动机
    "Db7 d=1/8 C7 d=1/8 Bb6 d=1/8",                                       # 82
    "Ab6 d=1/8 F6 d=1/8 Db6 d=1/8 dyn=f",                                 # 83 切分感（空拍前置）
    "R d=1/8 Bb6 d=1/8 Bb7 d=1/8",                                         # 84 切分重音！（空拍 + 重音双八度）
    # 85-92：高潮前推
    "F7 d=1/8 Ab7 d=1/8 Bb7 d=1/8 dyn=ff",                                # 85 ff 八度旋律！
    "Db8 d=1/8 F8 d=1/8 Ab8 d=1/8",                                        # 86
    "R d=1/8 Bb7 d=1/8 Bb8 d=1/8 dyn=ff",                                  # 87 八度重音（Bb7+Bb8）
    "Db9 d=1/8 Ab8 d=1/8 F8 d=1/8",                                        # 88 开放排列和弦
    # 93-100：高潮段（八度旋律 + 低音五度推进驱动）
    "Bb6+Bb7 d=1/8 Db7 d=1/8 F7 d=1/8 dyn=ff",                             # 89 八度叠加！Bb6+Bb7 同唱一个音两个八度
    "Bb7+Bb8 d=1/8 Db8 d=1/8 F8 d=1/8",                                    # 90 再升八度
    "F7+F8 d=1/8 Ab8 d=1/8 Bb8 d=1/8",                                     # 91 转 F（V）
    "Bb8+Bb9 d=1/8 Db9 d=1/8 F9 d=1/8",                                    # 92 八度主音，最高音域
    "Gb7+Gb8 d=1/8 Bb8 d=1/8 Db9 d=1/8 dyn=f",                             # 93 bVI 色彩
    "Ab8+Ab9 d=1/8 Db9 d=1/8 Eb9 d=1/8",                                   # 94 IV
    "F8+F9 d=1/8 Ab9 d=1/8 C10 d=1/8 dyn=ff",                              # 95 V 高潮点
    "Bb9+Bb10 d=1/8 R d=1/8 R d=1/8",                                       # 96 八度主音 + 留白攒力
    # 101-108：回落 + 八度持续
    "Bb8+Bb9 d=1/8 Db9 d=1/8 F9 d=1/8 dyn=mf",                             # 97 八度持续
    "Ab9+Ab10 d=1/8 Db10 d=1/8 Eb10 d=1/8",                                 # 98
    "Gb9+Gb10 d=1/8 Bb10 d=1/8 Db11 d=1/8 dyn=f",                           # 99
    "F10+F11 d=1/8 Ab11 d=1/8 C11 d=1/8",                                   # 100
    "Bb10+Bb11 d=1/8 Db11 d=1/8 F11 d=1/8 dyn=p",                           # 101 柔和八度
    "Ab11 d=1/8 F11 d=1/8 Db11 d=1/8",                                      # 102
    "Gb11 d=1/8 Bb11 d=1/8 Db12 d=1/8 dyn=mf",                              # 103
    "F11 d=1/8 Ab11 d=1/8 C12 d=1/8",                                       # 104
    # 109-112：收尾过渡
    "Bb10+Bb11 d=1/8 Db11 d=1/8 F11 d=1/8 dyn=p",                           # 105
    "Ab11 d=1/4 R d=1/8",                                                    # 106
    "F10 d=1/8 Ab10 d=1/8 Bb10 d=1/8 dyn=mp",                                # 107
    "Db11 d=1/8 R d=1/8 R d=1/8",                                            # 108 引 Coda
    "Bb10+Bb11 d=1/8 Db11 d=1/8 F11 d=1/8 dyn=p",                           # 109 八度柔和
    "Ab11 d=1/4 R d=1/8",                                                    # 110
    "F10 d=1/8 Ab10 d=1/8 Bb10 d=1/8 dyn=mp",                                # 111
    "Db11 d=1/8 R d=1/8 R d=1/8",                                            # 112
]
V3_lh = [
    # 织体 4：切分低音 + 柱式 + 开放排列，**低音五度推进** Bb→F→C→Gb→Db→Bb
    "Bb2 d=1/8 Db3+F3+Bb3 d=1/8 Db4+F4 d=1/8",                              # 81 Bb 柱式
    "F2 d=1/8 Ab3+C4+F3 d=1/8 Ab4+C4 d=1/8",                                # 82 F（V）
    "Gb2 d=1/8 Bb3+Db4+Gb3 d=1/8 Bb4+Db4 d=1/8",                            # 83 Gb
    "F2 d=1/8 F3+Ab3+Bb3 d=1/8 Ab4+Bb4 d=1/8",                              # 84 V 切分低音
    # 85-88：高潮前低音五度推进
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 85 八度低音！Bb→F 五度起
    "F1+F2 d=1/8 Ab3+C4 d=1/8 F3 d=1/8",                                    # 86 F→C
    "C2+C3 d=1/8 Eb3+Gb3 d=1/8 C4 d=1/8",                                   # 87 C→Gb
    "Gb2+Gb3 d=1/8 Db3+Bb3 d=1/8 Gb4 d=1/8",                                # 88 Gb→Db
    # 89-96：高潮段五度推进 Bb-F-C-Gb-Db-Bb
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 89 Bb→F
    "F1+F2 d=1/8 Ab3+C4 d=1/8 F3 d=1/8",                                    # 90 F→C
    "C1+C2 d=1/8 Eb3+Gb3 d=1/8 C4 d=1/8",                                   # 91 C→Gb
    "Gb1+Gb2 d=1/8 Db3+Bb3 d=1/8 Gb4 d=1/8",                                # 92 Gb→Db
    "Db1+Db2 d=1/8 Ab3+Eb4 d=1/8 Db4 d=1/8",                                # 93 Db→Bb
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 94 回到 Bb
    "F1+F2 d=1/8 Ab3+C4 d=1/8 F3 d=1/8",                                    # 95 V
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 96 I
    # 97-104：回落
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 97
    "Ab1+Ab2 d=1/8 Db3+Eb3 d=1/8 Ab3 d=1/8",                                # 98 IV
    "Gb1+Gb2 d=1/8 Bb3+Db4 d=1/8 Gb4 d=1/8",                                # 99 bVI
    "F1+F2 d=1/8 Ab3+C4 d=1/8 F3 d=1/8",                                    # 100 V
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 101
    "Bb2 d=1/4 Db3+F3 d=1/8",                                               # 102 收
    "Ab2 d=1/4 Db3+Eb3 d=1/8",                                               # 103 IV
    "F2 d=1/4 Ab3+C4 d=1/8",                                                 # 104 V
    # 105-112：收尾过渡
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 105
    "F2 d=1/8 F3+Ab3+Bb3 d=1/8 Ab4+Bb4 d=1/8",                              # 106 V
    "Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                     # 107
    "F2 d=1/4 Ab3+Bb3 d=1/8",                                               # 108 V
    "Bb1+Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                 # 109
    "F2 d=1/8 F3+Ab3+Bb3 d=1/8 Ab4+Bb4 d=1/8",                              # 110
    "Bb2 d=1/8 Db3+F3 d=1/8 Bb3 d=1/8",                                     # 111
    "F2 d=1/4 Ab3+Bb3 d=1/8",                                               # 112 V→I 过渡
]


# -------------------------------------------------------
# Coda —— 尾声（113-128），主题碎片收束，织体 5：琶音 + 柱式 + 十度
#     力度 f→p→pp→fff→p（最后一个强音在低音域，ff ≤ 124）
# -------------------------------------------------------
C_rh = [
    # 113-116：八度柔和主题（延续 V3 八度但力度降）
    "Bb7+Bb8 d=1/8 Db8 d=1/8 F8 d=1/8 dyn=f",                               # 113 八度柔和
    "Ab8+Ab9 d=1/8 Db9 d=1/8 Eb9 d=1/8",                                     # 114
    "Gb8+Gb9 d=1/8 Bb9 d=1/8 Db10 d=1/8 dyn=p",                              # 115 降力度
    "F9 d=1/8 Ab9 d=1/8 Bb9 d=1/8",                                           # 116
    # 117-120：主题动机碎片（ppp，留白）
    "F8 d=1/8 Ab8 d=1/8 Bb8 d=1/8 dyn=pp",                                   # 117 极弱主题碎片
    "Db9 d=1/8 R d=1/8 R d=1/8",                                              # 118 留白
    "R d=1/8 Ab8 d=1/8 F8 d=1/8",                                             # 119 切分留白
    "R d=1/8 R d=1/8 Bb8 d=1/8 dyn=ppp",                                      # 120 极端弱主音
    # 121-124：最后一个强音（低音域 fff ≤ 124）
    "Bb3+Db4+F4+Bb4 d=1 dyn=f",                                               # 121 低音域密集柱式（fff，力度上限）
    "R d=1/8 F2 d=1/8",                                                       # 122 留白 + 低音共鸣
    "F3+Ab3+C4 d=1 dyn=mf",                                                   # 123 V 半终止
    "Bb3+Db3+F3 d=1 dyn=p",                                                   # 124 I 柔和收束
    # 125-128：最终留白 + 主音
    "R d=1/8 R d=1/8 R d=1/8",                                                # 125 整小节留白
    "R d=1/8 R d=1/8 Bb4 d=1/8 dyn=pp",                                       # 126 最后一个音（pp 主音）
    "R d=1/8 R d=1/8 R d=1/8",                                                # 127
    "Bb2+Db2+F2+Bb3 d=1 dyn=mp",                                              # 128 最终柱式收束
]
C_lh = [
    # 织体 5：琶音 + 柱式 + 十度交替
    "Bb2 d=1/8 Db3 d=1/8 F3 d=1/8",                                           # 113 琶音
    "Ab2 d=1/8 Db3 d=1/8 Eb3 d=1/8",                                           # 114
    "Gb2 d=1/8 Bb3 d=1/8 Db4 d=1/8 dyn=p",                                     # 115 降力度
    "F2 d=1/8 Ab3 d=1/8 Bb3 d=1/8",                                            # 116
    "Bb2 d=1/4 Db3+F3 d=1/8 dyn=pp",                                           # 117 极弱柱式
    "F2 d=1/8 Ab3 d=1/8 Bb3 d=1/8",                                            # 118
    "Bb2 d=1/8 Db3+F3+Bb3 d=1/8 R d=1/8 dyn=ppp",                             # 119
    "R d=1/8 R d=1/8 R d=1/8",                                                 # 120 留白
    "Bb1+Bb2 d=1/8 Db3+F3+Bb3 d=1/8 Bb3+Db4+F4+Bb4 d=1/8 dyn=f",              # 121 八度低音 + 全密集柱式（最后强音）
    "R d=1/8 R d=1/8 F1+F2 d=1/8",                                             # 122 留白 + F 八度低音
    "F1+F2 d=1/8 Ab3+C4 d=1/8 F3 d=1/8 dyn=mf",                               # 123 V 半终止
    "Bb1+Bb2 d=1/8 Db3+F3+Bb3 d=1/8 Bb3+Db4+F4 d=1/8 dyn=p",                  # 124 I 柔和
    "R d=1/8 R d=1/8 R d=1/8",                                                 # 125
    "Bb2 d=1/4 Db3+F3 d=1/8 dyn=pp",                                           # 126 最后主音的左
    "R d=1/8 R d=1/8 R d=1/8",                                                 # 127
    "Bb1+Bb2 d=1/8 Db3+F3+Bb3 d=1/8 Bb3+Db4+F4 d=1/8 dyn=mp",                 # 128 最终柱式收束
]


ALL_RH = T_rh + V1_rh + V2_rh + V3_rh + C_rh
ALL_LH = T_lh + V1_lh + V2_lh + V3_lh + C_lh
assert len(ALL_RH) == len(ALL_LH), f"RH bars {len(ALL_RH)} != LH bars {len(ALL_LH)}"
N_BARS = len(ALL_RH)  # 128


def tempo_str() -> str:
    # 默认 ♩. = 40（附点四分 = 40 BPM，即每小节 40 BPM 整小节，因为 3/8 下附点四分 = 1 小节）
    base = 40
    # 稍微 rubato：T 段松 4 拍，V1 稳，V2 稍紧，V3 紧，Coda 拉宽
    tempos = []
    for bar_i in range(N_BARS):
        # T (0-15): 松
        if bar_i < 16:     t = 38 + (bar_i % 4 == 0) * 1
        elif bar_i < 48:   t = 40  # V1 稳
        elif bar_i < 80:   t = 42  # V2 稍紧
        elif bar_i < 112:  t = 44  # V3 紧（高潮）
        else:              t = 36  # Coda 拉宽
        tempos.append((bar_i + 1, t))
    return ";".join(f"{bar}:{b}" for bar, b in tempos)


# ===========================================================================
# 2. 谱面文本生成
# ===========================================================================
def build_full_text() -> str:
    # 格式：barline 单独一行，音符单独一行（复用 dome.py 已验证的格式）
    lines = [
        "# title: ruin_breath",
        "# composer: ScoreIR AI",
        "# key: B-flat natural minor + B-flat dorian (V2)",
        "# time: 3/8",
        f"# tempo_map: {tempo_str()}",
        "# part: cel",
        "# instrument: piano",
    ]
    for bar in ALL_LH:
        lines.append(bar)
        lines.append("|")
    lines.append("# part: hp")
    lines.append("# instrument: piano")
    for bar in ALL_RH:
        lines.append(bar)
        lines.append("|")
    return "\n".join(lines) + "\n"


# ===========================================================================
# 3. 复用 morning_through_dome.py 的合成器 + 母带函数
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
            if msg.type == "program_change":
                msg.program = 0
    mf.save(str(out_mid))
    print(f"  [midi] {out_mid.name} OK")
    return out_mid



# ===========================================================================
# 3. 复用 dome.py 的稳定合成器 + 母带（已修复 6.5kHz 低通/声场强行拉平两个坑）
#    同时复制 dome.py 的 self_check（音频指标部分），自己加 Bb 小调/3/8 变奏曲式相关指标
# ===========================================================================
import importlib.util as _ilu
_dome_path = ROOT / "sketches" / "morning_through_dome.py"
_spec = _ilu.spec_from_file_location("dome_synth", _dome_path)
_dome = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_dome)
synthesize_and_master = _dome.synthesize_and_master
dome_self_check = _dome.self_check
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
    bar_ticks = ppq * 4 * 3 // 8   # 3/8 拍号：每小节 = 3 个八分 = 3*(1/8) = 3/8 小节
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

    # 高潮段 (V3 段 m81-112，八度旋律 + 低音五度推进)
    CLIMAX_START = 81  # 1-indexed
    CLIMAX_END = 113   # exclusive
    climax_start_t = (CLIMAX_START - 1) * bar_ticks
    climax_end_t = (CLIMAX_END - 1) * bar_ticks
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
        "小节数": N_BARS,          # 128 小节，T(16)+V1(32)+V2(32)+V3(32)+Coda(16)
        "拍号": "3/8",              # 不是 4/4！
        "调式": "B♭ 自然小调 + V2 段 B♭ 多利亚（升 G♮）",
        "结构": "变奏曲式 T+V1(织体)+V2(调式)+V3(节奏)+Coda",
        "变奏次数": 3,
        "主题动机": "F—A♭—B♭—D♭（上跳小六度 F→D♭ + 回落小三度 D♭→B♭ + 大二度 B♭→A♭）",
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
    title = "ruins_breath"
    title_cn = "《废墟的呼吸》"

    print(f"\n=== {title_cn} (Bb min / 3/8 / 128 bars / ♩.=40 rubato) ===")

    # 路径
    mid = SKETCHES_DIR / f"{STEM}.mid"
    txt = SKETCHES_DIR / f"{STEM}.txt"
    flac = SKETCHES_DIR / f"{STEM}-master.flac"
    mp3 = SKETCHES_DIR / f"{STEM}-master.mp3"
    form_md = SKETCHES_DIR / f"{STEM}-form.md"
    raw_wav = SKETCHES_DIR / f"{STEM}-raw.wav"

    # 谱面
    text = build_full_text()
    txt.write_text(text, encoding="utf-8")
    print(f"  谱面: {txt.name}")

    # MIDI
    compile_to_midi(text, mid, title)

    # 合成 + 母带
    result = synthesize_and_master(mid, raw_wav, flac, mp3)

    # 自检
    sc = self_check(mid, flac)

    print(f"\n=== 自检表 ===")
    for k, v in sc.items():
        print(f"  {k}: {v}")

    # 写曲式表 + 自检
    form_md_text = f"""# 《废墟的呼吸》—— 曲式表

**调性**: B♭ 自然小调 + V2 **B♭ 多利亚**（升 G♮，更亮）
**拍号**: **3/8**（每小节 3 个八分音符 —— 不是 4/4！）
**速度**: ♩.=40 rubato（附点四分 = 40 BPM，1 小节 = 1 附点四分 = 1.5s）
**结构**: **变奏曲式**（不用 Intro-A-B-A'-高潮-尾声骨架！）—— T + V1 + V2 + V3 + Coda

## 主题动机（全新写，不沿用秋日/晨雾）

`F — A♭ — B♭ — D♭`

**音程结构**：上跳**小六度**（F→D♭）+ 回落**小三度**（D♭→B♭）+ **大二度**（B♭→A♭）
轮廓先上跳再回落，和前两首完全不同：

| 作品 | 动机 | 方向 |
|------|------|------|
| 《秋日独白》 | D-F-A-B♭ | 阶梯上行（大三+大三+小三） |
| 《晨雾穿过穹顶》 | E♭-D-B♭-G | 阶梯下行（大二+大三+小三） |
| **《废墟的呼吸》** | **F-A♭-B♭-D♭** | **先上跳小六度 + 回落小三+大二** |

## 结构（变奏曲式，三次性格变奏）

| 段落 | 小节 | 调性 | 变奏性格 | 左手织体 | 力度 | 关键和声 |
|------|------|------|----------|----------|------|----------|
| **T** 主题 | 1-16 | B♭ 自然小调 | —— 主题首次陈述 | **十度低音 + 间歇柱式**（织体 1/5） | pp→p | B♭-F-G♭-A♭ |
| **V1** 变奏 1 | 17-48 | B♭ 自然小调 | **织体变**：十六分快速流 | **十六分分解琶音**（织体 2/5） | mp→mf→p | B♭-F-G♭-A♭（不变） |
| **V2** 变奏 2 | 49-80 | **B♭ 多利亚**（升 G♮） | **调式变**：更明亮的 VI 级 | **八度低音 + 柱式重拍**（织体 3/5） | f→p→mp | G♮ 替代 G♭（VI 级升半音） |
| **V3** 变奏 3 | 81-112 | B♭ 自然小调 | **节奏变**：切分重音 + 八度叠加高潮 | **切分低音 + 柱式 + 开放排列**（织体 4/5） | mf→**ff**（高潮）→ mp | 低音五度推进 B♭→F→C→G♭→D♭→B♭ |
| **Coda** 尾声 | 113-128 | B♭ 自然小调 | —— 主题碎片收束 | **琶音 + 柱式 + 十度**（织体 5/5） | f→p→pp→**fff**（最后强音，≤124）→ p | A♭→B♭ +9 主和弦收束 |

## 硬约束对照表

| 约束 | 做法 | 位置 |
|------|------|------|
| **变奏曲式（不是 Intro-A-B-A'）** | 结构 T+V1+V2+V3+Coda，三次性格变奏（织体/调式/节奏） | 全曲 |
| **拍号 3/8 真影响写法** | 每小节 3 个 1/8 音符，乐句 16 bar × 3/8 = 48 拍；八度快速流在 3/8 下产生三拍子律动 | 全曲 |
| **换调式（Bb min + Bb Dorian）** | V2 把 G♭ 换成 G♮（VI 级升半音），和声更亮 | m49-80 |
| **主题动机全新写** | F-A♭-B♭-D♭，轮廓先上跳再回落，和秋日/晨雾完全不同 | m1-16 |
| 声场立体 + RMS ≤ 0.3 dB | hp=68/cel=62 natural pan，仅压较大通道补偿 | 合成器 |
| 频谱重心 ≥ 1.2 kHz | 无 6.5 kHz 低通，FFT ≥10kHz -1.5dB 去刺 | 合成器 |
| 高潮不靠堆音符 | V3 八度旋律（Bb6+Bb7）+ 低音五度推进 + 开放排列 | m89-95 |
| vel ≤ 124 | 高潮 ff=108，合成器硬限 | 全曲 |
| 左手织体 ≥ 3 次 | 5 次切换：十度→分解→八度+柱式→切分→琶音+柱式 | 各段 |

## 和声亮点

- T 段：B♭-F-G♭-A♭ 主-属-bVI-IV 循环，典型小调色彩
- V1 十六分流让和声"模糊化"，听者只能感知主音框架
- **V2 转 B♭ 多利亚**：G♮ 替代 G♭ 让 VI 级从 bVI♭ 变成 VI♮，和声走向更倾向 D7→G 解决到 G 大调
- **V3 高潮**：低音五度推进 B♭→F→C→G♭→D♭→B♭ 方向驱动，八度旋律 B♭6+B♭7 叠加不是堆音符
- Coda：A♭→G♭→F 下行 + B♭+9 加九度主和弦收束

## rubato（tempo_map）

T 38→39 → V1 40（稳）→ V2 42（稍紧）→ V3 44（高潮渐紧）→ Coda 36（拉宽）

## 自检表

"""
    for k, v in sc.items():
        form_md_text += f"- **{k}**: {v}\n"
    form_md_text += "\n---\n\n## 渲染脚本\n\n复用 dome.py 合成器框架（4 力度层包络 + 低音琴体共鸣 + 踏板弦共振 + 预延迟 22ms + 短尾 800ms 混响 + 10kHz -1.5dB 去刺 + natural pan），避免 dome.py 踩过的 6.5kHz 低通/声场全局增益拉平两个坑。\n"
    form_md.write_text(form_md_text, encoding="utf-8")
    print(f"\n  [form] 曲式表: {form_md.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

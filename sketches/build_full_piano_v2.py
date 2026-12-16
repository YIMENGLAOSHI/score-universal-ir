#!/usr/bin/env python3
"""《秋日独白》v2 谱面 —— 结构不动，B 段加挂留/副属，高潮和弦拉开。

v1 谱面在 sketches/autumn_monologue.txt，v2 在此。
"""
from __future__ import annotations

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sketches import build_full_piano as v1

TEMPO_MAP = v1.TEMPO_MAP

def _tempo_str() -> str:
    return ";".join(f"{bar}:{bpm}" for bar, bpm in TEMPO_MAP)


# ---------------------------------------------------------------------------
# v2 改动点（相对 v1）：
# ---------------------------------------------------------------------------
# 1. B 段 (37–52)：在 41–44 和 49–52 两批加入挂留 / 副属
#    - m41 从 F 改为 Fsus4 (F-Bb-C)，m42 解决到 D (D-F-A) —— 挂留
#    - m45 从 F 改为 A7 副属 (A-C#-E-G)，m46 解决到 Bb (Bb-D-F) —— 副属 V/IV
#    - 左手织体 m45-46 从 F-Bb-C 琶音改为 A-E-G-C 琶音（跟随副属）
#
# 2. A'' 段高潮 (61–76)：右手和弦排列拉开（从 close position 改 open）
#    - m69 柱式从 D6+F6+A6 改为 D6+A6+D7 或 D6+F6+A6+D7（八度加倍）
#    - m73 同样改 open position
#
# 3. B' 段 (53–60)：左手织体从整小节柱式 → m55 改一次十度低音
# ---------------------------------------------------------------------------

# ---- B 段右手 (37-52) —— v1 基础上改两处挂留 + 一处副属 ----
b_rh_v2 = [
    # 37-40 不变
    "F4 d=1/4 A4 d=1/4 C5 d=1/4 F5 d=1/4 dyn=mf",
    "G5 d=1/4 F5 d=1/4 Eb5 d=1/4 D5 d=1/4",
    "F5 d=1/4 A5 d=1/4 C6 d=1/4 A5 d=1/4",
    "G5 d=1/4 F5 d=1/4 Eb5 d=1/4 D5 d=1/4",
    # 41: Fsus4 (F-Bb-C) 挂留 —— 用 16 分音符的挂留感
    "F5 d=1/8 Bb5 d=1/8 C6 d=1/8 Bb5 d=1/8 F5 d=1/8 C6 d=1/8 Bb5 d=1/8 F5 d=1/8 dyn=f",
    # 42: 解决到 F (F-A-C)
    "F5 d=1/4 A5 d=1/4 C6 d=1/4 F6 d=1/4",
    # 43-44 不变
    "Eb6 d=1/4 D6 d=1/4 C6 d=1/4 Bb5 d=1/4",
    "A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4 dyn=mp",
    # 45: A7 副属 V/IV (A-C#-E-G) —— 引入降七级色彩
    "A5 d=1/4 C#6 d=1/4 E6 d=1/4 G6 d=1/4 dyn=f",
    # 46: 解决到 Bb (Bb-D-F) —— 副属的"期待感"落定
    "Bb6 d=1/4 D7 d=1/4 F7 d=1/4 D7 d=1/4",
    # 47-48 不变但稍柔和
    "A4 d=1/4 F4 d=1/4 D4 d=1/4 Bb3 d=1/4 dyn=mp",
    "F4 d=1/4 A4 d=1/4 C5 d=1/4 F5 d=1/4",
    # 49-52 不变
    "F5 d=1/8 G5 d=1/8 F5 d=1/8 A5 d=1/8 C6 d=1/8 A5 d=1/8 F5 d=1/8 dyn=f",
    "Eb5 d=1/4 D5 d=1/4 C5 d=1/4 Bb4 d=1/4",
    "A5 d=1/4 F5 d=1/4 D5 d=1/4 Bb4 d=1/4 dyn=mf",
    "F5 d=1/2 R d=1/2",
]

b_lh_v2 = [
    # 37-40 不变
    v1.arpeggio_eight("F", "A", "C"),
    v1.arpeggio_eight("F", "A", "C"),
    v1.arpeggio_eight("Bb", "D", "F"),
    v1.arpeggio_eight("C", "E", "G"),
    # 41-42 跟右手挂留改 Fsus4 琶音 (F-Bb-C-Bb 循环) → 然后正常 F
    "F3 d=1/8 Bb3 d=1/8 C4 d=1/8 Bb3 d=1/8 F4 d=1/8 Bb3 d=1/8 C4 d=1/8 Bb3 d=1/8",
    v1.arpeggio_eight("F", "A", "C"),
    v1.arpeggio_eight("D", "F", "A"),
    v1.arpeggio_eight("Eb", "G", "Bb"),
    # 45-46 A7 副属左手（A-E-G-C# 琶音，C# 做导音）
    "A2 d=1/8 E3 d=1/8 G3 d=1/8 C#4 d=1/8 A3 d=1/8 E4 d=1/8 G3 d=1/8 C#4 d=1/8",
    v1.arpeggio_eight("Bb", "D", "F"),
    v1.arpeggio_eight("D", "F", "A"),
    v1.arpeggio_eight("C", "E", "G"),
    v1.arpeggio_eight("F", "A", "C"),
    v1.arpeggio_eight("Eb", "G", "Bb"),
    v1.arpeggio_eight("C", "E", "G"),
    v1.arpeggio_eight("F", "A", "C"),
]

# ---- B' 段 (53-60) 左手：m55 从整小节柱式 → 十度低音（织体切换一次） ----
b_prime_lh_v2 = list(v1.b_prime_lh)  # 先复制 v1
b_prime_lh_v2[2] = v1.tenbass("D", "F")  # m55 改成 D-F 十度低音，织体切换一次


# ---- A'' 段高潮 (61-76)：右手和弦拉开（open position） ----
# v1 m69 是 D6+F6+A6 d=1/8 Bb6 d=1/8 ... —— close position
# v2 m69 改 open position 八度加倍：D6+A6+D7 d=1/8 F7 d=1/8 A7 d=1/8 F7 d=1/8 D7 d=1/8 A7 d=1/8 F7 d=1/8
# 这样和弦的音程拉开（D6-D7 八度、D6-A6 五度、A6-D7 五度），听感更开
a_dprime_rh_v2 = list(v1.a_doubleprime_rh)
# m69 = index 8 in a_dprime_rh (61 + 8 = 69)
a_dprime_rh_v2[8] = "D6+A6+D7 d=1/8 F7 d=1/8 A7 d=1/8 F7 d=1/8 D7 d=1/8 A7 d=1/8 F7 d=1/8 dyn=ff"
# m73 = index 12 (61 + 12 = 73) 同样拉开
a_dprime_rh_v2[12] = "D6+A6+D7 d=1/8 F7 d=1/8 A7 d=1/8 F7 d=1/8 D7 d=1/8 A7 d=1/8 F7 d=1/8 dyn=ff"

# A'' 左手：保持阿尔贝蒂，但 m67-68 (index 6,7) 织体切一次 → 十度低音（左手也切一次织体）
a_dprime_lh_v2 = list(v1.a_doubleprime_lh)
a_dprime_lh_v2[6] = v1.tenbass("F", "A")    # m67 阿尔贝蒂 → 十度低音
a_dprime_lh_v2[7] = v1.tenbass("A", "C")    # m68 继续十度低音，下 m69 又切回阿尔贝蒂


def build_full_piano_text_v2() -> str:
    """v2 完整钢琴谱面文本。"""
    all_rh = (v1.intro_rh + v1.a_rh + v1.a_prime_rh
              + b_rh_v2 + v1.b_prime_rh
              + a_dprime_rh_v2 + v1.coda_rh)
    all_lh = (v1.intro_lh + v1.a_lh + v1.a_prime_lh
              + b_lh_v2 + b_prime_lh_v2
              + a_dprime_lh_v2 + v1.coda_lh)

    assert len(all_rh) == 84, f"rh has {len(all_rh)}"
    assert len(all_lh) == 84, f"lh has {len(all_lh)}"

    lines = [
        "# title: Autumn Monologue v2",
        "# composer: ScoreIR AI (v2 revised)",
        "# key: D minor",
        "# time: 4/4",
        "# tempo_map: " + _tempo_str(),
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


if __name__ == "__main__":
    txt = build_full_piano_text_v2()
    out = Path(__file__).resolve().parent / "autumn_monologue-v2.txt"
    out.write_text(txt, encoding="utf-8")
    print(f"v2 谱面文本: {out}  ({len(txt.splitlines())} 行)")

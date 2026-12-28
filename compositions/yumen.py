# -*- coding: utf-8 -*-
"""《玉门》—— 边塞三乐章：出塞 / 孤城 / 归乡（以《潮生》v2 为标杆的下一部交响曲）。

沿用《潮生》v2 的整条管线（见 docs/CHAOSHENG-V2.md）：
  * 三乐章 100 / 100 / 110 小节（共 310），档位 symphony-yumen-v1；
  * 调性弧 D 羽 → A 羽 → D 羽（出塞苍凉、孤城属方向阴影、归乡回主调）；
  * 动作层（scoreir/action.py）写小节内音型/对位/打击乐型，段落内用 hairpin 推拉；
  * 第二乐章手写 3/4 抒情主题（A 羽五声，从《潮生》E 羽主题移调 +5 半音）；
  * 第三乐章合唱用唐代边塞诗（王昌龄《出塞》《从军行》、王之涣/王翰《凉州词》、
    王维《送元二使安西》、李益《夜上受降城闻笛》等），四声部轮唱 + 铺底。

输出：artifacts/yumen/（score.txt / audit.json / aesthetics.json /
score.musicxml / parts/*.musicxml）
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from scoreir import action as AC                        # noqa: E402
from scoreir import gen_orch as G                       # noqa: E402
from scoreir import work_plan as W                      # noqa: E402
from scoreir import lyrics as LY                        # noqa: E402
from scoreir import audit_orch                          # noqa: E402
from scoreir import aesthetics as AE                    # noqa: E402
from scoreir import export_musicxml as X                # noqa: E402

FORM = "symphony-yumen-v1"
TITLE = "玉门"
TOTAL_BARS = 310

POEM = (
    # 王昌龄《出塞》
    "秦时明月汉时关", "万里长征人未还",
    "但使龙城飞将在", "不教胡马度阴山",
    # 王昌龄《从军行·其四》
    "青海长云暗雪山", "孤城遥望玉门关",
    "黄沙百战穿金甲", "不破楼兰终不还",
    # 王之涣《凉州词》
    "黄河远上白云间", "一片孤城万仞山",
    "羌笛何须怨杨柳", "春风不度玉门关",
    # 王翰《凉州词》
    "葡萄美酒夜光杯", "欲饮琵琶马上催",
    "醉卧沙场君莫笑", "古来征战几人回",
    # 王维《送元二使安西》
    "渭城朝雨浥轻尘", "客舍青青柳色新",
    "劝君更尽一杯酒", "西出阳关无故人",
    # 王昌龄《从军行·其二》
    "琵琶起舞换新声", "总是关山旧别情",
    "撩乱边愁听不尽", "高高秋月照长城",
    # 王昌龄《从军行·其五》
    "大漠风尘日色昏", "红旗半卷出辕门",
    "前军夜战洮河北", "已报生擒吐谷浑",
    # 王昌龄《从军行·其一》
    "烽火城西百尺楼", "黄昏独上海风秋",
    "更吹羌笛关山月", "无那金闺万里愁",
    # 王昌龄《从军行·其三》
    "关城榆叶早疏黄", "日暮云沙古战场",
    "表请回军掩尘骨", "莫教兵士哭龙荒",
    # 岑参《逢入京使》
    "故园东望路漫漫", "双袖龙钟泪不干",
    "马上相逢无纸笔", "凭君传语报平安",
    # 李益《夜上受降城闻笛》
    "回乐峰前沙似雪", "受降城外月如霜",
    "不知何处吹芦管", "一夜征人尽望乡",
    # 戴叔伦《塞上曲》
    "汉家旌帜满阴山", "不遣胡儿匹马还",
    "愿得此身长报国", "何须生入玉门关",
)

# 全程休止的电声/玩具钢琴声部：v1 里 60 个 part 有 5 个从未发声
ELECTRO = ("ep", "eg", "eb", "ro", "tqp")

MOVEMENTS = (
    W.Movement(1, "symphony-sonata-v2", "第一乐章 · 出塞",
               "D", "yu", 100, "4/4", "♩=126",
               density="normal", texture="normal"),
    W.Movement(2, "symphony-slow-v2", "第二乐章 · 孤城",
               "A", "yu", 100, "3/4", "♩=52",
               density="normal", texture="sparse"),
    W.Movement(3, "symphony-finale-choral-v8", "第三乐章 · 归乡",
               "D", "yu", 110, "4/4", "♩=84",
               density="normal", texture="normal", has_chorus=True),
)

# 乐章号 / 标题 / 速度术语（渲染层读 `# movement-titles:`）
MV_TITLES = {
    1: ("第一乐章 · 出塞", "Allegro ♩=126 出塞"),
    2: ("第二乐章 · 孤城", "Adagio ♩=52 孤城"),
    3: ("第三乐章 · 归乡", "Maestoso ♩=84 归乡"),
}

# 段落底色力度（只标段落起点，块内用 hairpin 推拉）
SECTION_DYN = {
    "Intro": "mp", "Expo.P": "mf", "Expo.TR": "f", "Expo.S": "mf",
    "Expo.C": "f", "Dev": "ff", "Recap.P": "f", "Recap.S": "ff",
    "A": "p", "A'": "mp", "B": "mp", "A''": "mp",
    "Chorale": "mf", "Fugato": "f", "Solo": "p", "Chorale'": "f",
    "Fugue": "ff",
}


# 逐块力度覆盖：一乐章 Recap.P 第二块是 p 级喘息点（评审：折返太频繁、
# 缺一个真正的 p 级喘息）；三乐章尾声 fff 之后回落 pp（「斜月沉沉藏海雾」）。
BLOCK_DYN = {
    (1, 12): "p",
    (3, 39): "mp",
    (3, 46): "fff",
    (3, 47): "pp",
    (3, 48): "pp",
}


def _dyn(block, i: int, part=None) -> str:
    """段落起点给底色，Coda 按段内位置三级上顶；块内其余留空（由 hairpin 接）。"""
    if i != 0:
        return ""
    if (block.movement, block.index) in BLOCK_DYN:
        d = BLOCK_DYN[(block.movement, block.index)]
    elif block.section == "Coda":
        p = block.progress
        d = "f" if p < 0.3 else ("ff" if p < 0.65 else "fff")
    else:
        d = SECTION_DYN.get(block.section, "mf")
    # 全奏段人声压到 mf，用 legato 顶住（评审：人声不要跟着全奏一起吼）；
    # 但 fff 全奏段（三乐章 m.93 起）合唱只到 mf 会被盖住 → 提到 ff。
    if part is not None and part.family == "voice":
        if d == "fff":
            d = "ff"
        elif d in ("f", "ff"):
            d = "mf"
    return d


def _hairpin(block) -> str:
    """块内渐变：段落前半渐强、后半渐弱；尾声末段渐强到顶。"""
    if block.section == "Coda":
        return "cresc" if block.progress >= 0.5 else "dim"
    return "cresc" if block.progress < 0.5 else "dim"


def _expr(block, part) -> dict:
    """乐句表情：渐强渐弱铺到弦乐/管乐/人声主线条，补连线、重音、断音与呼吸。

    v4 评审：力度还停留在段落整块切换、缺旋律声部内部的渐强渐弱和连线。
    现在：
      * 弦乐/木管/铜管/人声：每 2 小节一段发卡线，cresc/dim 交替推拉；
      * 旋律声部：4 小节一句圆滑线，句峰（第 3 小节）重音，木管/人声句末呼吸；
      * 内声部：2 小节连线；一乐章快板段的弦乐内声部与木管色彩声部加断音；
      * 人声：4 小节 legato 连线，不加重音。
    """
    sec, mv = block.section, block.movement
    fam = part.family if part is not None else "voice"
    role = part.role if part is not None else "melody"
    lead = part is None or role == "melody"
    line = part is not None and fam in ("strings", "woodwind", "brass", "voice") \
        and role in ("melody", "color")
    hp: list[tuple[int, str]] = []
    breath: list[int] = []
    accents: list[int] = []
    for b0 in range(0, block.bars, 4):
        last = min(b0 + 3, block.bars - 1)
        if lead or line:
            if fam in ("woodwind", "voice"):
                breath.append(last)
            if b0 + 2 <= last and fam != "voice":
                accents.append(b0 + 2)
    # 发卡线：所有弦乐/管乐/人声，每 2 小节一段，cresc/dim 交替
    if part is None or fam in ("strings", "woodwind", "brass", "voice"):
        for b0 in range(0, block.bars, 2):
            hp.append((b0, "cresc" if (b0 // 2) % 2 == 0 else "dim"))
    if (lead or line) and fam in ("woodwind", "voice") \
            and (block.bars - 1) not in breath:
        breath.append(block.bars - 1)
    # 三乐章 Solo 段末：一路渐强推进到 Chorale' 的 f 全奏（原来转折生硬）
    if mv == 3 and sec == "Solo" and block.index == 39:
        hp = [(0, "cresc"), (2, "cresc")]
    if mv == 3 and block.index in (47, 48):      # pp 尾声：不加重音
        accents = []
    if mv == 3 and block.index == 46:
        # fff → pp 的过渡：最后两小节明确渐弱，并在小节首标 dim.
        hp = [(0, "cresc"), (2, "dim"), (4, "cresc"), (6, "dim")]
    slur = 0
    no_rest = False
    if lead:
        slur = 4
    elif fam in ("strings", "woodwind", "brass") and role == "harmony":
        slur = 2
    elif fam == "strings" and role == "bass":
        # 低音脉冲是「音—休止—音」，硬套 2 小节模板线会跨过休止；
        # 只在慢板长音与 pp 尾声给 4 小节句法连线，且遇休止断开。
        if mv == 2 or (mv == 3 and block.index in (47, 48)):
            slur = 4
            no_rest = True
    stacc = bool(fam in ("strings", "woodwind") and mv == 1
                 and sec in ("Expo.TR", "Expo.C", "Dev", "Recap.S", "Coda")
                 and not lead)
    return {
        "slur_bars": slur,
        "slur_no_rest": no_rest,
        "accent": mv != 2 and sec in ("Expo.C", "Dev", "Recap.P", "Coda")
                   and fam != "voice" and not (mv == 3 and block.index in (47, 48)),
        "accent_bars": accents,
        "staccato": stacc,
        "hairpin_bars": hp,
        "breath_bars": breath,
    }


# ---------------------------------------------------------------- 歌词推进
# 评审：第三乐章 SATB 每次进场都重复同一段四句诗。现在用全篇《春江花月夜》
# 36 句（252 字），每个声部一个跨块连续的游标，按音符顺序往下推进；女高音
# 每小节 8 个八分音符唱 7 个字（第 8 个音是上一字的拖腔），其余三声部一字
# 一音。36 句唱完（尾声第 8 小节）后回到开篇十句作「潮生→潮起」的再现。
def _lyric_table(plan) -> dict[int, list[str]]:
    """按小节给出 7 个字：全篇 36 句 252 字，每小节七字，唱完回到开篇再现。

    四声部共用同一张表（同一小节同一句），歌词同步推进，不再各声部错位。
    """
    bars: list[int] = []
    for b in plan.blocks:
        if b.movement == 3 and any(x in b.active for x in ("sop", "alt", "ten", "bs")):
            bars.extend(range(b.start_bar, b.end_bar))
    chars = [ch for line in POEM for ch in line]
    n = len(chars)
    return {bar: [chars[(i * 7 + k) % n] for k in range(7)]
            for i, bar in enumerate(bars)}


def _assign_lyrics_bars(text: str, table: dict[int, list[str]],
                        start_bar: int, block=None, part=None) -> str:
    """给这一块的谱面逐小节配字：每小节前 7 个发声事件各一字，第 8 个是拖腔。"""
    out: list[str] = []
    bar = start_bar
    idx = 0
    for line in text.splitlines():
        st = line.strip()
        if st == "|":
            bar += 1
            idx = 0
            out.append(line)
            continue
        if not st or st.startswith("#") or st.startswith("R"):
            out.append(line)
            continue
        if block is not None and part is not None \
                and AC.voice_sustain(block, part, bar - start_bar):
            out.append(line)
            continue
        syl = table.get(bar)
        if syl and idx < len(syl):
            out.append(f"{line} lyric={syl[idx]}")
        else:
            out.append(line)
        idx += 1
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def _rehearsal_marks(plan, every: int = 8) -> list[tuple[str, int]]:
    """排练号：每乐章从 A 起，每 `every` 小节一个（小节号 0 基）。"""
    out: list[tuple[str, int]] = []
    for mv in (1, 2, 3):
        blocks = [b for b in plan.blocks if b.movement == mv]
        if not blocks:
            continue
        lo = min(b.start_bar for b in blocks)
        hi = max(b.end_bar for b in blocks)
        k = 0
        for bar in range(lo, hi, every):
            out.append((chr(ord("A") + k % 26), bar))
            k += 1
    return out


# ---------------------------------------------------------------- 二乐章主旋律
# 评审：第二乐章整整 100 小节几乎全是长音衬底，缺一条立得住的 3/4 拍抒情
# 主旋律。这里手写一条 16 小节主题（四句、每句 4 小节）+ 展开段 + 尾声，
# 羽调式五声（E G A B D），按段落交给不同声部：A/A' 小提琴，B 双簧管，
# A'' 小提琴 + 长笛，尾声小提琴收束。
def _bar(*notes) -> list[str]:
    out: list[str] = []
    for p, d in notes:
        out.append(p)
        out.extend([AC.HOLD] * (d - 1))
    return out


_MV2_P1 = [_bar(("B4", 1), ("A4", 1), ("G4", 1)), _bar(("E4", 3)),
           _bar(("G4", 1), ("A4", 1), ("B4", 1)), _bar(("D5", 3))]
_MV2_P2 = [_bar(("E5", 1), ("D5", 1), ("B4", 1)), _bar(("A4", 3)),
           _bar(("G4", 1), ("A4", 1), ("B4", 1)), _bar(("E4", 3))]
_MV2_P3 = [_bar(("D5", 1), ("E5", 1), ("G5", 1)), _bar(("E5", 3)),
           _bar(("D5", 1), ("B4", 1), ("A4", 1)), _bar(("B4", 3))]
_MV2_P4 = [_bar(("G4", 1), ("A4", 1), ("B4", 1)),
           _bar(("D5", 1), ("B4", 1), ("A4", 1)), _bar(("G4", 3)), _bar(("E4", 3))]
_MV2_B = [_bar(("E4", 1), ("G4", 1), ("A4", 1)),
          _bar(("B4", 1), ("A4", 1), ("G4", 1)),
          _bar(("A4", 1), ("B4", 1), ("D5", 1)), _bar(("E5", 3)),
          _bar(("D5", 1), ("E5", 1), ("G5", 1)),
          _bar(("E5", 1), ("D5", 1), ("B4", 1)),
          _bar(("A4", 1), ("B4", 1), ("D5", 1)), _bar(("B4", 3))]


_SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
_MV2_SHIFT = 5          # E 羽主题 → A 羽（+5 半音）


def _shift(name: str, k: int) -> str:
    """把 "B4" / "F#5" 移调 k 个半音（只用升号拼写）。"""
    letter, rest = name[0], name[1:]
    acc = 0
    while rest and rest[0] in "#b":
        acc += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    midi = (int(rest) + 1) * 12 + _SEMI[letter] + acc + k
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def _mv2_melody() -> list[list[str]]:
    """100 小节主旋律（与二乐章小节号 0 基一一对应），已移调到 A 羽。"""
    bars: list[list[str]] = []
    bars += _MV2_P1 + _MV2_P2 + _MV2_P1 + _MV2_P2 + _MV2_P3          # A  20
    bars += _MV2_P3 + _MV2_P4 + _MV2_P1 + _MV2_P2 + _MV2_P3[:2]      # A' 18
    bars += _MV2_B + _MV2_B + _MV2_P3 + _MV2_B                       # B  28
    bars += _MV2_P1 + _MV2_P2 + _MV2_P3 + _MV2_P4 + _MV2_P1          # A'' 20
    bars += _MV2_P4 + [_bar(("E4", 3))] * 4 + [_bar(("B4", 3))] * 2 \
        + [_bar(("E4", 3))] * 4                                      # Coda 14
    return [[(_shift(p, _MV2_SHIFT) if p != AC.HOLD else p) for p in bar]
            for bar in bars]


_MV2_OWNER = {"A": "vn1", "A'": "ob1", "B": "ob1", "A''": "vn1", "Coda": "vn1"}


def _apply_mv2_melody(plan, fills, grids) -> None:
    mel = _mv2_melody()
    for b in plan.blocks:
        if b.movement != 2:
            continue
        owner = _MV2_OWNER.get(b.section, "vn1")
        if owner not in b.active:
            b.active.append(owner)
        seg = mel[b.start_bar - 100:b.end_bar - 100]
        text = "\n".join("\n".join(bar) + "\n|" for bar in seg)
        g = grids[b.index]
        dyn = [_dyn(b, i) for i in range(b.bars)]
        expr = _expr(b, None)
        expr["slur_bars"] = 4
        expr["accent"] = False
        if owner != "ob1":
            expr["breath_bars"] = []
        fills.setdefault(owner, {})[b.index] = G.conform(
            text, g, b.bars, owner, dynamics=dyn, expr=expr)


# ff 全奏段砍掉的加倍声部（12 个）
DROP_FF = ("hn4", "tp4", "tbn3", "tbn2", "glock", "xylo",
           "vib", "mar", "cel", "tri", "vn2", "va")

# 打击乐兼奏说明（写在首次发声处）
PERC_NOTE = {
    "sd": "S.D./B.D. 1人兼", "bd": "B.D./S.D. 1人兼",
    "cym": "Cym./Tri./Tam-t. 1人兼", "tri": "Tri./Cym. 1人兼",
    "tam": "Tam-t. 1人兼", "glock": "Glock./Xylo./Vib./Mar. 2人兼",
    "xylo": "Xylo./Glock. 1人兼", "vib": "Vib./Mar. 1人兼",
    "mar": "Mar./Vib. 1人兼", "tb": "Tub.Bells 1人兼",
}


def main() -> int:
    out = REPO / "artifacts" / "yumen"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    LY._VERSES = POEM
    LY.CHARS = tuple(ch for line in POEM for ch in line if not ch.isspace())

    plan = W.build_plan(movements=MOVEMENTS, form_spec=FORM,
                        total_bars=TOTAL_BARS, tension_drive=True,
                        title=TITLE, orch_profile="default")
    plan.parts = [p for p in plan.parts if p.id not in ELECTRO]
    for b in plan.blocks:
        b.active = [pid for pid in b.active if pid not in ELECTRO]
        # 织体分层（评审：主伴分层、别让弦乐全程主导）：
        # 慢板中段 B 交给木管独奏；合唱段弦乐收薄（留 vn1 + cb），
        # 合唱再现段去掉与女低音同八度的 bcl / cfg（平行八度）。
        if b.movement == 1 and b.section == "Intro":
            # 引子不能只有 12 个声部（第一页会是一片空谱表）：弦乐全进 + 木管骨干
            extra = ("vn1", "vn2", "va", "vc", "cb", "fl1", "fl2", "ob1", "cl1",
                     "fg1", "hn1", "hn2")
            b.active = list(dict.fromkeys(list(b.active) + list(extra)))
        if b.movement == 2 and b.section == "B":
            # 慢板中段：木管独奏 + 内声部（中提琴/大提琴/圆号/单簧管）独立走动
            b.active = [p for p in b.active if p not in ("vn1", "va", "vc")]
            b.active = list(dict.fromkeys(list(b.active) + [
                "hn1", "hn2", "cl2", "fl2", "ob2"]))
        if b.movement == 2 and b.section in ("A", "A'"):
            # 慢板织体加厚：木管二线（fl2/ob2/cl2/fg2）进来做内声部对位
            b.active = list(dict.fromkeys(list(b.active) + [
                "fl2", "ob2", "cl2", "fg2"]))
        if b.movement == 2 and b.index in (17, 18, 19):
            # 低音根基：Cb. 从第一小节就进，不再让 Vc. 单扛 16 小节
            b.active = list(dict.fromkeys(list(b.active) + ["cb"]))
        if b.movement == 2 and b.index <= 26:
            # 色彩乐器在 p 段全程挂着会被弦乐糊掉：A/B 段撤掉，A'' 与尾声再点染
            b.active = [p for p in b.active
                        if p not in ("cel", "vib", "mar", "hp")]
        if b.movement == 2 and 27 <= b.index <= 31:
            b.active = [p for p in b.active if p not in ("cel", "vib", "mar")]
        if b.movement == 3 and b.section in ("Chorale", "Chorale'"):
            b.active = [p for p in b.active if p not in ("vn2", "va", "vc")]
        if b.movement == 3 and b.section == "Chorale'":
            b.active = [p for p in b.active
                        if p not in ("bcl", "cfg", "cl1", "cl2")]
        if b.movement == 3 and b.section == "Coda":
            b.active = [p for p in b.active if p not in ("bcl", "cfg")]
        # 配器减法：ff 全奏段砍掉加倍声部（评审：51 个 part 全挂互相掩蔽）
        if (b.movement == 1 and b.index in (10, 11, 13, 14, 15, 16)) or \
                (b.movement == 3 and b.index in (42, 43, 44, 45, 46)):
            b.active = [p for p in b.active if p not in DROP_FF]
        # 一乐章 p 级喘息点：弦乐 + 木管独奏（不再 ff→f→ff 折返）
        if b.movement == 1 and b.index == 12:
            b.active = ["vn1", "vn2", "va", "vc", "cb", "fl1", "ob1", "cl1",
                        "fg1", "hp"]
        # 三乐章尾声：fff 之后 10 小节 pp 弦乐 + 单响 Tam-tam + 管钟，
        # 合唱轻声再现开篇（「斜月沉沉藏海雾」式收束）
        if b.movement == 3 and b.index in (47, 48):
            b.active = ["vn1", "vn2", "va", "vc", "cb", "tam", "tb",
                        "sop", "alt", "ten", "bs"]
    dens = {b.index: MOVEMENTS[b.movement - 1].density for b in plan.blocks}
    grids = {b.index: G.grid_for(b.time, dens.get(b.index, "normal"))
             for b in plan.blocks}
    chorus = {m.index for m in MOVEMENTS if m.has_chorus}
    print(f"计划：{len(plan.parts)} 分谱 / {len(plan.blocks)} 块 / "
          f"{plan.bars} 小节", flush=True)

    lyr_table = _lyric_table(plan)
    # 每声部在每乐章首次发声的块（挂兼奏说明）
    first_blk: dict[tuple[int, str], int] = {}
    for b in plan.blocks:
        for pid in b.active:
            first_blk.setdefault((b.movement, pid), b.index)
    prev_dyn: dict[int, str] = {}
    fills: dict[str, dict[int, str]] = {}
    for b in plan.blocks:
        g = grids[b.index]
        for p in plan.parts:
            if p.id not in b.active:
                continue
            dyn = [_dyn(b, i, p) for i in range(b.bars)]
            expr = _expr(b, p)
            texts: dict[tuple[int, int], str] = {}
            if p.family == "strings":
                texts.update(AC.bow_marks(b, p, g, idx=plan.parts.index(p)))
            if p.family == "brass":
                d0 = dyn[0] or prev_dyn.get(b.movement, "")
                if d0 in ("p", "mp"):
                    texts[(0, -1)] = "con sord."
                elif d0 in ("f", "ff", "fff") and \
                        prev_dyn.get(b.movement, "") in ("p", "mp"):
                    texts[(0, -1)] = "senza sord."
            if b.movement == 3 and b.index == 46 and p.id in ("vn1", "sop", "tbn1"):
                texts[(b.bars - 2, -1)] = "dim."     # fff → pp 的过渡记号
            if p.id in PERC_NOTE and first_blk.get((b.movement, p.id)) == b.index:
                texts[(0, -1)] = PERC_NOTE[p.id]
            fixed = G.conform(AC.action_drafter(b, p, g, idx=plan.parts.index(p),
                                                variant=b.index),
                              g, b.bars, p.id, dynamics=dyn, expr=expr,
                              texts=texts or None)
            if p.instrument in LY._VOICE_KEYS and b.movement in chorus:
                fixed = _assign_lyrics_bars(fixed, lyr_table, b.start_bar,
                                            block=b, part=p)
            fills.setdefault(p.id, {})[b.index] = fixed
        if dyn and dyn[0]:
            prev_dyn[b.movement] = dyn[0]

    _apply_mv2_melody(plan, fills, grids)

    # 兜底：仍然全程不发声的声部从编制里去掉（空谱表裁剪）
    silent = [p.id for p in plan.parts
              if not any(not ln.strip().startswith("R")
                         for t in fills.get(p.id, {}).values()
                         for ln in t.splitlines() if ln.strip() and ln.strip() != "|")]
    if silent:
        print(f"裁剪空谱表：{silent}", flush=True)
        plan.parts = [p for p in plan.parts if p.id not in silent]

    plan.rehearsal = _rehearsal_marks(plan)
    plan.movement_titles = {
        start: MV_TITLES[mv] for mv, _label, start, _k, _t, _tp in plan.movement_meta}
    score_text = G.render_score(plan, fills)
    (out / "score.txt").write_text(score_text, encoding="utf-8")
    print(f"组装完成：{len(score_text) / 1e6:.2f} MB 谱面文本", flush=True)

    rep = G.judge(score_text, spec=FORM)
    n0 = len(rep["defects"])
    print(f"审计：{n0} 条缺陷", flush=True)
    for d in rep["defects"][:20]:
        print("   ", d.get("code"), d.get("where"), str(d.get("detail"))[:100])
    fixed_text, fix = G.repair(plan, score_text, rep, max_rounds=4, spec=FORM)
    final = fix["final"]
    (out / "score.txt").write_text(fixed_text, encoding="utf-8")
    print(f"修复 {len(fix['rounds'])} 轮，剩余缺陷 {len(final['defects'])} 条",
          flush=True)

    marks = plan.rehearsal
    report = {
        "title": TITLE,
        "composer": plan.composer,
        "form_spec": FORM,
        "tonality": "I: D yu -> II: A yu -> III: D yu",
        "bars_per_movement": [c for _, c in plan.form_sections],
        "parts": len(plan.parts),
        "dropped_parts": list(ELECTRO) + silent,
        "rehearsal": [{"mark": m, "bar": b + 1} for m, b in marks],
        "drafter": "action",
        "tension_drive": True,
        "plan": W.summary(plan),
        "defectsBefore": n0,
        "defectsAfter": len(final["defects"]),
        "repairRounds": fix["rounds"],
        "defects": final["defects"][:200],
        "seconds": round(time.time() - t0, 1),
    }
    (out / "audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    doc = audit_orch.parse(fixed_text)
    ae = AE.analyze(doc, AE.fit_ngram([doc]))
    (out / "aesthetics.json").write_text(
        json.dumps(ae, ensure_ascii=False, indent=1), encoding="utf-8")
    ten = ae["tension"]
    print(f"美学实测：peakBar={ten['peakBar']} ({ten['peakPosition']:.3f}), "
          f"dynamicRange={ten['dynamicRange']:.3f}, "
          f"breathSlope={ae['breath']['slope']:.3f}", flush=True)

    res = X.export(doc, transposed=False, title=TITLE, composer=plan.composer)
    if res.errors:
        print(f"** 总谱导出有 {len(res.errors)} 处错误 **", flush=True)
        for e in res.errors[:10]:
            print("   ", e, flush=True)
    else:
        (out / "score.musicxml").write_text(res.xml, encoding="utf-8")
        print(f"总谱 → {out / 'score.musicxml'}", flush=True)

    parts_dir = out / "parts"
    parts_dir.mkdir(exist_ok=True)
    n_ok = n_err = 0
    for p in plan.parts:
        r = X.export(doc, transposed=True, part_ids=[p.id],
                     title=TITLE, composer=plan.composer)
        if r.errors:
            n_err += 1
            continue
        (parts_dir / f"{p.id}.musicxml").write_text(r.xml, encoding="utf-8")
        n_ok += 1
    print(f"分谱：{n_ok} 份成功，{n_err} 份有错", flush=True)
    print(f"用时 {time.time() - t0:.1f}s → {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

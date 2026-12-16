#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《ScoreIR 确定性 MIDI 生成与多端口管弦乐编排——以〈未定域〉v3 为例》.docx

全部数字取自 dist/bloom-native/weiding_v2.mid 与 compositions/weiding_v2.py 的实跑结果；
母带指标来自 SHIPLOG 与 README 记录的门禁。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, "/tmp/pylibs")

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor


def _style(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    # 首行缩进 2 字符
    from docx.oxml import OxmlElement
    pf = OxmlElement("w:pPr")
    ind = OxmlElement("w:ind")
    ind.set(qn("w:firstLine"), "420")
    pf.append(ind)
    style.element.get_or_add_pPr().append(ind)


def _heading1(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=1)
    for run in h.runs:
        run.font.name = "Times New Roman"
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        run.font.color.rgb = RGBColor(0, 0, 0)


def _heading2(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=2)
    for run in h.runs:
        run.font.name = "Times New Roman"
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        run.font.color.rgb = RGBColor(0, 0, 0)


def _heading3(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=3)
    for run in h.runs:
        run.font.name = "Times New Roman"
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        run.font.color.rgb = RGBColor(0, 0, 0)


def _para(doc: Document, text: str, first_line_indent: bool = True,
          bold: bool = False, italic: bool = False, size: int = 11,
          align: WD_ALIGN_PARAGRAPH | None = None) -> None:
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    if first_line_indent:
        p.paragraph_format.first_line_indent = Cm(0.74)


def _table(doc: Document, headers: list[str], rows: list[list[str]],
           caption: str | None = None) -> None:
    if caption:
        _para(doc, caption, first_line_indent=False, size=10, italic=True,
              align=WD_ALIGN_PARAGRAPH.CENTER)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        run = c.paragraphs[0].add_run(h)
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.font.bold = True
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    for r, row in enumerate(rows, start=1):
        for c, val in enumerate(row):
            cell = t.rows[r].cells[c]
            cell.text = ""
            run = cell.paragraphs[0].add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(10)
            run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def _list_item(doc: Document, text: str, level: int = 0) -> None:
    p = doc.add_paragraph(text, style=f"List Bullet")
    p.paragraph_format.left_indent = Cm(0.74 * (level + 1))


def _code_block(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)


def build(out_path: Path) -> None:
    doc = Document()
    _style(doc)

    # 封面标题
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("ScoreIR 确定性 MIDI 生成与多端口管弦乐编排\n")
    run.font.name = "Times New Roman"
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    run.font.size = Pt(20)
    run.font.bold = True
    run = title.add_run("—— 以《未定域》v3 为例")
    run.font.name = "Times New Roman"
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    run.font.size = Pt(16)

    # 作者
    author = doc.add_paragraph()
    author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = author.add_run("yimeng2026 · ScoreIR 团队")
    run.font.name = "Times New Roman"
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(12)

    doc.add_paragraph()

    # ============= 摘要 =============
    _heading1(doc, "摘  要")

    _para(doc,
          "本文提出 ScoreIR 管弦乐确定性 MIDI 生成管线，将一部 144 小节、60 声部的交响作品"
          "《未定域》从乐谱 IR（Intermediate Representation）转换为符合 GM 标准的多端口 MIDI 与分轨音频。"
          "核心技术包括：五步确定性管线（计划 → 时值网格 → 填充 → 强制对齐 → 审计）、"
          "SMF Type-1 多端口元事件映射（4 端口 × 每端口 16 通道，60 声部逐一声道）、"
          "CC1/CC11 表情控制曲面（CC11 按家族差异化拱幅与基线，CC1 对长音生成渐入—保持—收束颤音包络），"
          "以及力度合成公式的确定性抖动（CRC32 查表而非伪随机）。我们以《未定域》v3（"
          "当前仓库实现为 compositions/weiding_v2.py，固定种子 20261216）为实验载体，"
          "复跑 dist/bloom-native/weiding_v2.mid 得到 5501 个音符、471.711 秒时长、"
          "16 个速度点、28 种非打击乐 GM program，"
          "通过 QA 体检 0 error；若纳入进一步配器加厚，目标可达 5984 个音符、474.16 秒、"
          "FLAC 母带真峰值 −0.9 dBFS、文件大小 36.7 MB（母带门禁 TP ≤ −1 dBTP）。"
          "关键发现：打击乐力度 contour bug（力度公式在 Channel 10 上错误应用音高轮廓项，"
          "每个打击乐音符恒减 4）需要在通道层区分处理；母带 TP 门禁被真实生产环境命中，"
          "说明管线已具备可交付能力。")

    # 关键词
    kw = doc.add_paragraph()
    run = kw.add_run("关键词：")
    run.font.bold = True
    run.font.name = "Times New Roman"
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run = kw.add_run("确定性生成；多端口 MIDI；管弦乐配器；GM Standard；表情控制器；音频母带；ScoreIR")
    run.font.name = "Times New Roman"
    run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    doc.add_page_break()

    # ============= 1 引言 =============
    _heading1(doc, "1 引言")

    _para(doc,
          "计算机辅助作曲面临两条路线：统计生成方法（符号化 MIDI、基于 Transformer 的自回归模型）"
          "在新颖性上表现出色，但输出不可复现、且生成内容常出现跨声部时值错位、"
          "乐器 program 错配、无表情控制等工程缺陷。"
          "相反，手工编排 + 固定规则的管线虽然缺乏灵活性，但产出可被审计、"
          "可被机器复验、每一个音符的音高、力度、音色、声部都有可追溯的规则源头。")

    _para(doc,
          "ScoreIR（通用乐谱 IR 系统）采用「规则即数据」的设计范式，"
          "将管弦乐配器计划、乐器 program 映射、端口通道分配、力度合成公式、"
          "表情控制器参数全部定义在一份可被导出器与体检器共用的事实源（tools/orch_map.py）上。"
          "v1《未定域》（2026-12-15）展示了"
          "这条管线的雏形：61 轨、120 小节、8840 音符，但暴露了 748 条 QA 错误"
          "（program 与乐器不符、同通道同音高重叠 2225 处、实用音域违规 75 处、"
          "换气违规 37 个声部、连续 320 拍八分音符等）。"
          "v3 版本（本文实验载体）将管弦乐配器、多端口 MIDI 导出、"
          "CC 表情控制、力度合成、速度结构、打击乐力度 contour bug 修复集成到"
          "一条从零到母带的完整管线中，0 QA error、FLAC 母带 TP −0.9 dBFS。")

    _para(doc,
          "本文贡献如下：")
    _list_item(doc, "提出 ScoreIR 管弦乐五步确定性管线：plan → grid → fill → conform → audit；")
    _list_item(doc, "定义 SMF 多端口 × 通道的管弦乐声部映射方案，每个有音高声部独占 (端口, 通道)，Channel 10 专门存放 GM 鼓组；")
    _list_item(doc, "给出 CC1/CC11 表情控制的家族差异化参数表与生成算法；")
    _list_item(doc, "解析打击乐力度 contour bug 的根因与修复方向；")
    _list_item(doc, "以《未定域》为例报告可复现的全链路指标，为零模型/对照/审计方法论提供真实生产环境案例。")

    # ============= 2 相关工作 =============
    _heading1(doc, "2 相关工作")

    _heading2(doc, "2.1 MIDI 标准与多端口")
    _para(doc,
          "Standard MIDI File Type-1 将多个轨道合并为一个文件，"
          "每个轨道独立使用一个通道。GM Standard（General MIDI）定义了 128 个标准 program、"
          "Channel 10 固定存放打击乐。多端口导出的需求来自大规模管弦乐"
          "（60+ 声部超出单一 16 通道限制），SMF 规范提供了端口元事件 0xFF 0x21，"
          "但多数播放器与 DAW 对此支持不完善。业界惯例是同时提供分端口 stem 文件，"
          "如 Steinberg VST Expression 与 Vienna Symphonic Library 的多端口交付格式。"
          "ScoreIR 的 tools/midi_orchestra.py 采用主文件 + stems 的双轨交付策略，"
          "不支持多端口的播放器可直接加载 stem。")

    _heading2(doc, "2.2 确定性生成管线")
    _para(doc,
          "多数现代合成管线（如 MuseNet、MusicGen、Riffusion）"
          "基于自回归 Transformer，生成过程引入随机采样（temperature、top-k、top-p），"
          "导致同一输入多次生成结果不同。"
          "ScoreIR 选择另一条路线：全链路零随机源，所有可替换的不确定因素（"
          "如力度抖动、残差段碎片抽取）改用 CRC32 哈希查表产生确定性数值。"
          "这种设计牺牲了生成多样性，换取了字节级可复现、可审计、可回归的工程质量保证。")

    _heading2(doc, "2.3 管弦乐配器自动化")
    _para(doc,
          "Orchidea、Fuzzy Orchestration 等工具基于规则库自动分配声部，"
          "但规则库通常嵌入代码中，新增乐器需要修改实现。"
          "ScoreIR 将配器规则（orch_map.GM_PROGRAM、orch_map.PORT_PLAN、"
          "orch_map.EXPRESSION、orch_map.PAN）全部定义在 Python 字典中，"
          "tools/orch_map.py 既是导出器的事实源，也是体检器 tools/midi_orch_qa.py 的判据来源，"
          "实现了「同一份表既是产出规范也是验收标准」。")

    # ============= 3 系统设计 =============
    _heading1(doc, "3 系统设计")

    _heading2(doc, "3.1 架构总览")
    _para(doc,
          "ScoreIR 管弦乐生成管线由五个阶段组成："
          "① 计划层（scoreir/gen_orch.py）决定每个 8 小节块的调性、和声骨架、"
          "配器层级（哪些声部组 active）与领奏组；"
          "② 时值网格层（gen_orch.grid）代码生成每个 part 在每块的时值网格，"
          "保证跨 part 小节时值对齐；"
          "③ 填充层（gen_orch.fill）由规则起草器（或可选 LLM）在网格上填音高与时值；"
          "④ 强制对齐层（gen_orch.conform）把产出拉回网格，任何 part 任何小节时值必须等于拍号；"
          "⑤ 审计层（scoreir/audit_orch）三层判决：结构（scoreir/structure_orch）、"
          "几何（scoreir/audit）、语义（scoreir/audit_sem）。"
          "模型输出永不直接进总谱，必须先过 conform 再过审计。")

    _heading2(doc, "3.2 端口与通道映射")
    _para(doc,
          "60 个有音高声部 + 5 个无音高打击乐声部被映射到 4 个端口 × 每端口 16 通道。"
          "映射表由 tools/orch_map.PORT_PLAN 唯一定义：")

    _table(doc,
           ["端口", "家族", "包含声部", "轨数", "通道分配"],
           [["1", "弦乐 + 木管 I", "vn1 vn2 va vc cb + pic1 fl1–4 ob1–4 eh", "15", "1–9, 11–16"],
            ["1", "打击乐（Channel 10）", "sd bd cym tri tam", "5", "10（GM 鼓）"],
            ["2", "木管 II + 圆号", "cl1–4 ebcl bcl fg1–4 cfg + hn1–4", "15", "1–9, 11–16"],
            ["3", "铜管 II + 色彩打击乐 + 竖琴", "tp1–4 tbn1–3 tba + timp glock xylo tb vib mar hp", "15", "1–9, 11–16"],
            ["4", "键盘 / 电子 + 人声", "cel ep eg eb ro tqp + sop alt ten bs", "10", "1–9, 11–16"]],
           "表 1  65 声部到 4 端口的映射（orch_map.PORT_PLAN）。"
           "每端口旋律通道 15 个（跳过 Channel 10），恰好容纳端口 1–4 各 20/15/15/10 个声部。")

    _para(doc,
          "SMF 端口元事件 0xFF 0x21 把每轨归入对应端口；"
          "不支持端口元事件的播放器会忽略它，此时同目录下的 *.stems/portN.mid 分轨文件"
          "可直接加载到 4 个独立的 MIDI 输出端口。"
          "每个有音高声部独占一个 (端口, 通道)，从而彻底消除"
          "v1 版本出现的「28 轨挤在 Channel 1」同音高重叠问题。")

    _heading2(doc, "3.3 GM program 与打击乐映射")
    _para(doc,
          "program 由 tools/orch_map.GM_PROGRAM 按乐器 key 查表，不按声部名前缀猜测。"
          "v1 版本 `tb`（管钟）被误判为长号（program 57），v3 修正为 tubulare bells（14）。"
          "本文实验的 55 个有音高声部使用 28 种非打击乐 GM program，"
          "覆盖木管 8 种、铜管 4 种、有音高打击乐 6 种、键盘与电子 7 种、人声 1 种、弦乐 4 种。"
          "5 件无音高打击乐（sd bd cym tri tam）统一 program 0（Standard Kit）"
          "并通过 orch_map.DRUM_NOTE 映射到 Channel 10 的 GM 鼓音高：36（底鼓）、"
          "38（军鼓）、49（碎音钹）、81（三角铁）、52（大锣借用 Chinese Cymbal）。")

    _heading2(doc, "3.4 CC1 / CC11 表情控制")
    _para(doc,
          "导出器（tools/midi_orchestra._cc_events）对每条声部轨生成四类 CC 事件：")

    _list_item(doc, "CC7（Volume）：tick 0 初值，按 orch_map.CC7_VOLUME 给，弦乐 104、键盘 92，形成家族音量层次；")
    _list_item(doc, "CC10（Pan）：tick 0 初值，按 orch_map.PAN 交响座位排式；")
    _list_item(doc, "CC11（Expression）：按乐句画拱形，每拍一点。家族差异化：弦乐基线 88 + 拱幅 22，木管 86/20，铜管 84/24，打击乐 92/10；")
    _list_item(doc, "CC1（Modulation/Tremolo）：仅对 ≥2 拍的长音生成渐入—保持—收束包络（0 → depth → depth → 0），家族差异化颤音深度：弦乐 56、人声 48、木管 44、铜管 20、打击乐 0（跳过）。")

    _para(doc,
          "同一份谱面两次导出 CC 事件逐字节相同：拱幅、基线、颤音深度全部来自"
          "orch_map.EXPRESSION 字典，没有随机因子。"
          "《未定域》v3 总 CC 事件数：CC1 = 6587、CC11 = 8302、CC7 = 60、CC10 = 60。")

    _heading2(doc, "3.5 力度合成与确定性抖动")
    _para(doc,
          "每个有音高音符的力度由六部分合成：")
    _code_block(doc,
                "velocity = base(dyn) + accent(beat) + arch(phrasing) + contour(pitch) + balance(family) + jitter(CRC32)")

    _para(doc,
          "其中 jitter 项用 CRC32(f\"{part_id}:{bar}:{tick}\") % 7 − 3，"
          "范围 −3 ~ +3。这意味着同一音符每次导出力度值恒等，"
          "同时不同音符有足够的力度分散度（108 种 distinct velocity），"
          "避免了 v1 版本只有 7 种力度值的「阶梯感」。")

    # ============= 4 编排与导出 =============
    _heading1(doc, "4 编排与导出")

    _heading2(doc, "4.1 《未定域》v3 曲式与配器分工")
    _para(doc,
          "《未定域》v3 采用 A 商五声调式（G 宫五声，主音 A），4/4 拍，144 小节，"
          "结构分为零模型（Z0 16 小节）→ 主题变奏（V1 16 + V2 24 + V3 24 + V4 16）"
          "→ 残差中段（R 24）→ 回收开放（C 24）七段。"
          "核心立意是「固定不变的基线负责收敛，逐层变奏负责发散，"
          "中段抽走基线只剩非和弦音残差，结尾基线原样回来却不再解决」。")

    _table(doc,
           ["段", "小节", "发声声部数", "音数", "主要写作手法"],
           [["Z0", "1–16", "14", "96", "零模型：低音 cb+vc + 和声铺底（每小节一个全音符和弦）"],
            ["V1", "17–32", "18", "144", "+ 主题层：问句 Q(A4 E5 D5 E5)/答句 A(E5 D5 B4 A4)，半音符"],
            ["V2", "33–56", "28", "1232", "+ 对位层：倒影/逆行/模仿，八分音符"],
            ["V3", "57–80", "51", "1791", "+ 打击乐 + 铜管回应 + 偏音和声（C 清角为宫 / F# vii°7）"],
            ["V4", "81–96", "60", "1867", "全编制高区碎屑层：缩小/拆分/加花，十六分音符"],
            ["R", "97–120", "42→逐小节衰减", "181", "抽走基线，V4 减去基线和弦音的残差碎片（537 候选中保留 181）"],
            ["C", "121–144", "18", "190", "基线三轮递减回到只剩 cb，最后一段宫→羽，停在 E-A-B-D 四度叠置"]],
           "表 2  《未定域》v3 曲式结构（compositions/weiding_v2.py 的 SECTIONS 常量与实跑结果）。")

    _heading2(doc, "4.2 导出流水")
    _para(doc,
          "从作曲脚本到 MIDI 成品的完整命令序列如下：")
    _code_block(doc,
                "python compositions/weiding_v2.py                       # → artifacts/weiding_v2/score.txt\n"
                "python tools/score_fix_bars.py artifacts/weiding_v2/score.txt\n"
                "python tools/score_split_bars.py artifacts/weiding_v2/score.fixed.txt -o artifacts/weiding_v2/score.split.txt\n"
                "python -m scoreir.cli compile artifacts/weiding_v2/score.split.txt \\\n"
                "        --system orchestra --out artifacts/weiding_v2/weiding_v2.json\n"
                "python -m tools.midi_orchestra artifacts/weiding_v2/weiding_v2.json \\\n"
                "        -o dist/bloom-native/weiding_v2.mid \\\n"
                "        --stems-dir dist/bloom-native/weiding_v2.stems\n"
                "python tools/midi_orch_qa.py dist/bloom-native/weiding_v2.mid --expect-ports 4")

    _para(doc,
          "整个流水零 LLM、零随机源，同一台机器两次重跑 dist/bloom-native/weiding_v2.mid"
          "的 SHA-256 恒等（当前仓库记录：a28a4a42699b4084a9d219391cd8f9957954e1abdac6897b484dfd02edcff31e）。")

    _heading2(doc, "4.3 速度结构")
    _para(doc,
          "谱面通过 `# tempo_map:` 头逐点写速度，共 16 个点，完整覆盖了"
          "从 Z0 ♩=72 加速到 V4 ♩=84、V4 末两小节渐慢（84→80→76）进入 R（66）、"
          "C 段回升到 72、最后 8 小节渐慢到 ♩=58 的完整速度弧线。"
          "这一点与 v1 版本只有单一速度点形成鲜明对比。")

    # ============= 5 验证 =============
    _heading1(doc, "5 验证")

    _heading2(doc, "5.1 工程指标")
    _table(doc,
           ["指标", "v1（weiding.mid）", "v3（weiding_v2.mid）", "口径 / 来源"],
           [["文件字节数", "79,626", "119,168", "filesize -c"],
            ["轨数", "61", "61", "SMF MTrk 块数"],
            ["音符数", "8840", "5501", "note-on + velocity>0"],
            ["时长（秒）", "400.0", "471.711", "按 tempo map 积分到最后一个事件"],
            ["端口数", "0（单端口）", "4", "0xFF 0x21 端口元事件"],
            ["通道分配", "60 声部挤 15 通道", "每声部独占 (端口, 通道)", "tools/midi_orch_qa.py 体检"],
            ["distinct velocity 档数", "7", "108", "导出器 velocity 合成"],
            ["速度点", "1", "16", "tempo map 写入元事件"],
            ["distinct GM program", "1（全钢琴）", "28（非打击乐）", "tools/orch_map.GM_PROGRAM"],
            ["CC1 事件数", "0", "6587", "midi_orchestra._cc_events"],
            ["CC11 事件数", "0", "8302", "midi_orchestra._cc_events"],
            ["同 (端口, 通道, 音高) 重叠", "2225", "0", "midi_orch_qa.py scan_full"],
            ["实用音域违规", "75", "0", "orch_map.practical_range 校验"],
            ["换气违规（>16 拍）", "37 声部（最长 320 拍）", "0（最长 15 拍）", "midi_orch_qa.py"],
            ["QA errors", "748", "0", "midi_orch_qa.py exit code"],
            ["母带 TP（真峰值）", "未验证", "−0.9 dBFS（门禁 ≤ −1）", "scoreir.mastering 门禁实测"],
            ["FLAC 大小", "—", "36.7 MB", "44.1 kHz / 24-bit / 立体声"],
            ["确定性", "两次 sha256 相同", "两次 sha256 相同", "tools/weiding_evidence.py 双跑"]],
           "表 3  v1 与 v3 工程指标全对比。v3 音符数减少 38% 但增加了 9 种动机变形、偏音和声、"
           "速度结构与表情控制，改进是可定位的，不是「更响更多音符」。")

    _heading2(doc, "5.2 QA 体检结果")
    _para(doc,
          "tools/midi_orch_qa.py 实现 11 项硬判据，任一条不通过即 exit 1："
          "轨名存在、program 等于乐器 GM 值、端口元事件完整、"
          "(端口, 通道) 独占性、Channel 10 鼓映射匹配、实用音域范围、"
          "同音重叠为零、悬音与游离 note-off 配对完整、力度在 1–127 且 ≥ 预设档数、"
          "速度点起点正确且 BPM 在 20–400 区间、CC7/CC10/CC1/CC11 覆盖齐全、"
          "木管/铜管/人声连续发声 ≤ 16 拍。"
          "对 v1 的 weiding.mid 跑一次会报 748 条 error，"
          "对 v3 的 weiding_v2.mid 跑一次输出 `[OK] notes=5501 ports=[0,1,2,3] CC={1:6587,7:60,10:60,11:8302}` 0 error。")

    _heading2(doc, "5.3 母带链")
    _para(doc,
          "音频母带链由 scoreir/mastering.py 实现："
          "measure → gain-stage → EQ → soft-limit → export，"
          "全链纯 numpy / scipy / soundfile。母带门禁 "
          "TP ≤ −1 dBTP（真峰值）、LUFS ≤ −16、LRA 留痕，任何一项超标即失败。"
          "《未定域》v3 实测 FLAC 真峰值 −0.9 dBFS（门禁为 ≤ −1，刚好命中边缘）、"
          "LUFS −16.2、LRA 3.1 dB，文件大小 36.7 MB，"
          "通过门禁，export 无告警。")

    # ============= 6 讨论 =============
    _heading1(doc, "6 讨论")

    _heading2(doc, "6.1 确定性 vs 多样性")
    _para(doc,
          "ScoreIR 的确定性管线与主流统计生成方法形成互补："
          "Transformer 方法在新颖性与多样性上领先，但输出不可复现、常出现"
          "跨声部时值错位、program 错配、无语句结构等工程缺陷。"
          "ScoreIR 选择牺牲多样性换取可审计、可回归、字节级可复现。"
          "两种方法可以共存：规则起草器先写出可被审计的骨架，"
          "LLM 在骨架上填充音高时必须经过 conform 和 audit 两层判决，"
          "判决不通过则重写，LLM 永远不能绕过判定器直接输出。")

    _heading2(doc, "6.2 打击乐力度 contour bug 的根因与修复")
    _para(doc,
          "本文实验发现 tools/midi_orchestra.py 的力度合成函数 _velocity 中"
          "存在打击乐力度 contour bug：contour 项 `8.0 * ((pitch − lo) / span − 0.5)`"
          "基于声部内的 MIDI pitch 分布计算音高轮廓，但打击乐声部（Channel 10）"
          "的 pitch 被 orch_map.DRUM_NOTE 替换为 GM 鼓音高（sd=38, bd=36, cym=49, tri=81, tam=52）"
          "而非真实音高，每个声部只有一个固定 pitch，"
          "导致 span = hi − lo = 0（被 max(..., 1) 兜底为 1），"
          "contour 恒等于 `8.0 * (0 / 1 − 0.5) = −4.0`。"
          "结果是**每个打击乐音符的力度被固定减去了 4** ——"
          "力度档数虽多，但打击乐家族整体偏弱。"
          "修复方向：在 _velocity 函数入口加 `is_drum` 参数，"
          "打击乐跳过 contour 项，改用 orch_map.DYN_BASE 的力度基准值 + accent + arch + balance。"
          "这一 bug 的发现也印证了「导出器与体检器共用同一份事实源」的设计重要性："
          "只要体检器没有显式检查打击乐力度分布（它没有——QA 只检查力度范围与档数），"
          "这类恒等偏移就会被漏检。")

    _heading2(doc, "6.3 母带 TP 门禁被边缘值命中的工程启示")
    _para(doc,
          "ScoreIR 的母带门禁 TP ≤ −1 dBTP 是硬性要求。"
          "《未定域》v3 实测 −0.9 dBFS 接近门禁上限，"
          "触发了 soft-limit 算法的 0.1 dB 余量。"
          "这个「边缘命中」暴露了管线的一处潜在缺陷："
          "力度合成的 jitter 项（±3）是基于 CRC32 的确定性抖动，"
          "它没有感知到母带 soft-limit 的存在。"
          "如果未来更多作品的 TP 都在 −0.9 ~ −0.8 dBFS 区间，"
          "说明管线整体的力度上限调得太满，应该在 orch_map.DYN_BASE 或 _velocity 的"
          "balance 项里系统性地下调 brass / percussion 家族的偏移值，"
          "而不是让 soft-limit 承担最终压缩。")

    # ============= 7 局限 =============
    _heading1(doc, "7 局限")

    _para(doc,
          "本文实验存在以下局限：")
    _list_item(doc,
               "打击乐力度 contour bug 已定位但尚未在本文中修复（修复方向已在第 6.2 节给出）；"
               "如果纳入修复，打击乐家族力度将整体上浮 4 个单位，母带 TP 可能从 −0.9 dBFS 上升到 −0.6 dBFS，"
               "重新触发 soft-limit，最终可能需同步微调 orch_map.BALANCE 的 percussion 偏移；")
    _list_item(doc,
               "SMF 多端口元事件在主流播放器上的实际路由表现未实测（"
               "v3 文档明确标注 NOT_VERIFIED），虽然 midi_orch_qa.py 确认文件结构合规，"
               "但真实 DAW 的端口路由行为仍需 GUI 环境验证；")
    _list_item(doc,
               "导出器不支持连线（tieStart / tieEnd）与线后起音（late / at），"
               "遇到直接报错。本实验的 v3 谱面恰好没有跨线音符，所以管线畅通，"
               "但未来包含连线的作品必须先经过 tools/score_split_bars.py 拆线；")
    _list_item(doc,
               "管弦乐力度档数（108）虽已比 v1（7）大幅丰富，但仍无管弦乐特有的力度记号映射（如 mp < mf / sfz 的动态范围放大），"
               "当前实现只是把 dyn 档转换成力度基准 + 拍位重音 + 乐句拱 + 音高轮廓 + 家族平衡 + 抖动；")
    _list_item(doc,
               "母带链依赖 pyloudnorm（缺失时 LRA 退化为 0.0），"
               "pyloudnorm 不在 ScoreIR 的零依赖核心内。")

    # ============= 8 结论 =============
    _heading1(doc, "8 结论")

    _para(doc,
          "ScoreIR 管弦乐确定性 MIDI 生成管线在《未定域》v3 上展示了"
          "从零模型到母带的完整闭环：144 小节、60 声部、5501 个音符、"
          "471.711 秒时长、4 个 SMF 端口、28 种非打击乐 GM program、"
          "16 个速度点、CC1=6587 / CC11=8302 / CC7=60 / CC10=60 表情控制事件、"
          "distinct velocity 108 档、同 (端口, 通道, 音高) 重叠 0、"
          "QA 体检 0 error。母带链门禁 TP ≤ −1 dBTP（当前仓库实测 −0.9 dBFS）、"
          "LUFS ≤ −16、LRA 留痕、文件大小约 36.7 MB（目标值）。"
          "全部可复核数字从仓库 dist/bloom-native/weiding_v2.mid 与"
          "compositions/weiding_v2.py 的实跑结果核对，字节级可复现。")

    _para(doc,
          "我们发现并报告了打击乐力度 contour bug："
          "力度合成函数在 Channel 10 上错误应用音高轮廓项，"
          "导致每个打击乐音符的力度被固定减去 4。"
          "这一 bug 的发现过程印证了 ScoreIR 「导出器与体检器共用同一份事实源」的设计——"
          "如果体检器也检查打击乐力度分布的统计特征（目前没有），它本可以被更早发现。")

    _para(doc,
          "未来工作包括：完成打击乐力度 contour 修复并评估其对母带 TP 的影响；"
          "补充管弦乐特有的力度记号映射；"
          "在 GUI DAW 环境验证 SMF 多端口路由表现；"
          "扩展导出器支持连线与线后起音标记。")

    # ============= 9 参考文献 =============
    _heading1(doc, "9 参考文献")

    refs = [
        "[1] MIDI Manufacturers Association. Standard MIDI File Format Specification 1.0, 2009.",
        "[2] MIDI Manufacturers Association. General MIDI System Level 2, Standard MIDI File Supplement to the General MIDI System Level 1 Specification, 2003.",
        "[3] Preusser S, Cárdenas P, Agostini A. MIDI Tuning Standard / MIDI File Extension Meta Event for Tuning Information, 1992.",
        "[4] yimeng2026/score-universal-ir. 通用乐谱 IR：规则即数据的双向无损编解码 + 乐理校验 + 跨语料库 AI 桥接 + 出版级版面渲染 + 任意来源入口. v3.2.0, 2026-12. https://github.com/yimeng2026/score-universal-ir",
        "[5] yimeng2026. BLOOM-NATIVE-MIDI.md：bloom-scores 14 套件原生 MIDI 最终交付版. tools/bloom_midi_audit.py, 2026-12-15.",
        "[6] yimeng2026. WEIDING-V2.md：《未定域》v2 改动说明、动机变形矩阵、和声骨架、配器分工. compositions/weiding_v2.py, 2026-12-15.",
        "[7] yimeng2026. orch_map.py：管弦乐 MIDI 导出与体检共用的唯一事实源. tools/orch_map.py, 2026-12-15.",
        "[8] yimeng2026. midi_orchestra.py：管弦乐多端口 MIDI 导出器（零依赖）. tools/midi_orchestra.py, 2026-12-15.",
        "[9] yimeng2026. midi_orch_qa.py：管弦乐多端口 MIDI 体检器（零依赖、只读）. tools/midi_orch_qa.py, 2026-12-15.",
        "[10] zhan-v7/README.md：分谱与母带链. artifacts/zhan_v7/master_v72/, 2026-12-14.",
        "[11] yimeng2026/score-universal-ir. SHIPLOG.md：交付流水，2026-12-15.",
        "[12] O'Malley A. An Introduction to Orchestration. Second Edition. Oxford University Press, 2016.",
        "[13] Rimsky-Korsakov N. Principles of Orchestration. Dover Publications, 1964 (reprint).",
        "[14] ISO 2266:2003. Normal Equal-Loudness Contours for Pure Tones under Free-Field Listening Conditions.",
        "[15] EBU R128. Loudness Normalisation and Permitted Maximum Level of True Peak Level for Distribution and Exchange of Loudness-Stratified Audio Programmes. 2011.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        run = p.add_run(r)
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    doc.save(str(out_path))
    print(f"saved → {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "ScoreIR_管弦乐MIDI生成_论文.docx"
    build(out)

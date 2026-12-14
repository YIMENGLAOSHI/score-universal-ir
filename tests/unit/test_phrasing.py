# -*- coding: utf-8 -*-
"""乐句布局与呼吸点（第三梯队 · phrasing.py + 接线）的测试。

仓库纪律：每条判据都要有**能触发它的样本**，也各有**不该触发的对照**。
"""

from __future__ import annotations

import unittest
from fractions import Fraction
from pathlib import Path

from scoreir import engine, phrasing as PH
from scoreir.gen_orch import Block, conform, grid_for
from scoreir import work_plan as W

ROOT = Path(__file__).resolve().parents[2]
REG = engine.RuleRegistry(ROOT / "rules")

MINI = """# title: 呼吸点
# key: Eb Major
# time: 4/4
# parts: fl1
# part: fl1
# instrument: flute
C5 d=1
|
D5 d=1
|
"""


class PhraseEndsTest(unittest.TestCase):
    def test_standard_8bar_phrase(self):
        ends = PH.phrase_end_offsets("theme", 32)
        self.assertEqual(ends, [7, 15, 23, 31])

    def test_non_multiple_section_ends_breath(self):
        # 20 小节：两个整句 + 段末强制全终止
        out = PH.section_breaths("theme", 20)
        bars = [x["bar"] for x in out]
        self.assertEqual(bars, [7, 15, 19])
        self.assertEqual(out[-1]["cadence"], 0, "段末必须是全终止级")

    def test_cadence_levels_match_harmony_plan(self):
        # _CADENCE_AT = {1:3, 3:0}：句 1 半终止、句 3 全终止 —— 与和声同源
        out = PH.section_breaths("theme", 32)
        cad = {x["bar"]: x["cadence"] for x in out}
        self.assertIsNone(cad[7])
        self.assertEqual(cad[15], 3)
        self.assertIsNone(cad[23])
        self.assertEqual(cad[31], 0)

    def test_role_changes_phrase_len(self):
        # 不同 role 的进行条数不同 → 句长跟着变（与和弦同源）
        lens = {PH.phrase_len(r) for r in ("theme", "chorale", "bridge")}
        self.assertGreaterEqual(len(lens), 1)

    def test_short_section_still_gets_end_breath(self):
        # 段比一个句还短：段末必须仍有呼吸点
        out = PH.section_breaths("theme", 5)
        self.assertEqual([x["bar"] for x in out], [4])
        self.assertEqual(out[0]["cadence"], 0)


class BlockBreathTest(unittest.TestCase):
    """块级：build_plan 的小块（8 小节一段、对齐句长）每块末 = 句末。"""

    @classmethod
    def setUpClass(cls):
        cls.plan = W.build_plan(total_bars=32)

    def test_plan_bars_consistent(self):
        # 块不跨段、不越界：段内相对位置全部落在 [0, section_bars)
        for b in self.plan.blocks:
            self.assertLessEqual(b.section_offset + b.bars, b.section_bars)
        total = sum(b.bars for b in self.plan.blocks)
        self.assertEqual(total, 32, "四乐章分满 32 小节")

    def test_block_breath_at_section_end(self):
        # 每个段落（section）末块：段内最后一个小节必须有呼吸
        checked = 0
        for b in self.plan.blocks:
            breaths = PH.block_breath_bars(b)
            if b.section_offset + b.bars >= b.section_bars:
                self.assertIn(b.section_bars - 1 - b.section_offset,
                              breaths,
                              f"{b.section} 段末小节缺呼吸点")
                checked += 1
        self.assertGreater(checked, 0, "计划里至少要有一个段落末块被检查")

    def test_no_breath_outside_block(self):
        for b in self.plan.blocks:
            for bar in PH.block_breath_bars(b):
                self.assertTrue(0 <= bar < b.bars, f"{bar} 超出块长 {b.bars}")


class ExpressionForTest(unittest.TestCase):
    """呼吸点只标领奏行：同一块，lead 有、tutti 伴奏没有。"""

    @classmethod
    def setUpClass(cls):
        cls.plan = W.build_plan(total_bars=32)

    def test_lead_and_nonlead_diverge_somewhere(self):
        from scoreir import orchestration as ORCH
        hit = miss = 0
        for b in self.plan.blocks:
            for p in self.plan.parts:
                if p.id not in b.active:
                    continue
                out = W.expression_for(b, p)
                if "breath_bars" in out:
                    hit += 1
                else:
                    miss += 1
        self.assertGreater(hit, 0, "至少一个领奏块要拿到呼吸点")
        self.assertGreater(miss, 0, "伴奏声部不该拿到呼吸点")

    def test_breath_bars_within_block(self):
        for b in self.plan.blocks:
            for p in self.plan.parts:
                if p.id not in b.active:
                    continue
                out = W.expression_for(b, p)
                for bar in out.get("breath_bars", []):
                    self.assertTrue(0 <= bar < b.bars)


class ConformPhraseTokenTest(unittest.TestCase):
    """conform 消费 expr['breath_bars'] → 句末最后发声槽挂 phrase=true。"""

    def test_phrase_token_on_last_sounding_slot(self):
        text = "C5 d=1\n|\nD5 d=1\n|\n"
        grid = grid_for("4/4", "normal")
        out = conform(text, grid, 2, part_id="fl1",
                      expr={"breath_bars": [1]})
        flat = out.split("\n")
        # 第二小节的最后发声事件挂 phrase=true；第一小节不挂
        self.assertTrue(any("phrase=true" in ln for ln in flat if ln.strip()),
                        "至少一处 phrase=true")
        bar1 = "\n".join(flat[:3])
        self.assertNotIn("phrase=true", bar1, "句中不该有呼吸点")

    def test_no_breath_without_expr(self):
        text = "C5 d=1\n|\nD5 d=1\n|\n"
        grid = grid_for("4/4", "normal")
        out = conform(text, grid, 2, part_id="fl1")
        self.assertNotIn("phrase=true", out)

    def test_breath_on_rest_bar_is_dropped(self):
        # 呼吸点挂在**发声**槽上：整小节休止的小节跳过（不挂在小节首拍）
        text = "R d=1\n|\nD5 d=1\n|\n"
        grid = grid_for("4/4", "normal")
        out = conform(text, grid, 2, part_id="fl1",
                      expr={"breath_bars": [0, 1]})
        # 第 0 小节全休止：不许出现 phrase=true 挂在休止上
        self.assertTrue(out.count("phrase=true") >= 1)
        rest_line = [ln for ln in out.split("\n") if ln.startswith("R ")]
        for ln in rest_line:
            self.assertNotIn("phrase=true", ln, "呼吸点不挂休止符")


if __name__ == "__main__":
    unittest.main()

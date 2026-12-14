# -*- coding: utf-8 -*-
"""同类乐器合并谱表（staff_merge + 渲染接线）的测试。

仓库纪律：每条判据都要有**能触发它的样本**，也各有**不该触发的对照**。
"""

from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from scoreir import engine, paginate
from scoreir.render_orchestra import (
    _fit,
    _rows_of,
    _row_layout,
    build_oscore,
    render_orchestra_pages,
)
from scoreir.staff_merge import MAX_VOICES, _label_for, plan_merges

ROOT = Path(__file__).resolve().parents[2]
REG = engine.RuleRegistry(ROOT / "rules")

# 三支长笛：fl1 独占一行（a1 惯例），fl2+fl3 合一行
MINI_MERGE = """# title: 合并谱表
# key: Eb Major
# time: 4/4
# parts: fl1,fl2,fl3
# part: fl1
# instrument: flute
Bb5 d=1/2
G5 d=1/2
|
C6 d=1
|
# part: fl2
# instrument: flute
G4 d=1
|
Eb4 d=1
|
# part: fl3
# instrument: flute
Bb4 d=1
|
G4 d=1
|
"""


def _fake(pid, inst="flute", family="woodwind", clef="treble", staves=1,
          abbrev=None, unpitched=False):
    abbrev = abbrev or pid
    return SimpleNamespace(id=pid, inst=SimpleNamespace(key=inst),
                           family=family, clef=clef, staves=staves,
                           abbrev=abbrev, unpitched=unpitched)


class PlanMergesTest(unittest.TestCase):
    def test_pair_merges_consecutive_index_ge2(self):
        g = plan_merges([_fake("fl1", abbrev="Fl."), _fake("fl2", abbrev="Fl."),
                         _fake("fl3", abbrev="Fl.")])
        kinds = [(x.kind, [p.id for p in x.parts]) for x in g]
        self.assertEqual(kinds, [("single", ["fl1"]), ("pair", ["fl2", "fl3"])])
        self.assertEqual(g[1].label, "Fl. 2/3")

    def test_label_strips_trailing_number(self):
        # abbrev 里本身带序号（"Fl. 2"）时不能叠成 "Fl. 2 2/3"
        self.assertEqual(_label_for("Fl.", [2, 3]), "Fl. 2/3")
        self.assertEqual(_label_for("Fl. 2", [2, 3]), "Fl. 2/3")
        self.assertEqual(_label_for("Cl", [2, 3]), "Cl. 2/3")

    def test_index_below_2_never_merges(self):
        g = plan_merges([_fake("fl1"), _fake("fl2")])
        self.assertTrue(all(x.kind == "single" for x in g),
                        "a1 按惯例独占一行，fl2 没有可配对的 a3")

    def test_nonadjacent_index_never_merges(self):
        # fl2 + fl4：序号断了必有人改过编制，宁可不合
        g = plan_merges([_fake("fl2"), _fake("fl4")])
        self.assertTrue(all(x.kind == "single" for x in g))

    def test_different_instrument_never_merges(self):
        g = plan_merges([_fake("fl2"), _fake("cl2", inst="clarinet")])
        self.assertTrue(all(x.kind == "single" for x in g))

    def test_different_family_never_merges(self):
        g = plan_merges([_fake("fl2", family="woodwind"),
                         _fake("fl3", family="brass")])
        self.assertTrue(all(x.kind == "single" for x in g))

    def test_two_stave_part_never_merges(self):
        g = plan_merges([_fake("pn2", staves=2), _fake("pn3", staves=2)])
        self.assertTrue(all(x.kind == "single" for x in g))

    def test_unpitched_never_merges(self):
        g = plan_merges([_fake("dr2", unpitched=True), _fake("dr3", unpitched=True)])
        self.assertTrue(all(x.kind == "single" for x in g))

    def test_triple_pair_plus_single(self):
        # 三把连续段：前两把合一（分奏 a2 惯例），第三把落单单行
        g = plan_merges([_fake("fl2", abbrev="Fl."), _fake("fl3", abbrev="Fl."),
                         _fake("fl4", abbrev="Fl.")])
        kinds = [(x.kind, [p.id for p in x.parts]) for x in g]
        self.assertEqual(kinds, [("pair", ["fl2", "fl3"]),
                                 ("single", ["fl4"])])
        self.assertEqual(g[0].label, "Fl. 2/3")
        self.assertEqual(MAX_VOICES, 2)

    def test_plan_is_pure_and_ordered(self):
        parts = [_fake("fl1"), _fake("fl2"), _fake("fl3")]
        a = [(x.kind, [p.id for p in x.parts]) for x in plan_merges(parts)]
        b = [(x.kind, [p.id for p in x.parts]) for x in plan_merges(parts)]
        self.assertEqual(a, b)


class RowsOfTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = engine.compile_score(MINI_MERGE, "orchestra", REG)

    def test_default_merge_false_matches_legacy(self):
        score = build_oscore(self.bundle)
        rows = _rows_of(score, score.parts, False)
        self.assertEqual(len(rows), 3)
        for r, p in zip(rows, score.parts):
            self.assertEqual(len(r.items), 1)
            self.assertIsNone(r.items[0][3], "默认不强制符干方向")
            self.assertIsNone(r.label, "默认标签走旧逻辑（name/abbrev）")
            self.assertFalse(r.brace_span)

    def test_merge_true_one_line_two_voices(self):
        score = build_oscore(self.bundle)
        rows = _rows_of(score, score.parts, True)
        self.assertEqual(len(rows), 2, "fl1 独占 + fl2/3 合一")
        merged = [r for r in rows if r.label is not None]
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].label, "Fl. 2/3")
        self.assertEqual(len(merged[0].items), 2)
        self.assertTrue(merged[0].items[0][3])
        self.assertFalse(merged[0].items[1][3])
        self.assertEqual({it[0].id for it in merged[0].items}, {"fl2", "fl3"})

    def test_layout_shrinks_with_merge(self):
        score = build_oscore(self.bundle)
        _, h_off = _row_layout(_rows_of(score, score.parts, False), 1.0)
        _, h_on = _row_layout(_rows_of(score, score.parts, True), 1.0)
        self.assertLess(h_on, h_off, "少一行谱表，系统总高必须变小")

    def test_fit_accepts_rows(self):
        score = build_oscore(self.bundle)
        rows = _rows_of(score, score.parts, True)
        scale, total = _fit(rows, paginate.A4)
        self.assertGreater(scale, 0)
        self.assertGreater(total, 0)


class RenderMergeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = engine.compile_score(MINI_MERGE, "orchestra", REG)
        style = __import__("scoreir.visual_spec", fromlist=["x"]).UnifiedScoreStyle()
        cls.svg_off = render_orchestra_pages(cls.bundle, style, paginate.A4,
                                             merge=False)[0]
        cls.svg_on = render_orchestra_pages(cls.bundle, style, paginate.A4,
                                            merge=True)[0]

    def test_default_output_unchanged(self):
        # merge=False 必须与未改动前的行为一致：三个 part 各一行
        self.assertEqual(self.svg_off.count('class="inst"'), 3)

    def test_merged_svg_has_both_voices_and_label(self):
        self.assertIn("Fl. 2/3", self.svg_on)
        self.assertIn("fl2", self.svg_on)
        self.assertIn("fl3", self.svg_on)
        self.assertNotIn("Fl. 2/3", self.svg_off)

    def test_merged_fewer_staff_lines(self):
        self.assertLess(self.svg_on.count('role="staff"'),
                        self.svg_off.count('role="staff"'))

    def test_two_voices_do_not_collide(self):
        # 双声部同行：上/下声部的符头 y 必须分开（间距护栏交给几何审计）
        # 这里只验证渲染不崩且含两份 pen 命名空间
        for pid in ("fl2", "fl3"):
            self.assertIn(f'part="{pid}"', self.svg_on)


if __name__ == "__main__":
    unittest.main()

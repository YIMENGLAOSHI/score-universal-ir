# -*- coding: utf-8 -*-
"""调性张力驱动（第三梯队 · tension.py + harmony_for_section tension 参数）。"""

from __future__ import annotations

import unittest

from scoreir import tension as TN
from scoreir import work_plan as W


class ChordTensionTest(unittest.TestCase):
    def test_ordering_cadence_vs_base(self):
        # 全终止 < 宫 < 半终止：终止强改基线
        self.assertLess(TN.chord_tension(0, 0, cadence=0),
                        TN.chord_tension(0, 0))
        self.assertLess(TN.chord_tension(0, 0),
                        TN.chord_tension(0, 0, cadence=3))

    def test_qual1_is_more_tense(self):
        self.assertGreater(TN.chord_tension(3, 1), TN.chord_tension(3, 0))

    def test_deg0_is_calmer_than_deg4(self):
        self.assertLess(TN.chord_tension(0, 0), TN.chord_tension(4, 0))

    def test_range(self):
        for deg in range(5):
            for qual in (0, 1):
                t = TN.chord_tension(deg, qual)
                self.assertGreaterEqual(t, 0.0)
                self.assertLessEqual(t, 1.0)


class TargetCurveTest(unittest.TestCase):
    def test_len_and_range(self):
        c = TN.target_curve(32, 8)
        self.assertEqual(len(c), 32)
        for x in c:
            self.assertGreaterEqual(x, 0.0)
            self.assertLessEqual(x, 1.0)

    def test_rises_within_phrase(self):
        c = TN.target_curve(32, 8)
        self.assertLess(c[0], c[3])
        self.assertLess(c[8], c[11])

    def test_golden_boost(self):
        # 黄金分割点附近整体抬升：峰值邻域应高于句首
        c = TN.target_curve(32, 8)
        peak_bar = int(32 * 0.618)
        self.assertGreaterEqual(c[peak_bar], c[0] + 0.1)


class HarmonyTensionTest(unittest.TestCase):
    def setUp(self):
        self.old = W.harmony_for_section('D', 'gong', 'theme', 32)
        self.new = W.harmony_for_section('D', 'gong', 'theme', 32, tension=True)

    def test_len_preserved(self):
        self.assertEqual(len(self.new), 32)

    def test_deterministic(self):
        again = W.harmony_for_section('D', 'gong', 'theme', 32, tension=True)
        self.assertEqual(self.new, again)

    def test_default_false_unchanged(self):
        again = W.harmony_for_section('D', 'gong', 'theme', 32)
        self.assertEqual(self.old, again, "缺省 False：旧输出逐字节一致")

    def test_cadence_bars_untouched(self):
        # 终止级数非空的句末（15=半终止 3、31=段末全终止 0）逐字节保留
        for i, ch in enumerate(self.old):
            if i in (15, 31):
                self.assertEqual(ch, self.new[i],
                                 f"第 {i+1} 小节是终止结构，张力不许改写")

    def test_something_moves(self):
        diff = [i for i, (a, b) in enumerate(zip(self.old, self.new)) if a != b]
        self.assertGreater(len(diff), 0, "张力驱动总要改变一些句中选路")

    def test_build_plan_passthrough(self):
        p_old = W.build_plan(total_bars=64)
        p_new = W.build_plan(total_bars=64, tension_drive=True)
        old_chords = [b.chords for b in p_old.blocks]
        new_chords = [b.chords for b in p_new.blocks]
        self.assertNotEqual(old_chords, new_chords,
                            "tension_drive=True 时和弦计划要发生变化")


if __name__ == "__main__":
    unittest.main()

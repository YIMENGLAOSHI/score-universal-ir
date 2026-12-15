"""谱面小节时值检查与补齐的契约测试。

判据要有能触发它的样本：欠拍能补、超拍补不了、补齐只加行、重复跑不再改。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools import score_fix_bars, score_lint

# 第 0、1 小节是 4/4，第 2 小节起是 3/4（movements 头的起始小节）。
# vn1 第 1 小节欠拍（1/2 < 1），第 2 小节超拍（1 > 3/4）；vc 三小节都刚好。
SCORE = """# title: 小节时值
# parts: vn1,vc
# time: 4/4
# movements: 1|I|C|4/4|♩=60|0;2|II|G|3/4|♩=60|2
# part: vn1
C4 d=1
|
C4 d=1/2
|
C4 d=1
|
# part: vc
C3 d=1
|
C3 d=1
|
C3 d=3/4
|
"""

CLEAN = SCORE.replace("C4 d=1/2", "C4 d=1").replace("C4 d=1\n|\n# part: vc", "C4 d=3/4\n|\n# part: vc")


class ScoreLintTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "score.txt"
        self.path.write_text(SCORE, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)

    def test_detects_under_and_over_bars(self) -> None:
        report = score_lint.lint(score_lint.parse_score(self.path))
        self.assertEqual(report["parts"], 2)
        self.assertEqual(report["bars"], 3)
        self.assertEqual(report["under"]["bars"], 1)
        self.assertEqual(report["over"]["bars"], 1)
        self.assertEqual(report["under"]["detail"][0],
                         {"part": "vn1", "bars": 1, "expected": "1", "got": "1/2",
                          "delta": "-1/2"})
        self.assertEqual(report["over"]["detail"][0],
                         {"part": "vn1", "bars": 1, "expected": "3/4", "got": "1",
                          "delta": "1/4"})

    def test_clean_score_has_no_findings(self) -> None:
        self.path.write_text(CLEAN, encoding="utf-8")
        report = score_lint.lint(score_lint.parse_score(self.path))
        self.assertEqual(report["under"]["bars"], 0)
        self.assertEqual(report["over"]["bars"], 0)


class ScoreFixBarsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "score.txt"
        self.path.write_text(SCORE, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)
        self.score = score_lint.parse_score(self.path)

    def test_only_inserts_rest_lines(self) -> None:
        text, report = score_fix_bars.fix_score(self.score)
        fixed_lines = text.splitlines()
        # 删掉补进去的行之后，必须与原文逐行相同 —— 没有改、没有删、没有重排。
        kept = [line for line in fixed_lines if line != "R d=1/2"]
        self.assertEqual(kept, SCORE.splitlines())
        self.assertEqual(fixed_lines.count("R d=1/2"), 1)
        self.assertEqual(report["added_rests"]["bars"], 1)
        self.assertEqual(report["unfixable_over"]["bars"], 1)

    def test_rest_goes_before_the_barline(self) -> None:
        text, _ = score_fix_bars.fix_score(self.score)
        lines = text.splitlines()
        self.assertEqual(lines[lines.index("C4 d=1/2") + 1], "R d=1/2")

    def test_over_bars_are_left_alone(self) -> None:
        text, report = score_fix_bars.fix_score(self.score)
        self.assertIn("C4 d=1\n|", text)      # 超拍小节原样保留
        self.assertEqual(report["unfixable_over"]["detail"][0]["part"], "vn1")

    def test_fixed_score_is_bar_exact_and_idempotent(self) -> None:
        text, _ = score_fix_bars.fix_score(self.score)
        fixed = Path(self.tmp.name) / "score.fixed.txt"
        fixed.write_text(text, encoding="utf-8")
        report = score_lint.lint(score_lint.parse_score(fixed))
        self.assertEqual(report["under"]["bars"], 0)
        self.assertEqual(report["over"]["bars"], 1)

        again, again_report = score_fix_bars.fix_score(score_lint.parse_score(fixed))
        self.assertEqual(again, text)
        self.assertEqual(again_report["added_rests"]["bars"], 0)


class BaselineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "score.txt"
        self.path.write_text(SCORE, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)
        self.report = score_lint.lint(score_lint.parse_score(self.path))
        self.name = self.report["name"]

    def test_part_missing_from_baseline_fails(self) -> None:
        self.assertTrue(score_lint.exceeds(self.report, {self.name: {"over": {"vn1": 1}}}))

    def test_baseline_within_limit_passes(self) -> None:
        baseline = {self.name: {"over": {"vn1": 1}, "under": {"vn1": 1}}}
        self.assertEqual(score_lint.exceeds(self.report, baseline), [])

    def test_more_bars_than_baseline_fails(self) -> None:
        baseline = {self.name: {"over": {"vn1": 0}, "under": {"vn1": 1}}}
        self.assertTrue(score_lint.exceeds(self.report, baseline))


if __name__ == "__main__":
    unittest.main()

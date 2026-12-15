"""超拍小节按小节线拆开（连线续段）的契约测试。

三条硬约束：只加行不改音符；拆前后 note-on/off 时间线逐音符一致；幂等。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scoreir import engine
from scoreir.midi import bundle_to_midi
from tools import midi_timeline, score_lint, score_split_bars

ROOT = Path(__file__).resolve().parents[1]
REG = engine.RuleRegistry(ROOT / "rules")

# 第 0 小节 4/4：vn1 一个和弦跨 4 个小节线；第 1 小节：vn1 的第二个和弦同样超拍。
# vc 两小节都刚好，不该被碰。
SCORE = """# title: 拆分
# parts: vn1,vc
# time: 4/4
# part: vn1
C4+E4 d=4 dyn=f
|
C4+E4 d=4 dyn=f
|
# part: vc
C3 d=1
|
C3 d=1
|
"""

# 小节里事件太多：12/8 的一小节写了 12 个 d=1/2（应为 1.5 全音符）。
LATE = """# title: 线后事件
# parts: vn1
# time: 12/8
# part: vn1
D5 d=1/2
R d=1/2
E5 d=1/2
F#5 d=1/2
R d=1/2
A5 d=1/2
|
"""


def _midi(text: str) -> bytes:
    return bundle_to_midi(engine.compile_score(text, "orchestra", REG))


class SplitScoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "score.txt"
        self.path.write_text(SCORE, encoding="utf-8")
        self.addCleanup(self.tmp.cleanup)

    def test_crossing_note_becomes_tied_segments(self) -> None:
        text, report = score_split_bars.split_score(self.path)
        self.assertEqual(report["split_notes"], 2)
        lines = text.splitlines()
        self.assertIn("C4+E4 d=1 dyn=f tieStart=true", lines)
        # 和弦逐音拆分：续段按音高各写一行。
        self.assertIn("C4 d=1 dyn=f tieEnd=true tieStart=true", lines)
        self.assertIn("E4 d=1 dyn=f tieEnd=true tieStart=true", lines)
        self.assertIn("C4 d=1 dyn=f tieEnd=true", lines)

    def test_untouched_part_is_verbatim(self) -> None:
        text, _ = score_split_bars.split_score(self.path)
        vc = text.split("# part: vc", 1)[1]
        self.assertEqual(vc.strip().splitlines(), ["C3 d=1", "|", "C3 d=1", "|"])

    def test_lint_is_clean_after_split(self) -> None:
        text, _ = score_split_bars.split_score(self.path)
        out = Path(self.tmp.name) / "score.split.txt"
        out.write_text(text, encoding="utf-8")
        report = score_lint.lint(score_lint.parse_score(out))
        self.assertEqual(report["under"]["bars"], 0)
        self.assertEqual(report["over"]["bars"], 0)

    def test_idempotent(self) -> None:
        text, _ = score_split_bars.split_score(self.path)
        out = Path(self.tmp.name) / "score.split.txt"
        out.write_text(text, encoding="utf-8")
        again, report = score_split_bars.split_score(out)
        self.assertEqual(again, text)
        self.assertEqual(report["changed"], False)

    def test_timeline_is_identical_before_and_after(self) -> None:
        text, _ = score_split_bars.split_score(self.path)
        before = Path(self.tmp.name) / "before.mid"
        after = Path(self.tmp.name) / "after.mid"
        before.write_bytes(_midi(SCORE))
        after.write_bytes(_midi(text))
        result = midi_timeline.compare(before, after)
        self.assertTrue(result["identical"], result["diffs"])
        self.assertEqual(result["notes"][0], result["notes"][1])

    def test_late_events_are_marked_not_moved(self) -> None:
        self.path.write_text(LATE, encoding="utf-8")
        text, report = score_split_bars.split_score(self.path)
        # 6 个 d=1/2 事件：前 3 个占满 1.5 的小节，后 3 个在小节线之后起音。
        self.assertEqual(report["late_events"], 3)
        lines = [l for l in text.splitlines() if "late=true" in l]
        self.assertEqual(len(lines), 3)
        self.assertTrue(any("at=3/2" in l for l in lines))
        out = Path(self.tmp.name) / "late.split.txt"
        out.write_text(text, encoding="utf-8")
        lint = score_lint.lint(score_lint.parse_score(out))
        self.assertEqual(lint["under"]["bars"], 0)
        self.assertEqual(lint["over"]["bars"], 0)

        before = Path(self.tmp.name) / "late-before.mid"
        after = Path(self.tmp.name) / "late-after.mid"
        before.write_bytes(_midi(LATE))
        after.write_bytes(_midi(text))
        self.assertTrue(midi_timeline.compare(before, after)["identical"])


class TieExportTest(unittest.TestCase):
    def test_tie_chain_is_one_note_on(self) -> None:
        text, _ = score_split_bars.split_score(_write(SCORE))
        doc = midi_timeline.scan(_mid(text))
        vn1 = next(t for t in doc["tracks"] if t["name"] == "vn1")
        starts = sorted(n[0] for n in vn1["notes"])
        # 两个和弦各 2 个音高，各自只发一次 note-on（起点 0 与 1920）。
        self.assertEqual(starts, [0, 0, 1920, 1920])
        durations = sorted(n[1] for n in vn1["notes"])
        self.assertEqual(durations, [7680] * 4)      # 4 个全音符，没有被拆短

    def test_continuation_without_open_tie_raises(self) -> None:
        broken = "# parts: vn1\n# time: 4/4\n# part: vn1\nC4 d=1 tieEnd=true\n|\n"
        with self.assertRaises(ValueError):
            _midi(broken)

    def test_dangling_tie_raises(self) -> None:
        broken = "# parts: vn1\n# time: 4/4\n# part: vn1\nC4 d=1 tieStart=true\n|\n"
        with self.assertRaises(ValueError):
            _midi(broken)


def _write(text: str) -> Path:
    tmp = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    tmp.write(text)
    tmp.close()
    return Path(tmp.name)


def _mid(text: str) -> Path:
    path = _write_bytes(_midi(text))
    return path


def _write_bytes(data: bytes) -> Path:
    tmp = tempfile.NamedTemporaryFile("wb", suffix=".mid", delete=False)
    tmp.write(data)
    tmp.close()
    return Path(tmp.name)


if __name__ == "__main__":
    unittest.main()

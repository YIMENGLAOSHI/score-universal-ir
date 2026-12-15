"""《未定域》的交付契约：生成确定性、小节时值、MIDI 体检、dist manifest 与结构。

四条交付判据各锁一条，另加三条结构判据（基线逐轮相同 / 残差段抽走基线 / 结尾不解决）——
曲子可以改，但"零模型不变、变奏逐层加、中段只剩残差、结尾不解决"这四件事不能悄悄变没。
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "compositions"))

from scoreir import engine                      # noqa: E402
from scoreir import work_plan                   # noqa: E402
from scoreir.midi import bundle_to_midi         # noqa: E402
from tools import midi_qa, score_lint, score_split_bars   # noqa: E402

import weiding as W                             # noqa: E402

# docs/WEIDING.md 里登记的交付物哈希：谱面与入库的 MIDI。
SCORE_SHA256 = "a291108f3399cdce1f8ca703975bda8f6e9daaa64ddfaf88d9c44f415434324f"
MIDI = ROOT / "dist" / "bloom-native" / "weiding.mid"
MANIFEST = ROOT / "dist" / "bloom-native" / "manifest.json"
REG = engine.RuleRegistry(ROOT / "rules")

_TMP: tempfile.TemporaryDirectory
_TEXT: str
_REPORT: dict


def setUpModule() -> None:
    global _TMP, _TEXT, _REPORT
    _TMP = tempfile.TemporaryDirectory(prefix="weiding-test-")
    _REPORT = W.compose_weiding(str(Path(_TMP.name) / "first"))
    _TEXT = (Path(_TMP.name) / "first" / "score.txt").read_text(encoding="utf-8")


def tearDownModule() -> None:
    _TMP.cleanup()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _bars(text: str) -> dict[str, list[list[str]]]:
    """声部 → 每小节的事件行（去掉力度记号，只留音高与时值）。"""
    parts: dict[str, list[list[str]]] = {}
    current: str | None = None
    bar: list[str] = []
    for raw in text.splitlines():
        s = raw.strip()
        if s.startswith("# part:"):
            current = s.split(":", 1)[1].strip()
            parts[current] = []
            bar = []
        elif s == "|" and current is not None:
            parts[current].append(bar)
            bar = []
        elif s and not s.startswith("#") and current is not None:
            bar.append(" ".join(t for t in s.split() if not t.startswith("dyn=")))
    return parts


def _pc(line: str) -> int:
    return W.I.name_to_midi(line.split()[0]) % 12


class GenerationTest(unittest.TestCase):
    def test_same_seed_gives_the_same_score(self) -> None:
        W.compose_weiding(str(Path(_TMP.name) / "second"))
        again = (Path(_TMP.name) / "second" / "score.txt").read_text(encoding="utf-8")
        self.assertEqual(_sha(again.encode("utf-8")), _sha(_TEXT.encode("utf-8")))

    def test_score_matches_the_documented_sha256(self) -> None:
        self.assertEqual(_sha(_TEXT.encode("utf-8")), SCORE_SHA256)

    def test_every_part_has_every_bar(self) -> None:
        bars = _bars(_TEXT)
        self.assertEqual(len(bars), 60)
        self.assertEqual(set(bars), {p.id for p in work_plan.part_plans()})
        self.assertEqual({len(v) for v in bars.values()}, {W.TOTAL_BARS})


class StructureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bars = _bars(_TEXT)

    def test_baseline_is_identical_in_every_loop(self) -> None:
        """零模型：基线 14 个声部在每一轮循环里逐音相同（残差段与最后一小节除外）。"""
        loops = [*range(0, W.SECTION_START["R"], 8), W.SECTION_START["C"]]
        for pid in W.BASS + W.PAD:
            first = self.bars[pid][0:8]
            for start in loops:
                self.assertEqual(self.bars[pid][start:start + 8], first,
                                 f"{pid} 第 {start + 1} 小节起与第一轮不同")
            last = W.SECTION_START["C"] + 8
            self.assertEqual(self.bars[pid][last:last + 7], first[:7],
                             f"{pid} 结尾第二轮前 7 小节应仍与基线相同")

    def test_middle_section_removes_the_baseline(self) -> None:
        start = W.SECTION_START["R"]
        for pid in W.BASS + W.PAD:
            for i in range(start, start + W.R_BARS):
                self.assertEqual(self.bars[pid][i], ["R d=1"],
                                 f"{pid} 第 {i + 1} 小节应整小节休止")
        sounding = {pid for pid, bs in self.bars.items()
                    if any(not line.startswith("R")
                           for i in range(start, start + W.R_BARS) for line in bs[i])}
        self.assertGreaterEqual(len(sounding), 20, "残差段不应变成死寂")

    def test_residual_never_lands_on_the_baseline_harmony(self) -> None:
        """残差 = 变奏减去基线：留下的音都不是该小节基线和弦的和弦音。"""
        start = W.SECTION_START["R"]
        for pid, bs in self.bars.items():
            if pid in W.BASS + W.PAD or pid in W.UNPITCHED:
                continue
            for i in range(start, start + W.R_BARS):
                chord = W.bar_chord(i)
                for line in bs[i]:
                    if not line.startswith("R"):
                        self.assertNotIn(_pc(line), chord,
                                         f"{pid} 第 {i + 1} 小节 {line} 落在基线和弦里")

    def test_final_bar_does_not_resolve(self) -> None:
        last = W.TOTAL_BARS - 1
        for pid in W.BASS:
            self.assertEqual(_pc(self.bars[pid][last][0]), W.SCALE_PC[4],
                             f"{pid} 最后一小节应停在羽（E）")
        for pid in W.CODA_THEME:
            self.assertEqual(_pc(self.bars[pid][last][-1]), W.SCALE_PC[4],
                             f"{pid} 最后一个音应停在羽（E）")
        # 结尾第一轮照常解决：对照存在，不解决才是"变了"。
        self.assertEqual(_pc(self.bars["cb"][last - 8][0]), W.SCALE_PC[1])


class LintTest(unittest.TestCase):
    def setUp(self) -> None:
        self.path = Path(_TMP.name) / "lint" / "score.txt"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(_TEXT, encoding="utf-8")

    def test_every_bar_is_exact(self) -> None:
        report = score_lint.lint(score_lint.parse_score(self.path))
        self.assertEqual(report["parts"], 60)
        self.assertEqual(report["bars"], W.TOTAL_BARS)
        self.assertEqual(report["under"]["bars"], 0)
        self.assertEqual(report["over"]["bars"], 0)
        self.assertEqual(report["unparsable_d"], 0)

    def test_no_cross_barline_notes_so_split_is_a_no_op(self) -> None:
        text, report = score_split_bars.split_score(self.path)
        self.assertFalse(report["changed"])
        self.assertEqual(report["split_notes"], 0)
        self.assertEqual(report["late_events"], 0)
        self.assertEqual(text, _TEXT)


class MidiQaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        bundle = engine.compile_score(_TEXT, "orchestra", REG)
        cls.data = bundle_to_midi(bundle)
        cls.path = Path(_TMP.name) / "weiding.mid"
        cls.path.write_bytes(cls.data)
        cls.report = midi_qa.check(cls.path)

    def test_qa_passes_without_warnings(self) -> None:
        self.assertEqual(self.report["errors"], [])
        self.assertEqual(self.report["warnings"], [])
        self.assertTrue(self.report["ok"])
        self.assertEqual(self.report["tracks"], 61)            # 60 声部 + conductor
        self.assertEqual(self.report["named_tracks"], 61)
        self.assertEqual(self.report["notes"], _REPORT["notes"])
        self.assertEqual(self.report["tempo_changes"], 1)

    def test_delivered_midi_is_reproducible(self) -> None:
        """入库的 dist/bloom-native/weiding.mid 就是这份代码重新导出的那一份。"""
        self.assertEqual(_sha(self.data), _sha(MIDI.read_bytes()))


class ManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.entries = cls.manifest["suites"]

    def test_every_entry_matches_its_file(self) -> None:
        self.assertGreaterEqual(len(self.entries), 15)
        for entry in self.entries:
            path = ROOT / entry["file"]
            self.assertTrue(path.is_file(), entry["file"])
            self.assertEqual(_sha(path.read_bytes()), entry["sha256"], entry["file"])
            self.assertEqual(path.stat().st_size, entry["bytes"], entry["file"])

    def test_weiding_entry_passes_the_manifest_cross_check(self) -> None:
        entry = next(e for e in self.entries if Path(e["file"]).name == "weiding.mid")
        self.assertEqual(entry["suite"], W.TITLE)
        self.assertEqual(entry["tracks"], 61)
        self.assertEqual(entry["notes"], _REPORT["notes"])
        self.assertEqual(entry["tempo_bpm"], 72.0)
        self.assertEqual(entry["duration_seconds"], 400.0)
        self.assertEqual(entry["pitchless_notes"], 0)
        report = midi_qa.check(MIDI, expected=entry)
        self.assertTrue(report["ok"], report["errors"])


if __name__ == "__main__":
    unittest.main()

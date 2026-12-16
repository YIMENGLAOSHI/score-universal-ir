"""《未定域》v2 的交付契约：确定性、小节时值、动机可定位、和声偏音、声部分工、MIDI 体检、manifest。

v1 的四条立意（零模型不变 / 变奏逐层加 / 中段只剩残差 / 结尾不解决）在 v2 里仍然锁死；
v2 新增的判据锁的是「改进本身」：动机变形可定位、和声有偏音、铜管只做回应、
低音不再齐奏、木管铜管人声有换气、多端口 MIDI 的通道 / 节目 / CC / 音域 / 鼓映射全部合规。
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

from scoreir import engine                                  # noqa: E402
from scoreir import instruments as I                       # noqa: E402
from scoreir import work_plan                              # noqa: E402
from tools import midi_orch_qa, midi_orchestra, midi_qa    # noqa: E402
from tools import score_lint, score_split_bars, weiding_evidence   # noqa: E402

import weiding_v2 as W                                     # noqa: E402

# docs/WEIDING-V2.md 里登记的交付物哈希
SCORE_SHA256 = "0b8d3d2d6138d91d82754d27b656bfd4e37d077ae1e4a5829b973ade9adfe4e5"
MIDI_SHA256 = "a28a4a42699b4084a9d219391cd8f9957954e1abdac6897b484dfd02edcff31e"
V1_MIDI_SHA256 = "e19eb576fe1cfe6bcaa85696253f417471865899f2f1ad47ece3a5eb0c48f5d9"
MIDI = ROOT / "dist" / "bloom-native" / "weiding_v2.mid"
V1_MIDI = ROOT / "dist" / "bloom-native" / "weiding.mid"
MANIFEST = ROOT / "dist" / "bloom-native" / "manifest.json"
REG = engine.RuleRegistry(ROOT / "rules")

_TMP: tempfile.TemporaryDirectory
_TEXT: str
_REPORT: dict
_SCORE = None


def setUpModule() -> None:
    global _TMP, _TEXT, _REPORT, _SCORE
    _TMP = tempfile.TemporaryDirectory(prefix="weiding-v2-test-")
    _REPORT = W.compose_weiding_v2(str(Path(_TMP.name) / "first"))
    _TEXT = (Path(_TMP.name) / "first" / "score.txt").read_text(encoding="utf-8")
    _SCORE = score_lint.parse_score(Path(_TMP.name) / "first" / "score.txt")


def tearDownModule() -> None:
    _TMP.cleanup()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pc(midi: int) -> int:
    return midi % 12


def _notes(part: str, bar: int) -> list[tuple[float, int, float]]:
    """这一小节这个声部的 [(起拍, MIDI, 时值拍)]。"""
    return [e for e in weiding_evidence._events(_SCORE, part, bar) if e[1] is not None]


def _statement_actual(st: W.Statement) -> list[tuple[int, float, int]]:
    """谱面里这段陈述实际写出来的 (小节, 拍, 音高)，按时间排序。"""
    out: list[tuple[int, float, int]] = []
    for bar in range(st.start, st.start + st.bars):
        for beat, midi, _dur in _notes(st.part, bar):
            out.append((bar, round(beat, 3), midi))
    return sorted(out)


def _statement_expected(st: W.Statement) -> list[tuple[int, float, int]]:
    part = {p.id: p for p in work_plan.part_plans()}[st.part]
    shift = W._statement_shift(st, part)
    return sorted((st.start + bar_off, round(beat, 3), midi + st.transpose + shift)
                  for bar_off, beat, midi in W._statement_events(st))


class GenerationTest(unittest.TestCase):
    def test_same_seed_gives_the_same_score(self) -> None:
        W.compose_weiding_v2(str(Path(_TMP.name) / "second"))
        again = (Path(_TMP.name) / "second" / "score.txt").read_text(encoding="utf-8")
        self.assertEqual(_sha(again.encode("utf-8")), _sha(_TEXT.encode("utf-8")))

    def test_score_matches_the_documented_sha256(self) -> None:
        self.assertEqual(_sha(_TEXT.encode("utf-8")), SCORE_SHA256)

    def test_every_part_has_every_bar(self) -> None:
        self.assertEqual(len(_SCORE.bars), 60)
        self.assertEqual(set(_SCORE.bars), {p.id for p in work_plan.part_plans()})
        self.assertEqual({len(v) for v in _SCORE.bars.values()}, {W.TOTAL_BARS})

    def test_length_is_seven_to_eight_minutes(self) -> None:
        self.assertEqual(_REPORT["seconds"], W.seconds_of_tempo_map())
        self.assertGreaterEqual(_REPORT["seconds"], 420.0)
        self.assertLessEqual(_REPORT["seconds"], 480.0)


class StructureTest(unittest.TestCase):
    def test_baseline_roots_repeat_every_loop(self) -> None:
        """零模型：低音根音在每一轮都相同（残差段与最后一轮除外）。"""
        want = [W.SCALE_PC[d] for d in W.LOOP_DEGREES]
        for bar in range(W.TOTAL_BARS):
            label, offset = W.section_of(bar)
            if label == "R" or (label == "C" and offset >= 16):
                continue
            for pid in W.BASS_CORE:
                notes = _notes(pid, bar)
                self.assertTrue(notes, f"{pid} 第 {bar + 1} 小节应响")
                self.assertEqual(_pc(notes[0][1]), want[bar % 8],
                                 f"{pid} 第 {bar + 1} 小节根音跑了")

    def test_middle_section_removes_the_baseline(self) -> None:
        start = W.SECTION_START["R"]
        for pid in W.BASS + W.PAD + W.CHOIR + W.BRASS:
            for bar in range(start, start + W.R_BARS):
                self.assertEqual(_notes(pid, bar), [], f"{pid} 第 {bar + 1} 小节应休止")
        sounding = {pid for pid in _SCORE.bars
                    if any(_notes(pid, bar) for bar in range(start, start + W.R_BARS))}
        self.assertGreaterEqual(len(sounding), 15, "残差段不应变成死寂")

    def test_residual_never_lands_on_the_baseline_harmony(self) -> None:
        start = W.SECTION_START["R"]
        for pid in _SCORE.bars:
            if pid in W.UNPITCHED:
                continue
            for bar in range(start, start + W.R_BARS):
                chord = W.bar_harmony(bar)[1]
                for _beat, midi, _dur in _notes(pid, bar):
                    self.assertNotIn(_pc(midi), chord,
                                     f"{pid} 第 {bar + 1} 小节 {midi} 落在基线和弦里")

    def test_final_bar_stays_open_on_e(self) -> None:
        last = W.TOTAL_BARS - 1
        pcs = {_pc(midi) for pid in _SCORE.bars for _b, midi, _d in _notes(pid, last)}
        self.assertEqual(pcs, {4, 9, 11, 2})            # E A B D：四度叠置，没有三度
        self.assertEqual(_pc(_notes("cb", last)[0][1]), 4, "低音应停在羽（E）")
        # 结尾渐慢：最后 8 个速度点单调不增，且慢于原速
        tail = [bpm for bar, bpm in W.TEMPO_MAP if bar >= W.SECTION_START["C"] + 16]
        self.assertEqual(tail, sorted(tail, reverse=True))
        self.assertLess(tail[-1], 72)

    def test_motif_matrix_has_at_least_five_kinds(self) -> None:
        kinds = {st.kind for st in W.STATEMENTS}
        self.assertGreaterEqual(len(kinds), 5)
        self.assertEqual(kinds, set(_REPORT["motif_kinds"]))

    def test_every_statement_is_where_the_report_says(self) -> None:
        """报告里登记的每一处变形，谱面上真的在那个小节、那个声部、那个音高。"""
        for st in W.STATEMENTS:
            self.assertEqual(_statement_actual(st), _statement_expected(st),
                             f"{st.kind} @ {st.part} 第 {st.start + 1} 小节起")

    def test_transformations_keep_their_shape(self) -> None:
        """不看生成器、只看谱面：每种变形的音高 / 时值形状符合定义。"""
        by_kind: dict[str, list[W.Statement]] = {}
        for st in W.STATEMENTS:
            by_kind.setdefault(st.kind, []).append(st)

        for st in by_kind["inversion"]:
            actual = [m for _b, _beat, m in _statement_actual(st)]
            source = [m for name in st.cells for m in W.CELL[name]]
            for i, midi in enumerate(actual):
                cell_start = (i // 4) * 4               # 倒影以**每个细胞**的首音为轴
                self.assertEqual(midi - actual[cell_start],
                                 -(source[i] - source[cell_start]),
                                 f"倒影音程不对：{st.part} 第 {st.start + 1} 小节起")

        for st in by_kind["retrograde"]:
            actual = [m for _b, _beat, m in _statement_actual(st)]
            source = [m for name in st.cells for m in W.CELL[name]]
            for i in range(0, len(actual), 4):             # 逆行按**每个细胞**各自倒过来
                self.assertEqual([_pc(m) for m in actual[i:i + 4]],
                                 [_pc(m) for m in reversed(source[i:i + 4])],
                                 f"逆行顺序不对：{st.part} 第 {st.start + 1} 小节起")

        for st in by_kind["augmentation"]:
            for bar in range(st.start, st.start + st.bars):
                notes = _notes(st.part, bar)
                self.assertEqual(len(notes), 1)
                dur = round(notes[0][2], 3)
                # 全音符；落在换气小节（bar % 4 == 3）的那个音让出 1 拍给换气
                self.assertTrue(dur == 4.0 or (bar % 4 == 3 and dur == 3.0),
                                f"扩大的音时值不对：{st.part} 第 {bar + 1} 小节 {dur} 拍")

        for st in by_kind["diminution"]:
            notes = _notes(st.part, st.start)
            self.assertEqual(len(notes), 4)
            for beat, _midi, dur in notes:
                self.assertAlmostEqual(dur, 1.0, places=6)
            self.assertEqual([round(b, 3) for b, _m, _d in notes], [0.0, 1.0, 2.0, 3.0])

        for st in by_kind["fragmentation"]:
            head = _notes(st.part, st.start)
            tail = _notes(st.part, st.start + 1)
            self.assertEqual([round(b, 3) for b, _m, _d in head], [0.0, 1.0])
            self.assertEqual([round(b, 3) for b, _m, _d in tail], [0.0, 1.0])
            rest_after_head = weiding_evidence._events(_SCORE, st.part, st.start)
            self.assertTrue(any(e[1] is None and e[0] >= 2.0 for e in rest_after_head),
                            "拆分后应留白")

        for st in by_kind["ornament"]:
            actual = _statement_actual(st)
            self.assertEqual(len(actual), 8 * len(st.cells))
            self.assertEqual({round(beat, 3) for _b, beat, _m in actual},
                             {0.0, 1.0, 2.0, 3.0})

        leads = [st for st in by_kind["imitation"] if st.transpose == 0]
        answers = [st for st in by_kind["imitation"] if st.transpose != 0]
        self.assertTrue(leads and answers)
        for lead in leads:
            match = [a for a in answers
                     if a.cells == lead.cells and a.start == lead.start + 2]
            self.assertEqual(len(match), 1, "每个问句都应有两小节后的应答")
            lead_pcs = [_pc(m) for _b, _beat, m in _statement_actual(lead)]
            answer_pcs = [_pc(m) for _b, _beat, m in _statement_actual(match[0])]
            self.assertEqual(answer_pcs, [(_pc(m) + match[0].transpose) % 12 for m in lead_pcs])

    def test_harmony_introduces_f_sharp_and_c(self) -> None:
        """V3 / V4 的铺底声部里真的出现了 F# 与 C，而低音根音仍是基线那条。"""
        found: set[str] = set()
        for label in ("V3", "V4"):
            start = W.SECTION_START[label]
            for bar in range(start, start + dict(W.SECTIONS)[label]):
                for pid in W.PAD:
                    for _beat, midi, _dur in _notes(pid, bar):
                        found.add(I.midi_name(midi)[:-1])
        self.assertIn("F♯", found)
        self.assertIn("C", found)
        want = [W.SCALE_PC[d] for d in W.LOOP_DEGREES]
        for label in ("V3", "V4"):
            start = W.SECTION_START[label]
            for bar in range(start, start + dict(W.SECTIONS)[label]):
                self.assertEqual(_pc(_notes("cb", bar)[0][1]), want[bar % 8])

    def test_brass_only_plays_answers(self) -> None:
        """铜管不做全程琶音：只在登记过的回应小节里响，且每个 8 小节循环最多占后半。"""
        spans = {st.part: (st.start, st.start + st.bars) for st in W.STATEMENTS}
        for pid in W.BRASS:
            sounding = [bar for bar in range(W.TOTAL_BARS) if _notes(pid, bar)]
            self.assertTrue(sounding, f"{pid} 应该有回应")
            lo, hi = spans[pid]
            for bar in sounding:
                self.assertTrue(lo <= bar < hi, f"{pid} 第 {bar + 1} 小节不在回应段里")
                self.assertGreaterEqual(bar % 8, 4, f"{pid} 第 {bar + 1} 小节不在句末")
            per_loop: dict[int, int] = {}
            for bar in sounding:
                per_loop[bar // 8] = per_loop.get(bar // 8, 0) + 1
            self.assertLessEqual(max(per_loop.values()), 4)

    def test_bass_doubling_is_reduced(self) -> None:
        zero = [pid for pid in W.BASS if _notes(pid, 0)]
        self.assertEqual(zero, list(W.BASS_CORE), "零模型段只留两个低音声部")
        climax = [pid for pid in W.BASS if _notes(pid, W.SECTION_START["V4"])]
        self.assertEqual(len(climax), len(W.BASS), "高潮段低音才加厚")
        on_root = sum(1 for pid in _SCORE.bars
                      for _beat, midi, _dur in _notes(pid, 0)
                      if _pc(midi) == W.SCALE_PC[W.LOOP_DEGREES[0]])
        self.assertLessEqual(on_root, 4)


class LintTest(unittest.TestCase):
    def test_every_bar_is_exact(self) -> None:
        report = score_lint.lint(score_lint.parse_score(Path(_TMP.name) / "first" / "score.txt"))
        self.assertEqual(report["parts"], 60)
        self.assertEqual(report["bars"], W.TOTAL_BARS)
        self.assertEqual(report["under"]["bars"], 0)
        self.assertEqual(report["over"]["bars"], 0)
        self.assertEqual(report["unparsable_d"], 0)

    def test_no_cross_barline_notes_so_split_is_a_no_op(self) -> None:
        path = Path(_TMP.name) / "split" / "score.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_TEXT, encoding="utf-8")
        text, report = score_split_bars.split_score(path)
        self.assertFalse(report["changed"])
        self.assertEqual(report["split_notes"], 0)
        self.assertEqual(text, _TEXT)


class MidiQaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        bundle = engine.compile_score(_TEXT, "orchestra", REG)
        cls.dir = Path(_TMP.name) / "midi"
        cls.path = cls.dir / "weiding_v2.mid"
        cls.result = midi_orchestra.export(bundle, cls.path, stems_dir=cls.dir / "stems")
        cls.report = midi_orch_qa.check(cls.path, expect_ports=4)

    def test_orchestra_qa_passes(self) -> None:
        self.assertEqual(self.report["errors"], [])
        self.assertTrue(self.report["ok"])
        self.assertEqual(self.report["ports"], [0, 1, 2, 3])
        self.assertEqual(self.report["overlaps"], 0)
        self.assertEqual(self.report["tempo_points"], len(W.TEMPO_MAP))
        self.assertGreaterEqual(self.report["distinct_velocities"], 16)
        for controller in (1, 7, 10, 11):
            self.assertGreater(self.report["cc_events"][controller], 0)
        self.assertEqual(self.report["tracks"], 61)
        self.assertEqual(self.report["notes"], _REPORT["notes"])

    def test_stems_pass_qa(self) -> None:
        stems = sorted((self.dir / "stems").glob("port*.mid"))
        self.assertEqual(len(stems), 4)
        for stem in stems:
            report = midi_orch_qa.check(stem)
            self.assertEqual(report["errors"], [], stem.name)
            self.assertEqual(report["ports"], [0])

    def test_legacy_midi_qa_passes(self) -> None:
        report = midi_qa.check(self.path)
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(report["tracks"], 61)

    def test_delivered_midi_is_reproducible(self) -> None:
        self.assertEqual(_sha(self.path.read_bytes()), MIDI_SHA256)
        self.assertEqual(_sha(MIDI.read_bytes()), MIDI_SHA256)

    def test_v1_midi_is_untouched(self) -> None:
        self.assertEqual(_sha(V1_MIDI.read_bytes()), V1_MIDI_SHA256)


class ManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        cls.entries = cls.manifest["suites"]

    def test_every_entry_matches_its_file(self) -> None:
        self.assertGreaterEqual(len(self.entries), 16)
        for entry in self.entries:
            path = ROOT / entry["file"]
            self.assertTrue(path.is_file(), entry["file"])
            self.assertEqual(_sha(path.read_bytes()), entry["sha256"], entry["file"])
            self.assertEqual(path.stat().st_size, entry["bytes"], entry["file"])
            for stem in entry.get("stems", []):
                self.assertTrue((ROOT / stem).is_file(), stem)

    def test_v2_entry_cross_checks(self) -> None:
        entry = next(e for e in self.entries if Path(e["file"]).name == "weiding_v2.mid")
        self.assertEqual(entry["suite"], W.TITLE)
        self.assertEqual(entry["notes"], _REPORT["notes"])
        self.assertEqual(entry["tracks"], 61)
        self.assertEqual(entry["tempo_changes"], len(W.TEMPO_MAP))
        self.assertEqual(entry["duration_seconds"], _REPORT["seconds"])
        self.assertEqual(entry["pitchless_notes"], 0)
        self.assertEqual(len(entry["stems"]), 4)
        report = midi_qa.check(MIDI, expected=entry)
        self.assertTrue(report["ok"], report["errors"])


if __name__ == "__main__":
    unittest.main()

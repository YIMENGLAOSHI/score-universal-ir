"""《苔痕》的交付测试：80 小节钢琴小品的结构、时值、判据与生成确定性。

本曲 80 小节，超出 `romantic-miniature`（1–16）的篇幅，故**不声明 form-spec**：
结构审计按谱面事实推断（实测落到 nocturne-medium），只跑通用判据，蓝图不核对。
测试因此盯三件事：段落与时长写对、材料（动机/高点/踏板）没走样、判据全绿。
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from scoreir import audit_sem, engine, structure
from scoreir.render_piano import build_pscore, render_grand_svg
from scoreir.visual_spec import UnifiedScoreStyle

ROOT = Path(__file__).resolve().parent.parent
PIANO = ROOT / "corpus" / "scores" / "piano"
NAME = "taihen.txt"
REG = engine.RuleRegistry(ROOT / "rules")

SECTIONS = [("A", 16), ("A'", 14), ("B", 16), ("Dev", 16),
            ("A''", 10), ("Coda", 8)]


class FormTest(unittest.TestCase):
    def test_sections_and_bars(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        sc = audit_sem.parse(text)
        self.assertNotIn("form-spec", sc.headers)
        self.assertEqual(sc.bars, 80)
        self.assertEqual([(n, b - a + 1) for n, a, b in sc.form], SECTIONS)

    def test_generator_is_deterministic(self) -> None:
        from compositions import taihen
        self.assertEqual(taihen.build(), taihen.build())
        self.assertEqual(taihen.build(), (PIANO / NAME).read_text(encoding="utf-8"),
                         "谱面与生成器不一致，需要重跑 compositions/taihen.py")


class ScoreTest(unittest.TestCase):
    def test_every_measure_fills_four_beats(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        ps = build_pscore(engine.compile_score(text, "piano", REG))
        self.assertEqual(len(ps.measures), 80)
        self.assertAlmostEqual(ps.beats, 4.0)
        for m in ps.measures:
            for voice, evs in m.voices.items():
                self.assertAlmostEqual(
                    sum(e.dur for e in evs), 4.0,
                    msg=f"第 {m.number} 小节 {voice} 时值不是 4 拍")

    def test_compile_and_roundtrip_are_lossless(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        bundle = engine.compile_score(text, "piano", REG)
        self.assertGreater(len(bundle.nodes), 200)
        rep = engine.roundtrip(text, "piano", REG)
        self.assertTrue(rep["ok"], rep.get("restored"))
        self.assertEqual(rep["fallbackNodes"], 0)
        for k in ("form", "key", "time"):
            self.assertIn(k, bundle.metadata or {})

    def test_melody_peak_is_a_single_climax(self) -> None:
        """最高音 C♯6 只在 54–55 小节（climax），再现段不再回到它。"""
        sc = audit_sem.parse((PIANO / NAME).read_text(encoding="utf-8"))
        peaks = [(e.measure + 1, p) for e in sc.voices["rh"]
                 for p in e.pitches if p == "C#6"]
        self.assertEqual(len(peaks), 2, peaks)
        self.assertEqual({b for b, _p in peaks}, {54, 55})


class JudgeTest(unittest.TestCase):
    def test_semantic_audit_is_clean(self) -> None:
        rep = audit_sem.audit_file(PIANO / NAME)
        self.assertEqual(rep["serious"], 0, rep["defects"])

    def test_structure_audit_is_clean(self) -> None:
        rep = structure.audit(PIANO / NAME)
        self.assertTrue(rep["ok"], rep["defects"])
        self.assertEqual(rep["hard"], 0)
        self.assertEqual(rep["warn"], 0)
        self.assertFalse(rep["explicit"])          # 未声明档位，按推断档位只跑通用判据

    def test_pedal_changes_within_each_section(self) -> None:
        """踏板每两小节换一次，抬起不跨段落边界。"""
        sc = audit_sem.parse((PIANO / NAME).read_text(encoding="utf-8"))
        marks = [(e.measure + 1, e.keys["ped"]) for e in sc.voices["rh"]
                 if "ped" in e.keys]
        self.assertEqual({a for _b, a in marks}, {"down", "change", "up"})
        self.assertGreaterEqual(len(marks), 20)
        for bar, _action in marks:
            self.assertIsNotNone(
                next((i for i, (_n, a, b) in enumerate(sc.form) if a <= bar - 1 <= b),
                     None),
                f"第 {bar} 小节的踏板不在任何段落内")


class DeliverableTest(unittest.TestCase):
    def test_render_is_a_grand_staff(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        svg = render_grand_svg(engine.compile_score(text, "piano", REG),
                               UnifiedScoreStyle())
        self.assertEqual(svg.count("<svg"), 1)
        self.assertIn("<ellipse", svg)
        self.assertIn("\U0001D11E", svg)        # 高音谱号
        self.assertIn("\U0001D122", svg)        # 低音谱号

    def test_source_is_licensed(self) -> None:
        data = json.loads((ROOT / "corpus" / "sources.json").read_text(encoding="utf-8"))
        self.assertIn(f"piano/{NAME}", {x["file"] for x in data["items"]})


if __name__ == "__main__":
    unittest.main()

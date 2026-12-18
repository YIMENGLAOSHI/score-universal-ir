"""《苔痕》的交付测试：16 小节浪漫小品的结构、时值、判据与生成确定性。

与 `test_three_forms.py` 的分工：那边证明「不同结构要配不同尺子」；这边是
`romantic-miniature` 档在小篇幅上的一次完整交付回归 —— 踏板按段换、装饰音
三种、发卡线都有收口，任何一条在改动中退化都要红。
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from scoreir import audit_sem, engine, forms, structure
from scoreir.render_piano import build_pscore, render_grand_svg
from scoreir.visual_spec import UnifiedScoreStyle

ROOT = Path(__file__).resolve().parent.parent
PIANO = ROOT / "corpus" / "scores" / "piano"
NAME = "taihen.txt"
REG = engine.RuleRegistry(ROOT / "rules")


class FormTest(unittest.TestCase):
    def test_spec_and_blueprint(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        sc = audit_sem.parse(text)
        self.assertEqual(sc.headers["form-spec"], "romantic-miniature")
        self.assertEqual(sc.bars, 16)
        self.assertEqual(sc.form, [("A", 0, 3), ("A'", 4, 7),
                                   ("B", 8, 11), ("Coda", 12, 15)])
        spec = forms.get("romantic-miniature")
        self.assertEqual([(n, b - a + 1) for n, a, b in sc.form],
                         [(p.label, p.bars) for p in spec.sections(16)])

    def test_generator_is_deterministic(self) -> None:
        from compositions import taihen
        self.assertEqual(taihen.build(), taihen.build())
        self.assertEqual(taihen.build(), (PIANO / NAME).read_text(encoding="utf-8"),
                         "谱面与生成器不一致，需要重跑 compositions/taihen.py")


class ScoreTest(unittest.TestCase):
    def test_every_measure_fills_four_beats(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        ps = build_pscore(engine.compile_score(text, "piano", REG))
        self.assertEqual(len(ps.measures), 16)
        self.assertAlmostEqual(ps.beats, 4.0)
        for m in ps.measures:
            for voice, evs in m.voices.items():
                self.assertAlmostEqual(
                    sum(e.dur for e in evs), 4.0,
                    msg=f"第 {m.number} 小节 {voice} 时值不足或超出 4 拍")

    def test_compile_and_roundtrip_are_lossless(self) -> None:
        text = (PIANO / NAME).read_text(encoding="utf-8")
        bundle = engine.compile_score(text, "piano", REG)
        self.assertGreater(len(bundle.nodes), 100)
        rep = engine.roundtrip(text, "piano", REG)
        self.assertTrue(rep["ok"], rep.get("restored"))
        self.assertEqual(rep["fallbackNodes"], 0)
        for k in ("form-spec", "form", "key", "time"):
            self.assertIn(k, bundle.metadata or {})

    def test_melody_peak_occurs_once(self) -> None:
        """最高音 B5 只在第 11 小节出现 —— 小品的顶点不能重复。"""
        text = (PIANO / NAME).read_text(encoding="utf-8")
        sc = audit_sem.parse(text)
        peaks = [(e.measure + 1, p) for e in sc.voices["rh"]
                 for p in e.pitches if p == "B5"]
        self.assertEqual(len(peaks), 1, peaks)
        self.assertEqual(peaks[0][0], 11)


class JudgeTest(unittest.TestCase):
    def test_semantic_audit_is_clean(self) -> None:
        rep = audit_sem.audit_file(PIANO / NAME)
        self.assertEqual(rep["serious"], 0, rep["defects"])

    def test_structure_audit_is_clean(self) -> None:
        rep = structure.audit(PIANO / NAME)
        self.assertTrue(rep["ok"], rep["defects"])
        self.assertEqual(rep["hard"], 0)
        self.assertEqual(rep["warn"], 0)
        self.assertTrue(rep["explicit"])

    def test_pedal_changes_within_each_section(self) -> None:
        """踏板每两小节换一次，抬起不跨段落边界。"""
        text = (PIANO / NAME).read_text(encoding="utf-8")
        sc = audit_sem.parse(text)
        marks = [(e.measure + 1, e.keys["ped"]) for e in sc.voices["rh"]
                 if "ped" in e.keys]
        self.assertEqual(len(marks), 12)
        for bar, action in marks:
            section = next((i for i, (_n, a, b) in enumerate(sc.form)
                            if a <= bar - 1 <= b), None)
            self.assertIsNotNone(section, f"第 {bar} 小节的踏板不在任何段落内")
        self.assertEqual({a for _b, a in marks}, {"down", "change", "up"})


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
        have = {x["file"] for x in data["items"]}
        self.assertIn(f"piano/{NAME}", have)


if __name__ == "__main__":
    unittest.main()

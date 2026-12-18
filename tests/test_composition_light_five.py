"""轻快五首（涟漪 / 流萤 / 晴窗 / 风铃 / 晨露）的交付测试。

盯四件事：小节与段落数、每小节时值填满、生成器与谱面一致（确定性）、
编译/往返无损。音频与 PDF 由 ship 门禁单独校验，不在这层做。
"""

from __future__ import annotations

import importlib
import unittest
from pathlib import Path

from scoreir import audit_sem, engine
from scoreir.render_piano import build_pscore

ROOT = Path(__file__).resolve().parent.parent
PIANO = ROOT / "corpus" / "scores" / "piano"
REG = engine.RuleRegistry(ROOT / "rules")

PIECES = {
    "ripples": ("compositions.ripples", 77, 3.0, [("A", 16), ("A'", 16), ("B", 16), ("A''", 16), ("Coda", 13)]),
    "fireflies": ("compositions.fireflies", 72, 4.0, [("A", 16), ("B", 16), ("A'", 16), ("B'", 16), ("Coda", 8)]),
    "sunlit-window": ("compositions.sunlit_window", 96, 2.0, [("A", 24), ("B", 24), ("A'", 24), ("C", 16), ("Coda", 8)]),
    "wind-chime": ("compositions.wind_chime", 65, 3.0, [("A", 16), ("B", 16), ("A'", 24), ("Coda", 9)]),
    "morning-dew": ("compositions.morning_dew", 80, 4.0, [("A", 16), ("B", 16), ("A'", 16), ("B'", 16), ("Coda", 16)]),
}


class LightFiveTest(unittest.TestCase):
    def test_generator_matches_committed_score(self) -> None:
        for name, (module, _bars, _beats, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                self.assertEqual(mod.build(), mod.build(), "生成器不确定")
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                self.assertEqual(mod.build(), text, f"{name} 谱面与生成器不一致，需重跑")

    def test_sections_and_bars(self) -> None:
        for name, (_module, bars, _beats, form) in PIECES.items():
            with self.subTest(piece=name):
                sc = audit_sem.parse((PIANO / f"{name}.txt").read_text(encoding="utf-8"))
                self.assertNotIn("form-spec", sc.headers)
                self.assertEqual(sc.bars, bars)
                self.assertEqual([(n, b - a + 1) for n, a, b in sc.form], form)

    def test_every_measure_fills_the_bar(self) -> None:
        for name, (_module, bars, beats, _form) in PIECES.items():
            with self.subTest(piece=name):
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                ps = build_pscore(engine.compile_score(text, "piano", REG))
                self.assertEqual(len(ps.measures), bars)
                self.assertAlmostEqual(ps.beats, beats)
                for m in ps.measures:
                    for voice, evs in m.voices.items():
                        self.assertAlmostEqual(
                            sum(e.dur for e in evs), beats,
                            msg=f"{name} 第 {m.number} 小节 {voice} 时值不是 {beats} 拍")

    def test_compile_roundtrip_is_lossless(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                rep = engine.roundtrip(text, "piano", REG)
                self.assertTrue(rep["ok"], rep.get("restored"))
                self.assertEqual(rep["fallbackNodes"], 0)

    def test_semantic_audit_has_no_serious_defect(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                rep = audit_sem.audit_file(PIANO / f"{name}.txt")
                self.assertEqual(rep["serious"], 0, rep["defects"])


if __name__ == "__main__":
    unittest.main()

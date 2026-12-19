"""三首"轻"曲（纸鸢 / 雨后街角 / 拾穗）的交付测试。

盯六件事：
1. 生成器确定性，且与提交的谱面逐字节一致；
2. 小节数、段落数与拍号对得上，每小节两个声部都填满；
3. 编译往返无损，语义审计 serious=0、warn=0；
4. **两声部对等**：左手不是一条固定音型（节奏型 ≥ 6 种），并且有弱起（休止开头的小节）；
5. **对位干净**：强音之间不协和、或任何位置出现小二度/三全音/大七度的处数为 0；
6. 成品时长落在 180–240 秒。
"""

from __future__ import annotations

import importlib
import unittest
from fractions import Fraction
from pathlib import Path

import soundfile as sf

from compositions._duo import dissonance_report
from scoreir import audit_sem, engine
from scoreir.render_piano import build_pscore

ROOT = Path(__file__).resolve().parent.parent
PIANO = ROOT / "corpus" / "scores" / "piano"
REG = engine.RuleRegistry(ROOT / "rules")

PIECES = {
    "zhiyuan": ("compositions.zhiyuan", 136, Fraction(3, 8),
                [("引子", 4), ("A1", 24), ("A2", 24), ("B1", 24), ("B2", 24),
                 ("A3", 24), ("尾声", 12)]),
    "yujiao": ("compositions.yujiao", 64, Fraction(5, 4),
               [("引子", 4), ("A", 16), ("B", 16), ("A2", 16), ("尾声", 12)]),
    "shisui": ("compositions.shisui", 64, Fraction(1, 1),
               [("引子", 4), ("A1", 16), ("A2", 16), ("B", 16), ("尾声", 12)]),
}


class ThreeLightTest(unittest.TestCase):
    def test_generator_matches_committed_score(self) -> None:
        for name, (module, _bars, _len, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                self.assertEqual(mod.build(), mod.build(), "生成器不确定")
                self.assertEqual(mod.build(),
                                 (PIANO / f"{name}.txt").read_text(encoding="utf-8"),
                                 f"{name} 谱面与生成器不一致，需重跑")

    def test_sections_and_bars(self) -> None:
        for name, (_module, bars, _len, form) in PIECES.items():
            with self.subTest(piece=name):
                sc = audit_sem.parse((PIANO / f"{name}.txt").read_text(encoding="utf-8"))
                self.assertEqual(sc.bars, bars)
                self.assertEqual([(n, b - a + 1) for n, a, b in sc.form], form)

    def test_every_measure_fills_the_bar(self) -> None:
        for name, (_module, bars, length, _form) in PIECES.items():
            with self.subTest(piece=name):
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                ps = build_pscore(engine.compile_score(text, "piano", REG))
                self.assertEqual(len(ps.measures), bars)
                for m in ps.measures:
                    for voice, evs in m.voices.items():
                        self.assertAlmostEqual(
                            sum(e.dur for e in evs), float(length) * 4.0,
                            msg=f"{name} 第 {m.number} 小节 {voice} 没填满")

    def test_compile_roundtrip_is_lossless(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                rep = engine.roundtrip(text, "piano", REG)
                self.assertTrue(rep["ok"], rep.get("restored"))
                self.assertEqual(rep["fallbackNodes"], 0)

    def test_semantic_audit_is_clean(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                rep = audit_sem.audit_file(PIANO / f"{name}.txt")
                self.assertEqual(rep["serious"], 0, rep["defects"])
                self.assertEqual(rep["warn"], 0, rep["defects"])

    def test_two_voices_are_equal_partners(self) -> None:
        """左手不是固定音型、两条线共用材料、有弱起 —— 即不是"旋律 + 伴奏"。"""
        for name, (module, _bars, _len, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                secs = mod.build_sections()
                rh = [b for _n, bars, _lh in secs for b in bars]
                lh = [b for _n, _rh, bars in secs for b in bars]

                distinct = len({tuple(b) for b in lh})
                self.assertGreaterEqual(distinct / len(lh), 0.4,
                                        f"{name} 左手 {len(lh)} 小节里只有 {distinct} 种写法")
                cells = {tuple(lh[i] + lh[i + 1]) for i in range(0, len(lh) - 1, 2)}
                self.assertGreaterEqual(len(cells), 20, f"{name} 左手两小节句型只有 {len(cells)} 种")

                def pcs(bars):
                    return {p[:-1] for b in bars for p, _d in b if p != "r"}

                rh_pc, lh_pc = pcs(rh), pcs(lh)
                self.assertGreaterEqual(len(rh_pc & lh_pc) / len(lh_pc), 0.8,
                                        f"{name} 左右手音级几乎不重合，像伴奏而不是对位")

                pickups = sum(1 for b in rh + lh if b[0][0] == "r")
                self.assertGreaterEqual(pickups, 8, f"{name} 几乎没有弱起")

    def test_counterpoint_is_clean(self) -> None:
        for name, (module, _bars, _len, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                secs = mod.build_sections()
                rh = [b for _n, bars, _lh in secs for b in bars]
                lh = [b for _n, _rh, bars in secs for b in bars]
                bad = dissonance_report(rh, lh, mod.UNIT)
                self.assertEqual(bad, [], f"{name} 有 {len(bad)} 处问题音程")

    def test_delivered_audio_is_three_to_four_minutes(self) -> None:
        """用交付的 FLAC 量时长（soundfile 在 requirements 里，CI 也有）。"""
        for name in PIECES:
            with self.subTest(piece=name):
                d = ROOT / "examples/rendered_scores" / name
                flac = d / f"{name}.flac"
                info = sf.info(str(flac))
                self.assertEqual(info.samplerate, 48000)
                self.assertGreaterEqual(info.duration, 180.0, f"{name} 只有 {info.duration:.0f}s")
                self.assertLessEqual(info.duration, 240.0, f"{name} 长达 {info.duration:.0f}s")
                perform = d / f"{name}-perform.mid"
                self.assertGreater(perform.stat().st_size, 1000, f"{name} perform MIDI 太小")


if __name__ == "__main__":
    unittest.main()

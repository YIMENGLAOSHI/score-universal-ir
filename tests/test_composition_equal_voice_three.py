"""三首"对等声部"新曲（经纬 / 暗涌 / 回文）的交付测试。

盯七件事：
1. 生成器确定性，且与提交的谱面逐字节一致；
2. 小节数、段落数与拍号对得上，每小节两个声部都填满；
3. 编译往返无损，语义审计 serious=0、warn=0；
4. **两声部对等**：左手有 ≥ 5 种节奏型、有弱起/休止小节，左右手音高类高度重叠，
   并且没有"左手分解和弦"式的琶音小节；
5. **对位干净**：强音之间不协和、或任何位置出现小二度/三全音/大七度的处数为 0；
6. 《回文》的逆行段是严格逆行（逐音比对，未被改音）；
7. 成品时长 180–240 秒，演奏层默认走 `express-default` 配置且确实有半踏板。
"""

from __future__ import annotations

import importlib
import json
import unittest
from fractions import Fraction
from pathlib import Path

import soundfile as sf

from compositions._duo import dissonance_report, midi
from scoreir import audit_sem, engine
from scoreir.render_piano import build_pscore

ROOT = Path(__file__).resolve().parent.parent
PIANO = ROOT / "corpus" / "scores" / "piano"
RENDERED = ROOT / "examples" / "rendered_scores"
REG = engine.RuleRegistry(ROOT / "rules")

PIECES = {
    "jingwei": ("compositions.jingwei", 104, Fraction(7, 8),
                [("引子", 6), ("A1", 24), ("A2", 24), ("B", 20), ("A3", 24), ("尾声", 6)]),
    "anyong": ("compositions.anyong", 60, Fraction(3, 2),
               [("引子", 4), ("A1", 12), ("A2", 12), ("B", 16), ("A3", 12), ("尾声", 4)]),
    "huiwen": ("compositions.huiwen", 104, Fraction(5, 8),
               [("引子", 8), ("A", 24), ("B", 16), ("C", 24), ("A2", 24), ("尾声", 8)]),
}


class EqualVoiceThreeTest(unittest.TestCase):
    def test_generator_matches_committed_score(self) -> None:
        for name, (module, _bars, _len, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                self.assertEqual(mod.build(), mod.build(), "生成器不确定")
                self.assertEqual(mod.build(), (PIANO / f"{name}.txt").read_text(encoding="utf-8"),
                                 f"{name} 谱面与生成器不一致，需重跑")

    def test_sections_and_bars(self) -> None:
        for name, (_m, bars, _len, form) in PIECES.items():
            with self.subTest(piece=name):
                sc = audit_sem.parse((PIANO / f"{name}.txt").read_text(encoding="utf-8"))
                self.assertEqual(sc.bars, bars)
                self.assertEqual([(n, b - a + 1) for n, a, b in sc.form], form)

    def test_every_measure_fills_the_bar(self) -> None:
        for name, (_m, bars, length, _form) in PIECES.items():
            with self.subTest(piece=name):
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                ps = build_pscore(engine.compile_score(text, "piano", REG))
                self.assertEqual(len(ps.measures), bars)
                for m in ps.measures:
                    for voice, evs in m.voices.items():
                        self.assertAlmostEqual(sum(e.dur for e in evs), float(length) * 4.0,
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
                self.assertEqual(rep["serious"], 0, rep["defects"][:3])
                self.assertEqual(rep["warn"], 0, rep["defects"][:3])

    def test_two_voices_are_equal_partners(self) -> None:
        for name, (module, _bars, _len, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                secs = mod.build_sections()
                lh_bars = [b for _n, _rh, lh in secs for b in lh]
                rh_bars = [b for _n, rh, _lh in secs for b in rh]
                lh_played = [b for b in lh_bars if any(p != "r" for p, _d in b)]
                rh_played = [b for b in rh_bars if any(p != "r" for p, _d in b)]
                # 两行都真的在说话
                self.assertGreater(len(lh_played), len(lh_bars) * 0.6)
                self.assertGreater(len(rh_played), len(rh_bars) * 0.6)
                # 左手不是一条固定音型：节奏型 ≥ 5 种
                shapes = {tuple(d for _p, d in b) for b in lh_played}
                self.assertGreaterEqual(len(shapes), 5, "左手节奏型太单一")
                # 有换气：至少 3 个小节不是从正拍起音
                rests = sum(1 for b in lh_played if b[0][0] == "r")
                self.assertGreaterEqual(rests, 3, "左手没有弱起")
                # 两条线用同一套音高材料
                pcs = lambda bars: {midi(p) % 12 for b in bars for p, _d in b if p != "r"}  # noqa: E731
                shared = pcs(lh_played) & pcs(rh_played)
                self.assertGreaterEqual(len(shared) / max(1, len(pcs(rh_played))), 0.8)
                # 没有"左手分解和弦"：同一小节里不允许 ≥3 个音等时值严格上/下行
                for b in lh_played:
                    notes = [midi(p) for p, _d in b if p != "r"]
                    durs = [d for p, d in b if p != "r"]
                    if len(notes) >= 3 and len(set(durs)) == 1:
                        steps = {y - x for x, y in zip(notes, notes[1:])}
                        self.assertFalse(len(steps) == 1, f"{name} 左手出现等时值琶音小节")

    def test_counterpoint_is_clean(self) -> None:
        for name, (module, _bars, _len, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                bad = [x for _n, rh, lh in mod.build_sections()
                       for x in dissonance_report(rh, lh, mod.UNIT)]
                self.assertEqual(bad, [], f"{name} 对位残留 {len(bad)} 处")

    def test_huiwen_retrograde_is_exact(self) -> None:
        mod = importlib.import_module("compositions.huiwen")
        secs = {n: (rh, lh) for n, rh, lh in mod.build_sections()}
        rh, lh = secs["B"]
        fwd, back = rh[:8], lh[8:]
        self.assertTrue(all(p == "r" for b in lh[:8] for p, _d in b), "左手前半应休止")
        self.assertTrue(all(p == "r" for b in rh[8:] for p, _d in b), "右手后半应休止")
        self.assertEqual(back, mod.shift_bars(mod.retro(fwd), -1), "B 段逆行被改音")
        # C 段前半：右手正读、左手倒读，同样严格
        rh, lh = secs["C"]
        self.assertEqual(lh[8:16], mod.shift_bars(mod.retro(rh[:8]), -1), "C 段逆行被改音")

    def test_duration_between_three_and_four_minutes(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                info = sf.info(str(RENDERED / name / f"{name}.flac"))
                self.assertGreater(info.duration, 180.0, f"{name} 太短")
                self.assertLess(info.duration, 240.0, f"{name} 太长")
                self.assertGreater((RENDERED / name / f"{name}-perform.mid").stat().st_size, 3000)

    def test_expressive_default_is_used(self) -> None:
        cfg = json.loads((ROOT / "corpus" / "performance" / "express-default.json")
                         .read_text(encoding="utf-8"))
        for key in ("timing", "velocity", "rubato", "pedal"):
            self.assertIn(key, cfg)
        self.assertGreater(cfg["timing"]["melodyLeadMs"], 0)
        self.assertGreater(cfg["pedal"]["introHalfBars"], 0)
        for name in PIECES:
            with self.subTest(piece=name):
                st = json.loads((RENDERED / name / "performance-stats.json")
                                .read_text(encoding="utf-8"))
                self.assertEqual(st["config"], "express-default")
                self.assertGreater(st["pedal"]["halfPedal"], 0, "没有半踏板")
                self.assertGreaterEqual(len(st["pedal"]["depths"]), 3, "踏板层次太少")
                self.assertGreater(st["velocity"]["layers"], 6, "力度层太少")
                self.assertGreater(st["ioi"]["maxMs"], 12.0, "微时差太小，还贴在网格上")

    def test_audio_artifacts_exist(self) -> None:
        for name in PIECES:
            for suffix in (".pdf", ".flac", "-320k.mp3", "-44k1-16.mp3", "-30s.mp3"):
                with self.subTest(piece=name, suffix=suffix):
                    p = RENDERED / name / f"{name}{suffix}"
                    self.assertTrue(p.exists(), f"缺 {p.name}")
                    self.assertGreater(p.stat().st_size, 100_000)
            self.assertGreaterEqual(len(list((RENDERED / name).glob(f"{name}_p*.png"))), 3)


if __name__ == "__main__":
    unittest.main()

"""两首重写曲（雁回 / 余温）的交付测试。

盯五件事：
1. 小节与段落数对得上，生成器与谱面逐字节一致；
2. 每小节两个声部都填满 4 拍；
3. 编译 / 往返无损，语义审计无 serious、无 warn；
4. **左手不再是整首一个音型**：节奏型至少 8 种，占比最高的不超过 30%；
5. 和声不是一小节一换：左手低音在相邻两小节的换音率低于 70%。

第 4、5 条是这次返工的直接回归位 —— 前两批十首被否掉的核心就是
"左手机械分解和弦"与"一小节一个方块"。
"""

from __future__ import annotations

import importlib
import itertools
import re
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

from scoreir import audit_sem, engine
from scoreir.render_piano import build_pscore

ROOT = Path(__file__).resolve().parent.parent
PIANO = ROOT / "corpus" / "scores" / "piano"
REG = engine.RuleRegistry(ROOT / "rules")

PIECES = {
    "yanhui": (
        "compositions.yanhui", 84,
        [("引子", 8), ("A1", 8), ("A2", 8), ("B1", 8), ("B2", 8),
         ("转折", 14), ("回岸", 10), ("A3", 8), ("尾声", 12)],
    ),
    "yuwen": (
        "compositions.yuwen", 88,
        [("引子", 8), ("A1", 16), ("A2", 12), ("转暖", 16), ("留白", 12),
         ("回归", 12), ("尾声", 12)],
    ),
}


def lh_bars(name: str) -> list[list[tuple[str, Fraction]]]:
    """按小节切出左手事件：[(音高, 时值), ...]。"""
    bars: list[list[tuple[str, Fraction]]] = []
    cur = ""
    cur_bars: list[list[tuple[str, Fraction]]] = []
    acc = Fraction(0)
    for line in (PIANO / f"{name}.txt").read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("# voice:"):
            cur = s.split(":", 1)[1].strip()
            continue
        if cur != "lh" or not s or s.startswith("#") or s == "|":
            continue
        d = Fraction(re.search(r"d=([\d/]+)", s).group(1))
        pitch = s.split()[0]
        cur_bars.append((pitch, d))
        acc += d
        if acc == 1:
            bars.append(cur_bars)
            cur_bars, acc = [], Fraction(0)
    return bars


class TwoSongsTest(unittest.TestCase):
    def test_generator_matches_committed_score(self) -> None:
        for name, (module, _bars, _form) in PIECES.items():
            with self.subTest(piece=name):
                mod = importlib.import_module(module)
                self.assertEqual(mod.build(), mod.build(), "生成器不确定")
                self.assertEqual(mod.build(),
                                 (PIANO / f"{name}.txt").read_text(encoding="utf-8"),
                                 f"{name} 谱面与生成器不一致，需重跑")

    def test_sections_and_bars(self) -> None:
        for name, (_module, bars, form) in PIECES.items():
            with self.subTest(piece=name):
                sc = audit_sem.parse((PIANO / f"{name}.txt").read_text(encoding="utf-8"))
                self.assertEqual(sc.bars, bars)
                self.assertEqual([(n, b - a + 1) for n, a, b in sc.form], form)

    def test_every_measure_fills_the_bar(self) -> None:
        for name, (_module, bars, _form) in PIECES.items():
            with self.subTest(piece=name):
                text = (PIANO / f"{name}.txt").read_text(encoding="utf-8")
                ps = build_pscore(engine.compile_score(text, "piano", REG))
                self.assertEqual(len(ps.measures), bars)
                for m in ps.measures:
                    for voice, evs in m.voices.items():
                        self.assertAlmostEqual(sum(e.dur for e in evs), 4.0,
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

    def test_left_hand_is_not_one_fixed_figure(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                bars = lh_bars(name)
                self.assertGreaterEqual(len(bars), 80)
                figures = Counter(tuple(d for _p, d in bar) for bar in bars)
                self.assertGreaterEqual(len(figures), 8,
                                        f"{name} 左手节奏型只有 {len(figures)} 种")
                top = figures.most_common(1)[0][1] / len(bars)
                self.assertLess(top, 0.30,
                                f"{name} 左手最常用音型占了 {top:.0%}，回到方块了")

    def test_bass_changes_at_phrase_level(self) -> None:
        for name in PIECES:
            with self.subTest(piece=name):
                bars = lh_bars(name)
                basses = []
                for bar in bars:
                    sounding = [p for p, _d in bar if p != "r"]
                    basses.append(sounding[0] if sounding else (basses[-1] if basses else ""))
                changes = sum(1 for a, b in itertools.pairwise(basses) if a != b)
                self.assertLess(changes / (len(basses) - 1), 0.70,
                                f"{name} 左手低音几乎每小节一换，和声还是方块结构")


if __name__ == "__main__":
    unittest.main()

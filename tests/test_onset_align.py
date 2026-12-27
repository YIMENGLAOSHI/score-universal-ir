"""scoreir.onset_align 的行为测试：已知 warp 恢复、单调性保证、以及
证明旧贪心基线在同一构造上必然失败（否则"改进"无从谈起）。"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scoreir.onset_align import (  # noqa: E402
    align_monotone, beat_reference_map, density_warp, greedy_baseline,
    monotonicity_violations, parse_beat_annotation, read_midi_notes,
)


def _make_pair(n=120, seed=0, npts=12):
    """构造谱面（均匀网格）与一段**已知映射**下的实录：
    分段速度 warp + 每音表情抖动 + 丢 5% 的音。

    真值关系是「score 第 i 音 ↔ perf 第 rank(i) 音」——丢音后 perf 索引
    等于该 score 索引在保留序列中的名次。注意不能拿"对 warp 曲线求值的时间差"
    当误差：全局缩放本身就有秒级残差，那样量出来的是缩放误差不是配对错误。
    """
    rng = np.random.default_rng(seed)
    s_on = np.arange(n, dtype=float) * 0.4
    s_pt = 60 + rng.integers(0, npts, n)
    xs = np.array([0.0, s_on[n // 3], s_on[2 * n // 3], s_on[-1]])
    ys = xs * 1.4 + np.array([0.0, 0.0, 0.25 * (xs[2] - xs[1]), 0.25 * (xs[2] - xs[1])])
    p_full = np.interp(s_on, xs, ys) + rng.normal(0, 0.030, n)
    keep = rng.random(n) > 0.05
    kept_idx = [i for i in range(n) if bool(keep[i])]
    truth = {si: pos for pos, si in enumerate(kept_idx)}   # score idx -> perf idx
    return s_on, s_pt, p_full[keep], s_pt[keep], truth


class MonotoneAlignTest(unittest.TestCase):
    def test_recovers_known_warp_exactly(self):
        for seed in (1, 2, 3):
            s_on, s_pt, p_on, p_pt, truth = _make_pair(seed=seed)
            res, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0)
            hit = sum(1 for (i, j) in res.pairs if truth.get(i) == j)
            self.assertGreater(hit / max(1, len(res.pairs)), 0.95,
                               f"seed={seed} 真值命中率 {hit}/{len(res.pairs)}")
            self.assertEqual(monotonicity_violations(res.pairs), 0)

    def test_pitch_penalty_is_load_bearing(self):
        """实测（n=400、12 个音高池、同一段 warp）：
        默认 pitch_penalty=10 → 真值命中 90%；退回 1.5 → 34.7%、
        与真值时刻的中位偏离从 0 ms 涨到 2233 ms。
        罚值低了，DP 会宁可错配音高也要贴（错误的）全局缩放时间轴。"""
        s_on, s_pt, p_on, p_pt, truth = _make_pair(n=400, seed=1)
        good, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0)
        bad, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0,
                                pitch_penalty=1.5)
        hg = sum(1 for (i, j) in good.pairs if truth.get(i) == j) / max(1, len(good.pairs))
        hb = sum(1 for (i, j) in bad.pairs if truth.get(i) == j) / max(1, len(bad.pairs))
        self.assertGreater(hg, 0.85, f"默认罚值下命中率仅 {hg:.2f}")
        self.assertLess(hb, hg - 0.2, f"低罚值没有变差：{hb:.2f} vs {hg:.2f}")

    def test_refine_does_not_regress(self):
        """第二轮精化不得让已知映射的恢复变差（实测持平或略升）。"""
        s_on, s_pt, p_on, p_pt, truth = _make_pair(n=400, seed=1, npts=6)
        one, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0, refine=False)
        two, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0, refine=True)
        h1 = sum(1 for (i, j) in one.pairs if truth.get(i) == j) / max(1, len(one.pairs))
        h2 = sum(1 for (i, j) in two.pairs if truth.get(i) == j) / max(1, len(two.pairs))
        self.assertGreaterEqual(h2, h1 - 0.02, f"精化后反而变差: {h1:.2f} -> {h2:.2f}")

    def test_pre_warp_off_is_load_bearing_on_uniform_density(self):
        """密度预 warp 在均匀 onset 密度下没有信息可用（n=400 实测 90% → 65%，
        且配对数从 301 掉到 233），故默认关闭。"""
        s_on, s_pt, p_on, p_pt, truth = _make_pair(n=400, seed=1)
        off, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0, pre_warp=False)
        on, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0, pre_warp=True)
        ho = sum(1 for (i, j) in off.pairs if truth.get(i) == j) / max(1, len(off.pairs))
        hn = sum(1 for (i, j) in on.pairs if truth.get(i) == j) / max(1, len(on.pairs))
        self.assertGreater(ho, hn + 0.15, f"pre_warp=False {ho:.2f} vs True {hn:.2f}")

    def test_greedy_baseline_is_nonmonotone(self):
        """旧贪心 (pitch, dur±0.15s) 的本质缺陷：无单调约束。
        实测在同一批构造上逆序数 233–2003，而 DTW 恒为 0。"""
        s_on, s_pt, p_on, p_pt, truth = _make_pair(seed=2)
        sn = [{'pitch': int(p), 'onset_sec': float(t), 'duration_sec': 0.35,
               'velocity': 80} for p, t in zip(s_pt, s_on)]
        pn = [{'pitch': int(p), 'onset_sec': float(t), 'duration_sec': 0.35 * 1.4,
               'velocity': 80} for p, t in zip(p_pt, p_on)]
        gp = greedy_baseline(sn, pn)
        res, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0)
        self.assertGreater(monotonicity_violations(sorted(gp)), 0,
                           "贪心理应是非单调的——若这里为 0，说明对照构造失效")
        self.assertEqual(monotonicity_violations(res.pairs), 0)

    def test_greedy_time_error_on_drifting_warp(self):
        """n=120 但音高池只有 6（错配更易发生）：贪心与真值时刻的中位偏离
        1293 ms，DTW 为 0 ms。"""
        s_on, s_pt, p_on, p_pt, truth = _make_pair(seed=1, npts=6)
        sn = [{'pitch': int(p), 'onset_sec': float(t), 'duration_sec': 0.35,
               'velocity': 80} for p, t in zip(s_pt, s_on)]
        pn = [{'pitch': int(p), 'onset_sec': float(t), 'duration_sec': 0.35 * 1.4,
               'velocity': 80} for p, t in zip(p_pt, p_on)]
        gp = greedy_baseline(sn, pn)
        g_err = [abs(pn[j]['onset_sec'] - p_on[truth[i]])
                 for (i, j) in gp if truth.get(i) is not None]
        res, _ = align_monotone(s_on, s_pt, p_on, p_pt, window_s=3.0)
        d_err = [abs(p_on[j] - p_on[truth[i]])
                 for (i, j) in res.pairs if truth.get(i) is not None]
        self.assertGreater(float(np.median(g_err)), 0.5)
        self.assertLess(float(np.median(d_err)), 0.001)

    def test_empty_inputs_are_safe(self):
        res, r = align_monotone([], [], [1.0, 2.0], [60, 61])
        self.assertEqual(res.pairs, [])
        self.assertEqual(r, 1.0)


class BeatReferenceTest(unittest.TestCase):
    def test_parse_and_map_equal_beat_counts(self):
        txt = "\n".join(f"{t}\t{t}\t{'db' if i % 4 == 0 else 'b'}"
                        for i, t in enumerate([0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]))
        sb = parse_beat_annotation(txt)
        self.assertEqual(len(sb), 7)
        mp = beat_reference_map(sb, [t * 2.0 for t in sb])
        self.assertAlmostEqual(mp(1.0), 2.0, places=6)
        self.assertAlmostEqual(mp(6.0), 12.0, places=6)

    def test_map_returns_none_when_too_short(self):
        self.assertIsNone(beat_reference_map([0.0, 1.0], [0.0, 1.0]))

    def test_density_warp_is_monotone_and_spans(self):
        s_on, s_pt, p_on, p_pt, truth = _make_pair(seed=3, n=200)
        wx, wy = density_warp(s_on, p_on, bin_s=0.5, knots=16)
        self.assertTrue(np.all(np.diff(wx) > 0))
        self.assertAlmostEqual(float(wx[0]), float(s_on[0]), places=3)
        self.assertAlmostEqual(float(wx[-1]), float(s_on[-1]), places=3)
        self.assertAlmostEqual(float(wy[-1]), float(p_on[-1]), places=1)


class MidiReaderTest(unittest.TestCase):
    def test_reads_real_asap_pair_if_present(self):
        """有 ASAP 就地就读真数据，没有就跳过（CI 不依赖 NC 数据集）。"""
        d = Path(r'D:\github-music\_data\asap-dataset\Bach\Fugue\bwv_846')
        if not d.exists():
            self.skipTest('ASAP 数据集未入库，跳过真数据读取')
        sn = read_midi_notes(d / 'midi_score.mid')
        self.assertGreater(len(sn), 100)
        self.assertTrue(all(n['duration_sec'] >= 0 for n in sn))
        self.assertEqual([n['onset_sec'] for n in sn], sorted(n['onset_sec'] for n in sn))


if __name__ == '__main__':
    unittest.main()

"""scoreir.audio_qa 的已知答案测试（synthetic signals，不依赖任何真实录音）。

每个断言都对着一个"构造时就该知道答案"的信号：亮/暗、匀速/自由、重复/不重复、
高潮位置。如果这些都不成立，指标就是自造的噪声，不能拿去当门禁。
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scoreir.audio_qa import (assess, ioi_profile, material_reuse,
                         spectral_shape, structure_report)  # noqa: E402

SR = 16000
DUR = 24.0


def _band_noise(lo: float, hi: float, dur: float = DUR, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur)
    x = rng.standard_normal(n)
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0.0
    y = np.fft.irfft(spec, n)
    return y / (np.abs(y).max() + 1e-12) * 0.3


def _tone(f0: float, dur: float, amp: float = 0.3, seed: int = 3) -> np.ndarray:
    """带几次谐波的稳定音（相位固定 → 可复现）。"""
    rng = np.random.default_rng(seed)
    t = np.arange(int(SR * dur)) / SR
    y = np.sin(2 * np.pi * f0 * t + rng.uniform(0, 6.28))
    for k, g in ((2, 0.35), (3, 0.18), (4, 0.08)):
        y += g * np.sin(2 * np.pi * f0 * k * t + rng.uniform(0, 6.28))
    return y / (np.abs(y).max() + 1e-12) * amp


def _mono(x: np.ndarray) -> np.ndarray:
    return np.stack([x, x], axis=1)


def _mix(*bands, seed: int = 5) -> np.ndarray:
    """把若干 (lo, hi, weight) 频带噪声叠加。让参考带始终有能量，
    这样带能比才是有意义的比值，而不是「除以一个空带」。"""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(SR * DUR))
    for lo, hi, w in bands:
        n = int(SR * DUR)
        x = rng.standard_normal(n)
        spec = np.fft.rfft(x)
        f = np.fft.rfftfreq(n, 1 / SR)
        spec[(f < lo) | (f > hi)] = 0.0
        y = np.fft.irfft(spec, n)
        y = y / (np.abs(y).max() + 1e-12)
        out = out + w * y
    return out / (np.abs(out).max() + 1e-12) * 0.3


class SpectralShapeTest(unittest.TestCase):
    def test_bright_higher_than_dark(self):
        """两例共享 200–2000 Hz 参考带与微量 2–6 kHz，只改变后者权重，
        这样比值两侧都有能量，才是有意义的带能比对比。"""
        dark = _mix((600, 1800, 1.0), (2600, 5400, 0.12), seed=1)
        bright = _mix((600, 1800, 1.0), (2600, 5400, 1.2), seed=2)
        sd, sb = spectral_shape(dark, SR), spectral_shape(bright, SR)
        self.assertIsNotNone(sd['harshness_db'])
        self.assertIsNotNone(sb['harshness_db'])
        self.assertGreater(sb['centroid_median_hz'], sd['centroid_median_hz'] * 1.5)
        self.assertGreater(sb['harshness_db'], sd['harshness_db'] + 10)

    def test_empty_band_gives_none_not_absurd_db(self):
        """回归：带外信号的比值曾经是 125 dB 这种分母趋零造出来的假数。"""
        only_high = _mix((6500, 7900, 1.0), seed=9)     # 参考带 200–2000 Hz 全空
        s = spectral_shape(only_high, SR)
        self.assertIsNone(s['harshness_db'])
        self.assertIsNone(s['tonal_db'])
        self.assertIsNotNone(s['centroid_median_hz'])


class TimingProfileTest(unittest.TestCase):
    def test_gridlocked_vs_humanized(self):
        grid = [i * 0.5 for i in range(40)]
        human = [i * 0.5 + float(np.sin(i) * 0.035) for i in range(40)]
        g, h = ioi_profile(grid, 0.5), ioi_profile(human, 0.5)
        self.assertEqual(g['ioi_cv'], 0.0)
        self.assertEqual(g['grid_lock_pct'], 100.0)
        self.assertGreater(h['ioi_cv'], 0.03)
        self.assertLess(h['grid_lock_pct'], 60.0)


class StructureTest(unittest.TestCase):
    def test_repetition_detected_when_second_half_reuses_first(self):
        """注意断言的是**音色均质度**，不是材料复用：见下面那条对照测试，
        两首不同曲子拼接同样得高分——所以它不能当曲式门禁。"""
        a = _band_noise(100, 400, dur=DUR, seed=11)
        b = _band_noise(4000, 6500, dur=DUR, seed=12)
        rep = structure_report(np.concatenate([a, a]), SR)
        non = structure_report(np.concatenate([a, b]), SR)
        self.assertGreaterEqual(rep['homogeneity_assessed_frames'], 10)
        self.assertGreaterEqual(rep['timbre_homogeneity_rate'], 0.9)
        self.assertGreater(rep['self_similarity_mean'], non['self_similarity_mean'])
        self.assertGreater(non['novelty_p95'], rep['novelty_p95'])
        # 旧名字必须已经消失，防止有人再把它当"重复率"引用
        self.assertNotIn('second_half_repetition_rate', rep)

    def test_timbre_homogeneity_is_not_material_reuse(self):
        """钉住这个已知无效用法：音色迥异的两段（低噪 vs 高噪）拼在一起，
        均质度依然会判高——因此它测不了"乐思是否重复"，只有 material_reuse 能。"""
        low = _band_noise(100, 400, dur=DUR, seed=14)
        high = _band_noise(4000, 6500, dur=DUR, seed=15)
        st = structure_report(np.concatenate([low, high]), SR)
        self.assertIsNotNone(st['timbre_homogeneity_rate'])
        ru = material_reuse([(i * 0.4, 60 + (i % 5), 0.35, 80) for i in range(40)]
                            + [(20 + i * 0.4, 70 + (i % 7) * 3, 0.3, 90) for i in range(40)])
        self.assertIsNotNone(ru['reuse_rate'])
        self.assertLess(ru['reuse_rate'], 0.2)

    def test_material_reuse_finds_verbatim_restatement(self):
        """构造：主题 A（16 音）→ 插段 B → **原样再现 A** → 复用率必须逼近 1.0。"""
        a = [(i * 0.4, 60 + (i * 3) % 12, 0.35, 80) for i in range(24)]
        a2 = [(12.0 + t, pp, d, v) for (t, pp, d, v) in a]      # 同一音型，移后 12 秒
        ru = material_reuse(a + a2, k=8, min_lead_s=6.0)
        self.assertGreater(ru['reuse_rate'], 0.8)
        self.assertGreaterEqual(ru['longest_reused_run'], 20)

    def test_material_reuse_no_false_positive(self):
        """两段完全不同的材料，不得被判成复用。"""
        a = [(i * 0.4, 60 + (i * 3) % 12, 0.35, 80) for i in range(30)]
        b = [(12.0 + i * 0.35, 48 + (i * 7) % 20, 0.3, 90) for i in range(30)]
        ru = material_reuse(a + b, k=8, min_lead_s=6.0)
        self.assertLess(ru['reuse_rate'], 0.2)

    def test_material_reuse_refuses_too_short(self):
        ru = material_reuse([(i * 0.4, 60, 0.3, 80) for i in range(6)], k=8)
        self.assertIsNone(ru['reuse_rate'])
        self.assertIn('error', ru)

    def test_too_short_to_assess_returns_none(self):
        """素材太短时分母为 0，必须给 None，不能伪装成"0% 均质/无重复"。"""
        st = structure_report(_band_noise(100, 400, dur=12.0, seed=13), SR)
        self.assertEqual(st['homogeneity_assessed_frames'], 0)
        self.assertIsNone(st['timbre_homogeneity_rate'])

    def test_climax_position_recovered(self):
        """构造：前 2/3 弱、后 1/3 强 → 高潮应落在 ~0.75 处而非 0。"""
        quiet = _band_noise(200, 900, dur=DUR * 2 / 3, seed=21) * 0.25
        loud = _band_noise(200, 900, dur=DUR / 3, seed=22)
        x = np.concatenate([quiet, loud])
        st = structure_report(x, SR)
        self.assertGreater(st['climax_relative'], 0.6)

    def test_short_audio_reports_error_not_crash(self):
        st = structure_report(_tone(440, 2.0), SR)
        self.assertIn('error', st)


class AssessTest(unittest.TestCase):
    def test_flags_fire_on_harsh_mechanical_render(self):
        # 参考带 + 重 2–6 kHz；onset 完全锁死网格；音型原样再现
        harsh = _mix((600, 1800, 0.8), (2600, 5400, 1.6), seed=31)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'bad.wav'
            sf.write(str(p), _mono(np.concatenate([harsh, harsh])), SR)
            motif = [(i * 0.4, 60 + (i * 3) % 12, 0.35, 80) for i in range(24)]
            # 再现段紧接其后、间距仍是 0.4：既保证 onset 间隔完全均匀（机械感），
            # 又让 lead = 9.6s ≥ min_lead，复用与 IOI 两条判据都能触发
            reprise = [(9.6 + i * 0.4, p, d, v) for (i, (_, p, d, v)) in enumerate(motif)]
            rep = assess(p, midi_events=motif + reprise,
                         midi_onsets=[e[0] for e in motif + reprise], tempo_bpm=120,
                         harshness_max_db=3.0, ioi_cv_min=0.10,
                         reuse_rate_max=0.5, reuse_min_lead_s=6.0)
        kinds = ' '.join(rep.flags)
        self.assertIn('harshness', kinds)
        self.assertIn('IOI', kinds)
        self.assertIn('材料复用率', kinds)
        self.assertIn('homogeneity', kinds)
        self.assertTrue(rep.provisional, "阈值必须标 provisional，未经听感标定不得冒充判据")

    def test_clean_render_gets_no_flags(self):
        warm = _mix((600, 1800, 1.0), (2600, 4200, 0.15), seed=41)
        other = _mix((300, 1200, 1.0), (2600, 4200, 0.15), seed=42)
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'ok.wav'
            sf.write(str(p), _mono(np.concatenate([warm, other])), SR)
            onsets = [i * 0.5 + float(np.sin(i * 1.7) * 0.04) for i in range(96)]
            rep = assess(p, midi_onsets=onsets, tempo_bpm=120, harshness_max_db=9.0,
                         reuse_rate_max=0.9, ioi_cv_min=0.02)
        self.assertEqual(rep.flags, [])

    def test_cli_writes_ledger_and_decodes_real_file(self):
        with tempfile.TemporaryDirectory() as t:
            wav = Path(t) / 'x.wav'
            sf.write(str(wav), _mono(_band_noise(300, 1500, dur=10.0, seed=51)), SR)
            out = Path(t) / 'qa.json'
            r = subprocess.run([sys.executable, str(ROOT / 'tools/qa_audio.py'),
                                str(wav), '--json', str(out)],
                               capture_output=True, text=True, encoding='utf-8', timeout=600)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            rows = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(len(rows), 1)
            self.assertIn('centroid_median_hz', rows[0]['metrics'])
            self.assertTrue(rows[0]['provisional_thresholds'])


if __name__ == '__main__':
    unittest.main()

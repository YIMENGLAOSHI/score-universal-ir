"""de_harsh 一级的已知答案测试（全用合成信号，不依赖任何真实曲目）。

定位：`tests/unit/test_mastering.py` 已覆盖 measure / limiter / gain_to_lufs /
silence gap / render_master 端到端 / 确定性共 7 项，但**不含**本次新增的
2–6 kHz 动态压制。本文件专补这一级，重点锁三件事：

1. `de_harsh` 的"动态"语义是真的 —— 未越阈的段落必须逐样本不动，
   否则它就只是一个换了名字的固定 high-shelf，加了等于没加；
2. CLI 不再自带第二套默认值（历史上 `--lufs` 写死 -13.0，而 `MasterSpec`
   是 -16.0，同一条链按不同入口跑出差 3 LU 的结果）。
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

ROOT = Path(__file__).resolve().parent.parent.parent  # tests/unit/ -> 仓根
sys.path.insert(0, str(ROOT))

from scoreir.mastering import (  # noqa: E402
    MasterSpec,
    de_harsh,
    measure,
    spectrum_bands,
    to_stereo,
)

SR = 48000


def tone(freq: float, dur: float = 1.0, amp: float = 0.3, sr: int = SR) -> np.ndarray:
    t = np.arange(int(sr * dur)) / sr
    x = amp * np.sin(2 * np.pi * freq * t)
    return np.stack([x, x], axis=1)


def mixed(bright_amp: float, dark_amp: float, dur: float = 2.0,
          sr: int = SR) -> np.ndarray:
    """低频 120Hz + 中频 800Hz + 亮部 4kHz 同框。

    中频必须落在 200–2000Hz 内：`harshness_db` 是 2k–6k 相对 200–2k 的**带能比**，
    参考带空了指标就是 None（第一版测试就栽在这里）。
    """
    t = np.arange(int(sr * dur)) / sr
    lo = dark_amp * np.sin(2 * np.pi * 120.0 * t)
    md = dark_amp * 0.6 * np.sin(2 * np.pi * 800.0 * t)
    hi = bright_amp * np.sin(2 * np.pi * 4000.0 * t)
    x = lo + md + hi
    return np.stack([x, x], axis=1)


def bright_burst(quiet_amp: float = 1e-3, loud_amp: float = 0.6,
                 n_sections: int = 4, dur_each: float = 1.0,
                 sr: int = SR) -> tuple:
    """交替「安静亮部 / 响亮部（带中低频垫底）」的分段信号。

    这是证明 de_harsh 真的是**动态**而非换名 high-shelf 的关键形状：
    安静段带内包络远低于阈值 → 必须逐样本不动；响亮段 → 必须被切。
    返回 (信号, 安静段区间列表, 响亮段区间列表)。
    """
    seg = int(sr * dur_each)
    parts, quiet_spans, loud_spans = [], [], []
    for i in range(n_sections):
        t = np.arange(seg) / sr
        if i % 2 == 0:
            amp = quiet_amp
            quiet_spans.append((i * seg, (i + 1) * seg))
        else:
            amp = loud_amp
            loud_spans.append((i * seg, (i + 1) * seg))
        x = (amp * np.sin(2 * np.pi * 4000.0 * t)
             + 0.25 * np.sin(2 * np.pi * 800.0 * t)
             + 0.15 * np.sin(2 * np.pi * 120.0 * t))
        parts.append(x)
    full = np.concatenate(parts)
    return np.stack([full, full], axis=1), quiet_spans, loud_spans


def band_energy(x: np.ndarray, f1: float, f2: float, sr: int = SR) -> float:
    mono = to_stereo(x).mean(axis=1)
    spec = np.abs(np.fft.rfft(mono * np.hanning(mono.size))) ** 2
    freqs = np.fft.rfftfreq(mono.size, 1.0 / sr)
    return float(spec[(freqs >= f1) & (freqs < f2)].sum())


class TestDeHarshIdentity(unittest.TestCase):
    """关闭态与未触发态必须"一个样本都不动"，这是本改动的核心主张。"""

    def test_max_cut_zero_is_exact_noop(self):
        x = mixed(0.5, 0.3)
        y = de_harsh(x, SR, max_cut_db=0.0)
        self.assertTrue(np.array_equal(y, to_stereo(x)),
                        "max_cut_db=0 应当原样返回，实际有样本差异")

    def test_thresh_none_is_exact_noop(self):
        x = mixed(0.5, 0.3)
        y = de_harsh(x, SR, thresh_dbfs=None, max_cut_db=8.0)
        self.assertTrue(np.array_equal(y, to_stereo(x)))

    def test_quiet_inband_untouched(self):
        # 带内 -60 dBFS，远低于默认阈值 -46 dBFS → 不该触发
        x = tone(4000.0, amp=1e-3)
        y = de_harsh(x, SR, max_cut_db=6.0)
        self.assertLess(float(np.max(np.abs(y - to_stereo(x)))), 1e-9)

    def test_short_input_passthrough(self):
        x = tone(4000.0, dur=0.02)
        y = de_harsh(x, SR, max_cut_db=6.0)
        self.assertEqual(y.shape, to_stereo(x).shape)
        self.assertTrue(np.array_equal(y, to_stereo(x)))


class TestDeHarshEffect(unittest.TestCase):
    def test_quiet_sections_untouched_loud_sections_cut(self):
        """动态语义的正面证据：未越阈的亮部不被切，越阈的亮部被切。

        若 de_harsh 只是换了名字的固定 shelf，安静段也会一起变 → 本测试必挂。
        断言要按物理量给：首段（前面没有响段）从起点就应逐样本不动；后续安静段
        在 release（默认 180 ms）沉降完之前仍带残余增益，那是压缩器的正确行为，
        所以只在沉降后要求不动。
        """
        x, quiet_spans, loud_spans = bright_burst()
        y = de_harsh(x, SR, max_cut_db=6.0, release_ms=180.0)
        xs = to_stereo(x)
        release = int(SR * 0.30)  # 180ms release + 平滑窗余量
        edge = int(SR * 0.025)     # 25ms：零相位滤波在响段起始前的 pre-ring 跨度

        first_q_a, first_q_b = quiet_spans[0]
        body = slice(first_q_a + 500, first_q_b - edge)
        d0 = float(np.max(np.abs(y[body] - xs[body])))
        self.assertLess(d0, 1e-9,
                        f"首个安静亮段落被改动（最大差 {d0:g}）→ 不是动态压制")

        # 回归锁：逐样本门控把「响段前 pre-ring 区里被切的样本数」从实测 1175 个
        # 压到 142 个（48000 样本的 1 秒段）。若门控被删掉，这个数会涨回去 → 断言失败。
        seg = np.abs(y[first_q_a:first_q_b] - xs[first_q_a:first_q_b]).max(axis=1)
        touched = int(np.count_nonzero(seg > 1e-9))
        self.assertLessEqual(touched, 400,
                             f"响段起始前误伤安静素材 {touched} 个样本"
                             "（无门控时实测 1175 个）")

        for a, b in quiet_spans[1:]:
            s = a + release
            if s >= b - edge:
                continue
            d = float(np.max(np.abs(y[s:b - edge] - xs[s:b - edge])))
            self.assertLess(d, 1e-9,
                            f"release 沉降后安静段仍在变（最大差 {d:g}）")

        for a, b in loud_spans:
            before = band_energy(x[a + 200:b - 200], 2000.0, 6000.0)
            after = band_energy(y[a + 200:b - 200], 2000.0, 6000.0)
            self.assertLess(after, before * 0.9,
                            f"响亮部未被压制：{before:.3g} → {after:.3g}")

    def test_loud_inband_is_reduced(self):
        x = mixed(0.6, 0.3)
        y = de_harsh(x, SR, max_cut_db=6.0)
        before = band_energy(x, 2000.0, 6000.0)
        after = band_energy(y, 2000.0, 6000.0)
        self.assertLess(after, before * 0.9,
                        f"亮部未被压制：{before:.3g} → {after:.3g}")

    def test_low_frequency_preserved(self):
        x = mixed(0.6, 0.3)
        y = de_harsh(x, SR, max_cut_db=6.0)
        b = band_energy(x, 60.0, 250.0)
        a = band_energy(y, 60.0, 250.0)
        self.assertGreater(a, b * 0.97, f"低频被连带削掉：{b:.3g} → {a:.3g}")

    def test_cut_is_capped(self):
        # 极端响的带内信号，割除量也不得超过 max_cut_db（用带能比折算验证上限）
        x = mixed(0.9, 0.05)
        y = de_harsh(x, SR, max_cut_db=6.0, thresh_dbfs=-120.0, ratio=4.0)
        b = band_energy(x, 2000.0, 6000.0)
        a = band_energy(y, 2000.0, 6000.0)
        drop_db = 10 * np.log10(max(a, 1e-30) / max(b, 1e-30))
        self.assertGreater(drop_db, -8.0,
                           f"割除超过上限（实测 {drop_db:.2f} dB > max_cut 6 dB + 容差）")

    def test_harshness_metric_moves_down(self):
        x = mixed(0.6, 0.3)
        y = de_harsh(x, SR, max_cut_db=6.0)
        hb = spectrum_bands(x, SR)["harshness_db"]
        ha = spectrum_bands(y, SR)["harshness_db"]
        self.assertIsNotNone(hb, "带能比指标不该为空（参考带须有能量）")
        self.assertIsNotNone(ha)
        self.assertLess(ha, hb, f"harshness_db 未下降：{hb} → {ha}")

    def test_deterministic(self):
        x = mixed(0.6, 0.3)
        a = de_harsh(x, SR, max_cut_db=6.0)
        b = de_harsh(x, SR, max_cut_db=6.0)
        self.assertTrue(np.array_equal(a, b))

    def test_band_must_fit_nyquist(self):
        x = mixed(0.6, 0.3)
        with self.assertRaises(ValueError):
            de_harsh(x, SR, band=(2000.0, 30000.0), max_cut_db=6.0)


class TestSpectrumBands(unittest.TestCase):
    def test_harshness_orders_bright_vs_dark(self):
        # 两者都要在 200–2000Hz 有能量，否则比值退化为 None
        bright = mixed(0.5, 0.2)
        dark = mixed(0.02, 0.4)
        hb = spectrum_bands(bright, SR)["harshness_db"]
        hd = spectrum_bands(dark, SR)["harshness_db"]
        self.assertIsNotNone(hb)
        self.assertIsNotNone(hd)
        self.assertGreater(hb, hd, f"亮度排序反了：bright={hb} dark={hd}")

    def test_measure_still_reports_three_bands(self):
        m = measure(mixed(0.4, 0.3), SR)
        for k in ("true_peak_dbtp", "lufs_integrated"):
            self.assertIn(k, m)
        self.assertIn("low_pct", m["spectrum"])


class TestSingleSourceOfDefaults(unittest.TestCase):
    """CLI 与 MasterSpec 必须是同一套默认值（历史上差 3 LU）。"""

    def test_master_spec_target(self):
        self.assertEqual(MasterSpec().target_lufs, -16.0)

    def test_de_harsh_off_by_default(self):
        # 默认关闭：不改变既有 31 首交付的可复现性
        self.assertEqual(MasterSpec().de_harsh_db, 0.0)

    def test_cli_help_advertises_spec_default(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "master.py"), "--help"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("-16.0", r.stdout, "CLI 帮助未体现 MasterSpec 的 LUFS 默认值")
        self.assertNotIn("-13", r.stdout, "CLI 仍在宣传 -13 LUFS 的旧默认")


class TestCliEndToEnd(unittest.TestCase):
    def test_cli_writes_metrics_and_hits_target(self):
        """端到端：默认走 MasterSpec 的 -16 LUFS，且 --de-harsh 真的降亮度。

        信号必须是**有动态**的：稳态纯音 LRA≈0，会被 `dynamic_preserved` 门禁
        正确判 FAIL（第一版测试用的就是稳态音，挂在该门上，属测试设计错误）。
        """
        x, _, _ = bright_burst(n_sections=8, dur_each=1.0)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "probe.wav"
            sf.write(src, x, SR, subtype="FLOAT")
            out = Path(td) / "out"
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "master.py"),
                                str(src), str(out), "--de-harsh", "5"],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=600)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            mj = out / "probe-master-metrics.json"
            self.assertTrue(mj.exists(), "未写出 metrics 文件")
            res = json.loads(mj.read_text(encoding="utf-8"))
            after = float(res["after"]["lufs_integrated"])
            self.assertLess(abs(after - (-16.0)), 1.0,
                            f"默认目标 LUFS 未命中：实测 {after}")
            self.assertIn("harshness_db", res["after"]["spectrum"])
            hb = res["before"]["spectrum"]["harshness_db"]
            ha = res["after"]["spectrum"]["harshness_db"]
            self.assertIsNotNone(hb)
            self.assertIsNotNone(ha)
            self.assertLess(ha, hb, "--de-harsh 5 已生效但整段 harshness_db 未下降")


if __name__ == "__main__":
    unittest.main(verbosity=2)

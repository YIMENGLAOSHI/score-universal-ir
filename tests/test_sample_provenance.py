"""来源指纹门禁的回归测试（tools/render_piano.py::_validate_sample_provenance）。

覆盖的正是"文件头看不出来源"这个缺口：把 44.1 kHz 样本直接标成 48 kHz，
容器采样率检查会通过，但时长守恒检查必须拒绝。

只用标准库 + numpy + soundfile，不下载任何真实音频。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import importlib.util

_SPEC = importlib.util.spec_from_file_location(
    "render_piano_for_test",
    Path(__file__).resolve().parent.parent / "tools" / "render_piano.py",
)
rp = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rp)

SRC_SR = 44100
DST_SR = 48000
DUR = 0.5


def _tone(midi: int, sr: int, dur: float) -> np.ndarray:
    t = np.arange(int(sr * dur)) / sr
    f = 440.0 * 2 ** ((midi - 69) / 12)
    x = 0.4 * np.sin(2 * np.pi * f * t)
    return np.stack([x, x], axis=1)


def _record(wav_dir: Path, midis: list[int], real_resample: bool) -> dict:
    anchors = {}
    for midi in midis:
        x = _tone(midi, SRC_SR, DUR)
        if real_resample:
            from scipy.signal import resample_poly

            g = np.gcd(SRC_SR, DST_SR)
            y = resample_poly(x, DST_SR // g, SRC_SR // g, axis=0)
        else:
            y = x  # 假重采样：样本不动，只换标签
        sf.write(str(wav_dir / f"{midi}.wav"), y, DST_SR, subtype="PCM_16")
        anchors[f"N{midi}"] = {
            "midi": midi,
            "mp3_sha256": "0" * 64,
            "mp3_bytes": 0,
            "source_url": f"about:blank#{midi}",
            "decoded_sr": SRC_SR,
            "delivered_sr": DST_SR,
            "resampled": True,
            "channels": 2,
            "duration_in_sec": len(x) / SRC_SR,
            "duration_out_sec": len(y) / DST_SR,
            "duration_ratio": (len(y) / DST_SR) / (len(x) / SRC_SR),
            "f0_measured_hz": 440.0 * 2 ** ((midi - 69) / 12),
            "f0_expected_hz": 440.0 * 2 ** ((midi - 69) / 12),
            "pitch_error_cents": 0.0,
        }
    return {
        "ledger": "test",
        "ledger_sha256": None,
        "native_capture_sr_of_these_files": SRC_SR,
        "anchors": anchors,
    }


class ProvenanceGateTest(unittest.TestCase):
    def _mk(self, tmp: Path, real: bool):
        wav_dir = tmp / "wav"
        wav_dir.mkdir(parents=True)
        prov = _record(wav_dir, [60, 69, 72], real_resample=real)
        (tmp / "provenance.json").write_text(json.dumps(prov), encoding="utf-8")
        return wav_dir

    def test_real_resample_passes(self):
        with tempfile.TemporaryDirectory() as t:
            wav_dir = self._mk(Path(t), real=True)
            rp._validate_sample_rate(wav_dir)
            rp._validate_sample_provenance(wav_dir)  # 不抛即通过

    def test_relabelled_samples_rejected(self):
        """只改文件头：容器 SR 合规，但时长少 8.1% —— 必须被指纹门禁抓住。"""
        with tempfile.TemporaryDirectory() as t:
            wav_dir = self._mk(Path(t), real=False)
            rp._validate_sample_rate(wav_dir)  # 旧门禁确实看不出来
            with self.assertRaises(SystemExit) as ctx:
                rp._validate_sample_provenance(wav_dir)
            self.assertIn("时长不守恒", str(ctx.exception))

    def test_missing_provenance_is_fatal_by_default(self):
        with tempfile.TemporaryDirectory() as t:
            wav_dir = Path(t) / "wav"
            wav_dir.mkdir()
            sf.write(str(wav_dir / "60.wav"), _tone(60, DST_SR, DUR), DST_SR, subtype="PCM_16")
            with self.assertRaises(SystemExit):
                rp._validate_sample_provenance(wav_dir)
            # opt-out 只留痕，不拦截
            rp._validate_sample_provenance(wav_dir, allow_unverified=True)

    def test_anchor_set_mismatch_rejected(self):
        """provenance 说有 3 个锚点，目录里少了 1 个 —— 不能当没看见。"""
        with tempfile.TemporaryDirectory() as t:
            wav_dir = self._mk(Path(t), real=True)
            (wav_dir / "72.wav").unlink()
            with self.assertRaises(SystemExit) as ctx:
                rp._validate_sample_provenance(wav_dir)
            self.assertIn("锚点集合", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

"""strip_peak_chunk 的已知答案测试（合成 WAV，不需要任何音色库）。

背景：libsndfile 给 WAV 写的 PEAK 块记录的是**量化前**的 float64 峰值。
实测同一输入渲染两次，`data` 块逐位相同，但文件 sha 不同——差异 1 个字节，
就在 PEAK 块里。本仓交付以 sha 声明可复现，所以该块必须剥离，且要有测试兜住。
"""
from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]  # tests/unit/ -> 仓根
sys.path.insert(0, str(ROOT / "tools"))

from render_piano import strip_peak_chunk  # noqa: E402


def _write_float_wav(path: Path) -> None:
    t = np.arange(4800) / 48000
    buf = np.stack([0.5 * np.sin(2 * np.pi * 440 * t)] * 2, axis=1)
    sf.write(path, buf.astype(np.float32), 48000, subtype="FLOAT")


def test_strip_removes_peak_and_keeps_audio(tmp_path):
    p = tmp_path / "a.wav"
    _write_float_wav(p)
    before = p.read_bytes()
    frames_before, sr_before = sf.read(p, always_2d=True)

    if b"PEAK" not in before[:512]:
        # 平台/libsndfile 版本不写 PEAK 时，函数必须安静地什么都不做
        assert strip_peak_chunk(p) is False
        assert p.read_bytes() == before
        return

    assert strip_peak_chunk(p) is True
    after = p.read_bytes()
    assert b"PEAK" not in after[:512], "PEAK 块仍在"
    assert len(after) < len(before)
    # RIFF 声明长度必须与实际一致，否则播放器按旧长度读到越界
    assert int.from_bytes(after[4:8], "little") == len(after) - 8
    frames_after, sr_after = sf.read(p, always_2d=True)
    assert sr_after == sr_before
    assert frames_after.shape == frames_before.shape
    assert np.array_equal(frames_after, frames_before), "剥块改动了音频数据"


def test_strip_is_idempotent(tmp_path):
    p = tmp_path / "b.wav"
    _write_float_wav(p)
    strip_peak_chunk(p)
    once = p.read_bytes()
    assert strip_peak_chunk(p) is False, "第二次调用不应再改动文件"
    assert p.read_bytes() == once


def test_non_wav_is_left_alone(tmp_path):
    p = tmp_path / "x.bin"
    p.write_bytes(b"not a riff file at all")
    assert strip_peak_chunk(p) is False
    assert p.read_bytes() == b"not a riff file at all"

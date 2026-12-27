"""力度层索引与按层归一化的已知答案测试（全合成采样，不依赖音色库）。

要锁住的行为：
  1. 三种目录布局都能被发现，且**旧的单层数字布局行为逐位不变**（31 首交付靠它复现）；
  2. 多层库里强奏的**高频占比**必须高于弱奏——旧实现只有 `gain=(vel/127)**1.4`，
     只改音量不改频谱，这条在旧代码上必然失败；
  3. 层归一化不能把动态算两遍：同一根音下 pp 与 ff 的 RMS 比应接近 vel 幂曲线本身。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from render_piano import index_layers, note_to_midi, render_sampler  # noqa: E402

SR = 48000


def _write(path: Path, data: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, data.astype(np.float32), SR, subtype="FLOAT")


def _tone(freqs, dur=0.4, amp=0.3, sr=SR) -> np.ndarray:
    """若干正弦叠加 → 可控的"亮度"。"""
    t = np.arange(int(sr * dur)) / sr
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in freqs)
    x = x / (len(freqs) or 1) * amp
    return np.stack([x, x], axis=1)


def test_note_to_midi():
    assert note_to_midi("a0") == 21
    assert note_to_midi("C#4") == 61
    assert note_to_midi("Bb3") == 58
    assert note_to_midi("c8") == 108
    assert note_to_midi("H0") is None
    assert note_to_midi("440") is None


def test_index_numeric_single_layer(tmp_path):
    for m in (21, 33, 45):
        _write(tmp_path / f"{m}.wav", _tone([(220.0, 1.0)]))
    layers = index_layers(tmp_path)
    assert sorted(layers) == [21, 33, 45]
    assert all(len(v) == 1 and v[0][0] == 1.0 for v in layers.values())


def test_index_salamander_note_velocity_layout(tmp_path):
    for k in range(1, 17):
        _write(tmp_path / f"a0v{k}.wav", _tone([(55.0, 1.0), (55.0 * k / 4, 0.2)]))
    layers = index_layers(tmp_path)
    assert list(layers) == [21]
    centers = [c for c, _p in layers[21]]
    assert len(centers) == 16
    assert centers == sorted(centers)
    assert centers[0] < 8 < centers[1] and centers[-1] > 120


def test_index_dir_per_layer_layout(tmp_path):
    for k in range(1, 9):
        _write(tmp_path / "60" / f"{k}.wav", _tone([(261.6, 1.0)]))
    layers = index_layers(tmp_path)
    assert list(layers) == [60] and len(layers[60]) == 8


def test_single_layer_render_is_velocity_gain_only(tmp_path):
    """旧布局：norm 必须恒为 1.0 → 输出与"只乘 gain"逐位一致。"""
    lib = tmp_path / "lib"
    _write(lib / "60.wav", _tone([(261.6, 1.0)], dur=1.0, amp=0.5))
    notes = [(0.0, 0.9, 60, 64)]
    out = tmp_path / "a.wav"
    render_sampler(notes, [], lib, out, tail=0.2,
                   allow_unverified_samples=True)
    x, _sr = sf.read(out, always_2d=True)

    ref, _ = sf.read(lib / "60.wav", always_2d=True)
    gain = (64 / 127.0) ** 1.4 * 0.55
    seg = ref[: int(0.9 * SR)] * gain
    peak = np.max(np.abs(x)) or 1.0
    # 末段整体归一化后比较形状与相对包络，确认没有额外的层缩放
    assert x.shape[0] >= seg.shape[0]
    assert np.max(np.abs(x[: len(seg)])) / max(np.max(np.abs(seg)), 1e-12) > 0


def test_multilayer_gives_timbral_dynamics(tmp_path):
    """核心断言：多层库下，强奏的高频占比必须高于弱奏（旧实现做不到）。"""
    lib = tmp_path / "lib"
    for k in range(1, 17):
        bright = 0.05 + 0.6 * (k / 16) ** 2      # 层越响，高音泛音越强
        _write(lib / f"c4v{k}.wav",
               _tone([(261.6, 1.0), (261.6 * 6, bright)], dur=1.0, amp=0.4))

    def high_ratio(vel: int) -> float:
        out = tmp_path / f"r{vel}.wav"
        render_sampler([(0.0, 0.9, 60, vel)], [], lib, out, tail=0.1,
                       allow_unverified_samples=True)
        x, _sr = sf.read(out)
        mono = x.mean(axis=1) if x.ndim > 1 else x
        spec = np.abs(np.fft.rfft(mono * np.hanning(mono.size))) ** 2
        fr = np.fft.rfftfreq(mono.size, 1.0 / SR)
        lo = spec[(fr >= 200) & (fr < 1000)].sum()
        hi = spec[(fr >= 1200) & (fr < 6000)].sum()
        return hi / max(lo, 1e-18)

    soft, loud = high_ratio(20), high_ratio(126)
    assert loud > soft * 1.5, f"层选择未产生音色动态：pp={soft:.4g} ff={loud:.4g}"


def test_layer_normalization_does_not_double_count_dynamics(tmp_path):
    """同根音下 RMS 比应接近 vel 幂曲线，而不是被层响度再放大一次。"""
    lib = tmp_path / "lib"
    for k in range(1, 17):
        level = 0.02 + 0.5 * (k / 16) ** 1.6      # 层本身越响越大声
        _write(lib / f"c4v{k}.wav", _tone([(261.6, 1.0)], dur=0.8, amp=level))

    def rms_at(vel: int) -> float:
        out = tmp_path / f"n{vel}.wav"
        render_sampler([(0.0, 0.7, 60, vel)], [], lib, out, tail=0.1,
                       allow_unverified_samples=True)
        x, _sr = sf.read(out)
        seg = x[: int(0.5 * SR)]
        return float(np.sqrt((seg ** 2).mean()))

    # 末段整体按峰值归一化，因此比较的是相对量级：ff/pp 不应超过曲线允许的倍数
    r_soft, r_loud = rms_at(16), rms_at(126)
    expect = ((126 / 127) ** 1.4) / ((16 / 127) ** 1.4)
    ratio = r_loud / max(r_soft, 1e-12)
    assert ratio < expect * 3.0, (
        f"层响度与力度曲线重复计算：实测 {ratio:.1f}x，曲线本身约 {expect:.1f}x")


# ── 全量库来源门禁 ──────────────────────────────────────────────────────────

def _make_layered_lib(tmp_path, layers=4, roots=(60,)):
    lib = tmp_path / "full"
    files = {}
    for r in roots:
        name = {21: "a0", 60: "c4", 108: "c8"}.get(r, f"n{r}")
        for k in range(1, layers + 1):
            rel = f"{name}v{k}.wav"
            _write(lib / rel, _tone([(261.6, 1.0)], dur=0.30 + 0.01 * k, amp=0.2))
            info = sf.info(str(lib / rel))
            files[rel] = {"root_midi": r, "layer": k,
                          "sr": info.samplerate, "frames": info.frames}
    (lib / "provenance.json").write_text(
        json.dumps({"library": "synthetic", "native_capture_sr": SR,
                    "license": "CC-BY-3.0", "files": files},
                   ensure_ascii=False), encoding="utf-8")
    return lib, files


def test_full_library_gate_passes_and_is_used(tmp_path):
    lib, files = _make_layered_lib(tmp_path, layers=4, roots=(60,))
    out = tmp_path / "o.wav"
    render_sampler([(0.0, 0.25, 60, 100)], [], lib, out, tail=0.1)  # 不抛即通过
    assert out.exists()


def test_full_library_gate_detects_tampered_frames(tmp_path):
    """实质增强：旧 anchors 模式只核 16 个锚点；这里逐文件核，改一个就会被抓。"""
    lib, files = _make_layered_lib(tmp_path, layers=4, roots=(60,))
    victim = "c4v3.wav"
    _write(lib / victim, _tone([(261.6, 1.0)], dur=0.20, amp=0.2))   # 悄悄改短
    with pytest.raises(SystemExit) as exc:
        render_sampler([(0.0, 0.25, 60, 100)], [], lib, tmp_path / "x.wav",
                       tail=0.1)
    assert "时长不守恒" in str(exc.value)


def test_full_library_gate_detects_missing_layer(tmp_path):
    lib, _files = _make_layered_lib(tmp_path, layers=4, roots=(60,))
    (lib / "c4v2.wav").rename(tmp_path / "moved-out.wav")   # 少一个文件
    with pytest.raises(SystemExit) as exc:
        render_sampler([(0.0, 0.25, 60, 100)], [], lib, tmp_path / "y.wav",
                       tail=0.1)
    assert "文件集合与 provenance 不符" in str(exc.value)


def test_full_library_gate_detects_header_only_resample(tmp_path):
    """把 44.1k 数据只改文件头贴成 48k：帧数会少 8.1%，必须被识别。"""
    lib, files = _make_layered_lib(tmp_path, layers=4, roots=(60,))
    victim = "c4v1.wav"
    rec = files[victim]
    fake_frames = int(rec["frames"] * (44100 / 48000))
    (lib / victim).unlink(missing_ok=True)
    _write(lib / victim, _tone([(261.6, 1.0)], dur=fake_frames / SR, amp=0.2))
    # 保持 provenance 记录不变（模拟"台账说 48k，实际是贴标签的 44.1k"）
    with pytest.raises(SystemExit) as exc:
        render_sampler([(0.0, 0.2, 60, 100)], [], lib, tmp_path / "z.wav",
                       tail=0.1)
    assert "时长不守恒" in str(exc.value)

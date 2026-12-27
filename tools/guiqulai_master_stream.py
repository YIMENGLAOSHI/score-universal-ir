# -*- coding: utf-8 -*-
"""《玉门》流式母带：与 scoreir.mastering 同一套参数（EQ tilt + 响度归一 + 真峰值限制），
但按块处理，避免 61 分钟立体声整段进内存。

流程：
  1. ffmpeg ebur128 实测原始混音综合响度 / 真峰值；
  2. 逐乐章分块：high-shelf + mid-cut 均衡（lfilter 带状态，块间无缝）→ 统一增益；
  3. 分块 4× 过采样估真峰值 → 全局线性压到 ceiling → tanh 软膝 + 夹紧；
  4. 写 24-bit WAV，拼接后测最终指标，导出 FLAC / MP3。

用法：
  python tools/guiqulai_master_stream.py --raw-dir /tmp/guiqulai/raw \
      --out-dir /tmp/guiqulai/mastered --target -16 --ceiling -1.0
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import lfilter

SR = 44100
CHUNK = 1 << 20  # 约 24 秒/块


def ebur128(path: str) -> dict:
    return _ebur128_cmd(["-i", path])


def ebur128_list(listfile: str) -> dict:
    return _ebur128_cmd(["-f", "concat", "-safe", "0", "-i", listfile])


def _ebur128_cmd(inp: list[str]) -> dict:
    cp = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats"] + inp +
        ["-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True)
    log = cp.stderr or ""
    i = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", log)
    lra = re.findall(r"LRA:\s*(-?[\d.]+)\s*LU", log)
    tp = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", log)
    return {"integrated_lufs": float(i[-1]) if i else None,
            "lra_lu": float(lra[-1]) if lra else None,
            "true_peak_dbfs": float(tp[-1]) if tp else None}


def eq_coeffs(sr: int, high_shelf_db: float, high_f: float, q: float,
              mid_cut_db: float, mid_f: float):
    """返回 [(b, a), ...] 与 scoreir.mastering.eq_tilt 完全一致的双二阶。"""
    out = []
    if high_shelf_db:
        A = 10 ** (high_shelf_db / 40.0)
        w0 = 2 * math.pi * high_f / sr
        alpha = math.sin(w0) / (2 * q)
        sq = math.sqrt(A) / q
        b0 = A * ((A + 1) + (A - 1) * math.cos(w0) + sq * math.sin(w0))
        b1 = -2 * A * ((A - 1) + (A + 1) * math.cos(w0))
        b2 = A * ((A + 1) + (A - 1) * math.cos(w0) - sq * math.sin(w0))
        a0 = (A + 1) - (A - 1) * math.cos(w0) + sq * math.sin(w0)
        a1 = 2 * ((A - 1) - (A + 1) * math.cos(w0))
        a2 = (A + 1) - (A - 1) * math.cos(w0) - sq * math.sin(w0)
        out.append((np.array([b0, b1, b2]) / a0, np.array([1.0, a1 / a0, a2 / a0])))
    if mid_cut_db:
        A = 10 ** (mid_cut_db / 40.0)
        w0 = 2 * math.pi * mid_f / sr
        alpha = math.sin(w0) / (2 * 1.0)
        b0, b2 = 1 + alpha * A, 1 - alpha * A
        b1 = -2 * math.cos(w0)
        a0, a2 = 1 + alpha / A, 1 - alpha / A
        a1 = -2 * math.cos(w0)
        out.append((np.array([b0 / a0, b1 / a0, b2 / a0]),
                    np.array([1.0, a1 / a0, a2 / a0])))
    return out


def _tp_chunk(x: np.ndarray, oversample: int = 4) -> float:
    """与 scoreir.mastering.true_peak_dbtp 同法的分块真峰值（线性）。"""
    n = x.shape[0]
    L = oversample * 8
    t = np.arange(-L, L + 1)
    h = np.sinc(t / oversample) * np.hamming(2 * L + 1)
    h *= oversample / h.sum()
    peak = 0.0
    for ch in range(2):
        up = np.zeros(n * oversample, dtype=np.float64)
        up[::oversample] = x[:, ch]
        y = np.convolve(up, h, mode="same")
        peak = max(peak, float(np.max(np.abs(y))))
    return peak


def process(raw_paths: list[Path], out_paths: list[Path], coeffs,
            gain_db: float, ceiling_db: float, tp_scale: float = 1.0,
            write: bool = True) -> float:
    """分块 EQ → 增益 → 限幅。返回实测（分块）真峰值线性值。"""
    ceil = 10 ** (ceiling_db / 20.0)
    g = 10 ** (gain_db / 20.0) * tp_scale
    peak = 0.0
    for src, dst in zip(raw_paths, out_paths):
        r = sf.SoundFile(str(src))
        w = sf.SoundFile(str(dst), "w", samplerate=SR, channels=2,
                         subtype="PCM_24") if write else None
        zi = [np.zeros((2, 2)) for _ in coeffs]
        while True:
            x = r.read(CHUNK, dtype="float64", always_2d=True)
            if len(x) == 0:
                break
            for i, (b, a) in enumerate(coeffs):
                x, zi[i] = lfilter(b, a, x, axis=0, zi=zi[i])
            x *= g
            pk = _tp_chunk(x)
            peak = max(peak, pk)
            # 软膝 + 夹紧（与 mastering.soft_limiter 同式）
            near = np.abs(x) > ceil * 0.9
            if near.any():
                sgn = np.sign(x[near])
                a_ = np.abs(x[near]) / ceil
                knee = np.tanh(a_ * math.asinh(1.0)) / math.tanh(1.0)
                x[near] = sgn * np.minimum(a_, knee) * ceil
            np.clip(x, -ceil, ceil, out=x)
            if w is not None:
                w.write(x.astype(np.float32))
        if w is not None:
            w.close()
        r.close()
    return peak


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", default="/tmp/guiqulai/raw")
    ap.add_argument("--out-dir", default="/tmp/guiqulai/mastered")
    ap.add_argument("--target", type=float, default=-16.0)
    ap.add_argument("--ceiling", type=float, default=-1.0)
    ap.add_argument("--high-shelf", type=float, default=2.5)
    ap.add_argument("--mid-cut", type=float, default=-1.5)
    a = ap.parse_args()
    raw = [Path(a.raw_dir) / f"guiqulai-mv{i}-raw.wav" for i in (1, 2, 3)]
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dst = [out / f"guiqulai-mv{i}-master.wav" for i in (1, 2, 3)]
    coeffs = eq_coeffs(SR, a.high_shelf, 6000.0, 0.7, a.mid_cut, 1200.0)

    # 原始混音指标（拼接后测）
    lst = out / "raw-concat.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in raw), encoding="utf-8")
    before = ebur128_list(str(lst))
    print("BEFORE", before)

    gain_db = a.target - before["integrated_lufs"]
    tp_scale = 1.0
    for it in range(4):
        peak = process(raw, dst, coeffs, gain_db, a.ceiling, tp_scale, write=True)
        # 拼接母带测响度
        lst2 = out / "master-concat.txt"
        lst2.write_text("".join(f"file '{p.resolve()}'\n" for p in dst), encoding="utf-8")
        after = ebur128_list(str(lst2))
        print(f"iter {it}: gain={gain_db:.2f} tp_scale={tp_scale:.3f} "
              f"peak_lin={peak:.3f} after={after}")
        if abs(after["integrated_lufs"] - a.target) <= 0.3 and \
                after["true_peak_dbfs"] <= a.ceiling + 0.05:
            break
        gain_db += a.target - after["integrated_lufs"]
        tp_scale = min(1.0, 10 ** ((a.ceiling - after["true_peak_dbfs"]) / 20.0))
    res = {"before": before, "after": after,
           "gain_db": round(gain_db, 2), "tp_scale": round(tp_scale, 4),
           "spec": {"target_lufs": a.target, "ceiling_dbtp": a.ceiling,
                    "high_shelf_db": a.high_shelf, "mid_cut_db": a.mid_cut},
           "concat_list": str(lst2)}
    (out / "master-metrics.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()

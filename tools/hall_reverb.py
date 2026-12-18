# -*- coding: utf-8 -*-
"""厅堂混响：给采样钢琴加一点空间，不改演奏本身。

做法是可复现的**卷积混响**：合成一条 2.2 s 的厅堂脉冲响应（早期反射 +
指数衰减的扩散尾，左右声道用不同噪声种子，尾巴随频率变暗），归一化能量后
与干声卷积，再按指定的湿/干比混合。全部参数写死在代码里，同一输入两次
运行逐字节一致。

用法：
    python tools/hall_reverb.py artifacts/liuguang/piano/liuguang-piano-48k24.wav \
        artifacts/liuguang/reverb/liuguang-wet.wav [--wet-db -18] [--rt60 1.6]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt


def make_ir(sr: int, rt60: float, seed: int) -> np.ndarray:
    """合成一条立体声厅堂 IR：早期反射 5 个 + 指数衰减噪声尾。"""
    n = int(rt60 * sr)
    t = np.arange(n) / sr
    tail = np.random.default_rng(seed).standard_normal((n, 2))
    # 指数衰减：RT60 定义为衰减 60 dB 的时间
    env = 10 ** (-3.0 * t / rt60)
    tail *= env[:, None]
    # 尾巴随频率变暗：一阶低通（截止 4 kHz）后再叠一点原噪声，避免太闷
    sos = butter(2, 4000.0 / (sr / 2), btype="low", output="sos")
    tail = 0.75 * sosfilt(sos, tail, axis=0) + 0.25 * tail
    # 直达声之前留 22 ms 预延迟
    pre = int(0.022 * sr)
    ir = np.zeros((pre + n, 2))
    ir[pre:] = tail
    # 早期反射：左右交错，逐渐变弱
    for i, (dt, gain) in enumerate(((0.011, 0.50), (0.017, 0.40), (0.023, 0.34),
                                    (0.031, 0.27), (0.043, 0.21))):
        k = pre + int(dt * sr)
        ir[k, i % 2] += gain
    return ir / np.sqrt((ir ** 2).sum(axis=0, keepdims=True))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--wet-db", type=float, default=-18.0, help="湿声相对干声的 RMS")
    ap.add_argument("--rt60", type=float, default=1.6)
    ap.add_argument("--seed", type=int, default=20261218)
    a = ap.parse_args()

    x, sr = sf.read(a.src, dtype="float64", always_2d=True)
    ir = make_ir(sr, a.rt60, a.seed)
    wet = np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)
    # 湿声高通 180 Hz：不让混响把低频糊掉
    sos = butter(2, 180.0 / (sr / 2), btype="high", output="sos")
    wet = sosfilt(sos, wet, axis=0)
    wet *= 10 ** (a.wet_db / 20) * np.sqrt((x ** 2).mean()) / max(1e-12, np.sqrt((wet ** 2).mean()))
    y = x + wet

    out = Path(a.dst)
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, y, sr, subtype="FLOAT")
    print(f"reverb: RT60 {a.rt60}s · 湿声 {a.wet_db} dB · {len(x)/sr:.1f}s → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

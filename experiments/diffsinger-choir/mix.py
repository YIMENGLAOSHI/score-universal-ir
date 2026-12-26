# -*- coding: utf-8 -*-
"""把四个 DiffSinger 声部混成合唱人声，并叠到《玉门》母带的第三乐章合唱段上。

- 人声分轨：soprano/alto/tenor/bass 四条 wav（44.1k 单声道）
- choir-mix.wav：四声部合唱人声（立体声，轻微声像展开）
- yumen-mv3-choir-mix.mp3：母带 + 人声。母带在第三乐章合唱段（547.34s 起）压低 7 dB，
  再叠加合唱人声，最后整体归一到 -16 LUFS。
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
MV3_OFFSET_S = 547.34  # 母带里第三乐章第 201 小节的起点（由静音间隙检测得到）


def load_mono(path: Path) -> np.ndarray:
    w, sr = sf.read(str(path), dtype="float32")
    if w.ndim > 1:
        w = w.mean(axis=1)
    if sr != SR:
        import librosa
        w = librosa.resample(w, orig_sr=sr, target_sr=SR)
    return w


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stems-dir", required=True)
    ap.add_argument("--master", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    stems = Path(args.stems_dir)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    parts = ["sop", "alt", "ten", "bs"]
    names = {"sop": "soprano", "alt": "alto", "ten": "tenor", "bs": "bass"}
    pans = {"sop": -0.35, "alt": 0.35, "ten": -0.2, "bs": 0.2}
    gains = {"sop": 1.0, "alt": 0.85, "ten": 0.9, "bs": 0.9}
    n = 0
    waves = {}
    for p in parts:
        w = load_mono(stems / f"{p}.wav")
        waves[p] = w
        n = max(n, len(w))
        sf.write(str(out / f"yumen-choir-{names[p]}.wav"), w, SR, subtype="PCM_16")
        print(p, f"{len(w)/SR:.2f}s", "peak", round(float(np.abs(w).max()), 3))

    # 合唱人声：等功率声像
    mix = np.zeros((n, 2), np.float32)
    for p in parts:
        w = waves[p] * gains[p]
        ang = (pans[p] + 1) * np.pi / 4
        mix[: len(w), 0] += w * np.cos(ang)
        mix[: len(w), 1] += w * np.sin(ang)
    peak = float(np.abs(mix).max())
    if peak > 0.98:
        mix *= 0.98 / peak
    sf.write(str(out / "yumen-choir-mix.wav"), mix, SR, subtype="PCM_16")
    print("choir mix", f"{n/SR:.2f}s peak {peak:.3f}")

    # 读母带
    tmp = out / "_master.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", args.master, "-ar", str(SR), "-ac", "2", str(tmp)], check=True)
    m, sr = sf.read(str(tmp), dtype="float32")
    assert sr == SR
    total = max(len(m), int(MV3_OFFSET_S * SR) + n)
    bed = np.zeros((total, 2), np.float32)
    bed[: len(m)] = m
    start = int(MV3_OFFSET_S * SR)
    end = min(start + n, total)
    bed[start:end] *= 0.45  # -7 dB duck
    # 人声叠上去（对齐到合唱段起点）
    v = np.zeros((total, 2), np.float32)
    v[start : start + n] = mix
    outmix = bed + v * 0.95
    peak = float(np.abs(outmix).max())
    if peak > 0.98:
        outmix *= 0.98 / peak
    sf.write(str(out / "_premix.wav"), outmix, SR, subtype="PCM_16")

    # 归一 -16 LUFS 并导出 mp3
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(out / "_premix.wav"),
        "-af", "loudnorm=I=-16:TP=-1.0:LRA=11",
        "-c:a", "libmp3lame", "-b:a", "320k", str(out / "yumen-mv3-choir-mix.mp3"),
    ], check=True)
    tmp.unlink(missing_ok=True)
    (out / "_premix.wav").unlink(missing_ok=True)
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

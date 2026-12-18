# -*- coding: utf-8 -*-
"""《苔痕》钢琴合成：谱面事件 → 加法合成音频（非真钢琴，见 README/报告）。

设计取舍
--------
本机没有 fluidsynth / timidity / 任何 SoundFont，所以不冒充采样钢琴：
这是**自研加法合成**，用 8 个谐波 + 轻微非谐性 + 频率相关的指数衰减，
模拟钢琴的“敲击后自然衰减”，不做踏板共鸣、不做琴槌噪声、不做混响。

读 `corpus/scores/piano/taihen.txt`，按 `# tempo:` 的 ♩=56 定位时间轴；
右手偏右、左手偏左各 0.18 的等功率声像；力度取 `dyn=` 阶梯 + 拍点重音。

输出 48 kHz / 32-bit float 立体声 WAV，交给 `tools/master.py` 做母带。
用法：
    python tools/taihen_synth.py [score.txt] [out.wav]
"""

from __future__ import annotations

import re
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scoreir import instruments as I  # noqa: E402

SR = 48000
LADDER = ("ppp", "pp", "p", "mp", "mf", "f", "ff", "fff")
VEL = (0.18, 0.28, 0.38, 0.50, 0.62, 0.76, 0.88, 1.0)


def hz_of(name: str) -> float | None:
    a = I.name_to_alter(name)
    if a is None:
        return None
    letter, alter, octave = a
    midi_f = 12 * (octave + 1) + I.LETTER_SEMITONE[letter] + alter
    return 440.0 * 2 ** ((midi_f - 69) / 12.0)


def piano_note(freq: float, dur_s: float, vel: float) -> np.ndarray:
    """一次击键：8 谐波、非谐性、频率相关衰减、4ms attack + 60ms release。"""
    n = int(dur_s * SR)
    if n < 128:
        return np.zeros(0)
    t = np.arange(n) / SR
    # 低音衰减慢、高音衰减快（钢琴的物理事实，量级取听感近似）
    tau = 3.2 * (261.63 / max(freq, 40.0)) ** 0.45
    env = np.exp(-t / tau)
    at = int(0.004 * SR)
    env[:at] *= np.linspace(0.0, 1.0, at)
    rl = min(int(0.06 * SR), n // 4)
    if rl:
        env[n - rl:] *= np.linspace(1.0, 0.0, rl)
    w = np.zeros(n)
    B = 0.0004                      # 非谐性系数：高次谐波略微偏高
    for k in range(1, 13):
        fk = freq * k * np.sqrt(1.0 + B * k * k)
        if fk >= SR / 2:
            break
        amp = 1.0 / k ** 1.45
        # 高次谐波衰减更快
        w += amp * np.sin(2 * np.pi * fk * t) * np.exp(-t * (k - 1) * 0.28)
    return w * env * vel * 0.22


def main(argv: list[str]) -> int:
    score = Path(argv[1]) if len(argv) > 1 else ROOT / "corpus/scores/piano/taihen.txt"
    out = Path(argv[2]) if len(argv) > 2 else ROOT / "artifacts/taihen/taihen-synth.wav"
    text = score.read_text(encoding="utf-8")

    bpm = 56.0
    m = re.search(r"♩\s*=\s*(\d+(?:\.\d+)?)", text)
    if m:
        bpm = float(m.group(1))
    qsec = 60.0 / bpm

    events = []          # (voice, bar, pos_q, dur_q, pitches, vel)
    voice, bar, pos, vel = "", 0, 0.0, 0.5
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("# voice:"):
            voice, bar, pos = s.split(":", 1)[1].strip(), 0, 0.0
            continue
        if s == "|":
            bar += 1
            pos = 0.0
            continue
        if s.startswith("#") or not s or not voice:
            continue
        dm = re.search(r"d=([\d/]+)", s)
        dur_q = float(Fraction(dm.group(1))) * 4 if dm else 1.0
        dy = re.search(r"dyn=(\w+)", s)
        if dy and dy.group(1) in LADDER:
            vel = VEL[LADDER.index(dy.group(1))]
        if s.startswith("R"):
            pos += dur_q
            continue
        head = s.split()[0]
        pitches = [p for p in head.split("+") if p]
        events.append((voice, bar, pos, dur_q, pitches, vel, s))
        pos += dur_q

    max_bar = max(e[1] for e in events)
    total_s = (max_bar + 1) * 4 * qsec + 4.0
    buf = np.zeros((int(total_s * SR), 2), dtype=np.float64)

    for voice, bar, pos, dur_q, pitches, vel, raw in events:
        start = (bar * 4 + pos) * qsec
        dur = dur_q * qsec * 1.15          # 留一点重叠，模拟手指连奏
        # 拍点重音：正拍 +8%，反拍 -4%
        accent = 1.08 if abs(pos - round(pos)) < 1e-9 else 0.96
        amp = vel * accent
        pan = 0.18 if voice == "rh" else -0.18
        gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        for p in pitches:
            f = hz_of(p)
            if not f:
                continue
            w = piano_note(f, dur, amp)
            if not len(w):
                continue
            i0 = int(round(start * SR))
            i1 = min(i0 + len(w), len(buf))
            if i0 >= len(buf):
                continue
            seg = w[: i1 - i0]
            buf[i0:i1, 0] += seg * gl
            buf[i0:i1, 1] += seg * gr

    peak = np.max(np.abs(buf)) or 1.0
    buf *= 0.72 / peak
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, buf.astype(np.float32), SR, subtype="FLOAT")
    print(f"events {len(events)} · {total_s:.2f}s · bpm {bpm} · peak 0.72 → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

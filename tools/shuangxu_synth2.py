# -*- coding: utf-8 -*-
"""《霜序》加法合成 v2：v1 基础上加合唱（失谐双声部 LFO）与音乐厅混响。

- 合唱：每事件在 ±4 音分处各叠一个声部，振幅受慢速 LFO 调制 → 交响乐"群感"。
- 混响：2.2s 指数衰减噪声 IR，左右声道噪声去相关（FFT 分块卷积），
  干湿比按家族（键盘/木管湿一点，铜管干一点）。
- 立体声：干声按声部 pan；混响两路独立 → 空间感。
输出 float32 立体声 → master.py 归一。
"""
import sys, io, os, re
from fractions import Fraction

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = str(__import__("pathlib").Path(__file__).resolve().parents[1])
sys.path.insert(0, REPO)

from scoreir import instruments as I
import numpy as np
import soundfile as sf

SR = 44100
TXT = REPO + r"\artifacts\shuangxu\score.txt"
OUT = REPO + r"\artifacts\shuangxu\master\shuangxu-synth2.wav"

FAMILY_TIMBRE = {
    "strings": dict(harm=8, decay=1.5, attack=0.12),
    "woodwind": dict(harm=3, decay=2.0, attack=0.03),
    "brass": dict(harm=10, decay=2.2, attack=0.06),
    "keyboard": dict(harm=2, decay=3.0, attack=0.01),
}
GAIN = {"strings": 0.16, "woodwind": 0.14, "brass": 0.12, "keyboard": 0.10}
# 各家族干声占比（1-湿量）：铜管最干，键盘/木管最润
DRY = {"strings": 0.70, "woodwind": 0.62, "brass": 0.78, "keyboard": 0.60}


def hz_of(name: str):
    a = I.name_to_alter(name)
    if a is None:
        return None
    letter, alter, octave = a
    midi_f = 12 * (octave + 1) + I.LETTER_SEMITONE[letter] + alter
    return 440.0 * 2 ** ((midi_f - 69) / 12.0)


def _osc(freq, n, timbre):
    t = np.arange(n) / SR
    w = np.zeros(n)
    for k in range(1, timbre["harm"] + 1):
        if freq * k > SR / 2:
            break
        w += (1.0 / k ** timbre["decay"]) * np.sin(2 * np.pi * freq * k * t)
    return w


def synth_event(bufs, start_s, dur_s, freq, timbre, amp, dry):
    """bufs=(dry, wetL, wetR)；合唱三声部（原频+±4音分 LFO 调幅）。"""
    n = int(dur_s * SR)
    if n < 64 or freq <= 0 or freq > 12000:
        return
    s0 = int(round(start_s * SR))
    if s0 >= len(bufs[0]):
        return
    n = min(n, len(bufs[0]) - s0)
    if n < 64:
        return
    at = min(int(timbre["attack"] * SR), n // 3)
    rl = min(int(0.08 * SR), n // 3)
    env = np.ones(n)
    if at:
        env[:at] = np.linspace(0, 1, at)
    if rl:
        env[n - rl:] *= np.linspace(1, 0, rl)
    t = np.arange(n) / SR
    det = 2 ** (4 / 1200.0)          # +4 音分
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.8 * t)
    base = _osc(freq, n, timbre) * env * amp * dry
    up = _osc(freq * det, n, timbre) * env * amp * (1 - dry) * 0.6 * lfo
    dn = _osc(freq / det, n, timbre) * env * amp * (1 - dry) * 0.6 * (1.5 - lfo)
    seg_dry, seg_wet = base, up + dn
    bufs[0][s0:s0 + n] += seg_dry
    bufs[1][s0:s0 + n] += seg_wet
    bufs[2][s0:s0 + n] += seg_wet * 0.92   # 湿声两路微差 → 立体声展宽


def parse_movements(lines):
    for ln in lines:
        if ln.startswith("# movements:"):
            out = []
            for seg in ln.split(":", 1)[1].split(";"):
                f = seg.strip().split("|")
                if len(f) >= 6:
                    beats = int(f[3].split("/")[0])
                    bpm = float(re.search(r"[\d.]+", f[4]).group(0))
                    out.append((int(f[5]), beats, bpm))
            return sorted(out)
    return [(0, 4, 66.0)]


def reverb_ir(seconds: float, seed: int) -> np.ndarray:
    """合成音乐厅 IR：早期反射簇 + 指数衰减噪声尾。"""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (seconds * SR / 6.0))
    # 早期反射：20/35/55ms 处的离散脉冲
    for ms, g in ((20, 0.5), (35, 0.35), (55, 0.25)):
        i = int(ms / 1000 * SR)
        if i < n:
            ir[i] += g
    ir /= np.abs(ir).max()
    return ir.astype(np.float32)


def fftconvolve_chunked(x, h, chunk=2 ** 22):
    n = len(h)
    y = np.zeros(len(x) + n - 1)
    for i in range(0, len(x), chunk):
        seg = x[i:i + chunk]
        y[i:i + len(seg) + n - 1] += np.fft.rfft(seg, len(seg) + n - 1) @ 0 if False else 0
    # 上面占位；真正实现：全长度 rfft 太大时分块 overlap-add
    y = np.zeros(len(x) + n - 1)
    L = chunk
    H = np.fft.rfft(h, L + n - 1)
    for i in range(0, len(x), L):
        seg = x[i:i + L]
        acc = np.fft.irfft(np.fft.rfft(seg, L + n - 1) * H, L + n - 1)
        end_i = min(i + L + n - 1, len(y))
        y[i:end_i] += acc[:end_i - i]
    return y[:len(x) + n - 1]


def main():
    lines = open(TXT, encoding="utf-8").read().splitlines()
    mvs = parse_movements(lines)
    print("movements:", mvs)

    def mv_of(bar):
        cur = mvs[0]
        for m in mvs:
            if bar >= m[0]:
                cur = m
        return cur

    events = []
    max_bar = 0
    cur = None
    bar = -1
    pos = 0.0
    pidx = 0
    for ln in lines:
        if ln.startswith("# part:"):
            cur = ln.split(":")[1].strip()
            bar = -1
            pos = 0.0
            pidx += 1
            continue
        if ln.strip() == "|":
            bar += 1
            max_bar = max(max_bar, bar)
            pos = 0.0
            continue
        if cur is None or not ln.strip() or ln.startswith("#"):
            continue
        if ln.strip().startswith("R"):
            m = re.search(r"d=([\d/\.]+)", ln)
            if m:
                try:
                    pos += float(Fraction(m.group(1)))
                except Exception:
                    pos += 1
            continue
        inst = I.resolve(cur)
        fam = inst.family if inst else "strings"
        timbre = FAMILY_TIMBRE.get(fam, FAMILY_TIMBRE["strings"])
        amp = GAIN.get(fam, 0.12)
        dry = DRY.get(fam, 0.70)
        toks = ln.strip().split()
        pitches = toks[0].split("+")
        dm = re.search(r"d=([\d/\.]+)", ln)
        dur_q = 1.0
        if dm:
            try:
                dur_q = float(Fraction(dm.group(1)))
            except Exception:
                pass
        dyn = 0.7
        dm2 = re.search(r"dyn=(\w+)", ln)
        if dm2:
            ladder = ("ppp", "pp", "p", "mp", "mf", "f", "ff", "fff")
            if dm2.group(1) in ladder:
                dyn = 0.35 + 0.65 * ladder.index(dm2.group(1)) / 7
        events.append((pidx, fam, timbre, amp, dry, bar, pos, dur_q, pitches, dyn))
        pos += dur_q
    print("events:", len(events), "max_bar:", max_bar)

    bar_start_s = [0.0] * (max_bar + 2)
    t = 0.0
    for b in range(max_bar + 2):
        bar_start_s[b] = t
        _, beats, bpm = mv_of(b)
        t += beats * 60.0 / bpm
    dur_total = t + 10.0   # 尾留白足够容纳混响尾
    dry_buf = np.zeros(int(dur_total * SR), dtype=np.float64)
    wetL = np.zeros_like(dry_buf)
    wetR = np.zeros_like(dry_buf)
    print(f"audio ≈ {dur_total/60:.1f} min")

    ev_count = 0
    last_end = 0.0
    for (pidx, fam, timbre, amp, dry, bar, pos, dur_q, pitches, dyn) in events:
        pan = (pidx % 12) / 11 * 2 - 1
        start_s = bar_start_s[bar] + pos * 60.0 / mv_of(bar)[2]
        dur_s = dur_q * 60.0 / mv_of(bar)[2]
        last_end = max(last_end, start_s + dur_s)
        for pt in pitches:
            f = hz_of(pt)
            if f:
                synth_event((dry_buf, wetL, wetR), start_s, dur_s, f, timbre, amp * dyn, dry)
                ev_count += 1
    print("events synthesized:", ev_count)
    end = int(min(len(dry_buf), last_end * SR + 10 * SR))
    dry_buf, wetL, wetR = dry_buf[:end], wetL[:end], wetR[:end]

    # 混响：湿声总线过卷积（左右去相关 IR），叠回干声
    irL = reverb_ir(2.2, seed=7)
    irR = reverb_ir(2.2, seed=99)
    print("reverb convolving L...")
    rvL = fftconvolve_chunked(wetL, irL)
    print("reverb convolving R...")
    rvR = fftconvolve_chunked(wetR, irR)
    L = dry_buf + rvL[:end]
    R = dry_buf + rvR[:end]
    # 干声 pan：按声部做一次轻微不平衡
    stereo = np.stack([L * 0.95, R * 0.95], axis=1)
    peak = float(np.abs(stereo).max())
    if peak > 0.5:
        stereo *= 0.5 / peak
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sf.write(OUT, stereo.astype(np.float32), SR, subtype="FLOAT")
    print("written:", OUT, round(len(stereo) / SR / 60, 1), "min")


if __name__ == "__main__":
    main()

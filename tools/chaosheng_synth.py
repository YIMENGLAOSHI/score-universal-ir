# -*- coding: utf-8 -*-
"""《潮生》自研加法合成：谱面事件 → 三乐章音频（分乐章渲染，控制内存）。

沿用 shuangxu_synth / wei_synth 的思路：按家族取谐波表，逐音符波表合成，
力度取 `dyn=` 阶梯（同一声部内粘滞），`artic=staccato` 缩短时值、
`artic=accent` 加重音；无音高打击乐用噪声/低频脉冲模拟。
每乐章单独渲染成 32-bit float 立体声 WAV，再拼接后交 tools/master.py 母带。

用法：
    python tools/chaosheng_synth.py --score artifacts/chaosheng/score.txt \
        --outdir artifacts/chaosheng/master --movement 1
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scoreir import instruments as I  # noqa: E402

SR = 44100
TAB = 2048
LADDER = ("ppp", "pp", "p", "mp", "mf", "f", "ff", "fff")
VEL = (0.20, 0.30, 0.42, 0.55, 0.68, 0.80, 0.92, 1.0)

# 家族音色：谐波数、谐波衰减指数、起音秒、释音秒、增益
FAMILY_TIMBRE = {
    "strings":  dict(harm=8, decay=1.35, attack=0.10, release=0.10, gain=0.115),
    "woodwind": dict(harm=4, decay=1.90, attack=0.035, release=0.06, gain=0.125),
    "brass":    dict(harm=9, decay=1.80, attack=0.055, release=0.08, gain=0.105),
    "keyboard": dict(harm=3, decay=2.60, attack=0.012, release=0.12, gain=0.115),
    "voice":    dict(harm=5, decay=1.60, attack=0.075, release=0.10, gain=0.115),
    "percussion": dict(harm=4, decay=1.50, attack=0.004, release=0.20, gain=0.105),
}

# 键盘家族里偏拨弦/敲击的乐器：指数衰减
PLUCKED = {"harp", "celesta", "electric-piano", "electric-guitar",
           "electric-bass", "toy-piano", "marimba", "xylophone",
           "glockenspiel", "vibraphone", "tubular-bells", "timpani"}
UNPITCHED = {"snare", "bass-drum", "cymbals", "triangle", "tam-tam"}


def hz_of(name: str) -> float | None:
    a = I.name_to_alter(name)
    if a is None:
        return None
    letter, alter, octave = a
    midi_f = 12 * (octave + 1) + I.LETTER_SEMITONE[letter] + alter
    return 440.0 * 2 ** ((midi_f - 69) / 12.0)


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
    raise SystemExit("找不到 # movements: 头")


def parse_score(lines):
    """返回 (parts, events)。events: dict(part, inst, fam, bar, pos, dur, pitches, vel, flags)"""
    parts = []
    events = []
    cur = None
    bar = -1
    pos = 0.0
    dyn = 0.68
    for ln in lines:
        if ln.startswith("# part:"):
            cur = ln.split(":", 1)[1].strip()
            parts.append({"id": cur, "inst": None})
            bar = -1
            pos = 0.0
            dyn = 0.68
            continue
        if ln.startswith("# instrument:") and parts:
            parts[-1]["inst"] = ln.split(":", 1)[1].strip()
            continue
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if s == "|":
            bar += 1
            pos = 0.0
            continue
        if cur is None:
            continue
        toks = s.split()
        dm = re.search(r"d=([\d/\.]+)", s)
        try:
            dur_q = float(Fraction(dm.group(1))) if dm else 1.0
        except Exception:
            dur_q = 1.0
        m2 = re.search(r"dyn=(\w+)", s)
        if m2 and m2.group(1) in LADDER:
            dyn = VEL[LADDER.index(m2.group(1))]
        if toks[0].startswith("R"):
            pos += dur_q
            continue
        events.append({
            "part": cur, "inst": parts[-1]["inst"], "bar": bar,
            "pos": pos, "dur": dur_q, "pitches": toks[0].split("+"),
            "vel": dyn, "stacc": "artic=staccato" in s,
            "accent": "artic=accent" in s,
        })
        pos += dur_q
    return parts, events


_TABLES: dict = {}


def _table(fam: str, freq: float, decay: float, harm: int) -> np.ndarray:
    key = (fam, round(freq, 2), decay, harm)
    t = _TABLES.get(key)
    if t is not None:
        return t
    k = 1
    w = np.zeros(TAB)
    ph = np.arange(TAB) / TAB * 2 * np.pi
    while k <= harm and freq * k < SR * 0.45:
        w += (1.0 / k ** decay) * np.sin(ph * k)
        k += 1
    pk = np.abs(w).max() or 1.0
    t = (w / pk).astype(np.float32)
    _TABLES[key] = t
    return t


def _env(n: int, attack: float, release: float, decay: float | None) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    at = min(int(attack * SR), n // 3)
    rl = min(int(release * SR), n // 3)
    if at:
        env[:at] = np.linspace(0, 1, at, dtype=np.float32)
    if rl:
        env[n - rl:] *= np.linspace(1, 0, rl, dtype=np.float32)
    if decay:
        t = np.arange(n, dtype=np.float32) / SR
        env *= np.exp(-t / decay).astype(np.float32)
    return env


def _add(buf: np.ndarray, s0: int, seg: np.ndarray, pan: float, gain: float):
    n = len(seg)
    if s0 >= len(buf):
        return
    n = min(n, len(buf) - s0)
    if n <= 0:
        return
    gl = gain * (0.5 - 0.5 * pan) ** 0.5 * 1.4142
    gr = gain * (0.5 + 0.5 * pan) ** 0.5 * 1.4142
    buf[s0:s0 + n, 0] += seg[:n] * gl
    buf[s0:s0 + n, 1] += seg[:n] * gr


def synth_pitched(buf, s0, dur_s, freq, fam, inst, vel, stacc, accent, pan):
    if freq <= 0 or freq > 9000:
        return
    tb = FAMILY_TIMBRE.get(fam, FAMILY_TIMBRE["strings"])
    n = int(dur_s * SR)
    if n < 64:
        return
    plucked = inst in PLUCKED
    if plucked:
        n = min(n, int(max(dur_s * 1.6, 0.6) * SR))
        tab = _table(fam, freq, tb["decay"], tb["harm"])
        ph = np.arange(n, dtype=np.float32) * np.float32(freq / SR)
        seg = tab[(ph % 1.0 * TAB).astype(np.int32)]
        tau = max(0.25, min(2.2, 1.8 * (220.0 / freq) ** 0.35))
        env = _env(n, tb["attack"], tb["release"], tau)
    else:
        tab = _table(fam, freq, tb["decay"], tb["harm"])
        ph = np.arange(n, dtype=np.float32) * np.float32(freq / SR)
        if fam in ("strings", "voice"):
            t = np.arange(n, dtype=np.float32) / SR
            ph = ph + np.float32(0.004) * np.sin(2 * np.pi * 5.2 * t)
        seg = tab[(ph % 1.0 * TAB).astype(np.int32)]
        env = _env(n, tb["attack"], tb["release"], None)
    amp = tb["gain"] * vel * (1.25 if accent else 1.0)
    _add(buf, s0, seg * env * amp, pan, 1.0)


def synth_perc(buf, s0, dur_s, inst, vel, pan, rng):
    if inst == "bass-drum":
        n = int(min(1.2, max(0.4, dur_s)) * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = 55.0 * np.exp(-t * 6.0) + 38.0
        seg = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
        seg += rng.standard_normal(n).astype(np.float32) * 0.15 * np.exp(-t / 0.03)
    elif inst == "snare":
        n = int(0.28 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        nz = rng.standard_normal(n).astype(np.float32)
        nz = np.diff(nz, prepend=0.0)
        seg = nz * np.exp(-t / 0.075) + 0.35 * np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05)
    elif inst == "cymbals":
        n = int(1.8 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        nz = rng.standard_normal(n).astype(np.float32)
        nz = np.diff(nz, prepend=0.0)
        seg = nz * np.exp(-t / 0.55)
    elif inst == "triangle":
        n = int(1.4 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        seg = (np.sin(2 * np.pi * 3100 * t) + 0.5 * np.sin(2 * np.pi * 4650 * t)) * np.exp(-t / 0.45)
    elif inst == "tam-tam":
        n = int(3.5 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        nz = rng.standard_normal(n).astype(np.float32)
        seg = nz * np.exp(-t / 1.1) * 0.8
    else:
        return
    seg = seg.astype(np.float32)
    pk = np.abs(seg).max() or 1.0
    seg = seg / pk
    amp = FAMILY_TIMBRE["percussion"]["gain"] * vel * 1.5
    _add(buf, s0, seg * amp, pan, 1.0)


def reverb(buf: np.ndarray, wet: float = 0.16) -> None:
    """轻量厅堂混响：每声道 4 条梳状延迟，原地混入。"""
    delays = (0.0297, 0.0371, 0.0411, 0.0437)
    fb = 0.78
    for ch in range(2):
        x = buf[:, ch].astype(np.float32)
        acc = np.zeros_like(x)
        for d in delays:
            D = int(d * SR)
            a = np.zeros(D + 1, dtype=np.float32)
            a[0] = 1.0
            a[D] = -fb
            acc += lfilter([1.0], a, x).astype(np.float32)
        acc *= 0.25
        buf[:, ch] += acc * wet


def render_movement(events, parts, mvs, mv_index, out_wav: Path, seed: int = 20261225):
    start_bar, beats, bpm = mvs[mv_index - 1]
    end_bar = mvs[mv_index][0] if mv_index < len(mvs) else 10 ** 9
    sec_per_beat = 60.0 / bpm
    bar_s = beats * sec_per_beat
    n_bars = end_bar - start_bar
    total_s = n_bars * bar_s + 4.0
    buf = np.zeros((int(total_s * SR), 2), dtype=np.float32)
    rng = np.random.default_rng(seed + mv_index)
    pan_of = {}
    n_parts = len(parts)
    for i, p in enumerate(parts):
        pan_of[p["id"]] = ((i % 16) / 15.0 * 2 - 1) * 0.75
    cnt = 0
    for ev in events:
        if not (start_bar <= ev["bar"] < end_bar):
            continue
        inst = ev["inst"] or ""
        fam = (I.resolve(inst).family if I.resolve(inst) else "strings")
        t0 = (ev["bar"] - start_bar) * bar_s + ev["pos"] * sec_per_beat
        dur_s = ev["dur"] * sec_per_beat
        if ev["stacc"]:
            dur_s = max(0.06, dur_s * 0.45)
        s0 = int(t0 * SR)
        pan = pan_of.get(ev["part"], 0.0)
        if inst in UNPITCHED:
            synth_perc(buf, s0, dur_s, inst, ev["vel"], pan, rng)
            cnt += 1
            continue
        for pt in ev["pitches"]:
            f = hz_of(pt)
            if f:
                synth_pitched(buf, s0, dur_s, f, fam, inst, ev["vel"],
                              ev["stacc"], ev["accent"], pan)
                cnt += 1
    reverb(buf)
    pk = float(np.abs(buf).max())
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), buf, SR, subtype="FLOAT")
    del buf
    return {"movement": mv_index, "bars": n_bars, "seconds": round(total_s, 1),
            "events": cnt, "peak": round(pk, 4), "wav": str(out_wav)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", default=str(ROOT / "artifacts/chaosheng/score.txt"))
    ap.add_argument("--outdir", default=str(ROOT / "artifacts/chaosheng/master"))
    ap.add_argument("--movement", type=int, default=0, help="0=全部")
    a = ap.parse_args()
    lines = Path(a.score).read_text(encoding="utf-8").splitlines()
    mvs = parse_movements(lines)
    parts, events = parse_score(lines)
    print(f"movements={mvs} parts={len(parts)} events={len(events)}")
    outdir = Path(a.outdir)
    raw = outdir / "raw"
    idxs = [a.movement] if a.movement else list(range(1, len(mvs) + 1))
    info = []
    for i in idxs:
        t0 = time.time()
        r = render_movement(events, parts, mvs, i,
                            raw / f"chaosheng-mv{i}-raw.wav")
        r["render_seconds"] = round(time.time() - t0, 1)
        print(json.dumps(r, ensure_ascii=False))
        info.append(r)
    if a.movement == 0:
        (outdir / "synth-render-log.json").write_text(
            json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

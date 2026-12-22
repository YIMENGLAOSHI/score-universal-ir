# -*- coding: utf-8 -*-
"""用**采样钢琴**重渲染《苔痕》：Salarander 采样直采，或 MuseScore 的 MS Basic。

两个后端
--------
* `sampler`（默认）：读取 Salamander Grand Piano 的逐音采样（A0…C8 共 16 个锚点，
  锚点之间按半音数变速重采样），按 MIDI 事件时间轴混音。采样为 CC-BY 3.0
  （Alexander Holm），tonejs 镜像；踏板由谱面换算成 CC64 后驱动延音。
* `musescore`：调 MuseScore CLI（自带 MS Basic SF3）导出，作为 A/B 参考。

共同点：先用 `corpus/scores/piano/taihen.txt` 的 `ped=` 生成带 CC64 的 MIDI
（只改 MIDI，不改谱面），再按同一份 MIDI 渲染 48 kHz 音频。

用法：
    # 采样版（需先备好 samples/*.wav，48 kHz 立体声）
    python tools/render_piano.py --backend sampler --samples /tmp/salamander/wav \
        --out artifacts/taihen/piano
    # MuseScore 参考版
    python tools/render_piano.py --backend musescore \
        --musescore /tmp/ms4/squashfs-root/AppRun --out artifacts/taihen/piano-ms
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
PPQ = 480
SR = 48000


# ---------------------------------------------------------------- 音源采样率门禁（硬性规则，不可静默降级）

SRC_MIN_SR = 48000
SRC_MIN_KHZ = 48

def _validate_sample_rate(samples_dir: Path) -> None:
    """渲染启动时读目录里采样的容器采样率，不达标直接退出。

    规则见 docs/rendering_sources.md：禁止把 GM SoundFont（32 kHz 合成）当作交付音源。

    ⚠️ 口径说明（2026-12-21）：本函数只能看到 `.wav` **文件头里的采样率**，
    看不到它是怎么来的——任何 44.1 kHz 源重采样存盘都会通过。所以它证明的是
    "交付规格 = 48 kHz"，**不是**"原生采集采样率 ≥ 48 kHz"。
    docs/rendering_sources.md 的强制规则原文要求的是后者，两者之间有已知缺口
    （详见该文件"口径更正"节）。真正的来源指纹校验应对照锚点 WAV 的 sha256 台账。
    """
    if not samples_dir.exists():
        raise SystemExit(f"FATAL: sample directory not found: {samples_dir}")
    wavs = sorted(samples_dir.glob("*.wav"))
    if not wavs:
        raise SystemExit(f"FATAL: no .wav files in {samples_dir}")
    sr_ok, sr_bad = [], []
    for w in wavs[:5]:   # 抽前 5 个检查
        info = sf.info(str(w))
        if info.samplerate >= SRC_MIN_SR:
            sr_ok.append(info.samplerate)
        else:
            sr_bad.append((w.name, info.samplerate))
    if sr_bad:
        msg = [
            f"FATAL: sample rate below {SRC_MIN_KHZ} kHz threshold.",
            "This violates docs/rendering_sources.md rule #1.",
            "Bad files (first 3):",
        ] + [f"  {n}: {s} Hz" for n, s in sr_bad[:3]] + [
            f"Allowed source: Salamander Grand Piano (delivered at {SRC_MIN_KHZ} kHz).",
            "Forbidden: GM SoundFont / FluidR3 / Arachno upsampled from 32 kHz.",
            f"Expected delivery ≥ {SRC_MIN_KHZ} kHz for ALL instruments and voices.",
            "Note: this check reads the WAV container rate only — it does NOT prove the",
            "      source was natively captured at >= 48 kHz.",
        ]
        raise SystemExit("\n".join(msg))
    print(f"[src-check] OK: {len(wavs)} anchors, container SR = {sr_ok[0]} Hz (≥ {SRC_MIN_KHZ} kHz). "
          "Delivery spec compliant; native capture rate NOT verified by this check.")


# ---------------------------------------------------------------- 踏板 → CC64

def pedal_ticks(score_path: Path) -> list[tuple[int, int]]:
    """把谱面踏板换算成 (tick, 0/127)；up 落在事件结束处。"""
    marks: list[tuple[int, int]] = []
    bar, pos = 0, 0.0
    for ln in score_path.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s == "|":
            bar, pos = bar + 1, 0.0
            continue
        if not s or s.startswith("#"):
            continue
        dm = re.search(r"d=([\d/]+)", s)
        dur = float(Fraction(dm.group(1))) * 4 if dm else 1.0
        pm = re.search(r"ped=(\w+)", s)
        if pm:
            tick = int(round((bar * 4 + pos) * PPQ))
            if pm.group(1) == "down":
                marks.append((tick, 127))
            elif pm.group(1) == "change":
                marks += [(tick, 0), (tick, 127)]
            elif pm.group(1) == "up":
                marks.append((int(round((bar * 4 + pos + dur) * PPQ)), 0))
        pos += dur
    return sorted(marks, key=lambda x: x[0])


def write_pedal_midi(src: Path, dst: Path, marks: list[tuple[int, int]]) -> int:
    """把 CC64 写进所有有音符的通道，返回通道数。"""
    mid = mido.MidiFile(str(src))
    channels = sorted({m.channel for t in mid.tracks for m in t
                       if m.type in ("note_on", "note_off")})
    for track in mid.tracks:
        if not any(m.type in ("note_on", "note_off") for m in track):
            continue
        events, t = [], 0
        for m in track:
            t += m.time
            events.append((t, m))
        for tick, val in marks:
            for ch in channels:
                events.append((tick, mido.Message(
                    "control_change", channel=ch, control=64, value=val, time=0)))
        events.sort(key=lambda x: x[0])
        track[:] = []
        prev = 0
        for tick, msg in events:
            msg.time = tick - prev
            track.append(msg)
            prev = tick
    dst.parent.mkdir(parents=True, exist_ok=True)
    mid.save(str(dst))
    return len(channels)


# ---------------------------------------------------------------- MIDI → 事件

def read_events(mid_path: Path) -> tuple[list[tuple[float, float, int, int]], list[tuple[float, int]]]:
    """返回 (notes, pedal)：notes=(start_s, end_s, midi, vel)，pedal=(t_s, 0/127)。"""
    mid = mido.MidiFile(str(mid_path))
    tempo, t = 500_000, 0.0            # µs/四分音符
    active: dict[tuple[int, int], tuple[float, int]] = {}
    notes: list[tuple[float, float, int, int]] = []
    pedal: list[tuple[float, int]] = []
    for msg in mido.merge_tracks(mid.tracks):
        # 时间必须**逐段累加**：tempo map 下用「绝对 tick × 当前 tempo」会算错总长。
        t += msg.time / mid.ticks_per_beat * tempo / 1e6
        if msg.type == "set_tempo":
            tempo = msg.tempo
        elif msg.type == "note_on" and msg.velocity > 0:
            # 同音同通道可能因踏板/滚奏而叠住，用列表保留每一次起音
            active.setdefault((msg.channel, msg.note), []).append((t, msg.velocity))
        elif msg.type in ("note_off",) or (msg.type == "note_on" and msg.velocity == 0):
            stack = active.get((msg.channel, msg.note))
            if stack:
                st, vel = stack.pop(0)
                notes.append((st, t, msg.note, vel))
        elif msg.type == "control_change" and msg.control == 64:
            pedal.append((t, msg.value))
    notes.sort()
    pedal.sort()
    return notes, pedal


# ---------------------------------------------------------------- 采样后端

def render_sampler(notes, pedal, samples: Path, out: Path, tail: float = 4.0,
                   pedal_depth: bool = False, detune_cents: float = 0.0,
                   peak: float = 0.72) -> None:
    _validate_sample_rate(samples)   # 硬性门禁：不达标直接退出
    cache: dict[int, np.ndarray] = {}
    anchors = sorted(int(p.stem) for p in samples.glob("*.wav"))
    if not anchors:
        raise SystemExit(f"没有采样：{samples}")

    end = max((e for _s, e, _p, _v in notes), default=0.0) + tail
    buf = np.zeros((int(end * SR), 2), dtype=np.float64)

    def sample_for(midi: int) -> tuple[int, np.ndarray]:
        root = min(anchors, key=lambda a: abs(a - midi))
        if root not in cache:
            x, sr = sf.read(samples / f"{root}.wav", dtype="float64")
            if sr != SR:
                raise SystemExit(f"采样率必须是 {SR}: {root} {sr}")
            if x.ndim == 1:
                x = np.stack([x, x], 1)
            cache[root] = x
        return root, cache[root]

    # 踏板区间：同一 tick 上的 0→127 是「换踏板」（不断音），只有真正抬起才收尾。
    # 旧实现把换踏板当成一次抬起，凡起音落在换踏板前 0–30 ms 的音都会被 0.30 s
    # 淡出，于是在每个小节线出现一道「缝」——这是播放卡顿的根因。
    intervals: list[tuple[float, float]] = []
    down: float | None = None
    i = 0
    while i < len(pedal):
        t, v = pedal[i]
        if v >= 64:
            if down is None:
                down = t
        else:
            repress = any(abs(pedal[j][0] - t) < 1e-6 and pedal[j][1] >= 64
                          for j in range(i + 1, min(i + 3, len(pedal))))
            if down is not None:
                intervals.append((down, t))
                down = None
            if repress:
                down = t
        i += 1
    if down is not None:
        intervals.append((down, end))

    SNAP = 0.060   # 演奏层的负微时差最多 −19 ms、滚奏 +11 ms，留足余量

    def pedal_span(t0: float) -> tuple[float, float] | None:
        """起音若落在换踏板前 SNAP 内，归入新区间（微时差不是换和声）。"""
        t = t0
        for d, _u in intervals:
            if 0.0 < d - t0 <= SNAP:
                t = d
                break
        for d, u in intervals:
            if d <= t < u:
                return (d, u)
        return None

    depth_events = sorted(pedal) if pedal_depth else []

    def depth_at(t: float) -> int:
        d = 0
        for et, v in depth_events:
            if et <= t + 1e-6:
                d = v
            else:
                break
        return d

    def lift_after(t: float) -> float | None:
        for et, v in depth_events:
            if et > t + 1e-6 and v < 25:
                return et
        return None

    for st, en, midi, vel in notes:
        root, x = sample_for(midi)
        ratio = 2 ** ((midi - root) / 12.0)
        if detune_cents:
            # 同音重复去谐：由音高与起音确定，落在 ±detune_cents 内，不用随机数
            cents = (((midi * 7 + int(st * 1000)) % 7) - 3) * (detune_cents / 3.0)
            ratio *= 2 ** (cents / 1200.0)
        span = pedal_span(st) if not pedal_depth else None
        # 止音时刻取「手指离键」与「踏板抬起」的较晚者：键还按着，抬踏板不该闷掉。
        if pedal_depth:
            d = depth_at(st)
            lift = lift_after(st)
            if d >= 95 and lift is not None and lift >= en:
                ring_end, fade = lift, 0.30
            elif 60 <= d < 95 and lift is not None and lift >= en:
                ring_end, fade = lift, 0.14          # 半踏板：留着，但不糊
            elif 25 <= d < 60:
                ring_end, fade = max(en, min(lift, en + 0.35) if lift else en + 0.35), 0.12
            else:
                ring_end, fade = en, 0.12
        elif span is not None and span[1] >= en:
            ring_end, fade = span[1], 0.30
        else:
            ring_end, fade = en, 0.12
        dur = min(ring_end - st + fade, (len(x) / SR) / ratio)
        n = int(dur * SR)
        if n <= 0:
            continue
        idx = np.arange(n) * ratio
        idx = idx[idx < len(x) - 1]
        if not len(idx):
            continue
        i0 = np.floor(idx).astype(np.int64)
        frac = (idx - i0)[:, None]
        mono = x[i0] * (1 - frac) + x[i0 + 1] * frac
        # 力度：0.28–1.0 的幂曲线；再乘 0.55 留混音余量
        gain = (vel / 127.0) ** 1.4 * 0.55
        seg = mono * gain
        # 释放：踏板抬起 0.30 s 衰减；手指离键 0.12 s 止音
        rel_start = ring_end - st
        r0 = max(0, int(rel_start * SR))
        rl = min(int(fade * SR), len(seg) - r0)
        if rl > 0:
            seg[r0:r0 + rl] *= np.linspace(1.0, 0.0, rl)[:, None]
        s0 = int(st * SR)
        s1 = min(s0 + len(seg), len(buf))
        if s0 >= len(buf):
            continue
        buf[s0:s1] += seg[: s1 - s0]

    cur = np.max(np.abs(buf)) or 1.0
    buf *= peak / cur
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, buf.astype(np.float32), SR, subtype="FLOAT")
    print(f"sampler: {len(notes)} notes · {end:.1f}s · anchors {len(anchors)} → {out}")


# ---------------------------------------------------------------- MuseScore 后端

def render_musescore(mscore: Path, midi: Path, out44: Path) -> None:
    env = dict(os.environ, HOME="/tmp/mshome", QT_QPA_PLATFORM="offscreen")
    env["LD_LIBRARY_PATH"] = "/tmp/gl/root/usr/lib/x86_64-linux-gnu:" + env.get("LD_LIBRARY_PATH", "")
    if out44.exists():
        out44.unlink()
    subprocess.run([str(mscore), "-o", str(out44), str(midi)], check=True, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def to_48k24(src: Path, dst: Path) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src),
                    "-ar", "48000", "-c:a", "pcm_s24le", str(dst)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=("sampler", "musescore"), default="sampler")
    ap.add_argument("--musescore", default="/tmp/ms4/squashfs-root/AppRun")
    ap.add_argument("--samples", default="/tmp/salamander/wav")
    ap.add_argument("--score", default=str(ROOT / "corpus/scores/piano/taihen.txt"))
    ap.add_argument("--midi", default=str(ROOT / "examples/rendered_scores/taihen/taihen.mid"))
    ap.add_argument("--out", default=str(ROOT / "artifacts/taihen/piano"))
    ap.add_argument("--stem", default="taihen-piano-48k24",
                    help="输出 WAV 的文件名（不含扩展名）")
    ap.add_argument("--pedal-from-midi", action="store_true",
                    help="MIDI 已含 tempo/velocity/CC64（如 taihen-perform.mid），不再按谱面重写踏板")
    ap.add_argument("--pedal-depth", action="store_true",
                    help="把 CC64 当连续深度（半踏板/浅踩），而不是 on/off")
    ap.add_argument("--detune-cents", type=float, default=0.0,
                    help="同音重复的去谐幅度（±cents，确定性，不用随机数）")
    ap.add_argument("--peak", type=float, default=0.72, help="归一化后的峰值（0–1）")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.pedal_from_midi:
        src = Path(a.midi)
        print(f"沿用 MIDI 内的 tempo/velocity/CC64：{src}")
    else:
        marks = pedal_ticks(Path(a.score))
        src = out / "taihen-pedal.mid"
        nch = write_pedal_midi(Path(a.midi), src, marks)
        print(f"CC64: {len(marks)} 个事件 → {nch} 个通道；{src}")

    if a.backend == "sampler":
        notes, pedal = read_events(src)
        render_sampler(notes, pedal, Path(a.samples), out / f"{a.stem}.wav",
                       pedal_depth=a.pedal_depth, detune_cents=a.detune_cents, peak=a.peak)
    else:
        wav44 = out / "taihen-piano-44k.wav"
        render_musescore(Path(a.musescore), src, wav44)
        to_48k24(wav44, out / f"{a.stem}.wav")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

def render_sampler(notes, pedal, samples: Path, out: Path, tail: float = 4.0) -> None:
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

    # 踏板区间：用于决定 note-off 后是否继续延音
    def pedal_span(t: float) -> tuple[float, float] | None:
        down = None
        for pt, v in pedal:
            if pt > t:
                break
            if v >= 64 and down is None:
                down = pt
            elif v < 64:
                down = None
        if down is None:
            return None
        up = next((pt for pt, v in pedal if pt > max(t, down) and v < 64), end)
        return (down, up)

    for st, en, midi, vel in notes:
        root, x = sample_for(midi)
        ratio = 2 ** ((midi - root) / 12.0)
        span = pedal_span(st)
        ring_end = max(en, span[1]) if span else en
        dur = min(ring_end - st + 0.35, (len(x) / SR) / ratio)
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
        # 释放：踏板抬起后 0.30 s 衰减；无踏板时按 0.12 s 止音
        rel_start = span[1] - st if span and span[1] < st + dur else en - st
        r0 = max(0, int(rel_start * SR))
        fade = 0.30 if span and span[1] < st + dur else 0.12
        rl = min(int(fade * SR), len(seg) - r0)
        if rl > 0:
            seg[r0:r0 + rl] *= np.linspace(1.0, 0.0, rl)[:, None]
        s0 = int(st * SR)
        s1 = min(s0 + len(seg), len(buf))
        if s0 >= len(buf):
            continue
        buf[s0:s1] += seg[: s1 - s0]

    peak = np.max(np.abs(buf)) or 1.0
    buf *= 0.72 / peak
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
        render_sampler(notes, pedal, Path(a.samples), out / f"{a.stem}.wav")
    else:
        wav44 = out / "taihen-piano-44k.wav"
        render_musescore(Path(a.musescore), src, wav44)
        to_48k24(wav44, out / f"{a.stem}.wav")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

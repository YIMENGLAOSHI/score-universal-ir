# -*- coding: utf-8 -*-
"""《潮生》采样音源（SoundFont）离线渲染：MIDI + tinysoundfont → 流式 WAV。

tinysoundfont 只有 16 个通道，所以按端口（每端口 ≤15 个旋律声部 + 鼓通道）
分别渲染成 stem WAV，再按块相加混成乐章 WAV，全程流式写盘，内存占用恒定。

用法：
    python tools/chaosheng_sf_render.py --sf <soundfont.sf2> \
        --midi-dir artifacts/chaosheng/master/midi --out artifacts/chaosheng/master/raw
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import tinysoundfont

SR = 44100
BLOCK = 4096


def render_one(mid: Path, sf_path: str, out_wav: Path, gain_db: float,
               channels: list[dict], seconds: float, tail_s: float = 5.0) -> dict:
    synth = tinysoundfont.Synth(gain=gain_db, samplerate=SR)
    sfid = synth.sfload(sf_path, gain=0.0, max_voices=256)
    for c in channels:
        synth.program_select(c["chan"], sfid, 0, c["program"],
                             is_drums=bool(c["drums"]))
    seq = tinysoundfont.Sequencer(synth)
    seq.midi_load(str(mid))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(str(out_wav), "w", samplerate=SR, channels=2,
                      subtype="FLOAT") as f:
        total = 0
        limit = int((seconds + tail_s) * SR)
        while total < limit:
            buf = synth.generate(BLOCK)
            arr = np.frombuffer(buf, dtype=np.float32).reshape(-1, 2).copy()
            f.write(arr)
            total += len(arr)
    return {"midi": mid.name, "seconds": round(total / SR, 1), "wav": str(out_wav)}


def mix_stems(stems: list[Path], out_wav: Path) -> dict:
    """按块相加多份 stem → 一份 WAV（float32）。"""
    readers = [sf.SoundFile(str(p)) for p in stems]
    n = max(len(r) for r in readers)
    peak = 0.0
    with sf.SoundFile(str(out_wav), "w", samplerate=SR, channels=2,
                      subtype="FLOAT") as f:
        pos = 0
        while pos < n:
            acc = np.zeros((BLOCK, 2), dtype=np.float32)
            for r in readers:
                if pos < len(r):
                    r.seek(pos)
                    chunk = r.read(BLOCK, dtype="float32")
                    acc[:len(chunk)] += chunk
            f.write(acc)
            peak = max(peak, float(np.abs(acc).max()))
            pos += BLOCK
    for r in readers:
        r.close()
    return {"wav": str(out_wav), "seconds": round(n / SR, 1),
            "peak": round(peak, 4)}


def mv_seconds(mid: Path) -> float:
    """从 MIDI 的 tempo/拍号/末事件 tick 推算时长（秒）。"""
    import struct as _st
    data = mid.read_bytes()
    ppq = _st.unpack(">H", data[12:14])[0]
    pos = 14
    tempo = 500000
    num, den = 4, 4
    ticks_per_bar = ppq * num
    max_tick = 0
    while pos < len(data):
        if data[pos:pos + 4] != b"MTrk":
            break
        ln = _st.unpack(">I", data[pos + 4:pos + 8])[0]
        p = pos + 8
        end = p + ln
        t = 0
        while p < end:
            v = 0
            while True:
                b = data[p]; p += 1
                v = (v << 7) | (b & 0x7F)
                if not b & 0x80:
                    break
            t += v
            st = data[p]
            if st == 0xFF:
                kind = data[p + 1]; p += 2
                l = 0
                while True:
                    b = data[p]; p += 1
                    l = (l << 7) | (b & 0x7F)
                    if not b & 0x80:
                        break
                payload = data[p:p + l]; p += l
                if kind == 0x51:
                    tempo = int.from_bytes(payload, "big")
                elif kind == 0x58:
                    num, den = payload[0], 2 ** payload[1]
                    ticks_per_bar = ppq * num
                elif kind == 0x2F:
                    break
            elif (st & 0xF0) in (0xC0, 0xD0):
                p += 2
            else:
                p += 3
            max_tick = max(max_tick, t)
        pos = end
    # 简化：按平均 tempo 与每小节 tick 推算
    bars = max_tick / ticks_per_bar
    return bars * num * (tempo / 1e6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sf", required=True)
    ap.add_argument("--midi-dir", default="artifacts/chaosheng/master/midi")
    ap.add_argument("--out", default="artifacts/chaosheng/master/raw")
    ap.add_argument("--gain", type=float, default=-3.0)
    ap.add_argument("--movement", type=int, default=0)
    ap.add_argument("--seconds", type=float, default=0.0,
                    help="该乐章时长（秒）；0 则按 MIDI 速度/拍号推算")
    a = ap.parse_args()
    md = Path(a.midi_dir)
    chans = json.loads((md / "channels.json").read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    mvs = [a.movement] if a.movement else [1, 2, 3]
    log = []
    for mv in mvs:
        stems = []
        for port in range(4):
            mid = md / f"chaosheng-mv{mv}-port{port}.mid"
            if not mid.exists():
                continue
            t0 = time.time()
            w = out / f"chaosheng-mv{mv}-port{port}.wav"
            secs = a.seconds or mv_seconds(mid)
            r = render_one(mid, a.sf, w, a.gain, chans.get(str(port), []), secs)
            r["render_seconds"] = round(time.time() - t0, 1)
            print(json.dumps(r, ensure_ascii=False))
            stems.append(w)
            log.append(r)
        m = mix_stems(stems, out / f"chaosheng-mv{mv}-raw.wav")
        print(json.dumps(m, ensure_ascii=False))
        log.append(m)
        for w in stems:
            w.unlink()
    (out / "render-log.json").write_text(
        json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

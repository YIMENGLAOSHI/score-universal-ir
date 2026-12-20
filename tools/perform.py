# -*- coding: utf-8 -*-
"""演奏层：把谱面 MIDI 变成"一次演奏"（tempo map + 分声部力度 + CC64 + 微时差）。

这是《苔痕》演奏层（`tools/taihen_perform.py`）的通用版：tempo map 从 JSON 读，
不再写死在代码里，因此可以给不同作品各配一张速度表。

三件事：
1. **tempo map** —— 句尾 ritardando、climax 前 accelerando、高潮放宽、整体 rubato。
   逐拍写成 `set_tempo`，不是全曲一个速度。
2. **velocity 分层** —— 旋律 +2 dB 量级、内声部略让、左手 −2 dB 量级，
   再乘小节重音、乐句强弱弧与 ±4% 确定性抖动。
3. **CC64** —— 谱面 `ped=down/change/up` 换算成延音踏板，抬起比记谱晚 25 ms。

微时差：左手按小节正弦提前 5–19 ms，旋律 +10 ms，和弦自下而上 11 ms 滚奏。
所有抖动由小节/拍的正弦与音高哈希算出，同一份输入跑两次逐字节一致。

v2 增强：支持 3 声部（rh/ml/lh）、JSON 里的 rubatoPeriodBeats、半踏板（ped=half 或 change 过渡）。
仍不做多力度采样切换、不改谱面。

用法：
    python tools/perform.py \
        --midi examples/rendered_scores/liuguang/liuguang.mid \
        --score corpus/scores/piano/liuguang.txt \
        --tempo-json corpus/performance/liuguang-tempo.json \
        --out examples/rendered_scores/liuguang/liuguang-perform.mid \
        --map-json artifacts/liuguang/tempo-map.json
"""

from __future__ import annotations

import argparse
import json
import math
import re
from fractions import Fraction
from pathlib import Path

import mido

PPQ = 480
BAR_TICKS = PPQ * 4         # 默认 4/4；3/4 等由 --beats-per-bar 覆盖
RUBATO_PERIOD = 16.0        # 16 拍 ≈ 4 小节一个呼吸


# ---------------------------------------------------------------- tempo map

def load_tempo(path: Path) -> tuple[list[tuple[int, float]], float, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    pts = [(int(b), float(v)) for b, v in data["controlPoints"]]
    rubato = float(data.get("rubatoPercent", 2.5)) / 100.0
    period = float(data.get("rubatoPeriodBeats", 16.0))
    return sorted(pts), rubato, period


def bpm_at(bar_pos: float, pts: list[tuple[int, float]]) -> float:
    """bar_pos 是 1 起的小节位置（可带小数）。控制点之间线性插值。"""
    if bar_pos <= pts[0][0]:
        return pts[0][1]
    if bar_pos >= pts[-1][0]:
        return pts[-1][1]
    for (b0, v0), (b1, v1) in zip(pts, pts[1:]):
        if b0 <= bar_pos <= b1:
            k = 0.0 if b1 == b0 else (bar_pos - b0) / (b1 - b0)
            return v0 + (v1 - v0) * k
    return pts[-1][1]


def beat_times(total_beats: int, pts: list[tuple[int, float]], rubato: float,
               beats_per_bar: int = 4, rubato_period: float = 16.0) -> list[float]:
    """逐拍积分出"第 n 拍在几秒"。第 0 拍 = 0.0。"""
    secs = [0.0]
    t = 0.0
    for beat in range(total_beats):
        bpm = bpm_at(1.0 + beat / beats_per_bar, pts)
        bpm *= 1.0 + rubato * math.sin(2 * math.pi * beat / rubato_period + 0.7)
        t += 60.0 / bpm
        secs.append(t)
    return secs


def tick_to_sec(tick: int, secs: list[float]) -> float:
    beat = min(tick // PPQ, len(secs) - 2)
    frac = (tick - beat * PPQ) / PPQ
    return secs[beat] + frac * (secs[beat + 1] - secs[beat])


# ---------------------------------------------------------------- 读谱面踏板

def pedal_beats(score_path: Path, beats_per_bar: float = 4.0) -> list[tuple[float, int]]:
    """把 `ped=` 换算成 (拍, CC64 值)。up 落在该事件结束处。

    支持的 ped 值：
      down   → 127（全下）
      half   → 72（半踏板，保留泛音、稍消延）
      change → 0 然后 127（快踩换和声）
      half_change → 0 → 72 → 127（换和声但保留泛音）
      up     → 0（抬起）
    """
    out: list[tuple[float, int]] = []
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
            beat = bar * beats_per_bar + pos
            kind = pm.group(1)
            if kind == "down":
                out.append((beat, 127))
            elif kind == "half":
                out.append((beat, 72))
            elif kind == "change":
                out += [(beat, 0), (beat + 0.04, 127)]   # 40 ms 换踏板
            elif kind == "half_change":
                out += [(beat, 0), (beat + 0.025, 72), (beat + 0.05, 127)]
            elif kind == "up":
                out.append((bar * beats_per_bar + pos + dur, 0))
        pos += dur
    return sorted(out, key=lambda x: x[0])


# ---------------------------------------------------------------- 读基础 MIDI

def read_notes(path: Path) -> list[tuple[int, int, int, int, int, int]]:
    """返回 (hand, channel, midi, start_tick, end_tick, velocity)，hand 0=右 1=左。"""
    mid = mido.MidiFile(str(path))
    notes: list[tuple[int, int, int, int, int, int]] = []
    for ti, track in enumerate(mid.tracks):
        tick = 0
        active: dict[tuple[int, int], tuple[int, int]] = {}
        for msg in track:
            tick += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                active[(msg.channel, msg.note)] = (tick, msg.velocity)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                key = (msg.channel, msg.note)
                if key in active:
                    st, vel = active.pop(key)
                    notes.append((ti, msg.channel, msg.note, st, tick, vel))
    notes.sort(key=lambda x: (x[3], x[5], x[4]))
    hands = sorted({n[0] for n in notes})
    return [(hands.index(n[0]), *n[1:]) for n in notes]


# ---------------------------------------------------------------- 演奏处理

def humanize(notes, secs: list[float], total_bars: int, beats_per_bar: float = 4):
    """把 tick 事件变成带微差的时间（秒）与分声部力度。"""
    bar_ticks = int(round(PPQ * beats_per_bar))
    groups: dict[tuple[int, int], list[int]] = {}
    for i, (ti, _ch, _p, st, _en, _v) in enumerate(notes):
        groups.setdefault((ti, st), []).append(i)

    phrases = max(1, total_bars // 8)
    # 左手跟随右手当小节的力度（谱面的 dyn 只写在旋律声部）
    bar_ref: dict[int, int] = {}
    for ti, _ch, _p, st, _en, vel in notes:
        if ti == 0:
            bar = st // bar_ticks + 1
            bar_ref[bar] = max(bar_ref.get(bar, 0), vel)

    out = []
    for key, idxs in groups.items():
        ti, st = key
        pitches = sorted(notes[i][2] for i in idxs)
        top = pitches[-1]
        bar = st // bar_ticks + 1
        beat_in_bar = (st % bar_ticks) // PPQ
        pos_in_phrase = ((bar - 1) % 8 + beat_in_bar / beats_per_bar) / 8.0
        arc = 0.88 + 0.20 * math.sin(math.pi * min(1.0, pos_in_phrase + (0.12 if ti else 0.0)))
        accent = ({0: 1.07, 2: 1.02} if beats_per_bar == 4 else {0: 1.07, 1: 1.0}
                  ).get(int(beat_in_bar), 0.95)
        if ti == 0:
            base_ms = 6.0
        elif ti == 1:
            base_ms = 2.0 + 3.0 * math.sin(bar * 0.9 + beat_in_bar * 0.6)
        else:
            base_ms = -12.0 + 7.0 * math.sin(2 * math.pi * bar / phrases + 1.1)
        for rank, i in enumerate(sorted(idxs, key=lambda i: notes[i][2])):
            _ti, _ch, pitch, _st, en, vel = notes[i]
            role = ("melody" if (ti == 0 and pitch == top)
                    else ("ml" if ti == 1
                          else ("inner" if ti == 0 else "lh")))
            gain = {"melody": 1.35, "ml": 1.08, "inner": 0.88, "lh": 0.79}[role]
            jitter = 1.0 + 0.04 * math.sin(_st * 0.013 + pitch * 0.7)
            head = 0.85
            base = bar_ref.get(bar, 80) if role == "lh" else vel
            v = int(max(1, min(126, round(base * head * gain * accent * arc * jitter))))
            off = base_ms + rank * 11.0
            if role == "melody":
                off += 4.0
            start_s = tick_to_sec(_st, secs) + off / 1000.0
            end_s = tick_to_sec(en, secs) + off / 1000.0
            out.append((start_s, end_s, pitch, v, ti, _ch))
    out.sort(key=lambda x: (x[0], x[3]))
    return out


def write_midi(events, pedal, secs, total_beats, pts, rubato, out: Path,
               beats_per_bar: float = 4, time_signature: tuple[int, int] = (4, 4),
               rubato_period: float = 16.0) -> None:
    mid = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    conductor = mido.MidiTrack()
    mid.tracks.append(conductor)
    conductor.append(mido.MetaMessage("time_signature", numerator=time_signature[0],
                                      denominator=time_signature[1], time=0))
    conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(pts[0][1]), time=0))
    conductor.append(mido.MetaMessage("track_name", name="tempo map", time=0))
    prev_tick = 0
    for beat in range(1, total_beats):
        bpm = bpm_at(1.0 + beat / beats_per_bar, pts)
        bpm *= 1.0 + rubato * math.sin(2 * math.pi * beat / rubato_period + 0.7)
        tick = beat * PPQ
        conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm),
                                          time=tick - prev_tick))
        prev_tick = tick
    conductor.append(mido.MetaMessage("end_of_track", time=1))

    def sec_to_tick(t: float) -> int:
        lo, hi = 0, len(secs) - 1
        while lo < hi - 1:
            mid_i = (lo + hi) // 2
            if secs[mid_i] <= t:
                lo = mid_i
            else:
                hi = mid_i
        span = secs[hi] - secs[lo] or 1.0
        return int(round((lo + (t - secs[lo]) / span) * PPQ))

    # 收集所有声部 index
    all_ti = sorted({e[4] for e in events})
    voice_names = {0: "rh (melody)", 1: "ml (middle)", 2: "lh (bass)"}
    for ti in all_ti:
        track = mido.MidiTrack()
        mid.tracks.append(track)
        ch = ti   # 每个声部独立 channel
        track.append(mido.Message("program_change", channel=ch, program=0, time=0))
        track.append(mido.MetaMessage("track_name",
                                      name=voice_names.get(ti, f"voice-{ti}"), time=0))
        msgs: list[tuple[int, int, mido.Message]] = []
        for start_s, end_s, pitch, vel, eti, _ech in events:
            if eti != ti:
                continue
            msgs.append((sec_to_tick(start_s), 1, mido.Message(
                "note_on", channel=ch, note=pitch, velocity=vel, time=0)))
            msgs.append((sec_to_tick(end_s), 0, mido.Message(
                "note_off", channel=ch, note=pitch, velocity=0, time=0)))
        for beat, val in pedal:
            msgs.append((sec_to_tick(tick_to_sec(int(round(beat * PPQ)), secs) + 0.025), 2,
                         mido.Message("control_change", channel=ch, control=64,
                                      value=val, time=0)))
        msgs.sort(key=lambda x: (x[0], x[1]))
        prev = 0
        for tick, _order, msg in msgs:
            msg.time = max(0, tick - prev)
            track.append(msg)
            prev = tick
        track.append(mido.MetaMessage("end_of_track", time=0))

    out.parent.mkdir(parents=True, exist_ok=True)
    mid.save(str(out))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--midi", required=True, help="谱面直出的 MIDI")
    ap.add_argument("--score", required=True, help="谱面文本（读 ped=）")
    ap.add_argument("--tempo-json", required=True, help="tempo map JSON")
    ap.add_argument("--out", required=True, help="输出的演奏 MIDI")
    ap.add_argument("--map-json", default="", help="可选：把 tempo map 摘要写到这里")
    ap.add_argument("--beats-per-bar", type=int, default=4,
                    help="每小节四分音符拍数（3/4 传 3；默认 4/4）")
    ap.add_argument("--time-signature", default="",
                    help='拍号，如 "6/8"；给出时覆盖 --beats-per-bar 的拍数与 MIDI 拍号头')
    a = ap.parse_args()

    score = Path(a.score)
    pts, rubato, rubato_period = load_tempo(Path(a.tempo_json))
    notes = read_notes(Path(a.midi))
    if not notes:
        raise SystemExit("基础 MIDI 里没有音符")
    total_bars = score.read_text(encoding="utf-8").split("# voice: lh")[-1].count("\n|")
    if a.time_signature:
        num, den = (int(x) for x in a.time_signature.split("/"))
        bpb = num * 4.0 / den          # 每小节的四分音符数：6/8 → 3
        sig = (num, den)
    else:
        bpb = float(a.beats_per_bar)
        sig = (a.beats_per_bar, 4)
    total_beats = int(round(total_bars * bpb))
    secs = beat_times(total_beats, pts, rubato, bpb, rubato_period)
    events = humanize(notes, secs, total_bars, bpb)
    pedal = pedal_beats(score, bpb)
    write_midi(events, pedal, secs, total_beats, pts, rubato, Path(a.out), bpb, sig, rubato_period)

    if a.map_json:
        mp = Path(a.map_json)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps({
            "bars": total_bars,
            "beatsPerBar": bpb,
            "timeSignature": f"{sig[0]}/{sig[1]}",
            "rubatoPeriodBeats": rubato_period,
            "durationSec": round(secs[-1], 2),
            "controlPoints": [{"bar": b, "bpm": v} for b, v in pts],
            "rubatoPercent": round(rubato * 100, 2),
            "noteCount": len(events),
            "cc64": len(pedal),
        }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{total_bars} 小节 · {secs[-1]:.1f}s · {len(events)} 音 · CC64 {len(pedal)} "
          f"· rubatoPeriod={rubato_period} → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

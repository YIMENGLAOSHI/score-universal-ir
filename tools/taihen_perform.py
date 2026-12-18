# -*- coding: utf-8 -*-
"""《苔痕》演奏层：把"谱面事实"变成"一次演奏"。

谱面写的是**音符与表情**，MIDI 里必须再有三样东西才像人弹的：

1. **tempo map** —— 句尾 ritardando、climax 前 accelerando、高潮放宽、
   整体 rubato（±2–4%）。逐拍写成 `set_tempo`，不是全曲一个 ♩=60。
2. **velocity 分层** —— 旋律 +2.5 dB、左手 −2.5 dB、内声部 −0.8 dB，
   再乘乐句内的强弱弧（句首稍收、句腹稍推、句尾放掉）。
3. **CC64** —— 谱面的 `ped=down/change/up` 换算成延音踏板，抬起比记谱晚 25 ms。

另外做两件"人类的事"：和弦自下而上 8–16 ms 滚奏、左手整体比旋律早 10–25 ms
（旋律因此听起来是"浮"在伴奏上的）。所有抖动都是确定性的（按小节/拍算正弦），
同一份谱面跑两次结果完全一致，便于复现与 A/B。

不做的事（写清楚，不假装）：不做力度分层采样切换、不做半踏板、不做异步分句
（右手自由、左手严格），也不改谱面 —— 这里只产出 MIDI。

用法：
    python tools/taihen_perform.py \
        --midi examples/rendered_scores/taihen/taihen.mid \
        --score corpus/scores/piano/taihen.txt \
        --out examples/rendered_scores/taihen/taihen-perform.mid \
        --map-json artifacts/taihen/tempo-map.json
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
BAR_TICKS = PPQ * 4

# ---------------------------------------------------------------- tempo map
#
# (小节, ♩=)，小节 1 起。相邻控制点之间按拍线性插值；rubato 的正弦再叠 ±2.5%。
# 设计：A 段 62 稳、句尾 56；A′ 66 流动；B 60 沉稳、43 小节推到 67 再收回；
# 发展段 62→72 加速、54 小节高潮处放宽到 65；退潮 66→61；再现 60；
# 尾声 53→44。整体平均落在 ♩≈64，80 小节约 5 分 15 秒。

TEMPO: list[tuple[int, float]] = [
    (1, 62),
    (5, 62),
    (7, 60),
    (8, 56),
    (9, 62),
    (13, 62),
    (15, 59),
    (16, 55),
    (17, 66),
    (21, 66),
    (23, 63),
    (24, 60),
    (25, 66),
    (28, 66),
    (29, 61),
    (30, 56),
    (31, 60),
    (34, 60),
    (38, 62),
    (39, 62),
    (42, 64),
    (43, 67),
    (45, 67),
    (46, 61),
    (47, 62),
    (50, 65),
    (53, 70),
    (54, 72),
    (55, 65),
    (56, 62),
    (57, 64),
    (59, 66),
    (61, 64),
    (62, 61),
    (64, 55),
    (65, 60),
    (68, 60),
    (71, 58),
    (73, 56),
    (74, 52),
    (75, 53),
    (77, 52),
    (79, 48),
    (81, 47),
    (82, 44),
]

RUBATO = 0.025          # ±2.5%，比"±2–4%"取中间
RUBATO_PERIOD = 16.0    # 16 拍 ≈ 4 小节一个呼吸


def tick_to_sec(tick: int, secs: list[float]) -> float:
    beat = min(tick // PPQ, len(secs) - 2)
    frac = (tick - beat * PPQ) / PPQ
    return secs[beat] + frac * (secs[beat + 1] - secs[beat])


def bpm_at(bar_pos: float) -> float:
    """bar_pos 是 1 起的小节位置（可带小数）。控制点之间线性插值。"""
    pts = TEMPO
    if bar_pos <= pts[0][0]:
        return pts[0][1]
    if bar_pos >= pts[-1][0]:
        return pts[-1][1]
    for (b0, v0), (b1, v1) in zip(pts, pts[1:]):
        if b0 <= bar_pos <= b1:
            k = (bar_pos - b0) / (b1 - b0)
            return v0 + (v1 - v0) * k
    return pts[-1][1]


def beat_times(total_beats: int) -> list[float]:
    """逐拍积分出"第 n 拍在几秒"。第 0 拍 = 0.0。"""
    secs = [0.0]
    t = 0.0
    for beat in range(total_beats):
        bar_pos = 1.0 + beat / 4.0
        bpm = bpm_at(bar_pos)
        bpm *= 1.0 + RUBATO * math.sin(2 * math.pi * beat / RUBATO_PERIOD + 0.7)
        t += 60.0 / bpm
        secs.append(t)
    return secs


# ---------------------------------------------------------------- 读谱面踏板

def pedal_beats(score_path: Path) -> list[tuple[float, int]]:
    """把 `ped=` 换算成 (拍, 0/127)。up 落在该事件结束处。"""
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
            beat = bar * 4 + pos
            if pm.group(1) == "down":
                out.append((beat, 127))
            elif pm.group(1) == "change":
                out += [(beat, 0), (beat, 127)]
            elif pm.group(1) == "up":
                out.append((bar * 4 + pos + dur, 0))
        pos += dur
    return sorted(out, key=lambda x: x[0])


# ---------------------------------------------------------------- 读基础 MIDI

def read_notes(path: Path) -> list[tuple[int, int, int, int, int]]:
    """返回 (track, channel, midi, start_tick, end_tick, velocity -> 见下)。

    实际返回 6 元组：track, channel, midi, start_tick, end_tick, velocity。
    """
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
    # 基础 MIDI 的第 0 轨是速度轨；有音符的轨按出现顺序映射成 0=右、1=左
    hands = sorted({n[0] for n in notes})
    return [(hands.index(n[0]), *n[1:]) for n in notes]


# ---------------------------------------------------------------- 演奏处理

def humanize(notes, secs: list[float], total_bars: int):
    """把 tick 事件变成带微差的时间（秒）与分声部力度。"""
    # 每个 (track, start_tick) 是一个和弦：自下而上滚奏
    groups: dict[tuple[int, int], list[int]] = {}
    for i, (ti, _ch, _p, st, _en, _v) in enumerate(notes):
        groups.setdefault((ti, st), []).append(i)

    phrases = max(1, total_bars // 8)
    # 左手的力度跟随右手当小节的力度（谱面的 dyn 只写在旋律声部），
    # 否则左手会在全曲钉死在 mf 上——这正是"左手太均匀"的来源。
    bar_ref: dict[int, int] = {}
    for ti, _ch, _p, st, _en, vel in notes:
        if ti == 0:
            bar_ref[st // BAR_TICKS + 1] = max(bar_ref.get(st // BAR_TICKS + 1, 0), vel)
    out = []
    for key, idxs in groups.items():
        ti, st = key
        pitches = sorted(notes[i][2] for i in idxs)
        top = pitches[-1]
        bar = st // BAR_TICKS + 1
        beat_in_bar = (st % BAR_TICKS) // PPQ
        # 乐句内的力度弧：句腹稍推、句尾放掉；左手滞后一拍，避免两手齐刷刷
        pos_in_phrase = ((bar - 1) % 8 + beat_in_bar / 4.0) / 8.0
        arc = 0.88 + 0.20 * math.sin(math.pi * min(1.0, pos_in_phrase + (0.12 if ti else 0.0)))
        # 小节重音：一拍最重，三拍次之，弱拍让开
        accent = {0: 1.07, 2: 1.02}.get(int(beat_in_bar), 0.95)
        # 左手比旋律早，右手内声部居中；旋律几乎不提前，略"浮"
        if ti == 0:
            base_ms = 6.0
        else:
            base_ms = -12.0 + 7.0 * math.sin(2 * math.pi * bar / phrases + 1.1)
        for rank, i in enumerate(sorted(idxs, key=lambda i: notes[i][2])):
            _ti, _ch, pitch, _st, en, vel = notes[i]
            role = "melody" if (ti == 0 and pitch == top) else ("inner" if ti == 0 else "lh")
            gain = {"melody": 1.22, "inner": 0.95, "lh": 0.79}[role]
            # 每个音再抖 ±4%（确定性），并留 0.85 的整体余量，免得 ff 撞到 127
            jitter = 1.0 + 0.04 * math.sin(_st * 0.013 + pitch * 0.7)
            head = 0.85
            base = bar_ref.get(bar, 80) if role == "lh" else vel
            v = int(max(1, min(126, round(base * head * gain * accent * arc * jitter))))
            off = base_ms + rank * 11.0                # 和弦滚奏：每音 11 ms
            if role == "melody":
                off += 4.0
            start_s = tick_to_sec(_st, secs) + off / 1000.0
            end_s = tick_to_sec(en, secs) + off / 1000.0
            out.append((start_s, end_s, pitch, v, ti, _ch))
    out.sort(key=lambda x: (x[0], x[3]))
    return out


def write_midi(events, pedal, secs, total_beats: int, out: Path) -> None:
    mid = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    conductor = mido.MidiTrack()
    mid.tracks.append(conductor)
    conductor.append(mido.MetaMessage("time_signature", numerator=4, denominator=4, time=0))
    conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(TEMPO[0][1]), time=0))
    conductor.append(mido.MetaMessage("track_name", name="tempo map", time=0))
    prev_tick = 0
    for beat in range(1, total_beats):
        bar_pos = 1.0 + beat / 4.0
        bpm = bpm_at(bar_pos)
        bpm *= 1.0 + RUBATO * math.sin(2 * math.pi * beat / RUBATO_PERIOD + 0.7)
        tick = beat * PPQ
        conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm),
                                          time=tick - prev_tick))
        prev_tick = tick
    conductor.append(mido.MetaMessage("end_of_track", time=1))

    # 秒 -> tick（用采样后的拍表反查，避免 tempo 事件与音符对不上）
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

    for ti in (0, 1):
        track = mido.MidiTrack()
        mid.tracks.append(track)
        ch = 0 if ti == 0 else 1
        track.append(mido.Message("program_change", channel=ch, program=0, time=0))
        track.append(mido.MetaMessage("track_name",
                                      name="rh (melody)" if ti == 0 else "lh", time=0))
        msgs: list[tuple[int, int, mido.Message]] = []
        for start_s, end_s, pitch, vel, eti, ech in events:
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
    ap.add_argument("--midi", default="examples/rendered_scores/taihen/taihen.mid")
    ap.add_argument("--score", default="corpus/scores/piano/taihen.txt")
    ap.add_argument("--out", default="examples/rendered_scores/taihen/taihen-perform.mid")
    ap.add_argument("--map-json", default="artifacts/taihen/tempo-map.json")
    a = ap.parse_args()

    score = Path(a.score)
    notes = read_notes(Path(a.midi))
    if not notes:
        raise SystemExit("基础 MIDI 里没有音符")
    total_bars = score.read_text(encoding="utf-8").split("# voice: lh")[-1].count("\n|")
    total_beats = total_bars * 4
    secs = beat_times(total_beats)
    events = humanize(notes, secs, total_bars)
    pedal = pedal_beats(score)
    write_midi(events, pedal, secs, total_beats, Path(a.out))

    mp = Path(a.map_json)
    mp.parent.mkdir(parents=True, exist_ok=True)
    mp.write_text(json.dumps({
        "bars": total_bars,
        "durationSec": round(secs[-1], 2),
        "controlPoints": [{"bar": b, "bpm": v} for b, v in TEMPO],
        "rubatoPercent": RUBATO * 100,
        "noteCount": len(events),
        "cc64": len(pedal),
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{total_bars} 小节 · {secs[-1]:.1f}s · {len(events)} 音 · CC64 {len(pedal)} → {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

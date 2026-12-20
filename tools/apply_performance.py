"""把已训练好的表现模型应用到 ScoreIR 编译出的 MIDI 上。

用法：
    python -m tools.apply_performance --model <path>.pkl \
        --midi corpus/performance/xiwei.mid \
        --out /tmp/xiwei-perf.mid

或直接用 scoreir.cli midi 先出 MIDI 再喂进来：
    python -m scoreir.cli midi -o xiwei.mid corpus/ir/piano__xiwei.json
    python -m tools.apply_performance --model models/xiwei-perf.pkl \
        --midi xiwei.mid --out xiwei-perf.mid

输出 MIDI 与输入同 tracks / CC64，只有 velocity 和 note_on 时间戳被改。
"""
from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path
from typing import Any

import mido
import numpy as np


FEATURE_NAMES = [
    'pitch_norm', 'beat_in_bar', 'gap_before', 'gap_after',
    'duration', 'chord_size', 'pedal_down', 'sustain_prev',
]


def load_model(path: str) -> dict[str, Any]:
    with open(path, 'rb') as f:
        return pickle.load(f)


def extract_midi_notes(mid: mido.MidiFile) -> list[dict[str, Any]]:
    """把 MIDI 所有 track 的 note 事件拉平，返回 [{'pitch','velocity','onset','channel','duration'}]。"""
    notes: list[dict[str, Any]] = []
    for ti, track in enumerate(mid.tracks):
        abs_ticks = 0
        tpb = mid.ticks_per_beat
        tempo_us = 500000  # 默认 120 bpm
        open_onsets: dict[tuple[int, int], int] = {}
        open_velocities: dict[tuple[int, int], int] = {}
        pedal_state = 0.0

        for msg in track:
            abs_ticks += msg.time
            if msg.type == 'set_tempo':
                tempo_us = msg.tempo
            if msg.type == 'control_change' and msg.control == 64:
                pedal_state = msg.value / 127.0
            if msg.type == 'note_on' and msg.velocity > 0:
                key = (msg.note, msg.channel)
                open_onsets[key] = abs_ticks
                open_velocities[key] = msg.velocity
            elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                key = (msg.note, msg.channel)
                if key in open_onsets:
                    onset_ticks = open_onsets.pop(key)
                    vel = open_velocities.pop(key)
                    notes.append({
                        'pitch': msg.note,
                        'velocity': vel,
                        'onset_ticks': onset_ticks,
                        'duration_ticks': abs_ticks - onset_ticks,
                        'channel': msg.channel,
                        'track': ti,
                        'pedal_at_onset': pedal_state,
                        'tempo_us': tempo_us,
                    })
    notes.sort(key=lambda n: n['onset_ticks'])
    return notes


def tick_to_sec(ticks: int, tpb: int, tempo_us: int, tick0: int) -> float:
    """把 ticks 转成 sec，用 delta 区间近似（简化版）。"""
    # 先粗估：每 tick = tempo_us / tpb 微秒
    return (ticks - tick0) * (tempo_us / tpb) / 1_000_000.0


def build_features_for_inference(notes: list[dict[str, Any]], tpb: int) -> np.ndarray:
    """为推理构造特征矩阵，与训练同序。"""
    if not notes:
        return np.zeros((0, len(FEATURE_NAMES)))

    # 用 tempo 把 ticks → sec
    tick0 = notes[0]['onset_ticks']
    for n in notes:
        n['onset_sec'] = tick_to_sec(n['onset_ticks'], tpb, n['tempo_us'], tick0)
        n['duration_sec'] = tick_to_sec(n['onset_ticks'] + n['duration_ticks'],
                                        tpb, n['tempo_us'], tick0) - tick_to_sec(
            n['onset_ticks'], tpb, n['tempo_us'], tick0)

    onsets = [n['onset_sec'] for n in notes]
    onsets_arr = np.array(onsets)
    # beat 估计：用 onset 间隔 median
    diffs = np.diff(onsets_arr)
    beat = float(np.median(diffs[diffs > 0.05])) if np.any(diffs > 0.05) else 0.5

    X_rows = []
    for i, n in enumerate(notes):
        pitch_norm = n['pitch'] / 127.0
        beat_in_bar = (n['onset_sec'] % beat) / beat if beat > 0 else 0.0
        gap_before = onsets[i] - onsets[i - 1] if i > 0 else 0.0
        gap_after = onsets[i + 1] - onsets[i] if i < len(notes) - 1 else 0.0
        dur = n['duration_sec']
        chord_size = 1
        for j in range(i - 1, max(0, i - 30), -1):
            if onsets[i] - onsets[j] < 0.03 and onsets[i] - onsets[j] >= 0:
                chord_size += 1
            else:
                break
        for j in range(i + 1, min(len(notes), i + 30)):
            if onsets[j] - onsets[i] < 0.03:
                chord_size += 1
            else:
                break
        pedal = n.get('pedal_at_onset', 0.0)
        sustain_prev = 1.0 if gap_before < 0.03 else 0.0

        X_rows.append([pitch_norm, beat_in_bar, gap_before, gap_after, dur,
                       chord_size / 8.0, pedal, sustain_prev])

    return np.array(X_rows, dtype=np.float64)


def predict_vec(model: dict[str, Any], X: np.ndarray) -> np.ndarray:
    X_n = (X - model['mean']) / (model['std'] + 1e-8)
    return X_n @ model['w'] + model['y_mean']


def apply_performance_to_midi(mid: mido.MidiFile, model: dict[str, Any]) -> mido.MidiFile:
    """把模型输出 apply 到 MIDI：新 velocity = baseline(mean vel) + predicted_residual，
    新 onset_ticks = 原 onset_ticks + predicted_onset_offset_in_sec 换算的 ticks。"""
    tpb = mid.ticks_per_beat
    notes = extract_midi_notes(mid)
    if not notes:
        return mid

    X = build_features_for_inference(notes, tpb)

    vel_resid = predict_vec(model['velocity'], X)
    onset_offset = predict_vec(model['onset'], X)   # sec, ±

    for i, n in enumerate(notes):
        # 训练时 residual = performer_vel - score_actual_vel
        # 推理时 baseline 就是原始 velocity，直接加 residual
        new_vel = int(np.clip(n['velocity'] + vel_resid[i], 10, 127))
        new_tick_offset = int(round(onset_offset[i] * 1_000_000 / (500_000 / tpb)))
        n['new_velocity'] = new_vel
        n['onset_ticks'] = n['onset_ticks'] + new_tick_offset

    # 重建 MIDI（保留原始 track 结构 + CC + tempo，只改 note events）
    out = mido.MidiFile(ticks_per_beat=tpb)
    new_track = mido.MidiTrack()
    new_track.append(mido.MetaMessage('set_tempo', tempo=500000))
    new_track.append(mido.Message('program_change', program=0))

    # 把 notes 按新 onset 排序，生成 note_on/note_off
    notes_sorted = sorted(enumerate(notes), key=lambda x: x[1]['onset_ticks'])

    # 为了简化：重建 flat tracks（不保留分 track 信息，够用）
    # track[0] 保留 meta + conductor
    out.tracks.append(new_track)

    # 每个原 track 的 notes 分别输出（按 channel）
    channel_notes: dict[int, list[tuple[int, dict]]] = {}
    for i, n in enumerate(notes):
        channel_notes.setdefault(n['channel'], []).append((n['onset_ticks'], i, n))

    for ch, evs in channel_notes.items():
        evs.sort(key=lambda x: x[0])
        trk = mido.MidiTrack()
        abs_ticks = 0
        tick0_perf = notes[0]['onset_ticks']
        trk.append(mido.Message('program_change', channel=ch, program=0))
        trk.append(mido.Message('control_change', channel=ch, control=64, value=0))
        trk.append(mido.Message('control_change', channel=ch, control=64, value=64))   # 默认半踩

        open_offsets: dict[int, int] = {}   # pitch → note_off 绝对 ticks
        all_events: list[tuple[int, str, int, int]] = []   # (abs_ticks, type, pitch, vel)

        for onset_tk, i, n in evs:
            # note_on
            all_events.append((onset_tk, 'on', n['pitch'], n['new_velocity']))
            # note_off = onset + duration_ticks（保持原 duration 不变，只改 onset）
            all_events.append((onset_tk + n['duration_ticks'], 'off', n['pitch'], 0))

        all_events.sort(key=lambda e: (e[0], 0 if e[1] == 'on' else 1))

        last_tick = 0
        for abs_tk, typ, pitch, vel in all_events:
            delta = abs_tk - last_tick
            if delta < 0:
                delta = 0
            last_tick = abs_tk
            if typ == 'on':
                trk.append(mido.Message('note_on', channel=ch, note=pitch,
                                        velocity=vel, time=delta))
            else:
                trk.append(mido.Message('note_off', channel=ch, note=pitch,
                                        velocity=0, time=delta))
        out.tracks.append(trk)

    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True, help='.pkl 模型文件')
    ap.add_argument('--midi', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    model = load_model(args.model)
    mid = mido.MidiFile(args.midi)
    out = apply_performance_to_midi(mid, model)
    out.save(args.out)

    # 打印 vs 原始的 velocity 分布偏移
    notes_in = extract_midi_notes(mid)
    notes_out = extract_midi_notes(out)
    if notes_in and notes_out:
        vel_in = np.array([n['velocity'] for n in notes_in])
        vel_out = np.array([n['velocity'] for n in notes_out])
        print(f"in  vel: mean={vel_in.mean():.1f} std={vel_in.std():.1f} range=[{vel_in.min()},{vel_in.max()}]")
        print(f"out vel: mean={vel_out.mean():.1f} std={vel_out.std():.1f} range=[{vel_out.min()},{vel_out.max()}]")
    return 0


if __name__ == '__main__':
    sys.exit(main())

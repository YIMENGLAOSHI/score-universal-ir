"""把已训练好的表现模型应用到 ScoreIR 编译出的 MIDI 上。

修复 (vs v1)：
  ✅ vel residual = model 输出 residual，baseline 取每个音原始 velocity（不是全局 mean）
  ✅ onset 换算用 MIDI 自带的累积 tempo map，不用 500000 硬编码
  ✅ 重建时把原 MIDI 的所有 set_tempo / CC64 / meta events 原样复制
  ✅ 支持 baseline MIDI 或 perform.py 输出的带 tempo 图的 MIDI

用法：
    # 1) 先出 perform.py 带 tempo map 的 MIDI（强烈推荐）
    python -m scoreir.cli midi -o baseline.mid corpus/ir/piano__xiwei.json
    python tools/perform.py --midi baseline.mid --score xiwei.txt \
        --tempo-json xiwei-tempo.json --out perform.mid

    # 2) 应用模型（用 perform.mid，tempo 图会被保留）
    python tools/apply_performance.py --model models/xiwei-perf-v1.pkl \
        --midi perform.mid --out perf.mid

    # 3) 渲染 → FLAC
    python tools/render_piano.py --backend sampler --midi perf.mid \
        --score xiwei.txt --samples /tmp/salamander/wav \
        --out artifacts/xiwei --stem xiwei-perf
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
    'pitch_norm', 'beat_in_bar', 'duration', 'gap_before', 'gap_after',
    'chord_size', 'pedal_down', 'sustain_prev',
]

# onset head 可用性门槛（秒）—— 小于此值才算"毫秒级微表情"。
# 这是**默认行为，无 CLI 参数可覆盖**：apply_performance_to_midi() 内部按模型自身
# mae_val 自动判定，不在 main() argparse 暴露开关。任何需要启用 onset head 的训练
# 都必须先对 ASAP score/perf 做 DTW 对齐（tools/train_performance.py 的遗留问题）。
ONSET_USABLE_MAX_S = 0.20


def load_model(path: str) -> dict[str, Any]:
    with open(path, 'rb') as f:
        return pickle.load(f)


# ---------------------------------------------------------------- tempo map

def build_tempo_map(mid: mido.MidiFile) -> list[tuple[int, int]]:
    """从 MIDI conductor track（track[0]）提取 [(abs_ticks, tempo_us), ...]。"""
    tpb = mid.ticks_per_beat
    tempo_events: list[tuple[int, int]] = [(0, 500000)]  # 默认 120 bpm
    track = mid.tracks[0] if len(mid.tracks) > 0 else None
    if track is None:
        return tempo_events
    abs_tk = 0
    for msg in track:
        abs_tk += msg.time
        if msg.type == 'set_tempo':
            tempo_events.append((abs_tk, msg.tempo))
    return tempo_events


def ticks_to_sec(ticks: int, tpb: int, tempo_map: list[tuple[int, int]]) -> float:
    """用累积 tempo map 把 ticks 精确转成秒（处理中间有多个 tempo 变化）。"""
    total = 0.0
    for i in range(len(tempo_map) - 1):
        (tk0, t_us0), (tk1, _) = tempo_map[i], tempo_map[i + 1]
        if ticks <= tk1:
            tk1 = ticks
            dticks = tk1 - tk0
            sec = dticks * (t_us0 / tpb) / 1_000_000.0
            total += sec
            return total
        else:
            dticks = tk1 - tk0
            total += dticks * (t_us0 / tpb) / 1_000_000.0
    # tick 超出所有 tempo 段：用最后一个 tempo
    tk_last, t_last = tempo_map[-1]
    total += (ticks - tk_last) * (t_last / tpb) / 1_000_000.0
    return total


def sec_to_ticks(sec_offset: float, tpb: int, tempo_us: int) -> int:
    """秒级 onset 偏移 → tick 偏移（局部 tempo 近似，用于短距离微调）。"""
    return int(round(sec_offset * 1_000_000 / (tempo_us / tpb)))


def tempo_at_tick(ticks: int, tempo_map: list[tuple[int, int]]) -> int:
    """返回该 tick 处生效的 tempo（微秒/拍）。

    修复点：channel track 里没有 set_tempo，若用“本轨最后一次 set_tempo”会恒为
    500000（120 bpm），导致 sec→tick 换算速率错 1.5~1.8 倍，微小偏移被放大成秒级位移。
    这里统一从全局 conductor tempo map 查询。
    """
    cur = tempo_map[0][1]
    for tk, tempo in tempo_map:
        if tk <= ticks:
            cur = tempo
        else:
            break
    return cur


# ---------------------------------------------------------------- notes 提取

def extract_midi_notes(mid: mido.MidiFile, tempo_map: list[tuple[int, int]] | None = None) -> list[dict[str, Any]]:
    """拉平所有 track 的 note 事件，每个 note 带累积 tempo 下的 onset_sec。"""
    if tempo_map is None:
        tempo_map = build_tempo_map(mid)
    tpb = mid.ticks_per_beat
    notes: list[dict[str, Any]] = []

    # 从非 conductor track 收集（跳过 track[0] 那些只是 meta 的）
    # open_onsets / open_vels 用 list 做 stack —— 支持同 (pitch, channel) 在踏板挂住时的并行 attack
    for ti, track in enumerate(mid.tracks):
        abs_ticks = 0
        open_onsets: dict[tuple[int, int], list[int]] = {}
        open_vels: dict[tuple[int, int], list[int]] = {}
        pedal_state = 0.0
        local_tempo = 500000
        for msg in track:
            abs_ticks += msg.time
            if msg.type == 'set_tempo':
                local_tempo = msg.tempo
            if msg.type == 'control_change' and msg.control == 64:
                pedal_state = msg.value / 127.0
            if msg.type == 'note_on' and msg.velocity > 0:
                key = (msg.note, msg.channel)
                open_onsets.setdefault(key, []).append(abs_ticks)
                open_vels.setdefault(key, []).append(msg.velocity)
            elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                key = (msg.note, msg.channel)
                ons = open_onsets.get(key, [])
                vels = open_vels.get(key, [])
                if ons and vels:
                    onset_tk = ons.pop(0)     # FIFO —— 先 on 的先 off
                    vel = vels.pop(0)
                    notes.append({
                        'pitch': msg.note,
                        'velocity': vel,
                        'onset_ticks': onset_tk,
                        'duration_ticks': abs_ticks - onset_tk,
                        'channel': msg.channel,
                        'track': ti,
                        'pedal_at_onset': pedal_state,
                        # 用全局 tempo map 查该音起点的真实 tempo（channel 轨没有 set_tempo）
                        'local_tempo_us': tempo_at_tick(onset_tk, tempo_map),
                        'onset_sec': ticks_to_sec(onset_tk, tpb, tempo_map),
                        'duration_sec': ticks_to_sec(abs_ticks, tpb, tempo_map) - ticks_to_sec(onset_tk, tpb, tempo_map),
                    })

    notes.sort(key=lambda n: n['onset_sec'])
    return notes


# ---------------------------------------------------------------- 特征

def build_features_for_inference(notes: list[dict[str, Any]]) -> np.ndarray:
    """构造特征矩阵（与训练同序）。"""
    if not notes:
        return np.zeros((0, len(FEATURE_NAMES)))

    onsets_arr = np.array([n['onset_sec'] for n in notes])
    diffs = np.diff(onsets_arr)
    beat_vals = diffs[diffs > 0.05]
    beat = float(np.median(beat_vals)) if len(beat_vals) > 0 else 0.5

    X_rows = []
    for i, n in enumerate(notes):
        gap_b = onsets_arr[i] - onsets_arr[i - 1] if i > 0 else 0.0
        gap_a = onsets_arr[i + 1] - onsets_arr[i] if i < len(notes) - 1 else 0.0
        chord_size = 1
        for j in range(i - 1, max(0, i - 30), -1):
            if onsets_arr[i] - onsets_arr[j] < 0.03:
                chord_size += 1
            else:
                break
        for j in range(i + 1, min(len(notes), i + 30)):
            if onsets_arr[j] - onsets_arr[i] < 0.03:
                chord_size += 1
            else:
                break

        X_rows.append([
            n['pitch'] / 127.0,
            (n['onset_sec'] % (beat * 4)) / beat if beat > 0 else 0.0,
            n['duration_sec'],
            gap_b, gap_a,
            chord_size / 8.0,
            n.get('pedal_at_onset', 0.0),
            1.0 if gap_b < 0.03 else 0.0,
        ])
    return np.array(X_rows, dtype=np.float64)


def predict_vec(model: dict[str, Any], X: np.ndarray) -> np.ndarray:
    X_n = (X - model['mean']) / (model['std'] + 1e-8)
    return X_n @ model['w'] + model['y_mean']


# ---------------------------------------------------------------- 应用 + 重建

def apply_performance_to_midi(mid: mido.MidiFile, model: dict[str, Any]) -> mido.MidiFile:
    """核心：用模型预测的 residual 修正每个 note 的 velocity 和 onset。"""
    tpb = mid.ticks_per_beat
    tempo_map = build_tempo_map(mid)
    notes = extract_midi_notes(mid, tempo_map)
    if not notes:
        return mid

    X = build_features_for_inference(notes)
    vel_resid = predict_vec(model['velocity'], X)   # score vel baseline 的 residual
    onset_offset = predict_vec(model['onset'], X)   # sec，performer vs quantized

    # --- Residual 后处理：去中心化 + 边界 clamp ---
    # 根因：模型训练时 baseline vel 分布（ASAP quantized score ≈ 固定值附近）与
    # 推理时 baseline vel 分布（perform.py 分层后很宽 29-126）不同，导致 residual 整体偏移
    # 修法：先去中心化（residual -= mean），消除绝对 baseline 水平的影响；
    # 再 clamp 到合理边界，防止极端值。
    vel_mean_offset = vel_resid.mean()
    vel_resid = vel_resid - vel_mean_offset

    try:
        mae_val = model['metrics']['velocity_head']['mae_val']
        # mae 是 velocity 单位（0-127 量纲），×3 后仍需硬上限，否则 ±70 会吃掉全部动态
        vel_clip = min(25.0, max(12.0, 2.5 * float(mae_val)))
    except (KeyError, TypeError, ValueError):
        vel_clip = 25.0
    vel_resid = np.clip(vel_resid, -vel_clip, vel_clip)

    # --- onset head 可用性门禁（默认行为，无 CLI 参数覆盖） ---
    # 根因：ASAP 的 score MIDI 与 performer MIDI 速度基准不同（实测同曲 1.06~1.69x），
    # 且音符配对未做 DTW，导致训练目标 onset_deviation = performer_onset - score_onset
    # 的量级是数十秒（v2 mae_val≈60s）。这不是毫秒级微表情，而是噪声。
    # 未完成 DTW 对齐前一律停用，时间轴完全交给 perform.py 的确定性 tempo map。
    # 判定：模型 metrics.onset_head.mae_val（单位：秒）< ONSET_USABLE_MAX_S(0.20s) 才算可用。
    onset_metrics = (model.get('metrics') or {}).get('onset_head', {}) or {}
    onset_mae = onset_metrics.get('mae_val')
    onset_usable = isinstance(onset_mae, (int, float)) and 0.0 < float(onset_mae) < ONSET_USABLE_MAX_S
    if onset_usable:
        onset_mean_offset = onset_offset.mean()
        onset_offset = onset_offset - onset_mean_offset
        onset_clip = max(0.03, min(0.10, 3.0 * float(onset_mae)))
        onset_offset = np.clip(onset_offset, -onset_clip, onset_clip)
        onset_status = f"ON (mae={float(onset_mae)*1000:.1f}ms, clip=±{onset_clip*1000:.0f}ms)"
    else:
        onset_offset = np.zeros_like(onset_offset)
        onset_status = (
            f"DISABLED (mae_val={'N/A' if onset_mae is None else f'{float(onset_mae):.1f}s'} "
            f"不可用：ASAP score/perf 未做 DTW 对齐)"
        )

    # 对每个 note：新 vel = 原始 vel + residual  → 模型学的是 performer - score_actual_vel
    # 新 onset_sec = 原 onset_sec + onset_offset
    for i, n in enumerate(notes):
        n['new_velocity'] = int(np.clip(n['velocity'] + vel_resid[i], 10, 127))
        # onset 换算：用 local tempo 把 sec_offset 转 tick
        local_tempo = n.get('local_tempo_us', 500000)
        n['onset_ticks'] = n['onset_ticks'] + sec_to_ticks(onset_offset[i], tpb, local_tempo)

    # 重建 MIDI
    out = mido.MidiFile(ticks_per_beat=tpb)
    out.tracks.append(_copy_conductor_track(mid))

    # 按 channel 分 track（保持原 mid 的 voice 划分）
    by_channel: dict[int, list[dict]] = {}
    for n in notes:
        by_channel.setdefault(n['channel'], []).append(n)

    for ch, nlist in by_channel.items():
        out.tracks.append(_rebuild_channel_track(nlist, ch))

    return out


def _copy_conductor_track(mid: mido.MidiFile) -> mido.MidiTrack:
    """复制原 MIDI 的 conductor track（track[0]）的 meta + tempo + CC events。"""
    track = mid.tracks[0] if mid.tracks else None
    new = mido.MidiTrack()
    if track is None:
        new.append(mido.MetaMessage('set_tempo', tempo=500000))
        return new
    new.append(mido.MetaMessage('time_signature', numerator=4, denominator=4, time=0))
    abs_tk = 0
    for msg in track:
        abs_tk += msg.time
        if msg.type in ('set_tempo', 'time_signature', 'key_signature') or \
           isinstance(msg, mido.MetaMessage):
            new.append(msg)
    return new


def _rebuild_channel_track(notes: list[dict], channel: int) -> mido.MidiTrack:
    """按 onset_ticks 重建单 channel track。"""
    notes = sorted(notes, key=lambda n: (n['onset_ticks'], n['pitch']))
    trk = mido.MidiTrack()
    trk.append(mido.Message('program_change', channel=channel, program=0, time=0))
    trk.append(mido.Message('control_change', channel=channel, control=64, value=0, time=0))
    trk.append(mido.Message('control_change', channel=channel, control=64, value=64, time=0))

    all_events: list[tuple[int, str, int, int]] = []
    for n in notes:
        on_tk = int(n['onset_ticks'])
        off_tk = on_tk + n['duration_ticks']
        all_events.append((on_tk, 'on', n['pitch'], n['new_velocity']))
        all_events.append((off_tk, 'off', n['pitch'], 0))

    all_events.sort(key=lambda e: (e[0], 0 if e[1] == 'on' else 1))

    last_tk = 0
    for abs_tk, typ, pitch, vel in all_events:
        delta = max(0, abs_tk - last_tk)
        last_tk = abs_tk
        if typ == 'on':
            trk.append(mido.Message('note_on', channel=channel, note=pitch, velocity=vel, time=delta))
        else:
            trk.append(mido.Message('note_off', channel=channel, note=pitch, velocity=0, time=delta))
    return trk


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--midi', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    model = load_model(args.model)
    mid = mido.MidiFile(args.midi)
    out = apply_performance_to_midi(mid, model)
    out.save(args.out)

    # 报告
    notes_in = extract_midi_notes(mid)
    notes_out = extract_midi_notes(out)
    if notes_in and notes_out:
        vel_in = np.array([n['velocity'] for n in notes_in])
        vel_out = np.array([n['velocity'] for n in notes_out])
        dur_in = notes_in[-1]['onset_sec'] + notes_in[-1]['duration_sec']
        dur_out = notes_out[-1]['onset_sec'] + notes_out[-1]['duration_sec']
        onset_metrics = (model.get('metrics') or {}).get('onset_head', {}) or {}
        onset_mae = onset_metrics.get('mae_val')
        onset_state = ('ON' if isinstance(onset_mae, (int, float))
                       and 0.0 < float(onset_mae) < ONSET_USABLE_MAX_S
                       else f"OFF (onset_head mae_val={onset_mae})")
        print(f"[apply] notes={len(notes_in)} → {len(notes_out)}")
        print(f"  in  vel: mean={vel_in.mean():.1f} std={vel_in.std():.1f} range=[{vel_in.min()},{vel_in.max()}]")
        print(f"  out vel: mean={vel_out.mean():.1f} std={vel_out.std():.1f} range=[{vel_out.min()},{vel_out.max()}]")
        print(f"  dur: {dur_in:.2f}s → {dur_out:.2f}s   onset_head={onset_state}")
    return 0


if __name__ == '__main__':
    sys.exit(main())

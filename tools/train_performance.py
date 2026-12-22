"""ASAP / MAESTRO 训练流水线：score → features → model → velocity/onset 偏移。

ASAP 模式：每个 piece 目录下有 midi_score.mid（量化谱面 baseline）+ 若干以演奏者 ID
  命名的实录 MIDI（如 Ali01.mid；ASAP v1.0 中**不存在名为 performer.mid 的文件**）。
  对齐两个 MIDI → 特征来自 score → 标签来自 performer 的 velocity 和 onset 偏移。
MAESTRO 模式：只有 performer MIDI，自动估计 grid。

输出：pickle 模型 + metrics JSON。

许可证：模型权重继承训练数据许可（ASAP/MAESTRO 都是 CC BY-NC-SA 4.0 非商用）。
      见 docs/data_governance.md。

用法：
    # ASAP 模式
    python3 tools/train_performance /tmp/asap-dataset --mode asap \
        --max-perf 300 --out corpus/performance/xiwei-perf.pkl
    # MAESTRO 模式
    python3 tools/train_performance /tmp/maestro/midis --mode maestro \
        --out ...
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mido
import numpy as np

ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ 数据结构

@dataclass
class Sample:
    """单音训练样本。"""
    # 特征
    pitch_midi: int
    beat_in_bar: float
    duration_sec: float
    gap_before_sec: float
    gap_after_sec: float
    chord_size: int
    pedal_down: float
    sustain_prev: float
    # 标签（performer vs score 的差）
    velocity_residual: float    # performer_vel - score_baseline_vel (score 里全量化为 80)
    onset_deviation_sec: float  # performer_onset - score_onset (正=late)


# ------------------------------------------------------------------ MIDI 解析

def midi_notes(mid: mido.MidiFile) -> list[dict[str, Any]]:
    """拉平 MIDI 所有 track 的 note event。"""
    notes: list[dict[str, Any]] = []
    for ti, track in enumerate(mid.tracks):
        abs_ticks = 0
        tpb = mid.ticks_per_beat
        tempo_us = 500000
        open_onsets: dict[tuple[int, int], int] = {}
        open_vel: dict[tuple[int, int], int] = {}
        pedal = 0.0
        for msg in track:
            abs_ticks += msg.time
            if msg.type == 'set_tempo':
                tempo_us = msg.tempo
            if msg.type == 'control_change' and msg.control == 64:
                pedal = msg.value / 127.0
            if msg.type == 'note_on' and msg.velocity > 0:
                key = (msg.note, msg.channel)
                open_onsets[key] = abs_ticks
                open_vel[key] = msg.velocity
            elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                key = (msg.note, msg.channel)
                if key in open_onsets:
                    onset_tk = open_onsets.pop(key)
                    vel = open_vel.pop(key)
                    onset_sec = mido.tick2second(onset_tk, tpb, tempo_us)
                    dur = mido.tick2second(abs_ticks - onset_tk, tpb, tempo_us)
                    notes.append({
                        'pitch': msg.note, 'velocity': vel,
                        'onset_sec': onset_sec, 'duration_sec': dur,
                        'pedal_at_onset': pedal,
                    })
    notes.sort(key=lambda n: n['onset_sec'])
    return notes


def align_by_pitch_duration(
    score_notes: list[dict], perf_notes: list[dict],
    dur_tol_sec: float = 0.15, pitch_tol: int = 0,
) -> list[tuple[dict, dict]]:
    """贪心对齐：score 的每个 note 在 perf 里找最近的 (pitch, duration) 匹配。"""
    matched = []
    used_perf = set()
    for s in score_notes:
        best_j, best_d = -1, 1e18
        for j, p in enumerate(perf_notes):
            if j in used_perf:
                continue
            if abs(p['pitch'] - s['pitch']) > pitch_tol:
                continue
            if abs(p['duration_sec'] - s['duration_sec']) > dur_tol_sec:
                continue
            d = abs(p['onset_sec'] - s['onset_sec'])
            if d < best_d:
                best_d, best_j = d, j
        if best_j >= 0:
            matched.append((s, perf_notes[best_j]))
            used_perf.add(best_j)
    return matched


def build_samples_asap(score_midi: str, perf_midi: str) -> list[Sample]:
    """从 ASAP 一对 score/performer MIDI 构造样本。"""
    sm = mido.MidiFile(score_midi)
    pm = mido.MidiFile(perf_midi)
    s_notes = midi_notes(sm)
    p_notes = midi_notes(pm)
    if len(s_notes) < 5 or len(p_notes) < 5:
        return []

    pairs = align_by_pitch_duration(s_notes, p_notes)
    if len(pairs) < 5:
        return []

    # score onsets (带 index)
    s_onsets_idx = sorted([(s['onset_sec'], i) for i, s in enumerate(s_notes)])
    s_onsets_sorted = sorted([s['onset_sec'] for s in s_notes])
    beat_diffs = np.diff(s_onsets_sorted)
    beat_vals = beat_diffs[beat_diffs > 0.05]
    beat = float(np.median(beat_vals)) if len(beat_vals) > 0 else 0.5

    # onset → index 映射（用 tolerance）
    onset_to_idx: dict[float, int] = {}
    for (o, i) in s_onsets_idx:
        onset_to_idx[round(o, 6)] = i

    samples = []
    for s, p in pairs:
        s_idx = onset_to_idx.get(round(s['onset_sec'], 6), -1)
        if s_idx < 0:
            # fallback: binary search nearest
            arr = np.array(s_onsets_sorted)
            s_idx = int(np.argmin(np.abs(arr - s['onset_sec'])))
        if s_idx < 0:
            continue

        gap_b = s['onset_sec'] - s_onsets_sorted[s_idx - 1] if s_idx > 0 else 0.0
        gap_a = s_onsets_sorted[s_idx + 1] - s['onset_sec'] if s_idx < len(s_onsets_sorted) - 1 else 0.0

        chord_size = 1
        for j in range(s_idx - 1, max(0, s_idx - 30), -1):
            if 0 <= s_idx - 1 and s['onset_sec'] - s_onsets_sorted[j] < 0.03:
                chord_size += 1
            else:
                break

        beat_in_bar = (s['onset_sec'] % (beat * 4)) / beat if beat > 0 else 0.0
        pedal = p.get('pedal_at_onset', 0.0) or 0.0
        sustain_prev = 1.0 if gap_b < 0.05 else 0.0

        baseline_vel = float(s['velocity'])   # score 的实际 velocity（量化 baseline）
        vel_res = float(p['velocity'] - baseline_vel)
        onset_dev = float(p['onset_sec'] - s['onset_sec'])

        samples.append(Sample(
            pitch_midi=s['pitch'], beat_in_bar=beat_in_bar,
            duration_sec=s['duration_sec'], gap_before_sec=gap_b,
            gap_after_sec=gap_a, chord_size=chord_size,
            pedal_down=pedal, sustain_prev=sustain_prev,
            velocity_residual=vel_res, onset_deviation_sec=onset_dev,
        ))
    return samples


# ---------------------------------------------------------------- ASAP 扫描

def scan_asap(root: str, max_perf: int) -> list[tuple[str, str]]:
    """扫描 ASAP 目录：递归找每个 piece 目录下的 midi_score.mid + 演奏者实录 MIDI。

    `max_perf` 的单位是 **(score, performer) 对**，不是 piece 目录数。
    两级枚举都**必须排序**：`Path.glob` 顺序依赖文件系统，不排序时同一份
    `--max-perf` 在不同机器上会截到不同的样本集，训练结果无法复现。
    已知口径偏差：按排序路径截断会先吃满字母序靠前的 composer
    （ASAP v1.0 实测前 500 对只覆盖 4 个 composer），要跨作曲家覆盖
    就得不设 `--max-perf` 或按 composer 轮转取样。
    """
    pairs = []
    root_p = Path(root)
    for score_midi in sorted(root_p.rglob('midi_score.mid')):
        piece_dir = score_midi.parent
        for perf_midi in sorted(piece_dir.glob('*.mid')):
            if perf_midi.name == 'midi_score.mid':
                continue
            pairs.append((str(score_midi), str(perf_midi)))
            if len(pairs) >= max_perf:
                return pairs
    return pairs


# ---------------------------------------------------------------- Ridge 训练

def ridge_train(X: np.ndarray, y: np.ndarray, alpha: float = 1.0) -> dict[str, Any]:
    """纯 numpy Ridge：y = X @ w + b。"""
    mean, std = X.mean(axis=0), X.std(axis=0) + 1e-8
    X_n = (X - mean) / std
    y_mean = y.mean()
    y_c = y - y_mean
    n, d = X_n.shape
    A = X_n.T @ X_n + alpha * np.eye(d)
    w = np.linalg.solve(A, X_n.T @ y_c)
    y_pred = X_n @ w + y_mean
    ss_tot = float(np.sum((y - y_mean) ** 2))
    ss_res = float(np.sum((y - y_pred) ** 2))
    return {
        'w': w, 'mean': mean, 'std': std, 'y_mean': y_mean,
        'r2': 1 - ss_res / ss_tot if ss_tot > 0 else 0.0,
        'mae': float(np.mean(np.abs(y - y_pred))),
        'rmse': float(np.sqrt(np.mean((y - y_pred) ** 2))),
        'alpha': alpha,
    }


def predict_vec(model: dict[str, Any], X: np.ndarray) -> np.ndarray:
    X_n = (X - model['mean']) / (model['std'] + 1e-8)
    return X_n @ model['w'] + model['y_mean']


# ---------------------------------------------------------------- 主

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('dataset_root')
    ap.add_argument('--mode', choices=['asap', 'maestro'], default='asap')
    ap.add_argument('--max-perf', type=int, default=300)
    ap.add_argument('--out', required=True, help='.pkl 模型输出')
    ap.add_argument('--alpha', type=float, default=1.0)
    args = ap.parse_args()

    all_samples: list[Sample] = []

    if args.mode == 'asap':
        pairs = scan_asap(args.dataset_root, args.max_perf)
        print(f'[asap] {len(pairs)} pairs')
        for i, (sp, pp) in enumerate(pairs):
            try:
                smp = build_samples_asap(sp, pp)
                all_samples.extend(smp)
            except Exception as e:
                print(f'  skip {pp}: {e}', file=sys.stderr)
            if (i + 1) % 50 == 0:
                print(f'  [{i + 1}/{len(pairs)}] {len(all_samples)} samples')
    else:
        print('MAESTRO mode not implemented (use ASAP for now)', file=sys.stderr)
        return 1

    print(f'[parse] {len(all_samples)} total samples')
    if len(all_samples) < 500:
        print('ERR: too few samples', file=sys.stderr)
        return 1

    X = np.array([[s.pitch_midi / 127.0, s.beat_in_bar, s.duration_sec,
                   s.gap_before_sec, s.gap_after_sec, s.chord_size / 8.0,
                   s.pedal_down, s.sustain_prev] for s in all_samples], dtype=np.float64)
    y_v = np.array([s.velocity_residual for s in all_samples], dtype=np.float64)
    y_o = np.array([s.onset_deviation_sec for s in all_samples], dtype=np.float64)

    rng = np.random.default_rng(42)
    idx = rng.permutation(len(X))
    cut = int(len(X) * 0.8)
    tr_i, va_i = idx[:cut], idx[cut:]
    X_tr, X_va = X[tr_i], X[va_i]
    y_v_tr, y_v_va = y_v[tr_i], y_v[va_i]
    y_o_tr, y_o_va = y_o[tr_i], y_o[va_i]

    print('[train] velocity head...')
    vel = ridge_train(X_tr, y_v_tr, alpha=args.alpha)
    vel_pred = predict_vec(vel, X_va)
    vel_va_mae = float(np.mean(np.abs(y_v_va - vel_pred)))
    vel_va_r2 = 1 - float(np.sum((y_v_va - vel_pred) ** 2)) / float(np.sum((y_v_va - y_v_va.mean()) ** 2))
    vel_mae_0 = float(np.mean(np.abs(y_v_va)))
    vel_imp = (vel_mae_0 - vel_va_mae) / vel_mae_0 * 100 if vel_mae_0 > 0 else 0.0

    print('[train] onset head...')
    onset = ridge_train(X_tr, y_o_tr, alpha=args.alpha)
    onset_pred = predict_vec(onset, X_va)
    onset_va_mae = float(np.mean(np.abs(y_o_va - onset_pred)))
    onset_va_r2 = 1 - float(np.sum((y_o_va - onset_pred) ** 2)) / float(np.sum((y_o_va - y_o_va.mean()) ** 2))
    onset_mae_0 = float(np.mean(np.abs(y_o_va)))
    onset_imp = (onset_mae_0 - onset_va_mae) / onset_mae_0 * 100 if onset_mae_0 > 0 else 0.0

    metrics = {
        'dataset': 'ASAP v1.0 (aligned MIDI scores + Disklavier performances)',
        'license': 'CC BY-NC-SA 4.0 (derivative weights carry NC restriction)',
        'note': 'See docs/data_governance.md — weights are non-commercial.',
        'perf_pairs': len(pairs),
        'samples_total': len(all_samples),
        'train_size': len(tr_i),
        'val_size': len(va_i),
        'model': 'Ridge regression (numpy, alpha=1.0)',
        'feature_names': ['pitch_norm', 'beat_in_bar', 'duration_sec',
                          'gap_before', 'gap_after', 'chord_size',
                          'pedal_down', 'sustain_prev_attack'],
        'target_velocity_residual': 'performer_velocity - score_actual_velocity (score MIDI 里已量化的 velocity)',
        'target_onset_deviation': 'performer_onset_sec - score_onset_sec',
        'velocity_head': {
            'r2_train': vel['r2'], 'r2_val': vel_va_r2,
            'mae_train': vel['mae'], 'mae_val': vel_va_mae,
            'mae_zero_baseline': vel_mae_0,
            'improvement_pct_vs_zero_baseline': vel_imp,
        },
        'onset_head': {
            'r2_train': onset['r2'], 'r2_val': onset_va_r2,
            'mae_train': onset['mae'], 'mae_val': onset_va_mae,
            'mae_zero_baseline': onset_mae_0,
            'improvement_pct_vs_zero_baseline': onset_imp,
        },
    }
    print(json.dumps(metrics, indent=2))

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, 'wb') as f:
        pickle.dump({
            'velocity': vel, 'onset': onset,
            'metrics': metrics,
            'feature_names': metrics['feature_names'],
        }, f)
    print(f'[save] {out_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

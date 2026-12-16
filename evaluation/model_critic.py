#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""model_critic — 规则驱动的**模型代理评审**（不是人耳评分）。

边界（务必与 evaluation/ 人类评分体系区分）：

- 本模块对音频 FLAC/WAV（可选同名 MIDI）抽取可核数值特征，再用显式、可审计的
  规则映射到 evaluation/dimensions.json 的八维 1–5 量表，输出每维依据的具体数值。
- 规则版本 ``model-critic-rules-v0.1`` 的阈值是**音频工程先验/启发式**，没有经过
  任何人耳评分校准；输出只能用于排序、定位问题与复算，**不能替代 R1 等人类评分者**，
  也不允许写入 ``evaluation/pilot-pack/ratings_R1.csv`` 等人类评分表。
- ``artifacts/review-corpus/models/baseline_tfidf_logreg.joblib`` 是吃**乐评文本**
  的 TF-IDF + OneVsRest 逻辑回归（en/zh 两个 Pipeline，输出 8 个 aspect 多标签），
  输入面是字符串而不是音频样本，也没有 1–5 质量目标，因此**不能硬套到音频上**。
  本模块只复用：
    1) ``reviews/manifest/review_manifest.csv`` / ``summary.json`` 的 aspect 分类与分布；
    2) ``reviews/rubric.json`` 里 aspect → 可测代理的映射与证据等级；
    3) ``evaluation/dimensions.json`` 的 1/3/5 锚点作为维度语义。
- 所有产物只写入 ``evaluation/model-critic/``。

CLI：

    python -m evaluation.model_critic run \
        --works evaluation/model-critic/works.json \
        --inputs /tmp/scoreir-model-critic-src \
        --out evaluation/model-critic

输入音频/MIDI 不进本仓；works.json 记录它们在远端分支的路径与 sha256，
用 ``git show <branch>:<path>`` 提取到本地 --inputs 目录，文件名与 work_id 对应。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import struct
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

# ---------------------------------------------------------------------------
# 路径与版本常量
# ---------------------------------------------------------------------------

EVAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVAL_DIR.parent
DIMENSIONS_PATH = EVAL_DIR / "dimensions.json"
REVIEWS_DIR = REPO_ROOT / "reviews"
SUMMARY_PATH = REVIEWS_DIR / "manifest" / "summary.json"
BASELINE_METRICS_PATH = REVIEWS_DIR / "manifest" / "baseline_metrics.json"
RUBRIC_PATH = REVIEWS_DIR / "rubric.json"

MODEL_VERSION = "model-critic-v0.1.0"
RULE_VERSION = "model-critic-rules-v0.1"
SCHEMA_VERSION = "1.0"

# 本模型八维 → 乐评语料 aspect（reviews/manifest 口径）。
# overall_liking 在语料中没有对应标签：baseline 只做 aspect 多标签分类，
# 极性是另一套词典弱标注，都不是 1–5 整体喜好，因此显式标 None。
DIMENSION_ASPECT_MAP: dict[str, dict[str, str | None]] = {
    "melody_memorability": {
        "aspect": "melody",
        "basis": "沿用 melody aspect 的『动机/轮廓/重复』语义；用 MIDI 动机重复与级进比例做结构代理。",
    },
    "harmonic_direction": {
        "aspect": "harmony",
        "basis": "沿用 harmony aspect 的和声变化/终止/调性中心；用和声变化频率、调性熵、四五度低音进行代理。",
    },
    "rhythmic_groove": {
        "aspect": "rhythm",
        "basis": "沿用 rhythm aspect 的节拍/速度/律动；用起音包络周期清晰度、速度稳定性、音符密度代理。",
    },
    "orchestration_balance": {
        "aspect": "orchestration",
        "basis": "沿用 orchestration aspect 的声部/层次，并参考 mixing 的声像/平衡读数。",
    },
    "timbral_comfort": {
        "aspect": "timbre",
        "basis": "沿用 timbre aspect 的音色/刺耳/浑浊；用频带分布、频谱平坦度、削波、声场相关代理；混音清晰度参考 mixing。",
    },
    "dynamics_breath": {
        "aspect": "mixing",
        "basis": "reviews/rubric.json 把 LUFS/LRA/动态范围列为 mixing 的测量代理；呼吸/留白另用 MIDI 速度图、力度弧与静音段代理。",
    },
    "emotion_communication": {
        "aspect": "emotion",
        "basis": "rubric.json 明确情绪是听者主观标签，生成器只有结构/力度代理；本维仅输出结构唤醒度代理，不声称识别人类情绪。",
    },
    "overall_liking": {
        "aspect": None,
        "basis": "语料无整体喜好标签，baseline 也不输出质量分；本维由其余七维等权合成，是模型内部汇总而非独立证据。",
    },
}

DISCLAIMER = (
    "模型规则评审（model critic），不是人耳评分；规则阈值未经人耳校准，"
    "不能替代 R1 等人类评分者，不得写入 evaluation/pilot-pack 人类评分表；"
    "分数仅用于排序、定位问题与复算，不用于对外宣称或发布。"
)

# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------


def sha256_file(path: Path | str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def _round(x: Any, nd: int = 4) -> Any:
    if isinstance(x, (int,)):
        return x
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return x
    if not math.isfinite(v):
        return None
    return round(v, nd)


def clamp(v: float, lo: float = 1.0, hi: float = 5.0) -> float:
    return max(lo, min(hi, v))


def piecewise(x: float | None, points: list[tuple[float, float]]) -> float | None:
    """分段线性映射。points 为按 x 升序的 (输入, 1–5 分) 锚点；越界取端点。"""
    if x is None or not math.isfinite(float(x)):
        return None
    if x <= points[0][0]:
        return float(points[0][1])
    if x >= points[-1][0]:
        return float(points[-1][1])
    for (x0, s0), (x1, s1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            if x1 == x0:
                return float(s1)
            return float(s0 + (s1 - s0) * (x - x0) / (x1 - x0))
    return float(points[-1][1])


def score_to_int(raw: float | None) -> int | None:
    if raw is None:
        return None
    return int(clamp(math.floor(raw + 0.5)))


def percentile(values: list[float] | Any, q: float) -> float:
    """最近秩百分位（q∈[0,100]），避免依赖 numpy 的关键路径差异。"""
    vals = sorted(float(v) for v in values)
    if not vals:
        return float("nan")
    if len(vals) == 1:
        return vals[0]
    k = (len(vals) - 1) * q / 100.0
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return vals[lo]
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


# ---------------------------------------------------------------------------
# 最小 Standard MIDI File 解析器（零依赖，支持 format 0/1 的常用事件）
# ---------------------------------------------------------------------------

_GM_NAMES = {
    0: "AcousticGrandPiano", 4: "ElectricPiano1", 6: "Harpsichord",
    11: "Vibraphone", 14: "TubularBells", 19: "ChurchOrgan",
    24: "NylonGuitar", 25: "SteelGuitar", 32: "AcousticBass",
    33: "ElectricBassFinger", 40: "Violin", 41: "Viola", 42: "Cello",
    43: "Contrabass", 46: "OrchestralHarp", 48: "StringEnsemble1",
    49: "StringEnsemble2", 56: "Trumpet", 57: "Trombone",
    60: "FrenchHorn", 61: "BrassSection", 68: "Oboe", 70: "Bassoon",
    71: "Clarinet", 73: "Flute",
}


def _read_vlq(data: bytes, i: int) -> tuple[int, int]:
    value = 0
    while True:
        b = data[i]
        i += 1
        value = (value << 7) | (b & 0x7F)
        if not (b & 0x80):
            return value, i


def parse_midi(path: Path | str) -> dict[str, Any]:
    """解析 MIDI → 音符/速度/声像/程序与派生符号特征。

    只实现评分需要的事件：note on/off、program change、CC10(pan)、
    set tempo、track name；忽略其余通道事件与 sysex。
    """
    raw = Path(path).read_bytes()
    if raw[:4] != b"MThd":
        raise ValueError(f"{path}: 不是合法 MIDI（缺 MThd）")
    header_len = struct.unpack(">I", raw[4:8])[0]
    fmt, n_tracks, division = struct.unpack(">HHH", raw[8:14])
    if division & 0x8000:
        # SMPTE 时间码本批素材不会出现；显式报错而不是静默错算。
        raise ValueError(f"{path}: 暂不支持 SMPTE division")
    i = 8 + header_len

    tracks_raw: list[bytes] = []
    for _ in range(n_tracks):
        if raw[i:i + 4] != b"MTrk":
            raise ValueError(f"{path}: 轨道头损坏 @{i}")
        length = struct.unpack(">I", raw[i + 4:i + 8])[0]
        tracks_raw.append(raw[i + 8:i + 8 + length])
        i += 8 + length

    tempo_events: list[tuple[int, float]] = []
    parsed_tracks: list[dict[str, Any]] = []
    all_notes: list[dict[str, Any]] = []
    max_tick = 0

    for ti, chunk in enumerate(tracks_raw):
        j = 0
        tick = 0
        running_status: int | None = None
        active: dict[tuple[int, int], tuple[int, int]] = {}
        notes: list[dict[str, Any]] = []
        programs: list[tuple[int, int, int]] = []
        pans: list[tuple[int, int, int]] = []
        name: str | None = None

        while j < len(chunk):
            delta, j = _read_vlq(chunk, j)
            tick += delta
            if j >= len(chunk):
                break
            status = chunk[j]
            if status == 0xFF:  # meta event
                j += 1
                meta_type = chunk[j]
                j += 1
                length, j = _read_vlq(chunk, j)
                payload = chunk[j:j + length]
                j += length
                if meta_type == 0x51 and length == 3:
                    us_per_quarter = struct.unpack(">I", b"\x00" + payload)[0]
                    if us_per_quarter > 0:
                        tempo_events.append((tick, 60_000_000.0 / us_per_quarter))
                elif meta_type == 0x03:
                    try:
                        name = payload.decode("utf-8")
                    except UnicodeDecodeError:
                        name = payload.decode("latin-1", "replace")
                continue
            if status in (0xF0, 0xF7):  # sysex / escape
                j += 1
                length, j = _read_vlq(chunk, j)
                j += length
                continue
            if status & 0x80:
                running_status = status
                j += 1
            else:
                status = running_status  # running status，数据字节未移动
            if status is None:
                raise ValueError(f"{path}: 运行状态错误 @track {ti}")
            event = status >> 4
            channel = status & 0x0F

            if event in (0x8, 0x9):
                note = chunk[j]
                velocity = chunk[j + 1]
                j += 2
                if event == 0x9 and velocity > 0:
                    active[(channel, note)] = (tick, velocity)
                else:
                    start_vel = active.pop((channel, note), None)
                    if start_vel is not None:
                        start_tick, vel = start_vel
                        notes.append({
                            "start_tick": start_tick, "end_tick": tick,
                            "pitch": note, "velocity": vel,
                            "channel": channel, "track": ti,
                        })
            elif event == 0xC:
                program = chunk[j]
                j += 1
                programs.append((tick, program, channel))
            elif event == 0xB:
                cc = chunk[j]
                value = chunk[j + 1]
                j += 2
                if cc == 10:
                    pans.append((tick, value, channel))
            elif event in (0xA, 0xE):
                j += 2
            elif event == 0xD:
                j += 1
            # 其余未实现事件不会出现在本批文件；出现时按已读状态继续。

        # 未闭合的 note（极少数）用轨道末尾收口
        end_tick = tick
        for (channel, note), (start_tick, vel) in active.items():
            notes.append({
                "start_tick": start_tick, "end_tick": end_tick,
                "pitch": note, "velocity": vel,
                "channel": channel, "track": ti,
            })

        if notes:
            max_tick = max(max_tick, max(n["end_tick"] for n in notes))
        prog_ids = sorted({p for _, p, _ in programs})
        pan_vals = [v for _, v, _ in pans]
        parsed_tracks.append({
            "index": ti,
            "name": name,
            "n_notes": len(notes),
            "programs": prog_ids,
            "program_names": [_GM_NAMES.get(p, f"program_{p}") for p in prog_ids],
            "channels": sorted({n["channel"] for n in notes}),
            "pan_mean": _round(sum(pan_vals) / len(pan_vals), 2) if pan_vals else None,
            "pitch_min": min((n["pitch"] for n in notes), default=None),
            "pitch_max": max((n["pitch"] for n in notes), default=None),
            "velocity_min": min((n["velocity"] for n in notes), default=None),
            "velocity_mean": _round(
                sum(n["velocity"] for n in notes) / len(notes), 2) if notes else None,
            "velocity_max": max((n["velocity"] for n in notes), default=None),
        })
        for n in notes:
            n["program"] = prog_ids[0] if prog_ids else 0
        all_notes.extend(notes)

    tempo_events.sort(key=lambda x: x[0])
    if not tempo_events:
        tempo_events = [(0, 120.0)]

    def tick_to_seconds(tick: int) -> float:
        t = 0.0
        last_tick = 0
        last_bpm = tempo_events[0][1]
        for tk, bpm in tempo_events:
            if tk >= tick:
                break
            t += (tk - last_tick) * 60.0 / (division * last_bpm)
            last_tick, last_bpm = tk, bpm
        t += (tick - last_tick) * 60.0 / (division * last_bpm)
        return t

    for n in all_notes:
        n["start"] = tick_to_seconds(n["start_tick"])
        n["end"] = tick_to_seconds(n["end_tick"])
        if n["end"] <= n["start"]:
            n["end"] = n["start"] + 0.05
    duration_s = tick_to_seconds(max_tick) if max_tick else 0.0

    bpm_values = [b for _, b in tempo_events]
    bpm_median = percentile(bpm_values, 50)
    bpm_mean = sum(bpm_values) / len(bpm_values)
    bpm_cv = (math.sqrt(sum((b - bpm_mean) ** 2 for b in bpm_values) / len(bpm_values))
              / bpm_mean) if bpm_mean else None

    musical = _midi_musical_features(
        all_notes, parsed_tracks, duration_s, bpm_median)

    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "format": fmt,
        "ticks_per_quarter": division,
        "duration_s": _round(duration_s, 3),
        "n_tracks_total": n_tracks,
        "parts": sum(1 for t in parsed_tracks if t["n_notes"] > 0),
        "tracks": parsed_tracks,
        "tempo_events_n": len(tempo_events),
        "tempo_bpm_min": _round(min(bpm_values), 2),
        "tempo_bpm_median": _round(bpm_median, 2),
        "tempo_bpm_max": _round(max(bpm_values), 2),
        "tempo_bpm_cv": _round(bpm_cv, 4),
        "tempo_map_range_bpm": _round(max(bpm_values) - min(bpm_values), 2),
        "n_notes": len(all_notes),
        "note_density_per_s": _round(len(all_notes) / duration_s, 3) if duration_s else None,
        **musical,
    }


def _midi_musical_features(notes: list[dict], tracks: list[dict],
                           duration_s: float, bpm_median: float) -> dict[str, Any]:
    if not notes or duration_s <= 0:
        return {}

    # --- 复音数：50ms 网格上同时发声数 ---
    grid_h = 0.05
    n_grid = max(1, int(duration_s / grid_h) + 1)
    poly = [0] * n_grid
    for n in notes:
        i0 = max(0, int(n["start"] / grid_h))
        i1 = min(n_grid, int(n["end"] / grid_h) + 1)
        for k in range(i0, i1):
            poly[k] += 1
    poly_active = [p for p in poly if p > 0] or [0]

    # --- 和声变化频率：1.5s 居中重叠窗（约 2 拍），按时值加权音级，0.25s 步进 + 2 步去抖 ---
    # 用重叠时长加权而不是只看起音，避免分解和弦/阿尔贝蒂低音把一个和弦切成多个假状态；
    # 仅保留权重 >= 最大音级 20% 的音级，过滤经过音/倚音。
    step = 0.25
    half_win = 0.75
    times = [i * step for i in range(int(duration_s / step) + 1)]

    def harmony_state_at(t: float) -> tuple[int, ...]:
        weights = [0.0] * 12
        lo, hi = t - half_win, t + half_win
        for n in notes:
            ov = max(0.0, min(n["end"], hi) - max(n["start"], lo))
            if ov > 0:
                weights[n["pitch"] % 12] += ov
        max_w = max(weights, default=0.0)
        if max_w <= 0:
            return ()
        kept = tuple(sorted(pc for pc, w in enumerate(weights) if w >= 0.2 * max_w))
        return kept[:4]  # 最多 4 个音级，对应七/九和弦的骨干

    # 状态机：确认后的和声段 [(start_s, end_s, state)]
    segments: list[tuple[float, float, tuple[int, ...]]] = []
    current: tuple[int, ...] | None = None
    seg_start = 0.0
    pending: tuple[int, ...] | None = None
    pending_count = 0
    for t in times:
        s = harmony_state_at(t)
        if not s:
            continue
        if current is None:
            current, seg_start = s, t
            continue
        if s == current:
            pending, pending_count = None, 0
            continue
        if s == pending:
            pending_count += 1
        else:
            pending, pending_count = s, 1
        if pending_count >= 2:  # 连续 2 步（0.5s）为新状态才确认换和声
            segments.append((seg_start, t, current))
            current, seg_start = s, t
            pending, pending_count = None, 0
    if current is not None:
        segments.append((seg_start, duration_s, current))

    harmonic_changes = max(0, len(segments) - 1)
    harmonic_rate = harmonic_changes / duration_s
    seg_durations = [end - start for start, end, _ in segments if end - start > 0.2]
    harmonic_cv = (_round(
        math.sqrt(sum((d - sum(seg_durations) / len(seg_durations)) ** 2
                      for d in seg_durations) / len(seg_durations))
        / (sum(seg_durations) / len(seg_durations)), 4)
        if len(seg_durations) >= 2 else None)
    harmonic_mean_segment_s = (_round(sum(seg_durations) / len(seg_durations), 3)
                               if seg_durations else None)

    # --- 调性中心：按时值加权的音级熵 ---
    pc_dur = [0.0] * 12
    for n in notes:
        pc_dur[n["pitch"] % 12] += max(0.05, n["end"] - n["start"])
    total_dur = sum(pc_dur) or 1.0
    probs = [v / total_dur for v in pc_dur if v > 0]
    entropy = -sum(p * math.log2(p) for p in probs)
    tonal_clarity = 1.0 - entropy / math.log2(12)
    top_pc_share = max(pc_dur) / total_dur

    # --- 低音四五度进行（终止/方向代理）---
    bass_notes = sorted(
        (n for n in notes if n["pitch"] <= 55), key=lambda n: n["start"])
    fourth_fifth = 0
    bass_pairs = 0
    for a, b in zip(bass_notes, bass_notes[1:]):
        if a["end"] - a["start"] < 0.25:
            continue
        interval = abs((b["pitch"] - a["pitch"]) % 12)
        if interval in (5, 7):
            fourth_fifth += 1
        bass_pairs += 1
    cadence_ratio = fourth_fifth / bass_pairs if bass_pairs else None

    # --- 主旋律声部：平均音高最高且音符足够多的轨道，同音起点取最高音 ---
    per_track: dict[int, list[dict]] = {}
    for n in notes:
        per_track.setdefault(n["track"], []).append(n)
    candidates = [(ti, ns) for ti, ns in per_track.items() if len(ns) >= 20]
    if candidates:
        lead_ti, lead_notes = max(
            candidates, key=lambda kv: sum(n["pitch"] for n in kv[1]) / len(kv[1]))
    else:
        lead_ti, lead_notes = max(per_track.items(), key=lambda kv: len(kv[1]))

    by_start: dict[float, dict] = {}
    for n in sorted(lead_notes, key=lambda x: x["start"]):
        key = round(n["start"] / 0.02) * 0.02
        if key not in by_start or n["pitch"] > by_start[key]["pitch"]:
            by_start[key] = n
    lead_seq = [by_start[k] for k in sorted(by_start)]
    pitches = [n["pitch"] for n in lead_seq]
    intervals = [b - a for a, b in zip(pitches, pitches[1:])]
    stepwise_ratio = (sum(1 for x in intervals if abs(x) <= 2) / len(intervals)
                      if intervals else None)

    def ngram_repeat(seq: list, k: int = 4) -> float | None:
        if len(seq) < k + 1:
            return None
        grams = [tuple(seq[i:i + k]) for i in range(len(seq) - k + 1)]
        counts = Counter(grams)
        repeated_tokens = sum(c for g, c in counts.items() if c >= 2)
        return repeated_tokens / len(grams)

    interval_repeat = ngram_repeat(intervals, 4)
    beat_dur = 60.0 / max(40.0, min(200.0, bpm_median))
    dur_classes = [round(max(0.1, (n["end"] - n["start"]) / beat_dur) * 4) / 4
                   for n in lead_seq]
    duration_repeat = ngram_repeat(dur_classes, 4)
    # 节奏型重复只有在时值本身有变化时才有意义：全是四分音符会让 n-gram 重复率虚高。
    dur_counts = Counter(dur_classes)
    dur_total = sum(dur_counts.values()) or 1
    dur_entropy = -sum((c / dur_total) * math.log2(c / dur_total)
                       for c in dur_counts.values())
    duration_entropy_norm = (dur_entropy / math.log2(len(dur_counts))
                             if len(dur_counts) > 1 else 0.0)

    # 乐句/留白：旋律相邻起音间隔 >0.4s 视为分句
    phrase_gaps = 0
    gap_seconds = 0.0
    for a, b in zip(lead_seq, lead_seq[1:]):
        gap = b["start"] - a["end"]
        if gap > 0.4:
            phrase_gaps += 1
            gap_seconds += gap

    # --- 力度弧：按小节平均 velocity 的 p95-p5 ---
    bar_s = 4 * beat_dur
    bar_vel: dict[int, list[int]] = {}
    for n in notes:
        bar_vel.setdefault(int(n["start"] / bar_s), []).append(n["velocity"])
    bar_means = [sum(v) / len(v) for v in bar_vel.values() if v]
    velocity_arc = (percentile(bar_means, 95) - percentile(bar_means, 5)
                   if len(bar_means) >= 4 else None)

    # --- 声像跨度（MIDI CC10，0=左 64=中 127=右）---
    track_pans = [t["pan_mean"] for t in tracks if t.get("pan_mean") is not None]
    pan_spread = (math.sqrt(sum((p - sum(track_pans) / len(track_pans)) ** 2
                                for p in track_pans) / len(track_pans))
                  if len(track_pans) >= 2 else None)

    # --- 同时发声的刺耳音程张力序列（小二/三全音比例）---
    tension_series = []
    for t in times[::2]:  # 0.5s
        active_pitches = [n["pitch"] for n in notes if n["start"] <= t < n["end"]]
        if len(active_pitches) < 2:
            continue
        harsh = 0
        pairs = 0
        for i in range(len(active_pitches)):
            for j in range(i + 1, len(active_pitches)):
                ic = abs(active_pitches[i] - active_pitches[j]) % 12
                if ic in (1, 6):
                    harsh += 1
                pairs += 1
        if pairs:
            tension_series.append(harsh / pairs)
    tension_mean = sum(tension_series) / len(tension_series) if tension_series else None
    tension_std = (math.sqrt(sum((x - tension_mean) ** 2 for x in tension_series)
                             / len(tension_series))
                   if tension_series and tension_mean is not None else None)

    all_pitches = [n["pitch"] for n in notes]
    return {
        "poly_mean": _round(sum(poly) / len(poly), 3),
        "poly_p50": _round(percentile(poly, 50), 2),
        "poly_p95": _round(percentile(poly, 95), 2),
        "poly_max": max(poly),
        "harmonic_changes": harmonic_changes,
        "harmonic_changes_per_s": _round(harmonic_rate, 4),
        "harmonic_segment_cv": _round(harmonic_cv, 4),
        "harmonic_mean_segment_s": harmonic_mean_segment_s,
        "tonal_entropy_bits": _round(entropy, 4),
        "tonal_clarity": _round(tonal_clarity, 4),
        "top_pitch_class_share": _round(top_pc_share, 4),
        "bass_fourth_fifth_ratio": _round(cadence_ratio, 4),
        "lead_track_index": lead_ti,
        "lead_n_notes": len(lead_seq),
        "melody_stepwise_ratio": _round(stepwise_ratio, 4),
        "motif_interval_repeat_4gram": _round(interval_repeat, 4),
        "motif_duration_repeat_4gram": _round(duration_repeat, 4),
        "duration_class_entropy_norm": _round(duration_entropy_norm, 4),
        "lead_phrase_gaps": phrase_gaps,
        "lead_gap_seconds": _round(gap_seconds, 2),
        "velocity_arc_p95_p5": _round(velocity_arc, 2),
        "pan_spread_std": _round(pan_spread, 2),
        "dissonance_mean": _round(tension_mean, 4),
        "dissonance_std": _round(tension_std, 4),
        "pitch_range_p05_p95": [_round(percentile(all_pitches, 5), 1),
                                _round(percentile(all_pitches, 95), 1)],
    }


# ---------------------------------------------------------------------------
# 音频特征（numpy / scipy / soundfile / pyloudnorm，requirements.txt 已声明）
# ---------------------------------------------------------------------------

def extract_audio_features(path: Path | str) -> dict[str, Any]:
    import numpy as np
    import soundfile as sf
    import pyloudnorm as pyln
    from scipy import signal as sps

    path = Path(path)
    data, sr = sf.read(str(path), always_2d=True)
    channels = data.shape[1]
    if channels == 1:
        stereo = np.repeat(data, 2, axis=1)
    else:
        stereo = data[:, :2]
    mono = data.mean(axis=1)
    duration = len(mono) / sr

    meter = pyln.Meter(sr)
    integrated_lufs = float(meter.integrated_loudness(stereo))

    peak = float(np.max(np.abs(mono))) if len(mono) else 0.0
    peak_db = 20 * math.log10(peak + 1e-12)
    rms = float(np.sqrt(np.mean(mono ** 2))) if len(mono) else 0.0
    rms_db = 20 * math.log10(rms + 1e-12)
    crest_db = peak_db - rms_db
    clip_ratio = float(np.mean(np.abs(mono) >= 0.999)) if len(mono) else 0.0

    # 100ms 窗 / 50ms hop 的帧 RMS 动态
    win = int(0.10 * sr)
    hop = int(0.05 * sr)
    frame_db = []
    for st in range(0, max(1, len(mono) - win), hop):
        seg = mono[st:st + win]
        if len(seg) == 0:
            break
        r = float(np.sqrt(np.mean(seg ** 2) + 1e-20))
        frame_db.append(20 * math.log10(r + 1e-12))
    active_db = [v for v in frame_db if v > -60]
    frame_dr = (percentile(active_db, 95) - percentile(active_db, 10)
                if len(active_db) > 5 else 0.0)
    silence_ratio = sum(1 for v in frame_db if v < -50) / len(frame_db) if frame_db else 0.0

    # 3s 块 / 1.5s hop 的短时机响度（LRA 代理，非 ITU-R BS.1770 LRA 正式实现）
    block_loudness = []
    block_n = int(3.0 * sr)
    block_h = int(1.5 * sr)
    for st in range(0, max(1, len(stereo) - block_n), block_h):
        block = stereo[st:st + block_n]
        if len(block) < block_n // 2:
            break
        try:
            v = float(meter.integrated_loudness(block))
        except Exception:
            v = float("nan")
        if math.isfinite(v) and v > -70:
            block_loudness.append(v)
    loudness_range_proxy = (percentile(block_loudness, 95) - percentile(block_loudness, 10)
                            if len(block_loudness) >= 4 else None)

    # 8 大段力度弧（RMS dB），用于情绪/动态结构
    n_arcs = 8
    arc = []
    seg_len = max(1, len(mono) // n_arcs)
    for k in range(n_arcs):
        seg = mono[k * seg_len:(k + 1) * seg_len] if k < n_arcs - 1 else mono[k * seg_len:]
        if len(seg):
            r = float(np.sqrt(np.mean(seg ** 2) + 1e-20))
            arc.append(20 * math.log10(r + 1e-12))
    arc_range = (max(arc) - min(arc)) if arc else None
    climax_position = (arc.index(max(arc)) / max(1, len(arc) - 1)) if arc else None

    # 长期平均频谱（Welch, mean）
    freqs, power = sps.welch(mono, fs=sr, nperseg=min(8192, len(mono)), average="mean")
    band_mask = (freqs >= 20) & (freqs <= sr / 2 - 100)
    f = freqs[band_mask]
    p = power[band_mask]
    psum = float(p.sum()) + 1e-20
    centroid = float((f * p).sum() / psum)
    bandwidth = float(math.sqrt(((f - centroid) ** 2 * p).sum() / psum))
    cum = np.cumsum(p) / psum
    rolloff95 = float(f[min(int(np.searchsorted(cum, 0.95)), len(f) - 1)])
    flatness = float(np.exp(np.mean(np.log(p + 1e-30))) / (np.mean(p) + 1e-30))

    def band_share(a: float, b: float) -> float:
        m = (f >= a) & (f < b)
        return 100.0 * float(p[m].sum() / psum)

    low_pct = band_share(20, 250)
    mid_pct = band_share(250, 4000)
    high_pct = band_share(4000, 16000)
    air_pct = band_share(6000, min(16000, sr / 2 - 100))

    # 立体声/声像（音频实现层；与 MIDI CC 声像意图分开报告）
    left, right = stereo[:, 0], stereo[:, 1]
    if float(np.std(left)) > 1e-9 and float(np.std(right)) > 1e-9:
        stereo_corr = float(np.corrcoef(left, right)[0, 1])
    else:
        stereo_corr = 1.0
    mid_sig = (left + right) / 2.0
    side_sig = (left - right) / 2.0
    width = float(np.sum(side_sig ** 2) /
                  (np.sum(mid_sig ** 2) + np.sum(side_sig ** 2) + 1e-20))
    l_db = 20 * math.log10(float(np.sqrt(np.mean(left ** 2))) + 1e-12)
    r_db = 20 * math.log10(float(np.sqrt(np.mean(right ** 2))) + 1e-12)
    lr_balance_db = l_db - r_db

    tempo = _tempo_features(mono, sr)

    info = sf.info(str(path))
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "format": info.format,
        "subtype": info.subtype,
        "samplerate": sr,
        "channels": channels,
        "duration_s": _round(duration, 3),
        "integrated_lufs": _round(integrated_lufs, 3),
        "sample_peak_dbfs": _round(peak_db, 3),
        "rms_dbfs": _round(rms_db, 3),
        "crest_factor_db": _round(crest_db, 2),
        "clipping_ratio": _round(clip_ratio, 8),
        "frame_dynamic_range_db": _round(frame_dr, 2),
        "silence_frame_ratio": _round(silence_ratio, 4),
        "loudness_range_proxy_lu": _round(loudness_range_proxy, 2),
        "arc_range_db": _round(arc_range, 2),
        "climax_position": _round(climax_position, 3),
        "spectral_centroid_hz": _round(centroid, 1),
        "spectral_bandwidth_hz": _round(bandwidth, 1),
        "spectral_rolloff95_hz": _round(rolloff95, 1),
        "spectral_flatness": _round(flatness, 8),
        "band_low_20_250_pct": _round(low_pct, 2),
        "band_mid_250_4000_pct": _round(mid_pct, 2),
        "band_high_4000_16000_pct": _round(high_pct, 2),
        "air_6000_plus_pct": _round(air_pct, 3),
        "stereo_correlation": _round(stereo_corr, 4),
        "stereo_width_ms": _round(width, 4),
        "lr_balance_db": _round(lr_balance_db, 3),
        **tempo,
    }


def _tempo_features(mono, sr: int) -> dict[str, Any]:
    """起音包络自相关估速；12s 分窗 + 倍频折叠，输出稳定性而非单一 BPM。"""
    import numpy as np
    from scipy import signal as sps

    hop = 512
    fps = sr / hop

    def estimate(x) -> tuple[float | None, float | None, float | None]:
        if len(x) < sr * 3:
            return None, None, None
        _, _, z = sps.stft(x, fs=sr, nperseg=2048, noverlap=2048 - hop)
        mag = np.abs(z)
        flux = np.maximum(0.0, np.diff(mag, axis=1)).sum(axis=0)
        flux = flux - flux.mean()
        if float(flux.std()) < 1e-9:
            return None, None, None
        ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
        ac = ac / (ac[0] + 1e-12)
        lo = int(60 / 180 * fps)
        hi = min(int(60 / 55 * fps), len(ac) - 1)
        if hi <= lo:
            return None, None, None
        lag = lo + int(np.argmax(ac[lo:hi + 1]))
        bpm = 60 * fps / lag
        while bpm < 68:
            bpm *= 2
        while bpm > 152:
            bpm /= 2
        clarity = float(ac[lag])
        thr = flux.mean() + 0.6 * flux.std()
        peaks, _ = sps.find_peaks(flux, height=thr, distance=int(0.18 * fps))
        onset_density = len(peaks) / (len(x) / sr)
        return float(bpm), clarity, float(onset_density)

    global_bpm, global_clarity, global_onsets = estimate(mono)
    win_bpms: list[float] = []
    win_clarity: list[float] = []
    window_s = 12.0
    for st in np.arange(0, max(1.0, len(mono) / sr - window_s), window_s):
        seg = mono[int(st * sr):int((st + window_s) * sr)]
        b, c, _ = estimate(seg)
        if b is not None:
            win_bpms.append(b)
            win_clarity.append(c or 0.0)

    if len(win_bpms) >= 2:
        med = percentile(win_bpms, 50)
        cv = math.sqrt(sum((b - med) ** 2 for b in win_bpms) / len(win_bpms)) / med
        bpm_range = max(win_bpms) - min(win_bpms)
    else:
        med, cv, bpm_range = global_bpm, None, None
    return {
        "audio_tempo_bpm": _round(med, 2),
        "audio_tempo_global_bpm": _round(global_bpm, 2),
        "beat_clarity_autocorr": _round(
            sum(win_clarity) / len(win_clarity), 4) if win_clarity else _round(global_clarity, 4),
        "tempo_window_cv": _round(cv, 4),
        "tempo_window_range_bpm": _round(bpm_range, 2),
        "audio_onset_density_per_s": _round(global_onsets, 3),
        "tempo_window_bpms": [round(b, 1) for b in win_bpms],
    }


# ---------------------------------------------------------------------------
# 校准上下文：manifest / baseline / rubric 的可追溯口径
# ---------------------------------------------------------------------------

def load_calibration_context() -> dict[str, Any]:
    dims_doc = json.loads(DIMENSIONS_PATH.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8")) if SUMMARY_PATH.exists() else {}
    baseline = json.loads(BASELINE_METRICS_PATH.read_text(encoding="utf-8")) \
        if BASELINE_METRICS_PATH.exists() else {}
    rubric = json.loads(RUBRIC_PATH.read_text(encoding="utf-8")) if RUBRIC_PATH.exists() else {}

    en_f1: dict[str, float] = {}
    zh_f1: dict[str, float] = {}
    try:
        for row in baseline.get("by_language", {}).get("en", {}).get("per_label", []):
            en_f1[row["aspect"]] = row["f1"]
        for row in baseline.get("by_language", {}).get("zh", {}).get("per_label", []):
            zh_f1[row["aspect"]] = row["f1"]
    except (KeyError, TypeError):
        pass

    aspect_meta = {}
    for asp, count in summary.get("aspect_counts", {}).items():
        aspect_meta[asp] = {
            "manifest_count": count,
            "manifest_share_of_aspect_hits": _round(
                count / max(1, sum(summary.get("aspect_counts", {}).values())), 4),
            "baseline_en_f1": en_f1.get(asp),
            "baseline_zh_f1": zh_f1.get(asp),
        }

    rubric_proxies = {a["aspect"]: a.get("generator_metrics", [])
                      for a in rubric.get("aspects", [])}

    return {
        "dimensions_doc_version": dims_doc.get("schema_version"),
        "dimension_zh": {d["id"]: d["zh"] for d in dims_doc["dimensions"]},
        "manifest_summary_path": str(SUMMARY_PATH.relative_to(REPO_ROOT))
            if SUMMARY_PATH.exists() else None,
        "manifest_summary_sha256": sha256_file(SUMMARY_PATH) if SUMMARY_PATH.exists() else None,
        "baseline_metrics_path": str(BASELINE_METRICS_PATH.relative_to(REPO_ROOT))
            if BASELINE_METRICS_PATH.exists() else None,
        "baseline_metrics_sha256": sha256_file(BASELINE_METRICS_PATH)
            if BASELINE_METRICS_PATH.exists() else None,
        "rubric_path": str(RUBRIC_PATH.relative_to(REPO_ROOT)) if RUBRIC_PATH.exists() else None,
        "rubric_sha256": sha256_file(RUBRIC_PATH) if RUBRIC_PATH.exists() else None,
        "aspect_meta": aspect_meta,
        "rubric_proxies": rubric_proxies,
        "text_model": {
            "path": "artifacts/review-corpus/models/baseline_tfidf_logreg.joblib",
            "committed": False,
            "kind": "dict{'en','zh'} of sklearn Pipeline(FeatureUnion TF-IDF, OneVsRest LR)",
            "outputs": "8 个 aspect 的多标签 0/1（弱规则标签训练），不是 1–5 质量分",
            "input_surface": "字符串文本（en: word 8401 + char_wb 8643 词表；zh: jieba word 特征）",
            "why_not_applied_to_audio": (
                "特征空间是 Token n-gram 而非采样音频；pickle 反序列化依赖 train_baseline.zh_tokenize；"
                "对 float 音频数组调用 predict 会在向量化阶段失败；且没有任何人类 1–5 评分作为训练目标。"
                "强行把音频统计量喂给它属于跨模态错配，因此只复用其 aspect 分类法、manifest 分布与 rubric 代理。"
            ),
        },
    }


# ---------------------------------------------------------------------------
# 规则引擎：特征 → 八维分（每个指标都带数值、子分、权重）
# ---------------------------------------------------------------------------

def _ind(name: str, value: Any, points: list[tuple[float, float]],
         weight: float, unit: str = "") -> dict[str, Any]:
    raw = piecewise(float(value) if value is not None and not isinstance(value, str) else None,
                    points)
    return {
        "indicator": name,
        "value": _round(value, 4) if not isinstance(value, (list, dict)) else value,
        "unit": unit,
        "sub_score": _round(raw, 3),
        "weight": weight,
    }


def score_dimensions(feat: dict[str, Any], ctx: dict[str, Any]) -> dict[str, dict[str, Any]]:
    a = feat.get("audio", {})
    m = feat.get("midi") or {}
    midi_used = bool(m)
    out: dict[str, dict[str, Any]] = {}

    def finalize(dim_id: str, indicators: list[dict[str, Any]],
                 basis: str, validity: str) -> None:
        usable = [x for x in indicators if x["sub_score"] is not None]
        wsum = sum(x["weight"] for x in usable)
        if wsum > 0:
            raw = sum(x["sub_score"] * x["weight"] for x in usable) / wsum
        else:
            raw = None
        meta = DIMENSION_ASPECT_MAP[dim_id]
        out[dim_id] = {
            "zh": ctx["dimension_zh"].get(dim_id, dim_id),
            "score": score_to_int(raw),
            "raw": _round(raw, 3),
            "indicators": usable,
            "basis": basis,
            "validity_note": validity,
            "source_aspect": meta["aspect"],
            "aspect_trace": ctx["aspect_meta"].get(meta["aspect"]) if meta["aspect"] else None,
            "rubric_proxy": ctx["rubric_proxies"].get(meta["aspect"], []) if meta["aspect"] else [],
        }

    # 1) 旋律记忆性 -------------------------------------------------------
    inds = []
    if m.get("motif_interval_repeat_4gram") is not None:
        inds.append(_ind("motif_interval_repeat_4gram", m["motif_interval_repeat_4gram"],
                         [(0.0, 1.5), (0.10, 2.2), (0.20, 3.0), (0.35, 4.0),
                          (0.55, 4.8), (0.80, 5.0)], 0.45, "重复 4-gram 占比"))
    if m.get("motif_duration_repeat_4gram") is not None:
        rep_score = piecewise(m["motif_duration_repeat_4gram"],
                               [(0.0, 1.8), (0.10, 2.4), (0.25, 3.2), (0.45, 4.2),
                                (0.65, 4.8), (0.85, 5.0)])
        ent = m.get("duration_class_entropy_norm")
        variety_score = piecewise(ent if ent is not None else 0.0,
                                  [(0.0, 2.2), (0.20, 3.0), (0.45, 4.0),
                                   (0.70, 4.7), (0.95, 5.0)])
        inds.append({
            "indicator": "rhythm_pattern_repeat_gated_by_duration_variety",
            "value": {"motif_duration_repeat_4gram": m["motif_duration_repeat_4gram"],
                      "duration_class_entropy_norm": ent},
            "unit": "重复占比 / 时值类别归一化熵",
            "sub_score": _round(0.7 * rep_score + 0.3 * variety_score, 3),
            "weight": 0.25,
        })
    if m.get("melody_stepwise_ratio") is not None:
        inds.append(_ind("melody_stepwise_ratio", m["melody_stepwise_ratio"],
                         [(0.20, 2.0), (0.35, 3.2), (0.50, 4.2), (0.65, 4.8),
                          (0.80, 4.2), (0.95, 3.2)], 0.30, "级进/同音相邻音程占比"))
    if not inds:  # 无 MIDI 时的弱音频代理
        inds.append(_ind("beat_clarity_autocorr", a.get("beat_clarity_autocorr"),
                         [(0.15, 2.0), (0.35, 3.0), (0.55, 4.0), (0.75, 4.7)], 1.0,
                         "无 MIDI：仅能用起音周期稳定性弱代理"))
    finalize("melody_memorability", inds,
             "旋律记忆性无法由音频直接识别；这里只测量动机/节奏型重复与级进可唱性等结构相关量。",
             "low：重复动机是记忆性的必要非充分条件；音色、曝光、文化熟悉度均未建模，不能替代人耳哼唱测试。")

    # 2) 和声方向感 -------------------------------------------------------
    inds = []
    if m.get("harmonic_changes_per_s") is not None:
        inds.append(_ind("harmonic_changes_per_s", m["harmonic_changes_per_s"],
                         [(0.0, 1.5), (0.08, 2.2), (0.15, 3.2), (0.30, 4.3),
                          (0.50, 4.6), (0.80, 4.0), (1.20, 3.0), (2.0, 2.0),
                          (4.0, 1.2)], 0.35, "去抖后和声状态变化/秒"))
    if m.get("tonal_clarity") is not None:
        inds.append(_ind("tonal_clarity", m["tonal_clarity"],
                         [(0.05, 1.5), (0.15, 2.5), (0.25, 3.5), (0.35, 4.3),
                          (0.50, 4.9), (0.70, 5.0)], 0.25, "1 - 音级熵/log2(12)"))
    if m.get("bass_fourth_fifth_ratio") is not None:
        inds.append(_ind("bass_fourth_fifth_ratio", m["bass_fourth_fifth_ratio"],
                         [(0.0, 2.2), (0.15, 3.0), (0.30, 3.8), (0.50, 4.6),
                          (0.75, 5.0)], 0.25, "低音四五度进行占比（终止代理）"))
    if m.get("harmonic_segment_cv") is not None:
        inds.append(_ind("harmonic_segment_cv", m["harmonic_segment_cv"],
                         [(0.0, 4.2), (0.3, 4.6), (0.6, 3.6), (1.0, 2.4),
                          (1.6, 1.5)], 0.15, "和声段时长 CV"))
    finalize("harmonic_direction", inds,
             "用和声变化频率、调性集中度、低音四五度进行与和声节奏规则性做方向感代理。",
             "medium-low：能识别停滞/混乱等极端形态，但无法判断和弦色彩、转调说服力与终止的审美效果。")

    # 3) 节奏律动 ---------------------------------------------------------
    inds = [
        _ind("beat_clarity_autocorr", a.get("beat_clarity_autocorr"),
             [(0.15, 1.8), (0.25, 2.6), (0.35, 3.3), (0.50, 4.0),
              (0.65, 4.6), (0.80, 5.0)], 0.45, "起音包络自相关周期峰强度"),
    ]
    tempo_cv = m.get("tempo_bpm_cv")
    if tempo_cv is None:
        tempo_cv = a.get("tempo_window_cv")
    if tempo_cv is not None:
        inds.append(_ind("tempo_stability_cv", tempo_cv,
                         [(0.0, 4.3), (0.02, 4.6), (0.05, 4.4), (0.09, 3.6),
                          (0.15, 2.6), (0.25, 1.6)], 0.35,
                         "MIDI 速度图 CV；无 MIDI 时为分窗估计 CV"))
    density = m.get("note_density_per_s")
    if density is None:
        density = a.get("audio_onset_density_per_s")
    if density is not None:
        inds.append(_ind("event_density_per_s", density,
                         [(0.2, 1.8), (0.6, 2.8), (1.2, 3.8), (2.0, 4.4),
                          (4.0, 4.2), (8.0, 3.4), (14.0, 2.4)], 0.20,
                         "MIDI 音符密度；无 MIDI 时为起音密度"))
    finalize("rhythmic_groove", inds,
             "节拍清晰度 + 速度稳定性（含 rubato 容忍带）+ 事件密度。",
             "medium：周期稳定可测，但『摇摆/弹性/身体跟随』等人耳律动维度无法从自相关峰推出；本批素材无打击乐，证据更弱。")

    # 4) 配器平衡 ---------------------------------------------------------
    inds = []
    if m.get("parts") is not None:
        inds.append(_ind("part_count", m["parts"],
                         [(1, 2.0), (2, 3.4), (3, 4.2), (4, 4.6), (6, 4.7),
                          (8, 4.2), (10, 3.6), (14, 2.6)], 0.25, "有音符的 MIDI 轨道/声部数"))
    if m.get("poly_mean") is not None and m.get("poly_p95") is not None:
        s_mean = piecewise(m["poly_mean"],
                           [(1, 2.4), (1.8, 3.4), (2.5, 4.2), (4, 4.7),
                            (7, 4.5), (10, 3.8), (14, 2.8)])
        s_p95 = piecewise(m["poly_p95"],
                         [(3, 4.6), (6, 4.7), (9, 4.3), (12, 3.6),
                          (16, 2.6), (22, 1.6)])
        inds.append({"indicator": "polyphony_health",
                     "value": {"poly_mean": m["poly_mean"], "poly_p95": m["poly_p95"],
                               "poly_max": m.get("poly_max")},
                     "unit": "同时发声数",
                     "sub_score": _round(min(s_mean, s_p95), 3), "weight": 0.30})
    if m.get("pitch_range_p05_p95"):
        lo, hi = m["pitch_range_p05_p95"]
        inds.append(_ind("register_span_semitones", hi - lo,
                         [(12, 2.2), (20, 3.2), (28, 4.2), (36, 4.7),
                          (48, 4.8), (60, 4.4)], 0.20, "p5–p95 音域跨度"))
    # 声像/声场：宽度 0.7 + 相关系数 0.3（二者都在音频实现层测量；MIDI CC10 仅作意图证据）
    width_score = piecewise(a.get("stereo_width_ms"),
                            [(0.0, 2.6), (0.02, 3.2), (0.05, 3.9), (0.10, 4.4),
                             (0.20, 4.6), (0.35, 4.2), (0.60, 3.2)])
    corr_score = piecewise(a.get("stereo_correlation"),
                           [(-1.0, 2.0), (0.0, 3.0), (0.5, 4.4), (0.8, 4.5),
                            (0.95, 4.0), (0.99, 3.2), (1.0, 2.6)])
    if width_score is not None and corr_score is not None:
        stereo_sub = 0.7 * width_score + 0.3 * corr_score
    else:
        stereo_sub = width_score if width_score is not None else corr_score
    if stereo_sub is not None:
        inds.append({"indicator": "stereo_balance_realized",
                     "value": {"stereo_width_ms": a.get("stereo_width_ms"),
                               "stereo_correlation": a.get("stereo_correlation"),
                               "lr_balance_db": a.get("lr_balance_db"),
                               "midi_pan_spread_std": m.get("pan_spread_std")},
                     "unit": "M/S 能量比、相关系数、dB、CC10 标准差",
                     "sub_score": _round(stereo_sub, 3),
                     "weight": 0.25})
    finalize("orchestration_balance", inds,
             "声部数量、复音拥挤度、音域分层与立体声/声像实现（含 MIDI 声像意图与渲染结果差异）。",
             "medium：能发现声部拥挤、单声道堆叠、左右失衡；但主旋律是否被淹没、织体色彩是否恰当仍需人耳。")

    # 5) 音色舒适度 -------------------------------------------------------
    inds = [
        _ind("air_band_6000_plus_pct", a.get("air_6000_plus_pct"),
             [(0.0, 1.8), (0.5, 2.2), (1.0, 2.8), (3.0, 3.6), (6.0, 4.2),
              (10.0, 4.7), (18.0, 5.0)], 0.30, ">6kHz 能量占比（空气感代理）"),
        _ind("high_band_4000_16000_pct", a.get("band_high_4000_16000_pct"),
             [(0.0, 2.0), (1.0, 2.8), (3.0, 3.7), (7.0, 4.4), (12.0, 4.8),
              (20.0, 5.0)], 0.15, "4–16kHz 能量占比"),
        _ind("mid_band_250_4000_pct", a.get("band_mid_250_4000_pct"),
             [(20, 2.6), (35, 3.6), (48, 4.4), (60, 4.5), (72, 3.8),
              (85, 2.8)], 0.20, "250–4k 能量占比"),
        _ind("spectral_flatness",
             (-math.log10(a["spectral_flatness"]) if a.get("spectral_flatness") else None),
             [(1.5, 2.8), (2.5, 3.8), (3.5, 4.4), (5.0, 4.8), (7.0, 4.9),
              (9.0, 4.6)], 0.20, "-log10 频谱平坦度（越高越有音高结构）"),
    ]
    clip = a.get("clipping_ratio") or 0.0
    clip_score = 5.0 if clip == 0 else max(1.0, 5.0 - min(4.0, clip * 2000))
    inds.append({"indicator": "clipping_safety",
                 "value": {"clipping_ratio": clip,
                           "sample_peak_dbfs": a.get("sample_peak_dbfs")},
                 "unit": "满刻度样本占比 / dBFS",
                 "sub_score": _round(clip_score, 3), "weight": 0.15})
    finalize("timbral_comfort", inds,
             "频带平衡、空气感、频谱结构度与削波安全；不识别具体乐器音色的真实质感。",
             "low-medium：本批为 GM 合成渲染且频带受限，规则能捕捉闷/刺耳/削波等技术问题，但无法评价真实乐器质感、混响品味与合成器音色设计。")

    # 6) 动态与呼吸 -------------------------------------------------------
    inds = [
        _ind("frame_dynamic_range_db", a.get("frame_dynamic_range_db"),
             [(4, 1.8), (6, 2.6), (8, 3.3), (10, 3.9), (13, 4.5),
              (16, 4.8), (20, 4.9), (28, 4.6)], 0.30, "活跃帧 RMS p95-p10"),
        _ind("integrated_lufs", a.get("integrated_lufs"),
             [(-30, 2.8), (-24, 3.4), (-20, 4.3), (-17, 4.7), (-14, 4.4),
              (-11, 3.2), (-8, 2.0)], 0.10, "LUFS（母带响度健康带，非越大越好）"),
        _ind("silence_frame_ratio", a.get("silence_frame_ratio"),
             [(0.0, 3.4), (0.005, 3.8), (0.02, 4.4), (0.05, 4.6),
              (0.10, 4.0), (0.20, 3.0)], 0.15, "低于 -50dBFS 帧占比（留白代理）"),
    ]
    if m.get("velocity_arc_p95_p5") is not None:
        inds.append(_ind("velocity_arc_p95_p5", m["velocity_arc_p95_p5"],
                         [(2, 2.0), (5, 2.8), (10, 3.6), (16, 4.3), (24, 4.7),
                          (34, 4.9), (50, 5.0)], 0.25, "小节平均力度 p95-p5（MIDI velocity）"))
    if m.get("tempo_map_range_bpm") is not None:
        inds.append(_ind("tempo_rubato_range_bpm", m["tempo_map_range_bpm"],
                         [(0, 3.2), (2, 3.5), (5, 4.2), (10, 4.7), (14, 4.8),
                          (20, 4.3)], 0.20, "MIDI 速度图 max-min"))
    finalize("dynamics_breath", inds,
             "音频动态/响度/留白 + MIDI 力度弧与 rubato 速度范围。",
             "medium：能量化起伏与留白时长，但乐句呼吸是否自然、留白是否有表现力仍属人耳判断。")

    # 7) 情绪传达 ---------------------------------------------------------
    inds = [
        _ind("arc_range_db", a.get("arc_range_db"),
             [(2, 2.2), (4, 3.0), (7, 3.8), (10, 4.4), (14, 4.8), (20, 5.0)],
             0.30, "8 大段 RMS 弧跨度 dB"),
        _ind("climax_position", a.get("climax_position"),
             [(0.1, 2.5), (0.3, 3.4), (0.5, 4.3), (0.62, 4.8), (0.75, 4.7),
              (0.9, 4.0), (1.0, 3.2)], 0.15, "最响段在全曲的相对位置"),
        _ind("dissonance_std", m.get("dissonance_std"),
             [(0.0, 2.6), (0.02, 3.2), (0.05, 3.9), (0.10, 4.5), (0.18, 4.8),
              (0.30, 4.4)], 0.10, "刺耳音程比例随时间的波动（张力变化弱代理）"),
        _ind("pitch_range_span",
             (m["pitch_range_p05_p95"][1] - m["pitch_range_p05_p95"][0]
              if m.get("pitch_range_p05_p95") else None),
             [(12, 2.4), (20, 3.2), (30, 4.0), (42, 4.6), (55, 4.9),
              (70, 5.0)], 0.15, "p5–p95 音域跨度"),
        _ind("velocity_arc_p95_p5", m.get("velocity_arc_p95_p5"),
             [(2, 2.0), (5, 2.8), (10, 3.6), (16, 4.3), (24, 4.7), (34, 4.9),
              (50, 5.0)], 0.15, "力度弧跨度"),
        _ind("tempo_rubato_range_bpm", m.get("tempo_map_range_bpm"),
             [(0, 3.2), (2, 3.5), (5, 4.2), (10, 4.7), (14, 4.8), (20, 4.3)],
             0.15, "速度表情范围"),
    ]
    finalize("emotion_communication", inds,
             "仅把动态弧、高潮位置、张力变化、音域/力度/速度表情作为结构唤醒度代理。",
             "very-low：规则无法识别情绪类别、真实感染力或共鸣；悲伤的音乐也可能得高分，本维分数不得解读为『模型听出了感情』。")

    # 8) 整体喜好 = 其余七维等权合成 --------------------------------------
    seven = [out[k]["raw"] for k in out if k != "overall_liking" and out[k]["raw"] is not None]
    overall_raw = sum(seven) / len(seven) if seven else None
    out["overall_liking"] = {
        "zh": ctx["dimension_zh"].get("overall_liking", "整体喜好"),
        "score": score_to_int(overall_raw),
        "raw": _round(overall_raw, 3),
        "indicators": [{
            "indicator": "equal_weight_mean_of_seven_dimension_raw",
            "value": {k: out[k]["raw"] for k in out if k != "overall_liking"},
            "unit": "1–5",
            "sub_score": _round(overall_raw, 3),
            "weight": 1.0,
        }],
        "basis": "语料没有整体喜好真值；该分是前七维原始分的等权平均，不是独立评审。",
        "validity_note": "low：合成指标继承前七维全部效度缺陷，且不含任何独立喜好证据。",
        "source_aspect": None,
        "aspect_trace": None,
        "rubric_proxy": [],
    }
    return out


# ---------------------------------------------------------------------------
# 评分编排与产物
# ---------------------------------------------------------------------------

def build_features(audio_path: Path, midi_path: Path | None) -> dict[str, Any]:
    audio = extract_audio_features(audio_path)
    midi = parse_midi(midi_path) if midi_path and Path(midi_path).exists() else None
    return {"audio": audio, "midi": midi, "midi_used": midi is not None}


def score_work(work: dict[str, Any], inputs_dir: Path,
               ctx: dict[str, Any]) -> dict[str, Any]:
    audio_path = inputs_dir / f"{work['work_id']}.flac"
    if not audio_path.exists():
        wav = inputs_dir / f"{work['work_id']}.wav"
        if wav.exists():
            audio_path = wav
    midi_path = inputs_dir / f"{work['work_id']}.mid"
    if not midi_path.exists():
        midi_path = None

    features = build_features(audio_path, midi_path)

    # 与 works.json 登记的远端 blob sha256 核对（只核对，不阻断）
    sha_checks = {}
    if work.get("flac_sha256"):
        sha_checks["flac_sha256_expected"] = work["flac_sha256"]
        sha_checks["flac_sha256_actual"] = features["audio"]["sha256"]
        sha_checks["flac_match"] = work["flac_sha256"] == features["audio"]["sha256"]
    if work.get("midi_sha256") and features["midi"]:
        sha_checks["midi_sha256_expected"] = work["midi_sha256"]
        sha_checks["midi_sha256_actual"] = features["midi"]["sha256"]
        sha_checks["midi_match"] = work["midi_sha256"] == features["midi"]["sha256"]

    dimensions = score_dimensions(features, ctx)
    dim_scores = {k: dimensions[k]["score"] for k in dimensions}
    # 总分只对七个有独立指标的维度取等权均值；overall_liking 本身就是该均值的合成维，
    # 再把它算进总体会造成七维被双重计数。
    evidence_dims = [k for k in DIMENSION_ORDER if k != "overall_liking"]
    total_raw = sum(dimensions[k]["raw"] for k in evidence_dims
                    if dimensions[k]["raw"] is not None) / len(evidence_dims)
    total = score_to_int(total_raw)

    return {
        "schema_version": SCHEMA_VERSION,
        "model_version": MODEL_VERSION,
        "rule_version": RULE_VERSION,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "work": {
            "work_id": work["work_id"],
            "title": work.get("title"),
            "version": work.get("version"),
            "source_branch": work.get("source_branch"),
            "source_branch_head": work.get("source_branch_head"),
            "flac_path_in_branch": work.get("flac_path"),
            "midi_path_in_branch": work.get("midi_path"),
            "local_audio_used": str(audio_path),
            "local_midi_used": str(midi_path) if midi_path else None,
        },
        "sha256_checks": sha_checks,
        "review_type": "MODEL_CRITIC_RULE_BASED",
        "human_rating": False,
        "written_to_human_sheet": False,
        "disclaimer": DISCLAIMER,
        "features": features,
        "dimension_scores": dim_scores,
        "dimension_detail": dimensions,
        "total_score": total,
        "total_raw": _round(total_raw, 3),
        "total_100": _round(total_raw / 5 * 100, 2),
        "calibration": ctx,
    }


# CSV 列顺序：标识 + 关键特征 + 八维 + 总分
CSV_FEATURE_COLUMNS = [
    ("duration_s", ("audio", "duration_s")),
    ("integrated_lufs", ("audio", "integrated_lufs")),
    ("frame_dynamic_range_db", ("audio", "frame_dynamic_range_db")),
    ("crest_factor_db", ("audio", "crest_factor_db")),
    ("spectral_centroid_hz", ("audio", "spectral_centroid_hz")),
    ("band_low_pct", ("audio", "band_low_20_250_pct")),
    ("band_mid_pct", ("audio", "band_mid_250_4000_pct")),
    ("band_high_pct", ("audio", "band_high_4000_16000_pct")),
    ("air_6000_plus_pct", ("audio", "air_6000_plus_pct")),
    ("stereo_correlation", ("audio", "stereo_correlation")),
    ("stereo_width_ms", ("audio", "stereo_width_ms")),
    ("audio_tempo_bpm", ("audio", "audio_tempo_bpm")),
    ("beat_clarity", ("audio", "beat_clarity_autocorr")),
    ("tempo_window_cv", ("audio", "tempo_window_cv")),
    ("n_notes", ("midi", "n_notes")),
    ("note_density_per_s", ("midi", "note_density_per_s")),
    ("parts", ("midi", "parts")),
    ("poly_mean", ("midi", "poly_mean")),
    ("poly_p95", ("midi", "poly_p95")),
    ("tempo_map_min", ("midi", "tempo_bpm_min")),
    ("tempo_map_median", ("midi", "tempo_bpm_median")),
    ("tempo_map_max", ("midi", "tempo_bpm_max")),
    ("tempo_bpm_cv", ("midi", "tempo_bpm_cv")),
    ("motif_interval_repeat", ("midi", "motif_interval_repeat_4gram")),
    ("duration_entropy_norm", ("midi", "duration_class_entropy_norm")),
    ("melody_stepwise_ratio", ("midi", "melody_stepwise_ratio")),
    ("harmonic_changes_per_s", ("midi", "harmonic_changes_per_s")),
    ("harmonic_mean_segment_s", ("midi", "harmonic_mean_segment_s")),
    ("harmonic_segment_cv", ("midi", "harmonic_segment_cv")),
    ("tonal_clarity", ("midi", "tonal_clarity")),
    ("bass_fourth_fifth_ratio", ("midi", "bass_fourth_fifth_ratio")),
    ("velocity_arc_p95_p5", ("midi", "velocity_arc_p95_p5")),
    ("pan_spread_std", ("midi", "pan_spread_std")),
]

DIMENSION_ORDER = [
    "melody_memorability", "harmonic_direction", "rhythmic_groove",
    "orchestration_balance", "timbral_comfort", "dynamics_breath",
    "emotion_communication", "overall_liking",
]


def _get_path(feat: dict, path: tuple[str, ...]) -> Any:
    cur: Any = feat
    for key in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def write_scores_csv(cards: list[dict[str, Any]], path: Path) -> None:
    header = ["work_id", "title", "version", "source_branch"]
    header += [c[0] for c in CSV_FEATURE_COLUMNS]
    header += DIMENSION_ORDER + ["total_score", "total_raw", "total_100", "rule_version"]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for card in cards:
            row = [card["work"]["work_id"], card["work"]["title"],
                   card["work"]["version"], card["work"]["source_branch"]]
            for _, p in CSV_FEATURE_COLUMNS:
                row.append(_get_path(card["features"], p))
            row += [card["dimension_scores"][d] for d in DIMENSION_ORDER]
            row += [card["total_score"], card["total_raw"], card["total_100"],
                    card["rule_version"]]
            w.writerow(row)


def write_comparison_md(cards: list[dict[str, Any]], path: Path) -> None:
    zh = load_calibration_context()["dimension_zh"]
    lines = [
        "# 模型代理评分对照表（规则评审，非人耳）",
        "",
        f"- 规则版本：`{RULE_VERSION}`；模型版本：`{MODEL_VERSION}`",
        "- 评分性质：**模型规则评审，不是人耳评分**；未经人耳校准，不能替代 R1，不得写入人类评分表。",
        "- 每维单元格为 `整数分 (原始加权分)`；整数分按四舍五入落到 1–5。`总分` 为七个独立指标维原始分的等权均值（`overall_liking` 是其合成维，不重复计入），`百分制` 为总分线性 ×20（仅为与外部口径对照，不代表效度）。",
        "- 每维依据的具体数值见 `scorecards/<work_id>.json`，全量特征见 `scores.csv`。",
        "",
        "## 八维评分",
        "",
        "| 作品 | 版本 | " + " | ".join(zh[d] for d in DIMENSION_ORDER) + " | 总分 | 百分制 |",
        "| --- | --- | " + " | ".join(["---"] * 8) + " | --- | ---: |",
    ]
    for c in cards:
        w = c["work"]
        cells = " | ".join(
            f"{c['dimension_scores'][d]} ({c['dimension_detail'][d]['raw']:.2f})"
            for d in DIMENSION_ORDER)
        lines.append(
            f"| {w['title']} | {w['version']} | {cells} | {c['total_score']} ({c['total_raw']:.2f}) "
            f"| {c['total_100']:.2f} |")
    lines += [
        "",
        "## 关键测量特征（摘）",
        "",
        "| work_id | 时长s | LUFS | 帧DR dB | 峰值dBFS | 频谱中心Hz | 低/中/高% | >6k% | 声场相关 | 宽度 | BPM(窗CV) | 音符密度 | 声部 | 复音均值/p95 | 动机4gram重复 | 和声变化/s | 调性清晰 | 力度弧 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for c in cards:
        a = c["features"]["audio"]
        m = c["features"].get("midi") or {}
        lines.append(
            "| {wid} | {dur} | {lufs} | {dr} | {peak} | {cent} | {lo}/{mid}/{hi} | {air} | {corr} | {width} | {bpm}({cv}) | {dens} | {parts} | {poly} | {motif} | {harm} | {clar} | {vel} |".format(
                wid=c["work"]["work_id"], dur=a.get("duration_s"), lufs=a.get("integrated_lufs"),
                dr=a.get("frame_dynamic_range_db"), peak=a.get("sample_peak_dbfs"),
                cent=a.get("spectral_centroid_hz"),
                lo=a.get("band_low_20_250_pct"), mid=a.get("band_mid_250_4000_pct"),
                hi=a.get("band_high_4000_16000_pct"), air=a.get("air_6000_plus_pct"),
                corr=a.get("stereo_correlation"), width=a.get("stereo_width_ms"),
                bpm=a.get("audio_tempo_bpm"), cv=a.get("tempo_window_cv"),
                dens=m.get("note_density_per_s"), parts=m.get("parts"),
                poly=f"{m.get('poly_mean')}/{m.get('poly_p95')}",
                motif=m.get("motif_interval_repeat_4gram"),
                harm=m.get("harmonic_changes_per_s"),
                clar=m.get("tonal_clarity"), vel=m.get("velocity_arc_p95_p5")))
    lines += [
        "",
        "## 复现",
        "",
        "```bash",
        "# 1) 从远端分支提取素材到本地临时目录（音频不进 git）",
        "git show origin/trae/agent-19431455b2eade0e:sketches/autumn_monologue-master.flac > /tmp/scoreir-model-critic-src/autumn-monologue-v1.flac",
        "# ... 其余见 works.json 的 flac_path/midi_path 与 source_branch",
        "# 2) 运行",
        ".venv/bin/python -m evaluation.model_critic run \\",
        "  --works evaluation/model-critic/works.json \\",
        "  --inputs /tmp/scoreir-model-critic-src \\",
        "  --out evaluation/model-critic",
        "```",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_scorecard_md(card: dict[str, Any], path: Path) -> None:
    w = card["work"]
    a = card["features"]["audio"]
    m = card["features"].get("midi") or {}
    lines = [
        f"# 模型评分卡 · {w['title']} {w['version']}（`{w['work_id']}`）",
        "",
        "> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**",
        "> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；",
        "> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。",
        "",
        f"- 规则版本：`{card['rule_version']}`；模型版本：`{card['model_version']}`",
        f"- 来源分支：`{w['source_branch']}` @ `{w['source_branch_head']}`",
        f"- 分支内路径：`{w['flac_path_in_branch']}`"
        + (f"；`{w['midi_path_in_branch']}`" if w.get("midi_path_in_branch") else ""),
        f"- 时长：{a.get('duration_s')} s；采样：{a.get('samplerate')} Hz / {a.get('channels')} ch / {a.get('subtype')}",
        f"- **总分：{card['total_score']} / 5（raw {card['total_raw']:.3f}；百分制线性折算 {card['total_100']:.1f}/100，仅为口径对照）**",
        "",
        "## 八维评分与指标依据",
        "",
        "| 维度 | 整数分 | raw | 指标 → 子分（权重） |",
        "| --- | ---: | ---: | --- |",
    ]
    for d in DIMENSION_ORDER:
        det = card["dimension_detail"][d]
        bits = []
        for ind in det["indicators"]:
            val = ind["value"]
            if isinstance(val, (dict, list)):
                val = json.dumps(val, ensure_ascii=False)
            bits.append(f"`{ind['indicator']}`={val} → {ind['sub_score']} (w={ind['weight']})")
        lines.append(f"| {det['zh']} `{d}` | {det['score']} | {det['raw']:.2f} | {'<br>'.join(bits)} |")
    lines += [
        "",
        "## 关键测量特征",
        "",
        "| 组 | 数值 |",
        "| --- | --- |",
        f"| 响度/动态 | LUFS {a.get('integrated_lufs')}；帧动态范围 {a.get('frame_dynamic_range_db')} dB；"
        f"crest {a.get('crest_factor_db')} dB；峰值 {a.get('sample_peak_dbfs')} dBFS；削波样本占比 {a.get('clipping_ratio')}；"
        f"响度范围代理 {a.get('loudness_range_proxy_lu')} LU；静音帧 {a.get('silence_frame_ratio')} |",
        f"| 频谱 | 中心 {a.get('spectral_centroid_hz')} Hz；带宽 {a.get('spectral_bandwidth_hz')} Hz；"
        f"rolloff95 {a.get('spectral_rolloff95_hz')} Hz；平坦度 {a.get('spectral_flatness')}；"
        f"低/中/高(250/4k) {a.get('band_low_20_250_pct')}/{a.get('band_mid_250_4000_pct')}/{a.get('band_high_4000_16000_pct')}%；"
        f">6kHz 空气带 {a.get('air_6000_plus_pct')}% |",
        f"| 声场 | 相关系数 {a.get('stereo_correlation')}；M/S 宽度 {a.get('stereo_width_ms')}；"
        f"L-R {a.get('lr_balance_db')} dB；MIDI 声像跨轨标准差 {m.get('pan_spread_std')}（CC10） |",
        f"| 节拍 | 音频估计 BPM {a.get('audio_tempo_bpm')}（全局 {a.get('audio_tempo_global_bpm')}）；"
        f"周期清晰度 {a.get('beat_clarity_autocorr')}；分窗 CV {a.get('tempo_window_cv')}；"
        f"起音密度 {a.get('audio_onset_density_per_s')}/s |",
    ]
    if m:
        lines += [
            f"| MIDI 速度图 | {m.get('tempo_events_n')} 个速度事件；{m.get('tempo_bpm_min')}–{m.get('tempo_bpm_max')} BPM，"
            f"中位 {m.get('tempo_bpm_median')}，CV {m.get('tempo_bpm_cv')} |",
            f"| 音符/声部 | {m.get('n_notes')} 音符，密度 {m.get('note_density_per_s')}/s；{m.get('parts')} 个有声部；"
            f"复音均值/p95/max = {m.get('poly_mean')}/{m.get('poly_p95')}/{m.get('poly_max')} |",
            f"| 旋律 | 主奏轨 {m.get('lead_track_index')}（{m.get('lead_n_notes')} 音）；级进占比 {m.get('melody_stepwise_ratio')}；"
            f"音程 4-gram 重复 {m.get('motif_interval_repeat_4gram')}；节奏重复 {m.get('motif_duration_repeat_4gram')}"
            f"（时值熵 {m.get('duration_class_entropy_norm')}）；分句留白 {m.get('lead_phrase_gaps')} 次/{m.get('lead_gap_seconds')}s |",
            f"| 和声 | 变化 {m.get('harmonic_changes')} 次，{m.get('harmonic_changes_per_s')}/s；"
            f"平均段长 {m.get('harmonic_mean_segment_s')}s，段长 CV {m.get('harmonic_segment_cv')}；"
            f"调性清晰度 {m.get('tonal_clarity')}（熵 {m.get('tonal_entropy_bits')} bit）；"
            f"低音四五度进行 {m.get('bass_fourth_fifth_ratio')} |",
            f"| 力度/张力 | 小节力度弧 p95-p5 {m.get('velocity_arc_p95_p5')}；"
            f"刺耳音程比例均值/波动 {m.get('dissonance_mean')}/{m.get('dissonance_std')}；"
            f"p5–p95 音域 {m.get('pitch_range_p05_p95')} |",
            "",
            "### MIDI 轨道",
            "",
            "| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |",
            "| ---: | --- | ---: | --- | --- | ---: | --- | --- |",
        ]
        for t in m.get("tracks", []):
            if t["n_notes"] == 0:
                continue
            lines.append(
                f"| {t['index']} | {t['name']} | {t['n_notes']} | "
                f"{', '.join(t['program_names'])} ({t['programs']}) | {t['channels']} | "
                f"{t['pan_mean']} | {t['pitch_min']}–{t['pitch_max']} | "
                f"{t['velocity_min']}–{t['velocity_max']}（均 {t['velocity_mean']}） |")
    checks = card.get("sha256_checks", {})
    lines += [
        "",
        "## 来源校验",
        "",
        "```json",
        json.dumps(checks, ensure_ascii=False, indent=2),
        "```",
        "",
        "## 效度声明（每维）",
        "",
    ]
    for d in DIMENSION_ORDER:
        det = card["dimension_detail"][d]
        lines.append(f"- **{det['zh']} `{d}`**：{det['validity_note']}")
    lines += [
        "",
        "---",
        "本评分卡由 `python -m evaluation.model_critic run` 生成，数值可由来源 FLAC/MIDI 与规则版本复算；",
        "它是模型代理评审记录，**不是人类听觉评分**。",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# 外部评审折算与分歧
# ---------------------------------------------------------------------------

def load_external_reviews(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def compare_external(cards: list[dict[str, Any]], external: dict[str, Any],
                     out_dir: Path) -> dict[str, Any]:
    subject_id = external["subject_work_id"]
    subject = next((c for c in cards if c["work"]["work_id"] == subject_id), None)
    if subject is None:
        raise ValueError(f"external subject_work_id={subject_id} 不在评分结果中")

    rows: list[dict[str, Any]] = []
    overall_rows: list[dict[str, Any]] = []
    for review in external["reviews"]:
        if review.get("overall_raw") is not None:
            overall_rows.append({
                "review_id": review["review_id"],
                "kind": review.get("kind"),
                "raw": review["overall_raw"],
                "scale_max": review["scale_max"],
                "external_score_5": round(review["overall_raw"] / review["scale_max"] * 5, 3),
                "model_total_5": subject["total_raw"],
                "gap_model_minus_external": _round(
                    subject["total_raw"] - review["overall_raw"] / review["scale_max"] * 5, 3),
            })
        for d in review.get("dimensions", []):
            mapped = d.get("mapped_dimension")
            ext5 = round(d["raw"] / review["scale_max"] * 5, 3)
            model_score = subject["dimension_scores"].get(mapped) if mapped else None
            model_raw = subject["dimension_detail"][mapped]["raw"] if mapped else None
            rows.append({
                "review_id": review["review_id"],
                "external_id": d["external_id"],
                "external_zh": d["zh"],
                "external_raw": d["raw"],
                "scale_max": review["scale_max"],
                "external_score_5": ext5,
                "mapped_dimension": mapped,
                "mapping_confidence": d.get("mapping_confidence"),
                "mapping_note": d.get("note"),
                "model_score": model_score,
                "model_raw": model_raw,
                "gap_model_minus_external": _round(
                    model_raw - ext5, 3) if model_raw is not None else None,
            })

    mapped_rows = [r for r in rows if r["mapped_dimension"] and r["gap_model_minus_external"] is not None]
    top3 = sorted(mapped_rows, key=lambda r: abs(r["gap_model_minus_external"]), reverse=True)[:3]

    # CSV
    csv_path = out_dir / "external_comparison.csv"
    fields = ["review_id", "external_id", "external_zh", "external_raw", "scale_max",
              "external_score_5", "mapped_dimension", "mapping_confidence",
              "model_score", "model_raw", "gap_model_minus_external", "mapping_note"]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in fields})

    # Markdown
    zh = load_calibration_context()["dimension_zh"]
    md = [
        "# 外部评审折算 × 模型分对照（《秋日独白》v1）",
        "",
        "> 外部数值来源：`external_reviews.json`（用户 2026-12-16 任务输入；仓内无原文，不臆造作者/链接）。",
        "> 折算：100 分制 ÷20；10 分制 ÷2，线性映射到 1–5。外部评审是**人类评审**，模型分是**规则代理分**，两者效度不同，差值不是『对错判决』。",
        "",
        "## 总分对照",
        "",
        "| 外部评审 | 原始分 | 折算 1–5 | 模型总分(raw) | 差(模型-外部) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for r in overall_rows:
        md.append(f"| {r['review_id']} | {r['raw']}/{r['scale_max']} | {r['external_score_5']:.2f} "
                  f"| {r['model_total_5']:.2f} | {r['gap_model_minus_external']:+.2f} |")
    md += [
        "",
        "## 八维/外部维度对照",
        "",
        "| 外部维度 | 原始(/10) | 折算 1–5 | 映射到本体系 | 映射强度 | 模型整数分 | 模型 raw | 差(模型-外部) |",
        "| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |",
    ]
    for r in rows:
        mapped = r["mapped_dimension"] or "（无对应维度）"
        zhname = zh.get(mapped, "") if mapped != "（无对应维度）" else ""
        gap = r["gap_model_minus_external"]
        gap_s = "—" if gap is None else f"{gap:+.2f}"
        md.append(
            f"| {r['external_zh']} `{r['external_id']}` | {r['external_raw']} | {r['external_score_5']:.2f} "
            f"| {mapped} {zhname} | {r['mapping_confidence']} | "
            f"{r['model_score'] if r['model_score'] is not None else '—'} | "
            f"{r['model_raw'] if r['model_raw'] is not None else '—'} | {gap_s} |")
    md += [
        "",
        "## 分歧最大的三维（按绝对差，含弱映射，解读时注意映射强度）",
        "",
        "| # | 外部维度 → 本体系 | 外部 1–5 | 模型 raw | 差 | 映射强度 |",
        "| ---: | --- | ---: | ---: | ---: | --- |",
    ]
    for i, r in enumerate(top3, 1):
        md.append(
            f"| {i} | {r['external_zh']} → {r['mapped_dimension']} | {r['external_score_5']:.2f} "
            f"| {r['model_raw']:.2f} | {r['gap_model_minus_external']:+.2f} | {r['mapping_confidence']} |")
    md.append("")
    (out_dir / "external_comparison.md").write_text("\n".join(md), encoding="utf-8")

    result = {"subject_work_id": subject_id, "overall": overall_rows,
              "dimension_rows": rows, "top3": top3}
    (out_dir / "external_comparison.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_run(args: argparse.Namespace) -> int:
    works_path = Path(args.works)
    inputs_dir = Path(args.inputs)
    out_dir = Path(args.out)
    cards_dir = out_dir / "scorecards"
    cards_dir.mkdir(parents=True, exist_ok=True)

    works_doc = json.loads(works_path.read_text(encoding="utf-8"))
    ctx = load_calibration_context()
    cards: list[dict[str, Any]] = []
    errors = 0
    for work in works_doc["works"]:
        try:
            card = score_work(work, inputs_dir, ctx)
        except Exception as exc:  # 单首失败不影响其它作品，但要显式报错
            errors += 1
            print(f"[ERROR] {work.get('work_id')}: {type(exc).__name__}: {exc}")
            continue
        card_path = cards_dir / f"{work['work_id']}.json"
        card_path.write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        write_scorecard_md(card, cards_dir / f"{work['work_id']}.md")
        cards.append(card)
        checks = card.get("sha256_checks", {})
        flag = "sha-ok" if all(v for k, v in checks.items() if k.endswith("_match")) else "SHA-MISMATCH"
        print(f"[OK] {work['work_id']}: total={card['total_score']} "
              f"raw={card['total_raw']} 100={card['total_100']} ({flag}) -> {card_path}")

    if not cards:
        print("没有成功评分的作品；检查 --inputs 目录与 works.json 文件名约定。")
        return 2

    write_scores_csv(cards, out_dir / "scores.csv")
    write_comparison_md(cards, out_dir / "comparison.md")

    ext_path = out_dir / "external_reviews.json"
    if ext_path.exists():
        result = compare_external(cards, load_external_reviews(ext_path), out_dir)
        print(f"[OK] external comparison: top3="
              + ", ".join(f"{r['external_id']}({r['gap_model_minus_external']:+.2f})"
                          for r in result["top3"]))
    print(f"[OK] wrote {out_dir/'scores.csv'} and {out_dir/'comparison.md'}")
    print(DISCLAIMER)
    return 1 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="规则驱动的模型代理评审（非人耳评分）")
    sub = p.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="按 works.json 对本地提取的音频/MIDI 批量评分")
    run.add_argument("--works", default="evaluation/model-critic/works.json")
    run.add_argument("--inputs", default="/tmp/scoreir-model-critic-src",
                     help="存放 <work_id>.flac/.wav 与 <work_id>.mid 的本地目录")
    run.add_argument("--out", default="evaluation/model-critic")
    run.set_defaults(func=cmd_run)
    return p


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

"""渲染后音频感知 QA —— 把"符号层全绿但听感未知"这段盲区变成可量化、可门禁的实测。

设计边界（重要，别把这些指标当成心理声学结论）：

* 本模块给的是**可复现的物理量与结构统计量**，不是响度标准（LUFS/TP 由 `scoreir.mastering`
  负责，这里只做补充）也不是任何听感模型的输出。
* `harshness_db` 用 2–6 kHz 与 200 Hz–2 kHz 的带能比作为**代理量**：它对"刺耳"的
  预测力在本仓没有经过主观听感标定，首次使用时必须先在同一批曲目上对齐实听分数，
  再谈阈值。所以 `assess()` 默认只报数，绝对门禁全部是 `provisional=True`。
* 结构量（新颖度、重复率、高潮位置）从音频特征直接算，不依赖 MIDI 与谱面，
  因此可以审计任何外部送入的成品音频。

零外部依赖（numpy / scipy / soundfile / mido 已在 requirements 中），纯确定性。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

BANDS = 32
FMIN, FMAX = 20.0, 16000.0


# ------------------------------------------------------------------ 基础 DSP

def _stft_frames(x: np.ndarray, sr: int, frame: int, hop: int) -> np.ndarray:
    """返回 (n_frames, 1+frame//2) 的幅度谱。不做任何归一化，保证可复现。"""
    if frame <= 0 or hop <= 0:
        raise ValueError("frame/hop 必须为正")
    win = np.hanning(frame)
    pad = (frame - len(x) % hop) % hop
    xp = np.concatenate([x, np.zeros(pad)])
    n = 1 + (len(xp) - frame) // hop
    idx = np.arange(frame)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(xp[idx] * win, axis=1))
    return spec


def _band_edges(nbins: int = BANDS) -> np.ndarray:
    return np.geomspace(FMIN, FMAX, nbins + 1)


def band_energies(spec: np.ndarray, sr: int, frame: int, bins: int = BANDS) -> np.ndarray:
    """把幅度谱压成 `bins` 个对数等距频带能量，返回 (n_frames, bins)。"""
    freqs = np.linspace(0.0, sr / 2, spec.shape[1])
    edges = _band_edges(bins)
    e = spec ** 2
    out = np.zeros((spec.shape[0], bins))
    for b in range(bins):
        m = (freqs >= edges[b]) & (freqs < edges[b + 1])
        if m.any():
            out[:, b] = e[:, m].mean(axis=1)
    return out


def band_ratio_db(spec: np.ndarray, sr: int, lo1: float, hi1: float,
                  lo2: float, hi2: float, floor_rel: float = 1e-6) -> float | None:
    """两个频带总能量的比值（dB，全程平均）。

    任一带的能量低于总能量的 `floor_rel`（默认百万分之一）时返回 None，
    而不是给出 100+ dB 这种"分母趋零"造出来的荒谬值——那类数字一旦被当成指标
    写进报告，比没有指标更坏。
    """
    freqs = np.linspace(0.0, sr / 2, spec.shape[1])
    a = (freqs >= lo1) & (freqs < hi1)
    b = (freqs >= lo2) & (freqs < hi2)
    if not a.any() or not b.any():
        return None
    total = float((spec ** 2).sum())
    ea = float((spec[:, a] ** 2).sum())
    eb = float((spec[:, b] ** 2).sum())
    if total <= 0 or ea <= floor_rel * total or eb <= floor_rel * total:
        return None
    return float(10.0 * np.log10(ea / eb))


# ------------------------------------------------------------------ 频谱形状

def _r2(v, nd: int = 2):
    """None 安全取整：带外/空信号一律留 null，不产出 100+ dB 的假数。"""
    if v is None or not np.isfinite(v):
        return None
    return round(float(v), nd)


def spectral_shape(x: np.ndarray, sr: int) -> dict[str, Any]:
    """频谱质心与高频占比：区分"闷"与"亮/刺"的物理量。"""
    frame, hop = 2048, 512
    spec = _stft_frames(x, sr, frame, hop)
    freqs = np.linspace(0.0, sr / 2, spec.shape[1])
    e = spec ** 2
    tot = e.sum(axis=1)
    with np.errstate(invalid='ignore', divide='ignore'):
        cent = (e * freqs).sum(axis=1) / tot
    cent = cent[np.isfinite(cent) & (tot > 0)]
    if cent.size == 0:
        return {"centroid_median_hz": None, "centroid_p95_hz": None,
                "harshness_db": None, "air_db": None, "tonal_db": None}
    return {
        "centroid_median_hz": _r2(np.median(cent), 1),
        "centroid_p95_hz": _r2(np.percentile(cent, 95), 1),
        # 刺耳度代理量：2–6 kHz 相对 200 Hz–2 kHz
        "harshness_db": _r2(band_ratio_db(spec, sr, 2000, 6000, 200, 2000)),
        # 空气感：6–16 kHz 相对 200 Hz–2 kHz
        "air_db": _r2(band_ratio_db(spec, sr, 6000, 16000, 200, 2000)),
        # 基干：200 Hz–2 kHz 相对 60–200 Hz
        "tonal_db": _r2(band_ratio_db(spec, sr, 200, 2000, 60, 200)),
    }


# ------------------------------------------------------------------ 结构

def feature_matrix(x: np.ndarray, sr: int, frame_s: float = 2.0,
                   hop_s: float = 1.0, bins: int = BANDS) -> np.ndarray:
    """逐秒对数频带特征（行归一化 + L2 单位化），供自相似矩阵使用。"""
    frame = max(1024, int(round(frame_s * sr)))
    hop = max(256, int(round(hop_s * sr)))
    spec = _stft_frames(x, sr, frame, hop)
    e = band_energies(spec, sr, frame, bins)
    lg = np.log10(e + 1e-12)
    lg = lg - lg.mean(axis=1, keepdims=True)          # 每帧去均值 = 谱形而非音量
    n = np.linalg.norm(lg, axis=1, keepdims=True)
    return lg / np.where(n > 0, n, 1.0)


def self_similarity(x: np.ndarray, sr: int, **kw) -> np.ndarray:
    f = feature_matrix(x, sr, **kw)
    return f @ f.T


def structure_report(x: np.ndarray, sr: int, *, hop_s: float = 1.0,
                     min_lag_s: float = 20.0, sim_threshold: float = 0.95) -> dict[str, Any]:
    """自相似矩阵上的结构统计：音色同质度、新颖度、高潮位置、有效段落数。

    ⚠️ **`timbre_homogeneity_rate` 不是"重复率"，不能当曲式门禁。**
    实测对照（2026-12-21）：把《夜雨》与《锦瑟》两首完全不同的成品曲拼接，
    该值 = 1.0；把《夜雨》与自己拼接，同样 = 1.0。因为特征只有 32 个对数频带
    的谱形，而单一乐器（同一采样库）全曲谱形本来就几乎一致——它测的是
    "音色均质"，不是"材料复用"。判断后半段是否复用前面的乐思，
    请用 `material_reuse()`（符号层，精确可解释）。
    """
    f = feature_matrix(x, sr, hop_s=hop_s)
    n = f.shape[0]
    if n < 8:
        return {"frames": n, "error": "音频过短，结构量不可用"}
    ssm = f @ f.T
    rms = np.sqrt((x.astype(np.float64) ** 2).mean(axis=1)) if x.ndim > 1 else \
        np.sqrt((x.astype(np.float64) ** 2))
    # 逐秒能量（hop_s 秒粒度）
    seg = max(1, int(round(hop_s * sr)))
    pad = (seg - len(rms) % seg) % seg
    energy = np.sqrt((np.concatenate([rms, np.zeros(pad)]) ** 2).reshape(-1, seg).mean(axis=1))
    m = min(len(energy), n)
    energy = energy[:m]
    f2, e2 = f[:m], energy[:m]

    novelty = np.zeros(m)
    novelty[1:] = np.linalg.norm(np.diff(f2, axis=0), axis=1)
    k = max(1, int(round(4.0 / hop_s)))                       # 4 秒平滑
    sm = np.convolve(novelty, np.ones(k) / k, mode='same')
    drive = sm * (e2 - e2.min() + 1e-9)
    climax = int(np.argmax(drive))

    lag = max(1, int(round(min_lag_s / hop_s)))
    excl = int(round(10 / hop_s))                       # 排除紧邻 10 秒的自身相似
    rep = assessed = 0
    half = m // 2
    for i in range(half, m):
        j0 = i - lag - excl
        if j0 < 1:
            continue                                    # 离开头太近，无从判断"复用"
        assessed += 1
        if ssm[i, :j0].max() >= sim_threshold:
            rep += 1
    # 分母只算**可评估**的帧：前 min_lag+10 秒内的后半帧在结构上不可能有
    # 足够远的对照，硬算进分母会把 100% 重复的短样例压到 0.67，制造假阴性。
    second_half_rep = (rep / assessed) if assessed else None

    thr = float(np.percentile(sm, 60))
    span = max(1, int(8 / hop_s))
    boundaries = [i for i in range(2, m - 2)
                  if sm[i] == max(sm[max(0, i - span):min(m, i + span)]) and sm[i] > thr]
    return {
        "frames": int(m),
        "frame_seconds": hop_s,
        "duration_s": round(m * hop_s, 1),
        "climax_at_s": round(climax * hop_s, 1),
        "climax_relative": round(climax / max(1, m - 1), 3),
        "novelty_median": round(float(np.median(sm)), 4),
        "novelty_p95": round(float(np.percentile(sm, 95)), 4),
        "self_similarity_mean": round(float(ssm[np.triu_indices(m, 3)].mean()), 4),
        # 原名 second_half_repetition_rate —— 那是个误导性命名，已改名并降级为
        # 音色均质度：两首不同曲子拼接也会得 1.0，见本函数 docstring 的实测对照。
        "timbre_homogeneity_rate": (round(float(second_half_rep), 4)
                                   if second_half_rep is not None else None),
        "homogeneity_assessed_frames": int(assessed),
        "homogeneity_total_second_half": int(m - half),
        "novelty_boundaries": len(boundaries),
        "sim_threshold": sim_threshold,
        "min_lag_s": min_lag_s,
    }


# ------------------------------------------------------------------ 材料复用

def material_reuse(events: list[tuple[float, int, float, int]], *,
                   k: int = 8, min_lead_s: float = 15.0,
                   ioi_quant_s: float = 0.05) -> dict[str, Any]:
    """符号层的材料复用度：后半段有多少比例的音符，处在一个**前面出现过**的
    k 连续音型里（音高 + 时值间隔同时匹配）。

    `events` = [(onset_s, pitch, dur_s, velocity), ...]，由调用方从 MIDI 解析。
    与音频谱形不同，这里判定的是"这段乐思是否被原样重播"，可解释、可复核：
    匹配键是 (相对音高序列, 量化后的 onset 间隔序列)，节奏与音高必须同时对上。

    返回：
      reuse_rate           后半段起点里落在"早期已出现音型"中的比例
      longest_reused_run   最长连续复用音型包含的音符数
      assessed/total       分母口径（太短的曲子如实给 None）
    """
    if not events:
        return {"reuse_rate": None, "error": "无音符"}
    ev = sorted(events, key=lambda e: e[0])
    onsets = [float(e[0]) for e in ev]
    pitches = [int(e[1]) for e in ev]
    n = len(ev)
    if n < 2 * k:
        return {"reuse_rate": None, "longest_reused_run": 0,
                "error": f"音符数 {n} < 2k={2 * k}，无法可靠判定复用"}

    # 匹配键：绝对音高 + 量化 onset 间隔（节奏必须一起对上）
    keys = []
    for i in range(n):
        d = 0 if i == 0 else int(round((onsets[i] - onsets[i - 1]) / ioi_quant_s))
        keys.append((pitches[i], d))

    first_pos: dict[tuple, int] = {}
    for i in range(n - k + 1):
        gram = tuple(keys[i:i + k])
        first_pos.setdefault(gram, i)

    half = n // 2
    matched = assessed = 0
    run = best = 0
    for i in range(half, n - k + 1):
        j = first_pos.get(tuple(keys[i:i + k]))
        assessed += 1
        if j is not None and (onsets[i] - onsets[j]) >= min_lead_s:
            matched += 1
            run += 1
            best = max(best, run)
        else:
            run = 0
    return {
        "reuse_rate": round(matched / assessed, 4) if assessed else None,
        "assessed": int(assessed),
        "notes_total": int(n),
        "longest_reused_run": int(best + k - 1) if best else 0,
        "k": k, "min_lead_s": min_lead_s, "ioi_quant_s": ioi_quant_s,
    }


# ------------------------------------------------------------------ MIDI 侧

def ioi_profile(onsets_s: list[float], grid_s: float | None = None) -> dict[str, Any]:
    """演奏时值剖面：IOI 变异系数、力度离散度、量化锁死率。

    `cv=0 且 grid_lock=100%` 就是"机械感/匀速"的直接物理表征；真人独奏录音
    （ASAP 997 份）在这两项上的分布可作为后续标定的对照基线。
    """
    o = np.asarray(sorted(onsets_s), dtype=np.float64)
    if o.size < 3:
        return {"n_notes": int(o.size), "ioi_cv": None, "ioi_median_s": None}
    ioi = np.diff(o)
    ioi = ioi[ioi > 1e-6]
    out = {
        "n_notes": int(o.size),
        "ioi_median_s": round(float(np.median(ioi)), 4),
        "ioi_cv": round(float(ioi.std() / (ioi.mean() + 1e-12)), 4),
    }
    if grid_s:
        r = np.mod(o, grid_s)
        out["grid_lock_pct"] = round(float(((r < 0.02) | (r > grid_s - 0.02)).mean() * 100), 1)
    return out


# ------------------------------------------------------------------ 汇总

@dataclass
class QAReport:
    path: str
    sr: int
    duration_s: float
    channels: int
    metrics: dict[str, Any]
    flags: list[str] = field(default_factory=list)
    provisional: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {"file": self.path, "sr": self.sr, "duration_s": self.duration_s,
                "channels": self.channels, "provisional_thresholds": self.provisional,
                "metrics": self.metrics, "flags": self.flags}


def assess(path: str | Path, *, midi_events: list[tuple[float, int, float, int]] | None = None,
           midi_onsets: list[float] | None = None,
           tempo_bpm: float | None = None,
           harshness_max_db: float = 6.0, reuse_rate_max: float = 0.35,
           reuse_min_lead_s: float = 15.0, reuse_k: int = 8,
           ioi_cv_min: float = 0.10, climax_rel_min: float = 0.25,
           climax_rel_max: float = 0.85) -> QAReport:
    """读音频（+ 可选 MIDI 音符）→ 感知 QA 指标 + 建议门禁。

    阈值全部是**初版暂定值**（provisional），未经主观听感标定；`flags` 只表示
    "值得人耳复核"，不等于不合格。要用它做交付门禁，先在有一批实听分数的曲目上
    回归出阈值再收紧。

    结构复用走符号层 `material_reuse(midi_events)`；音频谱形只报
    `timbre_homogeneity_rate`（音色均质度）并报 flag，不冒充重复率。
    """
    p = Path(path)
    x, sr = sf.read(str(p), dtype='float64')
    if x.ndim == 1:
        x = x[:, None]
    dur = len(x) / sr
    mono = x.mean(axis=1)

    m: dict[str, Any] = {}
    m.update(spectral_shape(mono, sr))
    m['crest_factor_db'] = _r2(20 * np.log10(
        (np.abs(mono).max() + 1e-12) / (np.sqrt((mono ** 2).mean()) + 1e-12)))
    m['silence_floor_dbfs'] = _r2(20 * np.log10(np.percentile(np.abs(mono), 5) + 1e-12))
    m['structure'] = structure_report(mono, sr)
    if midi_events:
        m['reuse'] = material_reuse(midi_events, k=reuse_k, min_lead_s=reuse_min_lead_s)
    if midi_onsets:
        grid = (60.0 / tempo_bpm) if tempo_bpm else None
        m['timing'] = ioi_profile(midi_onsets, grid)

    flags: list[str] = []
    if m.get('harshness_db') is not None and m['harshness_db'] > harshness_max_db:
        flags.append(f"harshness {m['harshness_db']} dB > {harshness_max_db}（2–6 kHz 偏多，人耳复核）")
    st = m['structure']
    if 'error' not in st:
        if not (climax_rel_min <= st['climax_relative'] <= climax_rel_max):
            flags.append(f"高潮位置 {st['climax_relative']:.2f} 落在 [{climax_rel_min}, {climax_rel_max}] 之外")
        if st.get('timbre_homogeneity_rate') is not None and st['timbre_homogeneity_rate'] >= 0.98:
            flags.append("音色谱形几乎无起伏（homogeneity≥0.98；注意这是配器/织体提示，不是重复判定）")
    ru = m.get('reuse')
    if ru and ru.get('reuse_rate') is not None and ru['reuse_rate'] > reuse_rate_max:
        flags.append(f"后半段材料复用率 {ru['reuse_rate']:.0%} > {reuse_rate_max:.0%}"
                     f"（最长复用音型 {ru['longest_reused_run']} 音）")
    tm = m.get('timing')
    if tm and tm.get('ioi_cv') is not None and tm['ioi_cv'] < ioi_cv_min:
        flags.append(f"IOI 变异系数 {tm['ioi_cv']} < {ioi_cv_min}（节奏偏匀，机械感风险）")
    if tm and tm.get('grid_lock_pct') is not None and tm['grid_lock_pct'] > 99.0:
        flags.append("onset 完全锁死在拍网格上（无任何微时值偏移）")

    return QAReport(str(p), int(sr), round(dur, 2), int(x.shape[1]), m, flags, provisional=True)

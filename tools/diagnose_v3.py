#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3《未定域》可听性诊断脚本 —— 把「阴间感」拆成可测项。

用法：python3 tools/diagnose_v3.py

输出：全量 JSON 报告 + 终端摘要。
"""
from __future__ import annotations

import json, math, struct, sys, wave
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scoreir import instruments as I
from tools.midi_orch_qa import scan_full

ROOT = Path(__file__).resolve().parents[1]
MIDI = ROOT / "dist/bloom-native/weiding_v3.mid"
AUDIO = ROOT / "artifacts/weiding_v3/audio/weiding_v3.mix-44k16.flac"

# --- 音色家族（"恐怖联想" 暖色分类） ---
COLD_SINISTER = ("sop", "alt", "ten", "bs", "ro", "tqp", "tb", "cym")  # 合唱 / 簧风琴 / 玩具钢琴 / 管钟 / 钹
WARM_FAMILIES = ("strings", "woodwind", "brass")  # 对比用

FAMILY_OF = {  # part_id → family
    "vn1":"strings","vn2":"strings","va":"strings","vc":"strings","cb":"strings",
    "pic1":"woodwind","fl1":"woodwind","fl2":"woodwind","fl3":"woodwind","fl4":"woodwind",
    "ob1":"woodwind","ob2":"woodwind","ob3":"woodwind","ob4":"woodwind","eh":"woodwind",
    "cl1":"woodwind","cl2":"woodwind","cl3":"woodwind","cl4":"woodwind","ebcl":"woodwind","bcl":"woodwind",
    "fg1":"woodwind","fg2":"woodwind","fg3":"woodwind","fg4":"woodwind","cfg":"woodwind",
    "hn1":"brass","hn2":"brass","hn3":"brass","hn4":"brass",
    "tp1":"brass","tp2":"brass","tp3":"brass","tp4":"brass",
    "tbn1":"brass","tbn2":"brass","tbn3":"brass","tba":"brass",
    "timp":"percussion","sd":"percussion","bd":"percussion","cym":"percussion","tri":"percussion","tam":"percussion",
    "glock":"percussion","xylo":"percussion","tb":"percussion","vib":"percussion","mar":"percussion",
    "hp":"strings","cel":"percussion","ep":"keyboard","eg":"keyboard","eb":"keyboard","ro":"keyboard","tqp":"keyboard",
    "sop":"voice","alt":"voice","ten":"voice","bs":"voice",
}

# 终止式识别: bar 最后一拍 beat ∈ {3.0, 3.5} 且是重音（dyn=f/ff 或 accent=8）
# 或直接数 STATEMENTS 里带 resolution 的答句

def midi_diagnose(path: str) -> dict:
    doc = scan_full(path)
    tracks = doc["tracks"]
    part_names = [t["name"] for t in tracks if t["index"] != 0]

    # 1) 音色占比
    total_notes = sum(len(t["notes"]) for t in tracks if t["index"] != 0)
    family_count = Counter()
    for t in tracks:
        if t["index"] == 0: continue
        pid = t["name"]
        fam = FAMILY_OF.get(pid, "unknown")
        family_count[fam] += len(t["notes"])
    family_pct = {k: round(v/total_notes*100, 1) for k,v in family_count.items()}

    cold_count = sum(len(t["notes"]) for t in tracks if t["index"] != 0 and t["name"] in COLD_SINISTER)
    warm_count = sum(len(t["notes"]) for t in tracks if t["index"] != 0 and FAMILY_OF.get(t["name"]) in WARM_FAMILIES)
    sinister_pct = round(cold_count / total_notes * 100, 2)
    warm_pct = round(warm_count / total_notes * 100, 2)

    # 2) 音域能量分布（按 MIDI pitch 分 6 区）
    zone_labels = ["low (<C3=36)", "mid-low (C3–G4)", "mid (A4–E5)", "mid-high (F5–C6)", "high (C6–C7)", "very-high (>C7)"]
    zone_bounds = [(0,35),(36,59),(60,75),(76,83),(84,95),(96,127)]
    zone_counts = [0]*6
    for t in tracks:
        if t["index"] == 0: continue
        for start, dur, pitch, vel, ch in t["notes"]:
            for i, (lo, hi) in enumerate(zone_bounds):
                if lo <= pitch <= hi:
                    zone_counts[i] += 1; break
    zone_pct = {l: round(c/total_notes*100,1) for l, c in zip(zone_labels, zone_counts)}

    # 4) 并行五度/八度：同 tick、跨声部、音程=7 或 12
    parallel_5 = 0; parallel_8 = 0
    # 每个 tick → [(pid, pitch)]
    tick_events: dict[int, list[tuple[str, int]]] = defaultdict(list)
    for t in tracks:
        if t["index"] == 0: continue
        for start, dur, pitch, vel, ch in t["notes"]:
            tick_events[start].append((t["name"], pitch))
    for tick, lst in tick_events.items():
        # 只算 bar 起点 tick，且仅"音程 5/7/9/12"才是平行
        if tick % 1920 != 0: continue
        # 去掉同音高（vn1+vn2 同音齐奏不算平行）
        seen_pairs = set()
        for i in range(len(lst)):
            for j in range(i+1, len(lst)):
                pid1, p1 = lst[i]
                pid2, p2 = lst[j]
                if pid1 == pid2: continue
                d = abs(p1 - p2)
                if d in (7, 12):
                    key = tuple(sorted((pid1, pid2))) + tuple(sorted((p1, p2)))
                    if key in seen_pairs: continue
                    seen_pairs.add(key)
                    if d == 7: parallel_5 += 1
                    else: parallel_8 += 1
    parallel_total = parallel_5 + parallel_8
    parallel_ratio = round(parallel_total / max(total_notes, 1), 4)

    # 4) 终止式数：bar 平均力度高于全局 mean+σ，且 bar 最后 1-2 拍有 ≥ 8 个音符
    cadence_bars = set()
    vel_by_bar = defaultdict(list)
    for t in tracks:
        if t["index"] == 0 or t["name"] in ("sd","bd","cym","tri","tam"): continue
        for start, dur, pitch, vel, ch in t["notes"]:
            bar = int(start / (480*4))
            vel_by_bar[bar].append(vel)
    # 全局力度均值 + σ
    all_vels = [v for arr in vel_by_bar.values() for v in arr]
    if all_vels:
        mean_v = sum(all_vels)/len(all_vels)
        σ = (sum((v-mean_v)**2 for v in all_vels)/len(all_vels))**0.5
        # 终止式候选 bar：bar 平均力度 > mean + σ 且 bar 内最后 1 拍（tick=bar*1920+1440 到 1920）有 ≥ 5 个音符
        for bar, vels in vel_by_bar.items():
            if not vels: continue
            bar_mean = sum(vels)/len(vels)
            last_pulse_count = sum(1 for t in range(bar*1920+1440, bar*1920+1920, 120) if t in set(n[0] for t2 in tracks if t2["index"]!=0 for n in t2["notes"]))
            if bar_mean > mean_v + σ and len(vels) >= 10:
                cadence_bars.add(bar)
    cadence_count = len(cadence_bars)

    # 5) 低音 8 小节循环重复度：取 cb + tba + timp 声部，每 8 小节窗口的 pitch 序列 hash
    bass_parts = ("cb","tba","timp")
    bass_by_bar = defaultdict(list)  # bar → list[(pitch, tick)]
    for t in tracks:
        if t["index"] == 0 or t["name"] not in bass_parts: continue
        for start, dur, pitch, vel, ch in t["notes"]:
            bar = start // (480*4)
            bass_by_bar[bar].append((start, pitch))
    windows = {}
    for win_start in range(0, 144, 8):
        sig = []
        for b in range(win_start, win_start+8):
            items = sorted(bass_by_bar.get(b, []))
            for t, p in items: sig.append(p % 12)
        windows[win_start] = tuple(sig)
    unique_patterns = len(set(windows.values()))
    total_windows = len(windows)
    # 完整循环重复度（按所有 8 小节）
    rep_counts = Counter(windows.values())
    most_common, mc_count = rep_counts.most_common(1)[0]
    repetition_index = round(1 - unique_patterns/max(total_windows,1), 3)  # 越高越重复

    # 6) 恐怖音色占比（加上 celesta/管钟/钹单独看）
    sinister_breakdown = {}
    for t in tracks:
        if t["index"] == 0 or t["name"] not in COLD_SINISTER + ("cel",): continue
        sinister_breakdown[t["name"]] = len(t["notes"])
    sinister_pct_breakdown = {k: round(v/total_notes*100,2) for k,v in sinister_breakdown.items()}

    return {
        "total_notes": total_notes,
        "bars": 144,
        "family_pct": family_pct,
        "warm_pct": warm_pct,
        "sinister_pct": sinister_pct,
        "sinister_breakdown": sinister_pct_breakdown,
        "zone_pct": zone_pct,
        "parallel_5": parallel_5,
        "parallel_8": parallel_8,
        "parallel_total": parallel_total,
        "parallel_ratio_per_note": parallel_ratio,
        "cadence_count": cadence_count,
        "cadence_bars": sorted(cadence_bars),
        "bass_repetition_index": repetition_index,
        "bass_unique_patterns": unique_patterns,
        "bass_total_windows": total_windows,
        "bass_most_common_count": mc_count,
    }


def audio_diagnose(path: str) -> dict:
    """44.1k FLAC 频谱：重心 + 各频带能量比例。"""
    import soundfile as sf
    import numpy as np

    data, sr = sf.read(path)
    if data.ndim > 1: data = data.mean(axis=1)

    # Welch 频谱
    from scipy.signal import welch
    f, Pxx = welch(data, fs=sr, nperseg=4096)
    total_power = Pxx.sum() + 1e-12

    # 频谱重心 (Hz)
    centroid = float((f * Pxx).sum() / Pxx.sum())

    # 频带能量比例
    bands = {
        "sub-bass (20–80Hz)": (20, 80),
        "bass (80–250Hz)": (80, 250),
        "low-mid (250–500Hz)": (250, 500),
        "mid (500–2kHz)": (500, 2000),
        "upper-mid (2–6kHz)": (2000, 6000),
        "high (6–16kHz)": (6000, 16000),
        "air (16–22kHz)": (16000, 22000),
    }
    band_pct = {}
    for name, (lo, hi) in bands.items():
        mask = (f >= lo) & (f <= hi)
        band_pct[name] = round(float(Pxx[mask].sum() / total_power * 100), 1)

    # 中低频暖度：(250–2kHz) / 总能量
    warmth_mid = band_pct.get("mid (500–2kHz)", 0) + band_pct.get("low-mid (250–500Hz)", 0)
    # 高频亮感
    brightness = band_pct.get("high (6–16kHz)", 0) + band_pct.get("air (16–22kHz)", 0)

    # 动态范围 dB
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data.astype(np.float64)**2)))
    peak_db = 20*math.log10(max(peak,1e-12))
    rms_db = 20*math.log10(max(rms,1e-12))
    crest_db = peak_db - rms_db

    return {
        "duration_s": round(len(data)/sr, 2),
        "sr": sr,
        "spectral_centroid_hz": round(centroid, 1),
        "band_pct": band_pct,
        "mid_energy_250_2kHz_pct": round(warmth_mid, 1),
        "high_energy_6kHz_pct": round(brightness, 1),
        "true_peak_dbfs": round(peak_db, 2),
        "rms_dbfs": round(rms_db, 2),
        "crest_db": round(crest_db, 2),
    }


if __name__ == "__main__":
    print("=" * 70)
    print("v3 《未定域》可听性诊断")
    print("=" * 70)

    midi = midi_diagnose(str(MIDI))
    audio = audio_diagnose(str(AUDIO))

    # 终端摘要
    print("\n[MIDI 统计]")
    print(f"  总音符数: {midi['total_notes']}")
    print(f"  终止式数 (bar 平均力度 > mean+σ 且 ≥10 音): {midi['cadence_count']} / 144 bar ({midi['cadence_count']/144*100:.0f}%)")
    print(f"  平行五度: {midi['parallel_5']}  平行八度: {midi['parallel_8']}  合计: {midi['parallel_total']}")
    print(f"    → 占所有音符比例: {midi['parallel_ratio_per_note']:.4f}")
    print(f"  恐怖音色占比 (vocal/organ/toytp/tb/cym): {midi['sinister_pct']}%")
    print(f"    {midi['sinister_breakdown']}")
    print(f"  暖音色占比 (strings+woodwind+brass): {midi['warm_pct']}%")
    print(f"  低音 8 小节循环重复度: {midi['bass_repetition_index']}（1.0 = 完全循环）")
    print(f"    unique pattern: {midi['bass_unique_patterns']}/{midi['bass_total_windows']}")

    print("\n  [音域能量分布]")
    for k, v in midi["zone_pct"].items():
        bar = "█" * int(v/3)
        print(f"    {k:28s}: {v:5.1f}%  {bar}")

    print("\n[音频频谱 44.1k FLAC]")
    print(f"  时长: {audio['duration_s']}s  真峰值: {audio['true_peak_dbfs']} dBFS  RMS: {audio['rms_dbfs']} dBFS  crest: {audio['crest_db']} dB")
    print(f"  频谱重心: {audio['spectral_centroid_hz']} Hz")
    print(f"  中频能量 (250–2kHz): {audio['mid_energy_250_2kHz_pct']}%")
    print(f"  高频能量 (>6kHz): {audio['high_energy_6kHz_pct']}%")
    print("\n  [频带能量]")
    for k, v in audio["band_pct"].items():
        bar = "█" * int(v/3)
        print(f"    {k:22s}: {v:5.1f}%  {bar}")

    # 综合判定
    verdict = []
    if midi["cadence_count"] < 144 * 0.3: verdict.append(f"终止式稀疏（{midi['cadence_count']}/144 < 30%）")
    if midi["parallel_ratio_per_note"] > 0.05: verdict.append(f"平行五/八度偏多（{midi['parallel_ratio_per_note']:.4f} > 0.05）")
    if midi["sinister_pct"] > 10: verdict.append(f"恐怖音色偏高（{midi['sinister_pct']}% > 10%）")
    if audio["mid_energy_250_2kHz_pct"] < 45: verdict.append(f"中频偏冷（{audio['mid_energy_250_2kHz_pct']}% < 45%）")
    if midi["bass_repetition_index"] > 0.7: verdict.append(f"低音过度循环（重复指数 {midi['bass_repetition_index']} > 0.7）")
    if audio["spectral_centroid_hz"] > 3000: verdict.append(f"频谱重心偏高冷调（{audio['spectral_centroid_hz']} Hz > 3 kHz）")

    print("\n[阴间感可测项判定]")
    if verdict:
        for v in verdict: print(f"  ✗ {v}")
    else:
        print("  ✓ 无明显阴间感指标")

    report = {"midi": midi, "audio": audio, "verdict": verdict}
    (ROOT / "artifacts/weiding_v3/diagnosis.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\n全量报告写入 {ROOT/'artifacts/weiding_v3/diagnosis.json'}")

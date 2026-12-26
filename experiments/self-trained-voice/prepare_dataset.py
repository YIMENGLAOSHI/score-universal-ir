# -*- coding: utf-8 -*-
"""ACE-Opencpop 分片（parquet）→ DiffSinger 原始数据集（wavs/ + transcriptions.csv）。

ACE-Opencpop（espnet/ace-opencpop-segments）字段：
  audio, segment_id, transcription, singer, tempo,
  note_midi, note_phns, note_lyrics, note_start_times, note_end_times,
  phn, phn_start_time, phn_end_time

DiffSinger 声学模型只需要 name / ph_seq / ph_dur（秒）。
音素表与 DiffSinger 的 dictionaries/opencpop-extension.txt 一致（无调号）。
"""
from __future__ import annotations

import argparse
import csv
import json
import io
import os
from pathlib import Path

import librosa
import numpy as np
import pyarrow.parquet as pq
import soundfile as sf


def load_phoneme_set(dict_path: str) -> set[str]:
    known = {"AP", "SP"}
    with open(dict_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or "\t" not in line:
                continue
            _, phs = line.split("\t", 1)
            known.update(phs.split())
    return known


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True, nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=800)
    ap.add_argument("--dict", default="dictionaries/opencpop-extension.txt")
    ap.add_argument("--test-count", type=int, default=4)
    args = ap.parse_args()

    out = Path(args.out)
    (out / "wavs").mkdir(parents=True, exist_ok=True)
    known = load_phoneme_set(args.dict)

    rows = []
    for pq_path in args.parquet:
        t = pq.read_table(pq_path)
        rows.extend(t.to_pylist())
        print(f"parquet {pq_path}: rows={len(t)}")
    print(f"total rows: {len(rows)}")

    kept, skipped = [], 0
    reasons = {}
    unknown_count = {}
    for r in rows:
        if len(kept) >= args.limit:
            break
        phn = r.get("phn") or []
        st = r.get("phn_start_time") or []
        et = r.get("phn_end_time") or []
        if not phn or len(phn) != len(st) or len(phn) != len(et):
            skipped += 1; reasons["bad_phn"] = reasons.get("bad_phn", 0) + 1
            continue
        # 未知音素不整条丢弃：把它的时长并到相邻音素上（保持总时长不变）
        clean_phn, clean_dur = [], []
        pending = 0.0
        for i, ph in enumerate(phn):
            d = max(float(et[i]) - float(st[i]), 0.0)
            if ph in known:
                if pending:
                    d += pending; pending = 0.0
                clean_phn.append(ph); clean_dur.append(d)
            else:
                unknown_count[ph] = unknown_count.get(ph, 0) + 1
                if clean_dur:
                    clean_dur[-1] += d
                else:
                    pending += d
        if pending and clean_dur:
            clean_dur[-1] += pending
        if not clean_phn:
            skipped += 1; reasons["all_unknown"] = reasons.get("all_unknown", 0) + 1
            continue
        audio = r.get("audio")
        try:
            if isinstance(audio, dict):
                raw = audio.get("bytes")
                if raw is None and audio.get("path"):
                    raw = open(audio["path"], "rb").read()
            else:
                raw = audio
            wav, sr = sf.read(io.BytesIO(raw))
        except Exception as e:  # noqa: BLE001
            print("audio decode failed:", r.get("segment_id"), e)
            skipped += 1; reasons["decode"] = reasons.get("decode", 0) + 1
            continue
        if wav.ndim > 1:
            wav = wav.mean(axis=1)
        if len(wav) < int(sr * 0.3):
            skipped += 1; reasons["short_wav"] = reasons.get("short_wav", 0) + 1
            continue
        if sr != 44100:
            wav = librosa.resample(wav.astype(np.float32), orig_sr=sr, target_sr=44100)
        dur_wav = len(wav) / 44100.0
        if sum(clean_dur) > dur_wav + 0.05:
            skipped += 1; reasons["dur_exceeds_wav"] = reasons.get("dur_exceeds_wav", 0) + 1
            continue
        if sum(clean_dur) < 0.5:
            skipped += 1; reasons["too_short"] = reasons.get("too_short", 0) + 1
            continue
        name = str(r["segment_id"]).replace("#", "_").replace("/", "_")
        sf.write(out / "wavs" / f"{name}.wav", wav.astype(np.float32), 44100, subtype="PCM_16")
        kept.append({
            "name": name,
            "ph_seq": " ".join(clean_phn),
            "ph_dur": " ".join(f"{d:.4f}" for d in clean_dur),
        })

    with open(out / "transcriptions.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "ph_seq", "ph_dur"])
        w.writeheader()
        w.writerows(kept)

    test_names = [k["name"] for k in kept[: args.test_count]]
    (out / "test_prefixes.txt").write_text("\n".join(test_names), encoding="utf-8")
    total_s = sum(sum(float(x) for x in k["ph_dur"].split()) for k in kept)
    print(f"kept={len(kept)} skipped={skipped} total_audio={total_s/3600:.2f}h")
    print("skip reasons:", json.dumps(reasons, ensure_ascii=False)[:2000])
    print("unknown phonemes (merged into neighbours):", json.dumps(unknown_count, ensure_ascii=False)[:1000])

    # 裁剪字典：只保留数据里实际出现的音素。
    # 字典里含未覆盖音素的音节不整行丢弃，而是把该音素换成最接近的已覆盖音素
    # （ir/i0→i、E→e、En→en、er→e），这样推理时「痴 chi」「知 zhi」这类字不会退化成 a。
    SUB = {"ir": "i", "i0": "i", "E": "e", "En": "en", "er": "e"}
    used = set()
    for k in kept:
        used.update(k["ph_seq"].split())
    lines = []
    substituted = {}
    with open(args.dict, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if "\t" not in line:
                continue
            syl, phs = line.split("\t", 1)
            ph_list = phs.split()
            if all(x in used for x in ph_list):
                lines.append(line)
                continue
            mapped = []
            ok = True
            for x in ph_list:
                if x in used:
                    mapped.append(x)
                elif SUB.get(x) in used:
                    mapped.append(SUB[x]); substituted[x] = substituted.get(x, 0) + 1
                else:
                    ok = False; break
            if ok:
                lines.append(syl + "\t" + " ".join(mapped))
    print("substituted phonemes:", json.dumps(substituted, ensure_ascii=False))
    dict_phns = set()
    for line in lines:
        dict_phns.update(line.split("\t", 1)[1].split())
    missing = sorted(used - dict_phns)
    for ph in missing:
        lines.append(f"{ph}\t{ph}")
    (out / "dict_pruned.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"pruned dict: {len(lines)} syllables, phonemes used={len(used)}, added single-phoneme lines={missing}")
    print("test_prefixes:", test_names)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

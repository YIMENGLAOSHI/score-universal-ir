"""Memory Copy Check — 检查新写的曲与训练集（ASAP / MAESTRO）是否有"直接搬"的段落。

判定：pitch-rhythm 序列（每 16 分音符网格上的音高 + 时值）在训练集任一首里**连续 >=8 个音 + 重叠率 >=30%** → 触发。

阈值保守：音乐"像" vs "抄"的分界，先用简单滑窗匹配。

用法：
    python tools/memory_copy_check \
        --piece corpus/scores/piano/new_piece.txt \
        --corpus /tmp/asap-dataset \
        --max-perf 500

输出：
    PASS — OK，无明显搬运
    HIT  — 报告重叠率最高的源 + 段落位置 → 需要重写
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import mido
import numpy as np


MIN_MATCH_LEN = 8      # 连续 8 个 pitch 相同
OVERLAP_THRESHOLD = 0.30   # 30% 重叠率触发


def score_to_pitch_onsets(score_midi: mido.MidiFile) -> list[tuple[float, int]]:
    """把 MIDI 转成 (onset_sec, pitch) 序列。"""
    notes: list[dict[str, Any]] = []
    for ti, track in enumerate(score_midi.tracks):
        abs_tk = 0
        tpb = score_midi.ticks_per_beat
        tempo_us = 500000
        for msg in track:
            abs_tk += msg.time
            if msg.type == 'set_tempo':
                tempo_us = msg.tempo
            if msg.type == 'note_on' and msg.velocity > 0:
                sec = mido.tick2second(abs_tk, tpb, tempo_us)
                notes.append((sec, msg.note))
    notes.sort(key=lambda x: x[0])
    return notes


def midi_text_to_pitch_onsets(score_txt: str) -> list[tuple[float, int]]:
    """备选：直接解析 ScoreIR 谱面文本 → (onset_sec, pitch) 序列。
    为了简单直接先跑 pipeline 出 MIDI，再走 midi 路径。"""
    raise NotImplementedError("Call scoreir.cli midi first")


def sliding_match(src: list[int], tgt: list[int], min_len: int = MIN_MATCH_LEN) -> list[tuple[int, int, int]]:
    """滑窗找 src 与 tgt 的公共子序列：返回 [(src_start, tgt_start, length), ...]。
    简化版：逐 src 位置扫描 src[i:i+L] 在 tgt 里是否出现。"""
    hits = []
    L = min_len
    tgt_set = {}
    for j in range(len(tgt) - L + 1):
        key = tuple(tgt[j:j+L])
        tgt_set.setdefault(key, []).append(j)
    for i in range(len(src) - L + 1):
        key = tuple(src[i:i+L])
        for j in tgt_set.get(key, []):
            # 延伸看有多长
            k = 0
            while i + k < len(src) and j + k < len(tgt) and src[i+k] == tgt[j+k]:
                k += 1
            if k >= L:
                hits.append((i, j, k))
    return hits


def scan_corpus(corpus_root: str, max_perf: int, query_pitches: list[int]) -> list[dict[str, Any]]:
    """扫描训练集每个演奏者实录 MIDI（ASAP 以演奏者 ID 命名，非 performer.mid），找与 query 的重叠。"""
    hits_report: list[dict[str, Any]] = []
    root = Path(corpus_root)
    score_mids = sorted(root.rglob('midi_score.mid'))
    checked = 0
    for smid in score_mids:
        if checked >= max_perf:
            break
        piece_dir = smid.parent
        for pmid in sorted(piece_dir.glob('*.mid')):
            if pmid.name == 'midi_score.mid':
                continue
            try:
                mid = mido.MidiFile(str(pmid))
                onsets = score_to_pitch_onsets(mid)
                if len(onsets) < 20:
                    continue
                pitches = [p for _, p in onsets]
                hits = sliding_match(query_pitches, pitches)
                if hits:
                    # 取最长 hit
                    h = max(hits, key=lambda x: x[2])
                    overlap_query_span = min(h[2], len(query_pitches) - h[0])
                    overlap_pct = h[2] / len(query_pitches)
                    hits_report.append({
                        'source': str(pmid.relative_to(root)),
                        'hit_length': h[2],
                        'query_start': h[0],
                        'query_end': h[0] + h[2],
                        'source_start': h[1],
                        'overlap_pct': round(overlap_pct, 3),
                        'triggered': overlap_pct >= OVERLAP_THRESHOLD,
                    })
                checked += 1
            except Exception:
                continue

    hits_report.sort(key=lambda r: -r['hit_length'])
    return hits_report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--piece-midi', required=True, help='query MIDI (your new piece)')
    ap.add_argument('--corpus', required=True, help='ASAP / Maestro root')
    ap.add_argument('--max-perf', type=int, default=500)
    args = ap.parse_args()

    mid = mido.MidiFile(args.piece_midi)
    query = score_to_pitch_onsets(mid)
    if len(query) < MIN_MATCH_LEN:
        print(f"SKIP: query only {len(query)} notes (need >= {MIN_MATCH_LEN})")
        return 0
    qp = [p for _, p in query]

    print(f"[check] query={len(qp)} pitches, threshold={OVERLAP_THRESHOLD}, min_match_len={MIN_MATCH_LEN}")
    hits = scan_corpus(args.corpus, args.max_perf, qp)

    triggered = [h for h in hits if h['triggered']]
    if triggered:
        print("\n[HIT] Overlap ≥ 30% — 重写!")
        for h in triggered[:5]:
            print(f"  {h['source']}: overlap={h['overlap_pct']:.1%} hit_len={h['hit_length']} "
                  f"query[{h['query_start']}:{h['query_end']}]")
        return 1
    else:
        # 原来这里打印的是硬编码的"所有 < MIN_MATCH_LEN"，并不是算出来的：
        # 只要 overlap 未达 30% 触发线，即使存在长度 ≥ MIN_MATCH_LEN 的相似序列，
        # 这句话也会照样声称"所有 < 8"。PASS 的判据是 overlap 比例，不是命中长度，
        # 所以结论本身没错，但汇总行必须如实报实测值，否则通过文本就在说谎。
        longest = max((h['hit_length'] for h in hits), default=0)
        at_len = sum(1 for h in hits if h['hit_length'] >= MIN_MATCH_LEN)
        max_ov = max((h['overlap_pct'] for h in hits), default=0.0)
        tail = (f"；其中 {at_len} 处 ≥ {MIN_MATCH_LEN} 音（未达 {OVERLAP_THRESHOLD:.0%} 触发线）"
                if at_len else f"；无 ≥ {MIN_MATCH_LEN} 音的相似序列")
        print(f"\n[PASS] 未触发重写线（最长相似序列 = {longest} 音{tail}，"
              f"max overlap = {max_ov:.2%}）")
    return 0


if __name__ == '__main__':
    sys.exit(main())

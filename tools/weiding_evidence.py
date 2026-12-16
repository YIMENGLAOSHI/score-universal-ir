#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《未定域》评语验真脚本（只读）：把「批评里说的那件事」变成可核对的数字。

两套评价（7.4/10 与 42/100）里有真问题，也有说错的。这个脚本对**任意一版**谱面与
MIDI 给出同一套统计，文档里的每个数字都能用它重跑出来：

    python tools/weiding_evidence.py artifacts/weiding/score.txt \
        --midi dist/bloom-native/weiding.mid --json /tmp/v1.json
    python tools/weiding_evidence.py artifacts/weiding_v2/score.txt \
        --midi dist/bloom-native/weiding_v2.mid

谱面口径
--------
* 音高集合：所有 note 事件的音级直方图；五声之外（偏音）的音单独列出，并给出它们
  来自哪些声部 —— 「100% 锁在五声里」这类说法要连无音高打击乐的记谱位置一起算。
* 基线骨架：取 `cb` 每小节的音级，看 8 小节一循环是否逐轮相同。
* 齐奏：第 1 小节里有多少声部在响、多少落在根音音级、多少低于 C3。
* 连续八分音符：某声部「每小节正好 8 个八分音符」的最长连续小节数。
* 换气：某声部「一小节都不休止」的最长连续小节数。
* 音域：每个声部的最低 / 最高音，以及超出实用音域（`tools/orch_map.py`）的个数。

MIDI 口径
---------
轨数 / 每轨 program / 每个通道上有多少轨 / CC 事件数 / 不同力度值 / 速度点数 /
同 (端口, 通道, 音高) 重叠数 / 端口分布。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir import durations, instruments as I          # noqa: E402
from scoreir import work_plan                            # noqa: E402
from tools import orch_map as M                          # noqa: E402
from tools.midi_orch_qa import scan_full                 # noqa: E402
from tools.score_lint import parse_score                 # noqa: E402

PENTA = {"G", "A", "B", "D", "E"}                        # A 商五声
_FORCES = {pid: key for pid, key, _role in work_plan.FORCES}


def _events(score, part: str, bar_index: int) -> list[tuple[float, int, float]]:
    """这一小节这个声部的 [(起拍, MIDI 或 None, 时值拍)]。"""
    bar = score.bars[part][bar_index]
    out: list[tuple[float, int, float]] = []
    onset = Fraction(0)
    for raw in score.lines[bar.start_line:bar.end_line]:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        head = s.split()[0]
        d = Fraction(1)
        for token in s.split():
            if token.startswith("d="):
                d = Fraction(token[2:])
        beats = durations.to_beats(d)
        midi = None
        if head != "R":
            midi = I.name_to_midi(head.split("+")[0])
        out.append((float(onset), midi, float(beats)))
        onset += beats
    return out


def score_evidence(path: Path) -> dict:
    score = parse_score(path)
    parts = [p for p in score.parts if p in score.bars]
    total_bars = score.total_bars()
    try:
        num, den = score.time.split("/", 1)
        bar_beats = float(num) * 4 / float(den)
    except (ValueError, ZeroDivisionError):
        bar_beats = 4.0

    pc_hist: Counter[str] = Counter()
    outside: dict[str, int] = {}
    ranges: dict[str, list[int]] = {}
    out_of_range: dict[str, int] = {}
    notes_per_bar: dict[str, list[int]] = {}
    eighth_runs: dict[str, int] = {}
    sounding_runs: dict[str, int] = {}
    sounding_beats: dict[str, float] = {}

    for part in parts:
        inst = I.resolve(part, "") or I.BY_KEY.get(_FORCES.get(part, ""), None)
        lo_p, hi_p = (M.practical_range(inst.key) if inst else (0, 127))
        span: list[int] = []
        per_bar: list[int] = []
        for bar_index in range(len(score.bars[part])):
            events = _events(score, part, bar_index)
            sounding = [e for e in events if e[1] is not None]
            per_bar.append(len(sounding))
            for _beat, midi, _dur in sounding:
                name = f"{I.midi_name(midi)[:-1]}" if midi is not None else "?"
                pc_hist[name] += 1
                if name not in PENTA:
                    outside[part] = outside.get(part, 0) + 1
                span.append(midi)
                if not lo_p <= midi <= hi_p:
                    out_of_range[part] = out_of_range.get(part, 0) + 1
        notes_per_bar[part] = per_bar
        if span:
            ranges[part] = [min(span), max(span)]

        # 每小节正好 8 个八分音符的最长连续段
        run = best = 0
        for bar_index in range(len(score.bars[part])):
            events = [e for e in _events(score, part, bar_index) if e[1] is not None]
            is_eighths = len(events) == 8 and all(abs(dur - 0.5) < 1e-9 for _b, _m, dur in events)
            run = run + 1 if is_eighths else 0
            best = max(best, run)
        eighth_runs[part] = best

        # 一小节都不休止的最长连续段
        run = best = 0
        for count in per_bar:
            run = run + 1 if count else 0
            best = max(best, run)
        sounding_runs[part] = best

        # 连续发声（间隔不足半拍不算换气）的最长拍数 —— 与 midi_orch_qa 同一口径
        spans: list[list[float]] = []
        for bar_index in range(len(score.bars[part])):
            for beat, midi, dur in _events(score, part, bar_index):
                if midi is None:
                    continue
                start = bar_index * bar_beats + beat
                end = start + dur
                if spans and start - spans[-1][1] < 0.5:
                    spans[-1][1] = max(spans[-1][1], end)
                else:
                    spans.append([start, end])
        sounding_beats[part] = round(max((e - s for s, e in spans), default=0.0), 2)

    # 基线：cb 每小节的音级
    roots: list[str] = []
    if "cb" in score.bars:
        for bar_index in range(len(score.bars["cb"])):
            events = [e for e in _events(score, "cb", bar_index) if e[1] is not None]
            roots.append(I.midi_name(events[0][1])[:-1] if events else "-")
    loops = [roots[i:i + 8] for i in range(0, len(roots) - len(roots) % 8, 8)]
    identical_loops = sum(1 for loop in loops if loop == loops[0]) if loops else 0

    # 第 1 小节的齐奏情况
    first_bar_sounding = 0
    first_bar_on_root = 0
    first_bar_below_c3 = 0
    root_pc = roots[0] if roots and roots[0] != "-" else ""
    for part in parts:
        events = [e for e in _events(score, part, 0) if e[1] is not None]
        if not events:
            continue
        first_bar_sounding += 1
        for _beat, midi, _dur in events:
            if I.midi_name(midi)[:-1] == root_pc:
                first_bar_on_root += 1
            if midi < 48:
                first_bar_below_c3 += 1

    last = total_bars - 1
    final_pcs = sorted({I.midi_name(midi)[:-1]
                        for part in parts
                        for _beat, midi, _dur in _events(score, part, last)
                        if midi is not None})

    return {
        "score": str(path),
        "parts": len(parts),
        "bars": total_bars,
        "notes": sum(pc_hist.values()),
        "pitch_classes": dict(sorted(pc_hist.items())),
        "outside_pentatonic": outside,
        "outside_pentatonic_total": sum(outside.values()),
        "baseline_roots": roots[:16],
        "baseline_loops": len(loops),
        "baseline_identical_loops": identical_loops,
        "first_bar": {"sounding_parts": first_bar_sounding,
                      "notes_on_root": first_bar_on_root,
                      "notes_below_c3": first_bar_below_c3},
        "longest_eighth_run": dict(sorted(eighth_runs.items(), key=lambda kv: -kv[1])[:6]),
        "longest_sounding_run": dict(sorted(sounding_runs.items(), key=lambda kv: -kv[1])[:8]),
        "longest_sounding_beats": dict(sorted(sounding_beats.items(), key=lambda kv: -kv[1])[:8]),
        "ranges": dict(sorted(ranges.items())),
        "out_of_practical_range": out_of_range,
        "final_bar_pitch_classes": final_pcs,
    }


def midi_evidence(path: Path) -> dict:
    doc = scan_full(path)
    ppq = doc["ppq"]
    tracks = [t for t in doc["tracks"] if t["index"] != 0]
    programs: Counter[int] = Counter()
    per_channel: Counter[int] = Counter()
    tracks_per_channel: Counter[str] = Counter()
    cc: Counter[int] = Counter()
    velocities: set[int] = set()
    notes = 0
    global_notes: dict[tuple[int, int, int], list[tuple[int, int]]] = {}
    ports: Counter[int] = Counter()
    for track in tracks:
        port = track["ports"][0][1] if track["ports"] else 0
        ports[port] += 1
        for _tick, program in track["programs"]:
            programs[program] += 1
        for channel in {n[4] for n in track["notes"]}:
            tracks_per_channel[f"{port + 1}:{channel + 1}"] += 1
        for _tick, _ch, controller, _value in track["ccs"]:
            cc[controller] += 1
        for start, dur, pitch, vel, channel in track["notes"]:
            notes += 1
            velocities.add(vel)
            per_channel[channel + 1] += 1
            global_notes.setdefault((port, channel, pitch), []).append((start, start + dur))
    overlaps = 0
    for spans in global_notes.values():
        spans.sort()
        reach = spans[0][1]
        for start, end in spans[1:]:
            if start < reach:
                overlaps += 1
            reach = max(reach, end)
    tempos = sorted((tick, us) for t in doc["tracks"] for tick, us in t["tempos"])
    return {
        "midi": str(path),
        "tracks": len(doc["tracks"]),
        "notes": notes,
        "ports": {str(k + 1): v for k, v in sorted(ports.items())},
        "programs": dict(sorted(programs.items())),
        "notes_per_channel": dict(sorted(per_channel.items())),
        "tracks_per_channel": dict(sorted(tracks_per_channel.items())),
        "cc_events": dict(sorted(cc.items())),
        "distinct_velocities": len(velocities),
        "velocity_values": sorted(velocities),
        "tempo_points": len(tempos),
        "tempos_bpm": [round(60_000_000 / us, 2) for _tick, us in tempos][:24],
        "overlaps": overlaps,
        "ppq": ppq,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="《未定域》评语验真")
    ap.add_argument("score")
    ap.add_argument("--midi", default=None)
    ap.add_argument("--json", dest="json_out", default=None)
    args = ap.parse_args(argv)
    out = {"score": score_evidence(Path(args.score))}
    if args.midi:
        out["midi"] = midi_evidence(Path(args.midi))
    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

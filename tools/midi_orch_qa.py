#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""管弦乐多端口 MIDI 体检（零依赖、只读）：通道 / 节目 / 端口 / CC 覆盖 / 音域 / 打击乐映射 / 换气。

判据全部读 `tools/orch_map.py` 这一张表 —— 与导出器同源，所以「体检不过」就是
「导出错了」，不是两套口径互相打架。

| 检查 | 判据 | 级别 |
|---|---|---|
| 轨名 | 每条轨都有 track name | error |
| 节目 | 非 conductor 轨有 program change，且等于该乐器的 GM program | error |
| 端口 | 有任何端口元事件时，每条声部轨都要有；`--expect-ports N` 时端口数必须是 N | error |
| 通道 | 每个有音高声部独占 (端口, 通道)；无音高打击乐只在 Channel 10 | error |
| 鼓映射 | 无音高声部的每个音都等于 `orch_map.DRUM_NOTE` | error |
| 音域 | 有音高声部的每个音都在实用音域内 | error |
| 重叠 | 同一 (端口, 通道, 音高) 前一个音没结束又起音 | error |
| 悬音 / 游离 note-off | 配对必须完整 | error |
| 力度 | 1..127；不同力度值的个数 ≥ `--min-velocities` | error |
| 速度 | 第一个速度点在 tick 0；BPM 在 20..400；点数 ≥ `--min-tempo-points` | error |
| CC | 每条声部轨 tick 0 有 CC7 / CC10；有音高轨有 CC1 与 CC11；长音（≥2 拍）内至少一个 CC11 | error |
| 换气 | 木管 / 铜管 / 人声连续发声不超过 `--max-breath-beats` 拍 | error |

用法：
    python tools/midi_orch_qa.py dist/bloom-native/weiding_v2.mid --expect-ports 4
    python tools/midi_orch_qa.py dist/bloom-native/weiding_v2.stems/port1.mid
    python tools/midi_orch_qa.py dist/bloom-native/weiding.mid --json /tmp/v1.json   # v1 会大量报错
退出码：有 error 即 1。
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir import instruments as I          # noqa: E402
from scoreir import work_plan                 # noqa: E402
from tools import orch_map as M               # noqa: E402

MIN_BPM, MAX_BPM = 20.0, 400.0
_FORCES = {pid: key for pid, key, _role in work_plan.FORCES}


def _vlq(data: bytes, i: int) -> tuple[int, int]:
    value = 0
    while True:
        b = data[i]
        i += 1
        value = (value << 7) | (b & 0x7F)
        if not b & 0x80:
            return value, i


def scan_full(path: Path) -> dict:
    """比 `midi_timeline.scan` 多读三样：乐器名、端口元事件、CC 事件。"""
    data = Path(path).read_bytes()
    if data[:4] != b"MThd":
        raise ValueError(f"{path}: not a Standard MIDI File")
    _length, fmt, ntracks, ppq = struct.unpack(">IHHH", data[4:14])
    pos = 14
    tracks = []
    for index in range(ntracks):
        if data[pos:pos + 4] != b"MTrk":
            raise ValueError(f"{path}: bad track chunk at byte {pos}")
        length = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 8 + length
        info = {"index": index, "name": "", "instrument": "", "ports": [], "programs": [],
                "tempos": [], "meters": [], "ccs": [], "notes": [], "stuck": [],
                "orphan_offs": [], "end_tick": 0}
        i, tick, status = 0, 0, None
        open_notes: dict[tuple[int, int], list[tuple[int, int]]] = {}
        while i < len(chunk):
            delta, i = _vlq(chunk, i)
            tick += delta
            info["end_tick"] = max(info["end_tick"], tick)
            b = chunk[i]
            if b == 0xFF:
                kind = chunk[i + 1]
                size, i = _vlq(chunk, i + 2)
                payload = chunk[i:i + size]
                i += size
                if kind == 0x03 and not info["name"]:
                    info["name"] = payload.decode("utf-8", "replace")
                elif kind == 0x04 and not info["instrument"]:
                    info["instrument"] = payload.decode("utf-8", "replace")
                elif kind == 0x21 and payload:
                    info["ports"].append((tick, payload[0]))
                elif kind == 0x51:
                    info["tempos"].append((tick, int.from_bytes(payload, "big")))
                elif kind == 0x58 and payload:
                    info["meters"].append((tick, payload[0], 2 ** payload[1]))
            elif b in (0xF0, 0xF7):
                size, i = _vlq(chunk, i + 1)
                i += size
            else:
                if b & 0x80:
                    status = b
                    i += 1
                high = status & 0xF0
                channel = status & 0x0F
                if high == 0xC0:
                    info["programs"].append((tick, chunk[i]))
                    i += 1
                    continue
                if high == 0xD0:
                    i += 1
                    continue
                first, second = chunk[i], chunk[i + 1]
                i += 2
                if high == 0xB0:
                    info["ccs"].append((tick, channel, first, second))
                    continue
                key = (channel, first)
                if high == 0x90 and second > 0:
                    open_notes.setdefault(key, []).append((tick, second))
                elif high == 0x80 or (high == 0x90 and second == 0):
                    stack = open_notes.get(key)
                    if stack:
                        start, vel = stack.pop(0)
                        info["notes"].append((start, tick - start, first, vel, channel))
                    else:
                        info["orphan_offs"].append((channel, first, tick))
        for (channel, pitch), stack in open_notes.items():
            for start, vel in stack:
                info["stuck"].append((channel, pitch, start, vel))
        tracks.append(info)
    return {"format": fmt, "ppq": ppq, "tracks": tracks}


def _instrument_key(track: dict) -> str:
    if track["instrument"]:
        return track["instrument"]
    pid = track["name"]
    if pid in _FORCES:
        return _FORCES[pid]
    inst = I.resolve(pid)
    return inst.key if inst else ""


def _port_of(track: dict) -> int:
    return track["ports"][0][1] if track["ports"] else 0


def check(path: Path, *, expect_ports: int | None = None, min_velocities: int = 16,
          min_tempo_points: int = 2, max_breath_beats: int = 16) -> dict:
    doc = scan_full(path)
    ppq = doc["ppq"]
    errors: list[str] = []
    warnings: list[str] = []
    tracks = doc["tracks"]
    part_tracks = [t for t in tracks if t["index"] != 0]

    any_port = any(t["ports"] for t in part_tracks)
    ports_seen = sorted({_port_of(t) for t in part_tracks})
    if expect_ports is not None and len(ports_seen) != expect_ports:
        errors.append(f"端口数 {len(ports_seen)} 与期望 {expect_ports} 不符（{ports_seen}）")
    if any_port:
        for t in part_tracks:
            if not t["ports"]:
                errors.append(f"轨 {t['name'] or t['index']} 缺端口元事件")

    # v3 口径：同 (port, channel) 可有多声部共享（同音色），但 program 必须一致
    channel_programs: dict[tuple[int, int], set[int]] = {}
    channel_parts: dict[tuple[int, int], list[str]] = {}
    program_hist: dict[int, int] = {}
    cc_hist = {1: 0, 7: 0, 10: 0, 11: 0}
    velocities: set[int] = set()
    note_count = 0
    ranges: dict[str, list[int]] = {}
    overlaps: list[str] = []
    global_notes: dict[tuple[int, int, int], list[tuple[int, int, str, int]]] = {}
    breath: dict[str, float] = {}

    for track in tracks:
        if not track["name"]:
            errors.append(f"轨 {track['index']} 没有 track name")
        if track["index"] == 0:
            continue
        pid = track["name"]
        key = _instrument_key(track)
        if not key:
            errors.append(f"轨 {pid} 认不出乐器，无法判节目 / 音域")
            continue
        inst = I.BY_KEY.get(key)
        if inst is None:
            errors.append(f"轨 {pid} 的乐器 {key!r} 不在乐器表里")
            continue
        port, channel = _port_of(track), None
        if not track["programs"]:
            errors.append(f"轨 {pid} 没有 program change")
        else:
            for _tick, program in track["programs"]:
                program_hist[program] = program_hist.get(program, 0) + 1
                if not 0 <= program <= 127:
                    errors.append(f"轨 {pid} program {program} 越界")
                elif program != M.program_for(key):
                    errors.append(f"轨 {pid}（{inst.name}）program {program} "
                                  f"应为 {M.program_for(key)}")
        drum = M.drum_note(key)
        channels = {n[4] for n in track["notes"]}
        if len(channels) > 1:
            errors.append(f"轨 {pid} 用了多个通道 {sorted(channels)}")
        channel = next(iter(channels), None)
        if channel is not None:
            if drum is not None and channel != M.DRUM_CHANNEL:
                errors.append(f"轨 {pid}（{inst.name}）是无音高打击乐，却不在 Channel 10"
                              f"（实际 Channel {channel + 1}）")
            if drum is None and channel == M.DRUM_CHANNEL:
                errors.append(f"轨 {pid}（{inst.name}）有音高，却占了 Channel 10")
            # v3 口径：同 (port, channel) 允许多声部共享，只要 program 一致
            cp_key = (port, channel)
            expected_prog = M.program_for(key)
            if cp_key in channel_programs:
                channel_programs[cp_key].add(expected_prog)
                channel_parts[cp_key].append(pid)
            else:
                channel_programs[cp_key] = {expected_prog}
                channel_parts[cp_key] = [pid]
        for start, dur, pitch, vel, ch in track["notes"]:
            note_count += 1
            if not 1 <= vel <= 127:
                errors.append(f"轨 {pid} 音高 {pitch} 力度 {vel} 越界")
            velocities.add(vel)
            if drum is not None:
                if pitch != drum:
                    errors.append(f"轨 {pid} 鼓音高 {pitch} 应为 {drum}")
            else:
                lo, hi = M.practical_range(key)
                span = ranges.setdefault(pid, [pitch, pitch])
                span[0], span[1] = min(span[0], pitch), max(span[1], pitch)
                if not lo <= pitch <= hi:
                    errors.append(f"轨 {pid}（{inst.name}）音高 {pitch} 超出实用音域 {lo}–{hi}")
            global_notes.setdefault((port, ch, pitch), []).append(
                (start, start + dur, pid, M.program_for(key)))
        for _tick, _ch, controller, _value in track["ccs"]:
            if controller in cc_hist:
                cc_hist[controller] += 1
        by_controller: dict[int, list[int]] = {}
        for tick, _ch, controller, _value in track["ccs"]:
            by_controller.setdefault(controller, []).append(tick)
        for controller in (7, 10):
            if 0 not in by_controller.get(controller, []):
                errors.append(f"轨 {pid} 缺 tick 0 的 CC{controller}")
        if drum is None and track["notes"]:
            for controller in (1, 11):
                if not by_controller.get(controller):
                    errors.append(f"轨 {pid} 缺 CC{controller} 曲线")
            cc11 = sorted(by_controller.get(11, []))
            for start, dur, _pitch, _vel, _ch in track["notes"]:
                if dur >= 2 * ppq and not any(start <= t <= start + dur for t in cc11):
                    errors.append(f"轨 {pid} 长音 @{start}（{dur} ticks）内没有 CC11")
                    break
        for ch, pitch, start, _vel in track["stuck"]:
            errors.append(f"轨 {pid} 悬音：通道 {ch} 音高 {pitch} 起于 {start}")
        for ch, pitch, tick in track["orphan_offs"]:
            errors.append(f"轨 {pid} 游离 note-off：通道 {ch} 音高 {pitch} @{tick}")

        if M.needs_breath(key) and track["notes"]:
            spans: list[list[int]] = []
            for start, dur, _p, _v, _c in sorted(track["notes"]):
                end = start + dur
                if spans and start - spans[-1][1] < ppq // 2:
                    spans[-1][1] = max(spans[-1][1], end)
                else:
                    spans.append([start, end])
            longest = max((e - s for s, e in spans), default=0)
            breath[pid] = round(longest / ppq, 2)
            if longest / ppq > max_breath_beats:
                errors.append(f"轨 {pid}（{inst.name}）连续发声 {longest / ppq:.1f} 拍"
                              f"没有换气（上限 {max_breath_beats} 拍）")

    for (port, channel, pitch), spans in global_notes.items():
        spans.sort(key=lambda x: x[0])
        reach = spans[0][1]
        for i in range(1, len(spans)):
            start, end, pid, prog = spans[i]
            if start < reach:
                prev_prog = spans[i - 1][3]
                if prog != prev_prog:
                    # 不同 program 的同音重叠 → 真冲突
                    errors.append(f"Port{port + 1}/Ch{channel + 1} prog{prev_prog}/{prog} "
                                  f"pitch {pitch} 重叠 @{start} （声部 {spans[i-1][2]} vs {pid}）")
                else:
                    # 同 program 组的同音高重叠 → 同音齐奏（合法），记 warning
                    warnings.append(f"Port{port + 1}/Ch{channel + 1} prog{prog} "
                                    f"pitch {pitch} 同音齐奏 @{start} （{spans[i-1][2]} + {pid}）")
            reach = max(reach, end)

    # v3: 同 (port, channel) program 必须一致（同音色共享通道不冲突；不同 program 才冲突）
    for (port, channel), progs in channel_programs.items():
        if len(progs) > 1:
            parts = ", ".join(channel_parts.get((port, channel), []))
            errors.append(f"Port{port + 1}/Ch{channel + 1} program 冲突："
                          f"通道内有 {sorted(progs)} 种 program，声部 {parts}")

    tempos = sorted((tick, us) for t in tracks for tick, us in t["tempos"])
    if not tempos or tempos[0][0] != 0:
        errors.append("没有 tick 0 处的速度点")
    for _tick, us in tempos:
        bpm = 60_000_000 / us
        if not MIN_BPM <= bpm <= MAX_BPM:
            errors.append(f"速度 {bpm:.1f} BPM 超出 {MIN_BPM}..{MAX_BPM}")
    if len(tempos) < min_tempo_points:
        errors.append(f"速度点只有 {len(tempos)} 个，少于要求的 {min_tempo_points} 个")
    if len(velocities) < min_velocities:
        errors.append(f"不同力度值只有 {len(velocities)} 个，少于要求的 {min_velocities} 个")

    # 真 program 冲突重叠 + 同音齐奏 warning 的总数（供 report）
    overlap_errors = sum(1 for e in errors if "重叠" in e)
    unison_warnings = sum(1 for w in warnings if "同音齐奏" in w)

    return {
        "file": str(path),
        "format": doc["format"], "ppq": ppq, "tracks": len(tracks),
        "notes": note_count,
        "ports": ports_seen,
        "channels": sorted({(n[4] + 1) for t in part_tracks for n in t["notes"]}),
        "programs": dict(sorted(program_hist.items())),
        "cc_events": cc_hist,
        "cc_total": sum(cc_hist.values()),
        "distinct_velocities": len(velocities),
        "velocity_values": sorted(velocities),
        "tempo_points": len(tempos),
        "tempos_bpm": [round(60_000_000 / us, 2) for _tick, us in tempos][:24],
        "ranges": {pid: span for pid, span in sorted(ranges.items())},
        "overlaps": overlap_errors + unison_warnings,
        "overlap_errors": overlap_errors,
        "unison_warnings": unison_warnings,
        "breath_beats": dict(sorted(breath.items())),
        "errors": errors, "warnings": warnings,
        "ok": not errors,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="管弦乐多端口 MIDI 体检")
    ap.add_argument("target", help="单个 .mid")
    ap.add_argument("--expect-ports", type=int, default=None)
    ap.add_argument("--min-velocities", type=int, default=16)
    ap.add_argument("--min-tempo-points", type=int, default=2)
    ap.add_argument("--max-breath-beats", type=int, default=16)
    ap.add_argument("--json", dest="json_out", default=None)
    args = ap.parse_args(argv)

    report = check(Path(args.target), expect_ports=args.expect_ports,
                   min_velocities=args.min_velocities,
                   min_tempo_points=args.min_tempo_points,
                   max_breath_beats=args.max_breath_beats)
    state = "OK" if report["ok"] else "FAIL"
    print(f"[{state}] {Path(report['file']).name}  tracks={report['tracks']} "
          f"notes={report['notes']} ports={report['ports']} "
          f"CC={report['cc_events']} 力度档={report['distinct_velocities']} "
          f"速度点={report['tempo_points']} 重叠={report['overlaps']}")
    for line in report["errors"][:12]:
        print(f"       ERROR {line}")
    if len(report["errors"]) > 12:
        print(f"       ... 另有 {len(report['errors']) - 12} 条 error")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

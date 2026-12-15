#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MIDI 解析（零依赖、只读）：note-on/off 时间线、轨道元信息与配对异常。

`scan(path)` 返回每个轨的：
- name / programs / tempos / meters（元信息）
- notes：配对后的 `(起始 tick, 持续 tick, 音高, 力度, 通道)`
- stuck：没有 note-off 的 note-on（悬音）
- orphan_offs：没有 note-on 的 note-off
- overlaps：同一通道同一音高在前一个音还没结束时又起音（卡音风险）

`timeline(path)` 是它的扁平排序版本，用于拆前/拆后的等价性比对：
`(轨序, 通道, 音高, 起始 tick, 持续 tick, 力度)` —— 音高、起点、时值、力度全在里面。

用法：
    python tools/midi_timeline.py dump a.mid
    python tools/midi_timeline.py compare a.mid b.mid
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

Note = tuple[int, int, int, int, int, int]   # track, channel, pitch, start, duration, velocity


def _vlq(data: bytes, i: int) -> tuple[int, int]:
    value = 0
    while True:
        b = data[i]
        i += 1
        value = (value << 7) | (b & 0x7F)
        if not b & 0x80:
            return value, i


def scan(path: Path) -> dict:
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
        info = {"index": index, "name": "", "programs": [], "tempos": [], "meters": [],
                "notes": [], "stuck": [], "orphan_offs": [], "overlaps": [],
                "end_tick": 0}
        i, tick, status = 0, 0, None
        open_notes: dict[tuple[int, int], list[tuple[int, int]]] = {}
        while i < len(chunk):
            delta, i = _vlq(chunk, i)
            tick += delta
            info["end_tick"] = max(info["end_tick"], tick)
            b = chunk[i]
            if b == 0xFF:
                kind = chunk[i + 1]
                length_meta, i = _vlq(chunk, i + 2)
                payload = chunk[i:i + length_meta]
                i += length_meta
                if kind == 0x03 and not info["name"]:
                    info["name"] = payload.decode("utf-8", "replace")
                elif kind == 0x51:
                    info["tempos"].append((tick, int.from_bytes(payload, "big")))
                elif kind == 0x58 and payload:
                    info["meters"].append((tick, payload[0], 2 ** payload[1]))
            elif b in (0xF0, 0xF7):
                length_sysex, i = _vlq(chunk, i + 1)
                i += length_sysex
            else:
                if b & 0x80:
                    status = b
                    i += 1
                high = status & 0xF0
                if high in (0xC0, 0xD0):
                    if high == 0xC0:
                        info["programs"].append((tick, chunk[i]))
                    i += 1
                    continue
                pitch, velocity = chunk[i], chunk[i + 1]
                i += 2
                channel = status & 0x0F
                key = (channel, pitch)
                if high == 0x90 and velocity > 0:
                    stack = open_notes.setdefault(key, [])
                    if stack:
                        info["overlaps"].append((channel, pitch, tick, stack[-1][0]))
                    stack.append((tick, velocity))
                elif high == 0x80 or (high == 0x90 and velocity == 0):
                    stack = open_notes.get(key)
                    if stack:
                        start, vel = stack.pop(0)
                        info["notes"].append((start, tick - start, pitch, vel, channel))
                    else:
                        info["orphan_offs"].append((channel, pitch, tick))
        for (channel, pitch), stack in open_notes.items():
            for start, vel in stack:
                info["stuck"].append((channel, pitch, start, vel))
        tracks.append(info)
    return {"format": fmt, "ppq": ppq, "tracks": tracks}


def timeline(path: Path) -> tuple[list[Note], int]:
    """排序后的音符表 + ppq。"""
    doc = scan(path)
    notes: list[Note] = []
    for track in doc["tracks"]:
        for start, duration, pitch, velocity, channel in track["notes"]:
            notes.append((track["index"], channel, pitch, start, duration, velocity))
    return sorted(notes), doc["ppq"]


def compare(a: Path, b: Path, limit: int = 5) -> dict:
    notes_a, ppq_a = timeline(a)
    notes_b, ppq_b = timeline(b)
    identical = notes_a == notes_b and ppq_a == ppq_b
    diffs = []
    if not identical:
        set_b = set(notes_b)
        set_a = set(notes_a)
        for note in [n for n in notes_a if n not in set_b][:limit]:
            diffs.append({"side": "a", "note": list(note)})
        for note in [n for n in notes_b if n not in set_a][:limit]:
            diffs.append({"side": "b", "note": list(note)})
    return {
        "identical": identical,
        "ppq": [ppq_a, ppq_b],
        "notes": [len(notes_a), len(notes_b)],
        "diffs": diffs,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="MIDI note-on/off 时间线：导出与等价性比对")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump"); d.add_argument("midi")
    c = sub.add_parser("compare"); c.add_argument("a"); c.add_argument("b")
    args = ap.parse_args(argv)
    if args.cmd == "dump":
        notes, ppq = timeline(Path(args.midi))
        print(json.dumps({"ppq": ppq, "notes": [list(n) for n in notes]}, ensure_ascii=False))
        return 0
    result = compare(Path(args.a), Path(args.b))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

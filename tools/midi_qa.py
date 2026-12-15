#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MIDI 交付物体检（零依赖、只读）：轨名、GM program、力度、乐章 tempo、卡音/悬音、manifest 对照。

每条检查都对应一个可观察的失败模式：

| 检查 | 判据 | 级别 |
|---|---|---|
| 轨名 | 每条轨都有 track name 元事件 | error |
| GM program | 除 conductor 外每条轨都有 program change，且 0..127 | error |
| 力度 | note-on 力度落在 1..127 | error |
| tempo | 第一个 tempo 在 tick 0；BPM 在 20..400；速度点数与 manifest 一致 | error |
| 悬音 | 有 note-on 却没有配对的 note-off | error |
| 游离 note-off | 有 note-off 却没有配对的 note-on | error |
| 同音重叠 | 同一通道同一音高在前一个音未结束时又起音 | warning（听感保留的既有现象） |
| manifest | 轨数、音符数与 manifest.json 一致 | error |

用法：
    python tools/midi_qa.py dist/bloom-native
    python tools/midi_qa.py dist/bloom-native --json qa.json
    python tools/midi_qa.py some.mid
退出码：有 error 即 1；只有 warning 时 0（warning 照样写进报告）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from midi_timeline import scan  # noqa: E402

SCHEMA = 1
MIN_BPM, MAX_BPM = 20.0, 400.0


def check(path: Path, expected: dict | None = None) -> dict:
    doc = scan(path)
    errors: list[str] = []
    warnings: list[str] = []
    tracks = doc["tracks"]

    for track in tracks:
        if not track["name"]:
            errors.append(f"轨 {track['index']} 没有 track name")
        if track["index"] == 0:
            continue                      # conductor 轨只放速度/拍号/标题
        if not track["programs"]:
            errors.append(f"轨 {track['index']}（{track['name']}）没有 GM program change")
        for _tick, program in track["programs"]:
            if not 0 <= program <= 127:
                errors.append(f"轨 {track['index']} program {program} 越界")

    note_count = 0
    for track in tracks:
        note_count += len(track["notes"])
        for _start, _duration, pitch, velocity, _channel in track["notes"]:
            if not 1 <= velocity <= 127:
                errors.append(f"轨 {track['index']} 音高 {pitch} 力度 {velocity} 越界")
        for channel, pitch, start, _vel in track["stuck"]:
            errors.append(f"轨 {track['index']} 悬音：通道 {channel} 音高 {pitch} 起于 {start} 无 note-off")
        for channel, pitch, tick in track["orphan_offs"]:
            errors.append(f"轨 {track['index']} 游离 note-off：通道 {channel} 音高 {pitch} @{tick}")
        if track["overlaps"]:
            warnings.append(
                f"轨 {track['index']}（{track['name']}）同音重叠 {len(track['overlaps'])} 处"
                f"，例如通道 {track['overlaps'][0][0]} 音高 {track['overlaps'][0][1]} "
                f"@{track['overlaps'][0][2]}")

    tempos = [(tick, us) for track in tracks for tick, us in track["tempos"]]
    tempos.sort()
    bpm = [round(60_000_000 / us, 3) for _tick, us in tempos]
    if not tempos or tempos[0][0] != 0:
        errors.append("没有 tick 0 处的 tempo")
    for value in bpm:
        if not MIN_BPM <= value <= MAX_BPM:
            errors.append(f"tempo {value} BPM 超出 {MIN_BPM}..{MAX_BPM}")

    result = {
        "file": str(path),
        "format": doc["format"],
        "ppq": doc["ppq"],
        "tracks": len(tracks),
        "notes": note_count,
        "tempo_changes": len(tempos),
        "tempos": bpm[:16],
        "named_tracks": sum(1 for t in tracks if t["name"]),
        "overlaps": sum(len(t["overlaps"]) for t in tracks),
        "errors": errors,
        "warnings": warnings,
    }
    if expected is not None:
        for field in ("tracks", "notes", "tempo_changes"):
            if field in expected and expected[field] != result[field]:
                errors.append(f"manifest 不一致：{field} 期望 {expected[field]}，实际 {result[field]}")
    result["ok"] = not errors
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="MIDI 交付物体检")
    ap.add_argument("target", help="dist 目录（含 manifest.json）或单个 .mid")
    ap.add_argument("--json", dest="json_out", default=None, help="报告写到这个 JSON")
    args = ap.parse_args(argv)

    target = Path(args.target)
    reports = []
    if target.is_dir():
        manifest_path = target / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
        expected = {}
        for entry in manifest.get("suites", []):
            expected[entry["file"]] = entry
            expected[Path(entry["file"]).name] = entry
        files = sorted(target.glob("*.mid"))
        for path in files:
            reports.append(check(path, expected.get(path.name)))
    else:
        reports.append(check(target))

    failed = 0
    for report in reports:
        state = "OK" if report["ok"] else "FAIL"
        print(f"[{state}] {Path(report['file']).name}  tracks={report['tracks']} "
              f"notes={report['notes']} tempos={report['tempo_changes']} "
              f"命名轨={report['named_tracks']}/{report['tracks']} 同音重叠={report['overlaps']}")
        for line in report["errors"][:8]:
            print(f"       ERROR {line}")
        for line in report["warnings"][:4]:
            print(f"       WARN  {line}")
        failed += 0 if report["ok"] else 1

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"schema": SCHEMA, "reports": reports}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print(f"midi_qa: {len(reports)} 个文件，{failed} 个有 error，"
          f"{sum(len(r['warnings']) for r in reports)} 条 warning")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

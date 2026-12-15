#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bloom-scores 14 套件 → 原生 MIDI 全量重出，并与既有成品逐套件对账。

零依赖（只用标准库），不调用 MuseScore。三段流水 per suite：

    python compositions/<name>.py                       # 生成 artifacts/<name>/score.txt
    python -m scoreir.cli compile <score.txt> --system orchestra --out <name>.json
    python -m scoreir.cli midi <name>.json -o <name>.mid

新导出的 MIDI 与 bloom-scores/suites/<套件>/*.mid 用**同一套统计口径**解析
（轨数 / 音符数 / 时长 / tempo），差异写进 `artifacts/bloom-midi-audit.json`。
bloom-scores 只读：只以 "rb" 打开既有 .mid，不写、不覆盖、不重排。

统计口径（两边的 MIDI 都走 `midi_stats`）：
- tracks   MTrk 块数（含 conductor 轨）
- notes    note-on 且 velocity > 0 的事件数
- duration 按 tempo map 积分到全谱最后一个事件的 tick，换算成秒
- tempo    tick 0 处的速度（quarter-note BPM）；多乐章另记 tempo_changes 与全部速度点
- end_tick 全谱最后一个事件（含 note-off / end-of-track）的 tick

用法：
    python tools/bloom_midi_audit.py --bloom-repo ../bloom-scores
    python tools/bloom_midi_audit.py --only 承,衡 --skip-generate
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "corpus" / "bloom_scores_manifest.json"
SCHEMA = 1
PPQ = 480
STAGE_TIMEOUT = 3600

STATS_DEFINITION = {
    "tracks": "MTrk 块数（含 conductor 轨）",
    "notes": "note-on 且 velocity > 0 的事件数",
    "duration_seconds": "按 tempo map 积分到全谱最后一个事件 tick 的秒数",
    "tempo_bpm": "tick 0 处的速度，单位是四分音符 BPM",
    "tempo_changes": "全谱速度元事件个数",
    "end_tick": "全谱最后一个事件（note-off / end-of-track）的 tick",
    "expected_ticks": "谱面全长：各乐章小节数 × 该乐章拍号的 ticks，ppq=480",
}


# --------------------------------------------------------------------------
# SMF 解析（只读）
# --------------------------------------------------------------------------

def _vlq(data: bytes, i: int) -> tuple[int, int]:
    value = 0
    while True:
        b = data[i]
        i += 1
        value = (value << 7) | (b & 0x7F)
        if not b & 0x80:
            return value, i


def _scan_track(track: bytes) -> list[tuple]:
    """返回 [(tick, kind, ...)]；kind 为 meta / chan / sysex。"""
    i, tick, status, out = 0, 0, None, []
    while i < len(track):
        delta, i = _vlq(track, i)
        tick += delta
        b = track[i]
        if b == 0xFF:
            meta_kind = track[i + 1]
            length, i = _vlq(track, i + 2)
            out.append((tick, "meta", meta_kind, track[i:i + length]))
            i += length
        elif b in (0xF0, 0xF7):
            length, i = _vlq(track, i + 1)
            out.append((tick, "sysex", b, track[i:i + length]))
            i += length
        else:
            if b & 0x80:
                status = b
                i += 1
            high = status & 0xF0
            if high in (0xC0, 0xD0):
                out.append((tick, "chan", status, track[i], 0))
                i += 1
            else:
                out.append((tick, "chan", status, track[i], track[i + 1]))
                i += 2
    return out


def _seconds(tempo_map: list[tuple[int, int]], end_tick: int, ppq: int) -> float:
    """tempo_map = [(tick, 微秒/四分音符)]，按 tick 升序；积分到 end_tick。"""
    total = 0.0
    for idx, (tick, us) in enumerate(tempo_map):
        stop = tempo_map[idx + 1][0] if idx + 1 < len(tempo_map) else end_tick
        stop = min(stop, end_tick)
        if stop > tick:
            total += (stop - tick) * us / ppq / 1_000_000
    return total


def midi_stats(path: Path) -> dict:
    """一套口径读一个 .mid：新导出的和 bloom-scores 既有的都走这里。"""
    data = path.read_bytes()
    if data[:4] != b"MThd":
        raise ValueError(f"{path}: not a Standard MIDI File")
    _length, fmt, ntracks, ppq = struct.unpack(">IHHH", data[4:14])
    pos = 14
    tracks = []
    for _ in range(ntracks):
        if data[pos:pos + 4] != b"MTrk":
            raise ValueError(f"{path}: bad track chunk at byte {pos}")
        length = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        tracks.append(data[pos + 8:pos + 8 + length])
        pos += 8 + length

    notes = 0
    end_tick = 0
    tempo_events: list[tuple[int, int]] = []
    meters: list[tuple[int, int, int]] = []
    track_ends: list[tuple[int, str]] = []
    for track in tracks:
        name = ""
        last = 0
        for ev in _scan_track(track):
            tick = ev[0]
            last = max(last, tick)
            if ev[1] == "meta":
                if ev[2] == 0x51:
                    tempo_events.append((tick, int.from_bytes(ev[3], "big")))
                elif ev[2] == 0x58:
                    meters.append((tick, ev[3][0], 2 ** ev[3][1]))
                elif ev[2] == 0x03 and not name:
                    name = ev[3].decode("utf-8", "replace")
            elif ev[1] == "chan":
                status = ev[2]
                if (status & 0xF0) == 0x90 and ev[4] > 0:
                    notes += 1
        end_tick = max(end_tick, last)
        track_ends.append((last, name))

    tempo_map = sorted(tempo_events) or [(0, 500_000)]
    if tempo_map[0][0] != 0:
        tempo_map.insert(0, (0, 500_000))
    ordered_ends = sorted(t for t, _ in track_ends)
    median = ordered_ends[len(ordered_ends) // 2] if ordered_ends else 0
    longest = max(track_ends, key=lambda item: item[0])[1] if track_ends else ""
    return {
        "path": str(path),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "format": fmt,
        "ppq": ppq,
        "tracks": ntracks,
        "notes": notes,
        "end_tick": end_tick,
        "duration_seconds": round(_seconds(tempo_map, end_tick, ppq), 3),
        "tempo_bpm": round(60_000_000 / tempo_map[0][1], 3),
        "tempo_changes": len(tempo_events),
        "tempos": [[tick, round(60_000_000 / us, 3)] for tick, us in sorted(tempo_events)][:16],
        "meters": [[tick, num, den] for tick, num, den in sorted(meters)][:16],
        "median_track_end_tick": median,
        "longest_track": longest,
    }


# --------------------------------------------------------------------------
# 谱面期望长度
# --------------------------------------------------------------------------

def _ticks_per_bar(time_signature: str, ppq: int = PPQ) -> Fraction:
    try:
        num, den = (int(x) for x in time_signature.split("/"))
    except ValueError:
        return Fraction(4 * ppq)
    if den <= 0:
        return Fraction(4 * ppq)
    return Fraction(num * 4 * ppq, den)


def score_summary(score_path: Path) -> tuple[int | None, dict]:
    """读谱面文本：算谱面全长（ticks），并数出"小节时值与拍号不符"的声部。

    导出长度对不上全长，就说明导出器或谱面时值有问题 —— 不能只看"和旧成品像不像"。
    """
    parts: list[str] = []
    movements: list[dict] = []
    time_header = "4/4"
    bars_by_part: dict[str, list[Fraction]] = {}
    unparsable_d = 0
    current: str | None = None
    acc = Fraction(0)
    with score_path.open(encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if s == "|":
                if current is not None:
                    bars_by_part.setdefault(current, []).append(acc)
                acc = Fraction(0)
            elif s.startswith("# parts:"):
                parts = [p.strip() for p in s.split(":", 1)[1].split(",") if p.strip()]
            elif s.startswith("# part:"):
                current = s.split(":", 1)[1].strip()
            elif s.startswith("# time:"):
                time_header = s.split(":", 1)[1].strip()
            elif s.startswith("# movements:"):
                for row in s.split(":", 1)[1].split(";"):
                    cols = [c.strip() for c in row.split("|")]
                    if len(cols) < 6:
                        continue
                    try:
                        start = int(cols[5])
                    except ValueError:
                        continue
                    movements.append({"index": cols[0], "label": cols[1], "key": cols[2],
                                      "time": cols[3], "tempo": cols[4], "start_bar": start})
            elif s and not s.startswith("#"):
                for token in re.findall(r"\bd=(\S+)", s):
                    try:
                        acc += Fraction(token)
                    except (ValueError, ZeroDivisionError):
                        unparsable_d += 1

    barlines = sum(len(v) for v in bars_by_part.values())
    detail: dict = {"parts": len(parts), "barlines": barlines, "movements": movements}
    if unparsable_d:
        detail["unparsable_d"] = unparsable_d
    if not parts or not barlines:
        return None, {**detail, "reason": "score has no # parts header or no barlines"}
    if barlines % len(parts):
        return None, {**detail, "reason": f"{barlines} barlines not divisible by {len(parts)} parts"}
    total_bars = barlines // len(parts)
    detail["total_bars"] = total_bars

    def bar_length(bar: int) -> Fraction:
        """该小节应占的全音符数：num/den。"""
        meter = time_header
        for mv in movements:
            if mv["start_bar"] <= bar:
                meter = mv["time"]
        num, den = (int(x) for x in meter.split("/")) if "/" in meter else (4, 4)
        return Fraction(num, den) if den else Fraction(1)

    mismatch_parts: dict[str, dict[str, int]] = {}
    mismatch_bars = 0
    for part, bars in bars_by_part.items():
        counts: dict[str, int] = {}
        for index, dur in enumerate(bars):
            expected = bar_length(index)
            if dur != expected:
                counts[f"{expected}→{dur}"] = counts.get(f"{expected}→{dur}", 0) + 1
                mismatch_bars += 1
        if counts:
            mismatch_parts[part] = counts
    detail["bar_duration_mismatch"] = {
        "parts": len(mismatch_parts),
        "bars": mismatch_bars,
        "examples": [{"part": p, "expected→got": c} for p, c in
                     sorted(mismatch_parts.items(), key=lambda kv: -sum(kv[1].values()))[:6]],
    }

    if not movements:
        return int(total_bars * _ticks_per_bar(time_header)), detail
    total = Fraction(0)
    for idx, mv in enumerate(movements):
        start = mv["start_bar"]
        end = movements[idx + 1]["start_bar"] if idx + 1 < len(movements) else total_bars
        if end < start:
            return None, {**detail, "reason": f"movement {mv['index']} has a negative span"}
        total += (end - start) * _ticks_per_bar(mv["time"])
    return int(total), detail


# --------------------------------------------------------------------------
# 流水
# --------------------------------------------------------------------------

def run_stage(stage_id: str, cmd: list[str]) -> dict:
    started = time.time()
    try:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                              timeout=STAGE_TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"id": stage_id, "status": "failed", "exit_code": None,
                "seconds": round(time.time() - started, 2),
                "cmd": " ".join(cmd), "reason": f"timeout after {STAGE_TIMEOUT}s"}
    result = {"id": stage_id, "status": "ok" if proc.returncode == 0 else "failed",
              "exit_code": proc.returncode, "seconds": round(time.time() - started, 2),
              "cmd": " ".join(cmd)}
    if proc.returncode != 0:
        # 失败原因原样留证，不吞。
        result["reason"] = (proc.stderr or proc.stdout or "").strip()[-2000:]
    else:
        # CLI 的最后一行是 JSON 结果（nodes / tracks / pitchless_notes 等），原样留档。
        for line in reversed((proc.stdout or "").splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    result["json"] = json.loads(line)
                except ValueError:
                    pass
                break
    return result


def bloom_midi(bloom_repo: Path, suite: str) -> tuple[Path | None, str]:
    d = bloom_repo / "suites" / suite
    if not d.is_dir():
        return None, f"missing suite directory: {d}"
    mids = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() == ".mid")
    if len(mids) != 1:
        return None, f"expected exactly 1 .mid in {d}, found {len(mids)}"
    return mids[0], ""


def audit_suite(suite: str, generator: str, mapping: str, bloom_repo: Path,
                skip_generate: bool) -> dict:
    stem = Path(generator).stem
    work = ROOT / "artifacts" / stem
    score_txt = work / "score.txt"
    bundle_json = work / f"{stem}.json"
    mid_path = work / f"{stem}.mid"
    entry: dict = {"suite": suite, "generator": generator, "mapping": mapping,
                   "status": "ok", "stages": []}
    started = time.time()

    if skip_generate and score_txt.is_file():
        entry["stages"].append({"id": "generate", "status": "skipped",
                                "reason": "--skip-generate: reusing existing score.txt"})
    else:
        result = run_stage("generate", [sys.executable, generator])
        entry["stages"].append(result)
        if result["status"] != "ok":
            return _fail(entry, started, "generate", result.get("reason", ""))
    if not score_txt.is_file():
        return _fail(entry, started, "generate", f"generator did not write {score_txt}")

    result = run_stage("compile", [sys.executable, "-m", "scoreir.cli", "compile",
                                   str(score_txt.relative_to(ROOT)), "--system", "orchestra",
                                   "--out", str(bundle_json.relative_to(ROOT))])
    entry["stages"].append(result)
    if result["status"] != "ok":
        return _fail(entry, started, "compile", result.get("reason", ""))

    result = run_stage("midi", [sys.executable, "-m", "scoreir.cli", "midi",
                                str(bundle_json.relative_to(ROOT)),
                                "-o", str(mid_path.relative_to(ROOT))])
    entry["stages"].append(result)
    if result["status"] != "ok":
        return _fail(entry, started, "midi", result.get("reason", ""))
    if not mid_path.is_file():
        return _fail(entry, started, "midi", f"exporter did not write {mid_path}")

    try:
        entry["new"] = midi_stats(mid_path)
        entry["new"]["path"] = str(mid_path.relative_to(ROOT))
    except Exception as exc:  # 解析失败也是失败，不吞
        return _fail(entry, started, "stats", f"{type(exc).__name__}: {exc}")

    expected, detail = score_summary(score_txt)
    entry["expected_ticks"] = expected
    entry["score"] = detail
    remarks: list[str] = []
    if expected is None:
        remarks.append(f"谱面期望长度无法计算：{detail.get('reason', '')}")
    elif entry["new"]["end_tick"] != expected:
        remarks.append(
            f"新导出长度 {entry['new']['end_tick']} ticks 与谱面全长 {expected} ticks 不一致"
            f"（最长轨 {entry['new']['longest_track']}）")
    else:
        remarks.append("新导出长度与谱面全长一致")
    mismatch = detail.get("bar_duration_mismatch") or {}
    if mismatch.get("bars"):
        remarks.append(
            f"谱面有 {mismatch['parts']} 个声部共 {mismatch['bars']} 个小节的时值与拍号不符"
            f"（谱面生成侧问题，导出按小节定位，不带偏后面的音）")
    pitchless = (result.get("json") or {}).get("pitchless_notes") or 0
    entry["pitchless_notes"] = pitchless
    if pitchless:
        remarks.append(f"IR 里有 {pitchless} 个没有音高的 note 节点，已按休止写出")
    entry["remarks"] = remarks

    path, reason = bloom_midi(bloom_repo, suite)
    if path is None:
        entry["bloom"] = None
        entry["bloom_error"] = reason
        entry["remarks"].append(f"既有成品缺失：{reason}")
    else:
        try:
            stats = midi_stats(path)
            stats["path"] = str(path.relative_to(bloom_repo))
            entry["bloom"] = stats
            entry["diff"] = diff_stats(entry["new"], stats, expected)
        except Exception as exc:
            entry["bloom"] = None
            entry["bloom_error"] = f"{type(exc).__name__}: {exc}"
            entry["remarks"].append(f"既有成品解析失败：{entry['bloom_error']}")

    entry["seconds"] = round(time.time() - started, 2)
    return entry


def _fail(entry: dict, started: float, stage: str, reason: str) -> dict:
    entry["status"] = "failed"
    entry["error"] = {"stage": stage, "reason": reason}
    entry["seconds"] = round(time.time() - started, 2)
    return entry


def diff_stats(new: dict, bloom: dict, expected: int | None) -> dict:
    fields = ("tracks", "notes", "duration_seconds", "tempo_bpm", "tempo_changes", "end_tick")
    diff = {f: {"new": new[f], "bloom": bloom[f], "delta": round(new[f] - bloom[f], 3)}
            for f in fields}
    diff["identical"] = all(new[f] == bloom[f] for f in ("tracks", "notes", "duration_seconds", "tempo_bpm"))
    if expected:
        diff["bloom_coverage"] = round(bloom["end_tick"] / expected, 4)
        diff["new_coverage"] = round(new["end_tick"] / expected, 4)
    return diff


def git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="bloom-scores 套件 → 原生 MIDI 重出 + 对账")
    ap.add_argument("--bloom-repo", default=str(ROOT.parent / "bloom-scores"),
                    help="bloom-scores 仓库路径（只读），默认同级目录")
    ap.add_argument("--out", default=str(ROOT / "artifacts" / "bloom-midi-audit.json"))
    ap.add_argument("--only", default=None, help="逗号分隔的套件名，只跑这些")
    ap.add_argument("--skip-generate", action="store_true",
                    help="已有 artifacts/<name>/score.txt 时跳过生成阶段")
    args = ap.parse_args(argv)

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = [(name, gen, "mapped") for name, gen in manifest.get("mapped", {}).items()]
    entries += [(name, gen, "probable_pending_verification")
                for name, gen in manifest.get("probable_pending_verification", {}).items()]
    only = {s.strip() for s in args.only.split(",")} if args.only else None
    if only:
        entries = [e for e in entries if e[0] in only]

    bloom_repo = Path(args.bloom_repo).resolve()
    report = {
        "schema": SCHEMA,
        "tool": "tools/bloom_midi_audit.py",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repo_commit": git_commit(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "manifest": str(MANIFEST.relative_to(ROOT)),
        "bloom_repo": str(bloom_repo),
        "bloom_repo_readonly": True,
        "stats_definition": STATS_DEFINITION,
        "suites": [],
    }

    for suite, generator, mapping in entries:
        print(f"== {suite}  ({generator})", flush=True)
        entry = audit_suite(suite, generator, mapping, bloom_repo, args.skip_generate)
        report["suites"].append(entry)
        if entry["status"] != "ok":
            print(f"   FAILED at {entry['error']['stage']}: {entry['error']['reason'][:400]}", flush=True)
            continue
        new, bloom = entry["new"], entry.get("bloom")
        line = (f"   new: tracks={new['tracks']} notes={new['notes']} "
                f"dur={new['duration_seconds']}s tempo={new['tempo_bpm']} bytes={new['bytes']}")
        print(line, flush=True)
        if bloom:
            print(f"   bloom: tracks={bloom['tracks']} notes={bloom['notes']} "
                  f"dur={bloom['duration_seconds']}s tempo={bloom['tempo_bpm']} bytes={bloom['bytes']}",
                  flush=True)
        for remark in entry["remarks"]:
            print(f"   ! {remark}", flush=True)

    ok = [s for s in report["suites"] if s["status"] == "ok"]
    report["summary"] = {
        "suites": len(report["suites"]),
        "ok": len(ok),
        "failed": len(report["suites"]) - len(ok),
        "identical_stats": sum(1 for s in ok if s.get("diff", {}).get("identical")),
        "with_bloom": sum(1 for s in ok if s.get("bloom")),
        "seconds": round(sum(s.get("seconds", 0) for s in report["suites"]), 2),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"audit: {out}  {json.dumps(report['summary'], ensure_ascii=False)}")
    return 1 if report["summary"]["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

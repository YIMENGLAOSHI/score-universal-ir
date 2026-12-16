#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bloom-scores 14 套件 → 原生 MIDI 全量重出，并与既有成品逐套件对账。

零依赖（只用标准库），不调用 MuseScore。每套件五段流水：

    python compositions/<name>.py                       # 生成 artifacts/<name>/score.txt
    tools/score_fix_bars.py                             # 欠拍小节补休止 → score.fixed.txt
    tools/score_split_bars.py                           # 超拍小节按小节线拆开 → score.split.txt
    python -m scoreir.cli compile <score.split.txt> --system orchestra --out <name>.json
    python -m scoreir.cli midi <name>.json -o <name>.mid

编译的是拆完的谱面；拆开只加连线续段与 late/at 标注，不移动、不改写任何音符，
所以拆前拆后的 note-on/off 时间线必须逐音符一致 —— 不一致就判该套件失败，不硬改。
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
    python tools/bloom_midi_audit.py --dist dist/bloom-native        # 同时产出可交付 MIDI
    python tools/bloom_midi_audit.py --native 未定域=compositions/weiding.py \
        --dist dist/bloom-native --merge-dist                       # 原生套件并入已有 manifest
    python tools/bloom_midi_audit.py --only 未定域v2 \
        --native 未定域v2=compositions/weiding_v2.py \
        --exporter tools.midi_orchestra --stems \
        --dist dist/bloom-native --merge-dist                       # 多端口导出 + 分端口 stem
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from score_fix_bars import fix_score  # noqa: E402
from score_lint import _bar_length, lint, parse_score  # noqa: E402
from score_split_bars import split_score  # noqa: E402
from midi_timeline import compare as midi_compare  # noqa: E402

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

def expected_ticks(score) -> int:
    """谱面全长（ticks）：各乐章小节数 × 该乐章拍号，ppq=480。

    导出长度对不上这个数，就说明导出器或谱面时值有问题 —— 不能只看"和旧成品像不像"。
    """
    total_bars = score.total_bars()
    if not score.movements:
        return int(total_bars * _bar_length(score.time) * 4 * PPQ)
    total = Fraction(0)
    for idx, mv in enumerate(score.movements):
        start = mv["start_bar"]
        end = score.movements[idx + 1]["start_bar"] if idx + 1 < len(score.movements) else total_bars
        if end > start:
            total += (end - start) * _bar_length(mv["time"]) * 4 * PPQ
    return int(total)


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
                skip_generate: bool, dist_dir: Path | None = None,
                exporter: str = "scoreir.cli midi", stems: bool = False) -> dict:
    stem = Path(generator).stem
    work = ROOT / "artifacts" / stem
    score_txt = work / "score.txt"
    fixed_txt = work / "score.fixed.txt"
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

    # 欠拍小节补休止：只加行，不动任何音符。
    try:
        score = parse_score(score_txt)
        fixed_text, fix_report = fix_score(score)
        fixed_txt.write_text(fixed_text, encoding="utf-8")
        entry["stages"].append({"id": "fix-bars", "status": "ok",
                                "added_rests": fix_report["added_rests"]["bars"],
                                "unfixable_over": fix_report["unfixable_over"]["bars"],
                                "out": str(fixed_txt.relative_to(ROOT))})
    except Exception as exc:
        return _fail(entry, started, "fix-bars", f"{type(exc).__name__}: {exc}")

    # 超拍小节按小节线拆开：跨线音符切成连线续段，线后起音的事件标注 late/at。
    split_txt = work / "score.split.txt"
    try:
        split_text, split_report = split_score(fixed_txt)
        split_txt.write_text(split_text, encoding="utf-8")
        entry["stages"].append({"id": "split-bars", "status": "ok",
                                "split_notes": split_report["split_notes"],
                                "late_events": split_report["late_events"],
                                "continuation_lines": split_report["continuation_lines"],
                                "out": str(split_txt.relative_to(ROOT))})
    except Exception as exc:
        return _fail(entry, started, "split-bars", f"{type(exc).__name__}: {exc}")

    # 拆前 MIDI：只用于等价性验证（拆前后 note-on/off 时间线必须完全一致）。
    pre_mid: Path | None = None
    if split_report["changed"]:
        pre_bundle = work / f"{stem}.presplit.json"
        pre_mid = work / f"{stem}.presplit.mid"
        result = run_stage("compile-presplit", [sys.executable, "-m", "scoreir.cli", "compile",
                                                str(fixed_txt.relative_to(ROOT)), "--system",
                                                "orchestra", "--out",
                                                str(pre_bundle.relative_to(ROOT))])
        entry["stages"].append(result)
        if result["status"] != "ok":
            return _fail(entry, started, "compile-presplit", result.get("reason", ""))
        result = run_stage("midi-presplit", [sys.executable, "-m", *exporter.split(),
                                             str(pre_bundle.relative_to(ROOT)),
                                             "-o", str(pre_mid.relative_to(ROOT))])
        entry["stages"].append(result)
        if result["status"] != "ok":
            return _fail(entry, started, "midi-presplit", result.get("reason", ""))
        pre_bundle.unlink(missing_ok=True)      # 200MB 级中间产物，用完即删

    result = run_stage("compile", [sys.executable, "-m", "scoreir.cli", "compile",
                                   str(split_txt.relative_to(ROOT)), "--system", "orchestra",
                                   "--out", str(bundle_json.relative_to(ROOT))])
    entry["stages"].append(result)
    if result["status"] != "ok":
        return _fail(entry, started, "compile", result.get("reason", ""))

    result = run_stage("midi", [sys.executable, "-m", *exporter.split(),
                                str(bundle_json.relative_to(ROOT)),
                                "-o", str(mid_path.relative_to(ROOT))]
                       + (["--stems-dir", str((work / "stems").relative_to(ROOT))] if stems else []))
    entry["stages"].append(result)
    if result["status"] != "ok":
        return _fail(entry, started, "midi", result.get("reason", ""))
    if not mid_path.is_file():
        return _fail(entry, started, "midi", f"exporter did not write {mid_path}")

    if pre_mid is not None:
        equivalence = midi_compare(pre_mid, mid_path)
        entry["equivalence"] = equivalence
        if not equivalence["identical"]:
            # 拆完听感变了就是改了音乐 —— 停下报告，不硬改。
            return _fail(entry, started, "equivalence",
                         f"拆前后 note-on/off 时间线不一致：{equivalence['diffs'][:3]}")

    try:
        entry["new"] = midi_stats(mid_path)
        entry["new"]["path"] = str(mid_path.relative_to(ROOT))
    except Exception as exc:  # 解析失败也是失败，不吞
        return _fail(entry, started, "stats", f"{type(exc).__name__}: {exc}")

    split_score_doc = parse_score(split_txt)
    expected = expected_ticks(split_score_doc)
    entry["expected_ticks"] = expected
    entry["score"] = {"parts": len(split_score_doc.bars), "bars": split_score_doc.total_bars(),
                      "movements": split_score_doc.movements,
                      "bar_fix": fix_report, "bar_split": split_report,
                      "lint": lint(split_score_doc)}
    remarks: list[str] = []
    if entry["new"]["end_tick"] != expected:
        remarks.append(
            f"新导出长度 {entry['new']['end_tick']} ticks 与谱面全长 {expected} ticks 不一致"
            f"（最长轨 {entry['new']['longest_track']}）")
    else:
        remarks.append("新导出长度与谱面全长一致")
    if fix_report["added_rests"]["bars"]:
        remarks.append(f"欠拍小节已补 {fix_report['added_rests']['bars']} 条休止"
                       f"（{fix_report['added_rests']['parts']} 声部，未动任何音符）")
    if split_report["split_notes"] or split_report["late_events"]:
        remarks.append(
            f"超拍小节已拆：{split_report['split_notes']} 个跨线音符切成连线续段"
            f"（{split_report['continuation_lines']} 行），"
            f"{split_report['late_events']} 个线后事件标注 late/at")
    if pre_mid is not None:
        remarks.append("拆前后 note-on/off 时间线逐音符一致"
                       f"（{entry['equivalence']['notes'][1]} 个音符）")
    pitchless = (result.get("json") or {}).get("pitchless_notes")
    entry["pitchless_notes"] = pitchless if pitchless is not None else 0
    if entry["pitchless_notes"]:
        remarks.append(f"IR 里有 {entry['pitchless_notes']} 个没有音高的 note 节点")
    entry["remarks"] = remarks

    if mapping == "native_only":
        # 原生套件不在 bloom-scores 清单里，没有既有成品可对账 —— 不去找，也不报"缺失"。
        entry["bloom"] = None
        entry["remarks"].append("原生套件：不在 bloom-scores 清单内，无既有成品对账")
    else:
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

    if dist_dir is not None:
        dist_dir.mkdir(parents=True, exist_ok=True)
        target = dist_dir / f"{stem}.mid"
        shutil.copyfile(mid_path, target)
        try:
            shown = str(target.relative_to(ROOT))
        except ValueError:
            shown = str(target)
        entry["dist"] = {"path": shown,
                         "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                         "bytes": target.stat().st_size}
        # 导出器自己声明的 stem（分端口文件）：不支持多端口的播放器靠它们发声。
        stem_paths = (result.get("json") or {}).get("stems") or []
        if stem_paths:
            stem_dir = dist_dir / f"{stem}.stems"
            stem_dir.mkdir(parents=True, exist_ok=True)
            copied = []
            for src in stem_paths:
                src_path = Path(src)
                if not src_path.is_absolute():
                    src_path = ROOT / src_path
                dst = stem_dir / src_path.name
                shutil.copyfile(src_path, dst)
                copied.append(str(dst.relative_to(ROOT)) if dst.is_relative_to(ROOT) else str(dst))
            entry["dist"]["stems"] = copied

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
    ap.add_argument("--dist", default=None,
                    help="把最终 MIDI 复制到这个目录（可交付产物），并写 manifest.json")
    ap.add_argument("--native", default=None,
                    help="额外审计不在 bloom-scores 清单里的原生套件：名称=生成器路径，逗号分隔可多个")
    ap.add_argument("--merge-dist", action="store_true",
                    help="把本次结果并入 dist 目录已有的 manifest.json（按 file 覆盖/追加），"
                         "其它套件的条目原样保留")
    ap.add_argument("--exporter", default="scoreir.cli midi",
                    help="MIDI 导出命令（`python -m <这里>`），默认 scoreir.cli midi；"
                         "管弦乐多端口导出用 tools.midi_orchestra")
    ap.add_argument("--stems", action="store_true",
                    help="导出器支持 --stems-dir 时同时产出分端口 stem，并复制进 dist")
    args = ap.parse_args(argv)

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    entries = [(name, gen, "mapped") for name, gen in manifest.get("mapped", {}).items()]
    entries += [(name, gen, "probable_pending_verification")
                for name, gen in manifest.get("probable_pending_verification", {}).items()]
    only = {s.strip() for s in args.only.split(",")} if args.only else None
    if only:
        entries = [e for e in entries if e[0] in only]
    for item in (args.native.split(",") if args.native else []):
        name, _, gen = item.partition("=")
        if not name.strip() or not gen.strip():
            ap.error(f"--native 的写法是 名称=生成器路径，收到 {item!r}")
        entries.append((name.strip(), gen.strip(), "native_only"))

    bloom_repo = Path(args.bloom_repo).resolve()
    dist_dir = Path(args.dist).resolve() if args.dist else None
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
        entry = audit_suite(suite, generator, mapping, bloom_repo, args.skip_generate, dist_dir,
                            exporter=args.exporter, stems=args.stems)
        report["suites"].append(entry)
        if entry["status"] != "ok":
            print(f"   FAILED at {entry['error']['stage']}: {entry['error']['reason'][:400]}", flush=True)
            continue
        new, bloom = entry["new"], entry.get("bloom")
        line = (f"   new: tracks={new['tracks']} notes={new['notes']} "
                f"dur={new['duration_seconds']}s tempo={new['tempo_bpm']} bytes={new['bytes']} "
                f"pitchless={entry['pitchless_notes']}")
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
        "pitchless_notes": sum(s.get("pitchless_notes", 0) for s in ok),
        "added_rests": sum(s.get("score", {}).get("bar_fix", {}).get("added_rests", {}).get("bars", 0)
                           for s in ok),
        "split_notes": sum(s.get("score", {}).get("bar_split", {}).get("split_notes", 0)
                           for s in ok),
        "late_events": sum(s.get("score", {}).get("bar_split", {}).get("late_events", 0)
                           for s in ok),
        "continuation_lines": sum(
            s.get("score", {}).get("bar_split", {}).get("continuation_lines", 0) for s in ok),
        "equivalence_checked": sum(1 for s in ok if s.get("equivalence")),
        "equivalence_identical": sum(1 for s in ok if s.get("equivalence", {}).get("identical")),
        "seconds": round(sum(s.get("seconds", 0) for s in report["suites"]), 2),
    }

    if dist_dir is not None:
        new_suites = [{
            "suite": s["suite"],
            "file": s["dist"]["path"],
            "sha256": s["dist"]["sha256"],
            "bytes": s["dist"]["bytes"],
            "tracks": s["new"]["tracks"],
            "notes": s["new"]["notes"],
            "duration_seconds": s["new"]["duration_seconds"],
            "tempo_bpm": s["new"]["tempo_bpm"],
            "tempo_changes": s["new"]["tempo_changes"],
            "pitchless_notes": s["pitchless_notes"],
            **({"stems": s["dist"]["stems"]} if s["dist"].get("stems") else {}),
        } for s in ok if s.get("dist")]
        tool = "tools/bloom_midi_audit.py --dist"
        suites = new_suites
        manifest_path = dist_dir / "manifest.json"
        if args.merge_dist and manifest_path.is_file():
            # 并入：已有条目保持原次序、原内容；本次新增的接在后面，同名 file 覆盖。
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
            by_file = {e["file"]: e for e in existing.get("suites", [])}
            for entry in new_suites:
                by_file[entry["file"]] = entry
            suites = [by_file[e["file"]] for e in existing.get("suites", [])]
            known = {e["file"] for e in existing.get("suites", [])}
            suites += [e for e in new_suites if e["file"] not in known]
            tool += " --merge-dist"
        dist_manifest = {
            "schema": SCHEMA,
            "generated_at": report["generated_at"],
            "repo_commit": report["repo_commit"],
            "tool": tool,
            "suites": suites,
        }
        manifest_path.write_text(
            json.dumps(dist_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"audit: {out}  {json.dumps(report['summary'], ensure_ascii=False)}")
    return 1 if report["summary"]["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

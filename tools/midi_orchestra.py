#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""管弦乐多端口 MIDI 导出（零依赖）：IRBundle → SMF Type-1 + 分端口 stem。

与 `scoreir/midi.py` 的差别（那个导出器是既有 14 套成品的来源，不动它）：

| 维度 | scoreir/midi.py | 本模块 |
|---|---|---|
| 音色 | 按声部名前缀猜，未命中 → 钢琴 | 读 bundle 的 `# instrument:`，查 `orch_map.GM_PROGRAM` |
| 通道 | 同 program 共用通道 | 每个声部独占 (端口, 通道)；无音高打击乐统一 Channel 10 |
| 端口 | 无 | SMF 端口元事件 0xFF 0x21，60 声部 → 4 端口 |
| 表情 | 无 CC | CC7 / CC10 初值 + CC11 乐句拱 + CC1 长音颤音渐入 |
| 力度 | 8 档 dyn | dyn 基准 + 拍位重音 + 乐句拱 + 音高轮廓 + 家族平衡 + 确定性抖动 |
| 速度 | 只在乐章起点 | 读 `# tempo_map:`（`小节:BPM;…`），逐点写速度元事件 |
| 打击乐 | 与有音高乐器混排 | 无音高声部按 `orch_map.DRUM_NOTE` 映射到 GM 鼓音高 |

同一份 bundle 永远导出同一份字节：没有时间戳、没有随机源，抖动用 crc32 算。

已知限制：连线（`tieStart` / `tieEnd`）与线后起音（`late` / `at`）**不支持**，
遇到直接报错 —— 管线会先跑 `score_split_bars`，v2 谱面没有跨线音符，测试锁死这一点。

用法：
    python -m tools.midi_orchestra artifacts/weiding_v2/weiding_v2.json -o out.mid \
        --stems-dir dist/bloom-native/weiding_v2.stems
最后一行是 JSON 结果（含 `stems` / `cc_events` / `tempo_points`），供流水线读取。
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import zlib
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir.model import IRBundle                                   # noqa: E402
from scoreir.midi import (_bar_ticks, _flag, _key_signature, _meta,   # noqa: E402
                          _meter_at, _movements, _node_duration, _node_pitches,
                          _text, _tick_at_bar, _time_signature, _track_chunk)
from tools import orch_map as M                                      # noqa: E402

PPQ = M.PPQ
PORT_META = 0x21
INSTRUMENT_META = 0x04

# 同 tick 内的写出次序：元事件 / program / CC → note-off → note-on。
# note-off 必须排在同音高的 note-on 前面，否则播放器会把前一个音切掉一半。
_PRIO_CTRL, _PRIO_OFF, _PRIO_ON = 0, 1, 2


def _tempo_points(headers: dict[str, str], movements: list[dict],
                  default_time: str, ppq: int) -> list[tuple[int, float]]:
    """速度点 [(tick, BPM)]。有 `# tempo_map:` 用它，否则退回乐章 / 全局速度。"""
    raw = str(headers.get("tempo_map", "")).strip()
    if raw:
        rows: list[tuple[int, float]] = []
        for item in raw.split(";"):
            item = item.strip()
            if not item:
                continue
            bar_s, _, bpm_s = item.partition(":")
            rows.append((int(bar_s), float(bpm_s)))
        rows.sort()
        return [(_tick_at_bar(bar, movements, default_time, ppq), bpm) for bar, bpm in rows]
    if movements:
        return [(_tick_at_bar(mv["start_bar"], movements, default_time, ppq),
                 _bpm_of(mv["tempo"])) for mv in movements]
    return [(0, _bpm_of(headers.get("tempo", "")))]


def _bpm_of(text: str) -> float:
    import re
    m = re.search(r"(\d+(?:\.\d+)?)\s*$", text or "") or re.search(r"[=＝]\s*(\d+(?:\.\d+)?)", text or "")
    bpm = float(m.group(1)) if m else 80.0
    if re.search(r"[♩♪♫♬]\.\s*[=＝]", text or ""):
        bpm *= 1.5
    return bpm if bpm > 0 else 80.0


def collect(bundle: IRBundle, ppq: int = PPQ) -> dict:
    """把 bundle 摊平成「每个声部一串音符」，时间轴按小节定位（与渲染器一致）。"""
    md = dict(bundle.metadata or {})
    headers = {str(k).lower(): str(v) for k, v in md.items()
               if isinstance(v, (str, int, float))}
    default_time = headers.get("time", "4/4")
    movements = _movements(headers.get("movements", ""))
    voice_order = [str(v) for v in (md.get("voiceOrder") or [])]
    voice_headers = dict(md.get("voiceHeaders") or {})
    ticks_per_whole = ppq * 4

    notes_by_voice: dict[str, list[dict]] = {}
    bar_by_voice: dict[str, int] = {}
    bar_start_by_voice: dict[str, int] = {}
    onset_by_voice: dict[str, int] = {}
    dyn_by_voice: dict[str, str] = {}
    current: str | None = None

    for node in bundle.nodes:
        voice = node.analysis.get("voice")
        if voice is not None:
            current = str(voice)
        if node.type == "barline":
            if current is not None:
                if current not in bar_by_voice:
                    bar_by_voice[current] = 0
                    bar_start_by_voice[current] = 0
                bar_by_voice[current] += 1
                bar_start_by_voice[current] += int(_bar_ticks(
                    _meter_at(bar_by_voice[current] - 1, movements, default_time), ppq))
                onset_by_voice[current] = 0
            continue
        if node.type not in ("note", "rest"):
            continue
        name = str(node.analysis.get("voice") or "voice")
        if name not in bar_by_voice:
            bar_by_voice[name] = 0
            bar_start_by_voice[name] = 0
            onset_by_voice[name] = 0
            dyn_by_voice[name] = "mf"
            notes_by_voice.setdefault(name, [])
            if name not in voice_order:
                voice_order.append(name)
        if (_flag(node.analysis.get("tieStart")) or _flag(node.analysis.get("tieEnd"))
                or _flag(node.analysis.get("late"))):
            raise NotImplementedError(
                f"{name} 的节点 {node.id} 带连线 / 线后起音标记，本导出器不支持；"
                f"请先确认 score_split_bars 没有改动谱面")
        duration = int(round(float(_node_duration(node)) * ticks_per_whole))
        dyn = str(node.analysis.get("dyn") or "").strip().lower()
        if dyn:
            dyn_by_voice[name] = dyn
        tick = bar_start_by_voice[name] + onset_by_voice[name]
        if node.type == "note":
            pitches = _node_pitches(node)
            if not pitches:
                raise ValueError(f"{name} 的节点 {node.id} 没有音高；导出层不替编译器兜底")
            for pitch in sorted(set(pitches)):
                notes_by_voice[name].append({
                    "tick": tick, "dur": max(duration, 1), "pitch": int(pitch),
                    "dyn": dyn_by_voice[name], "bar": bar_by_voice[name],
                    "beat": Fraction(onset_by_voice[name], ppq),
                })
        onset_by_voice[name] += duration

    return {
        "headers": headers, "movements": movements, "default_time": default_time,
        "voice_order": voice_order, "voice_headers": voice_headers,
        "notes_by_voice": notes_by_voice, "bars_by_voice": bar_by_voice,
    }


def _velocity(note: dict, part_id: str, family: str, lo: int, hi: int) -> int:
    """dyn 基准 + 拍位重音 + 乐句拱 + 音高轮廓 + 家族平衡 + 确定性抖动。

    ★ v3 修复：打击乐（family=percussion 且 lo==hi，因为 build_tracks 对 drum
    把 pitched=[] → lo=hi=0，再被 `lo or drum_note` 覆盖）contour 固定为 0。
    旧逻辑里 note["pitch"]（score 里的 PERC_PITCH，如 sd=60）和 lo（GM drum note=38）
    不匹配，导致 contour=172 → velocity 截断到 127。
    """
    base = M.DYN_BASE.get(note["dyn"], 76)
    beat = float(note["beat"])
    if beat == 0:
        accent = 8
    elif beat == 2:
        accent = 4
    elif float(beat).is_integer():
        accent = 0
    else:
        accent = -4
    arch = 6.0 * math.sin(math.pi * ((note["bar"] % 4) + beat / 4.0) / 4.0)
    span = max(hi - lo, 1)
    if family == "percussion" and lo == hi:
        contour = 0.0
    else:
        contour = 8.0 * ((note["pitch"] - lo) / span - 0.5)
    balance = M.BALANCE.get(family, 0)
    jitter = zlib.crc32(f"{part_id}:{note['bar']}:{note['tick']}".encode("utf-8")) % 7 - 3
    # ★ v3 打击乐力度角色 bonus：滚奏/重音 +8~12，碎击/装饰 -8~12
    drum_bonus = M.DRUM_VEL_BONUS.get(part_id, 0) if family == "percussion" else 0
    return max(1, min(127, int(round(base + accent + arch + contour + balance + jitter + drum_bonus))))


def _phrases(notes: list[dict]) -> list[tuple[int, int]]:
    """按「连续有音的小节」把音符切成乐句，返回 [(起 tick, 止 tick)]。"""
    bars = sorted({n["bar"] for n in notes})
    if not bars:
        return []
    runs: list[list[int]] = [[bars[0]]]
    for bar in bars[1:]:
        if bar == runs[-1][-1] + 1:
            runs[-1].append(bar)
        else:
            runs.append([bar])
    out: list[tuple[int, int]] = []
    for run in runs:
        inside = [n for n in notes if n["bar"] in set(run)]
        out.append((min(n["tick"] for n in inside),
                    max(n["tick"] + n["dur"] for n in inside)))
    return out


def _cc_events(notes: list[dict], part_id: str, family: str, channel: int,
               is_drum: bool, ppq: int) -> list[tuple[int, int, bytes]]:
    """CC7 / CC10 初值 + CC11 乐句拱（每拍一点）+ CC1 长音颤音渐入。"""
    status = 0xB0 | channel
    events: list[tuple[int, int, bytes]] = []
    events.append((0, _PRIO_CTRL, bytes([status, 7, M.CC7_VOLUME.get(family, 100)])))
    events.append((0, _PRIO_CTRL, bytes([status, 10, M.pan_of(part_id, family)])))
    if is_drum:
        return events
    # 颤音初值：即使这个声部一个长音都没有，也写一个 0，播放器与体检都不必猜默认值。
    events.append((0, _PRIO_CTRL, bytes([status, 1, 0])))
    if not notes:
        return events
    profile = M.EXPRESSION.get(family, M.EXPRESSION["strings"])
    base, amp, depth = profile["cc11_base"], profile["cc11_amp"], profile["cc1_depth"]
    for start, end in _phrases(notes):
        length = max(end - start, 1)
        tick = start
        while tick < end:
            value = base + amp * math.sin(math.pi * (tick - start) / length)
            events.append((tick, _PRIO_CTRL,
                           bytes([status, 11, max(1, min(127, int(round(value))))])))
            tick += ppq
    if depth <= 0:
        return events
    for note in notes:
        if note["dur"] < 2 * ppq:
            continue
        start, dur = note["tick"], note["dur"]
        events.append((start, _PRIO_CTRL, bytes([status, 1, 0])))
        events.append((start + int(dur * 0.4), _PRIO_CTRL, bytes([status, 1, depth])))
        events.append((start + int(dur * 0.85), _PRIO_CTRL, bytes([status, 1, depth])))
        events.append((start + dur - 1, _PRIO_CTRL, bytes([status, 1, 0])))
    return events


def build_tracks(bundle: IRBundle, ppq: int = PPQ) -> dict:
    """返回 {"conductor": [...], "ports": {port: [track events]}, "stats": {...}}。"""
    data = collect(bundle, ppq)
    headers, movements, default_time = data["headers"], data["movements"], data["default_time"]

    conductor: list[tuple[int, int, bytes]] = [(0, _PRIO_CTRL, _text(0x03, headers.get("title", "ScoreIR")))]
    for tick, bpm in _tempo_points(headers, movements, default_time, ppq):
        conductor.append((tick, _PRIO_CTRL,
                          _meta(0x51, int(round(60_000_000 / bpm)).to_bytes(3, "big"))))
    num, den = _time_signature(default_time)
    conductor.append((0, _PRIO_CTRL, _meta(0x58, bytes([num, den.bit_length() - 1, 24, 8]))))
    conductor.append((0, _PRIO_CTRL, _meta(
        0x59, struct.pack(">bB", _key_signature(headers.get("key", "C")),
                          1 if "minor" in headers.get("key", "").lower() else 0))))

    ports: dict[int, list[list[tuple[int, int, bytes]]]] = {}
    stats = {"notes": 0, "cc_events": 0, "velocities": set(), "ports": {}, "drums": 0}
    for part_id in data["voice_order"]:
        head = data["voice_headers"].get(part_id, {})
        inst = M.instrument_of(part_id, str(head.get("instrument", "")))
        port, channel = M.assign(part_id, inst.key)
        drum = M.drum_note(inst.key)
        notes = data["notes_by_voice"].get(part_id, [])
        pitched = [n for n in notes] if drum is None else []
        lo = min((n["pitch"] for n in pitched), default=0)
        hi = max((n["pitch"] for n in pitched), default=0)
        track: list[tuple[int, int, bytes]] = [
            (0, _PRIO_CTRL, _text(0x03, part_id)),
            (0, _PRIO_CTRL, _text(INSTRUMENT_META, inst.key)),
            (0, _PRIO_CTRL, _meta(PORT_META, bytes([port - 1]))),
            (0, _PRIO_CTRL, bytes([0xC0 | channel, M.program_for(inst.key)])),
        ]
        track.extend(_cc_events(notes, part_id, inst.family, channel, drum is not None, ppq))
        for note in notes:
            pitch = drum if drum is not None else note["pitch"]
            velocity = _velocity(note, part_id, inst.family, lo or pitch, hi or pitch)
            stats["velocities"].add(velocity)
            track.append((note["tick"], _PRIO_ON, bytes([0x90 | channel, pitch & 0x7F, velocity])))
            track.append((note["tick"] + note["dur"], _PRIO_OFF, bytes([0x80 | channel, pitch & 0x7F, 0])))
            stats["notes"] += 1
            if drum is not None:
                stats["drums"] += 1
        stats["cc_events"] += sum(1 for _t, _p, raw in track if raw[0] & 0xF0 == 0xB0)
        ports.setdefault(port, []).append(track)
        stats["ports"][port] = stats["ports"].get(port, 0) + 1

    return {"conductor": conductor, "ports": ports, "stats": stats,
            "tempo_points": _tempo_points(headers, movements, default_time, ppq)}


def _chunk(events: list[tuple[int, int, bytes]]) -> bytes:
    ordered = sorted(events, key=lambda e: (e[0], e[1]))
    return _track_chunk([(tick, raw) for tick, _prio, raw in ordered])


def _file(tracks: list[bytes], ppq: int) -> bytes:
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ppq) + b"".join(tracks)


def _strip_port_meta(events: list[tuple[int, int, bytes]]) -> list[tuple[int, int, bytes]]:
    return [e for e in events if not (e[2][:2] == b"\xff" + bytes([PORT_META]))]


def export(bundle: IRBundle, out: Path, stems_dir: Path | None = None,
           ppq: int = PPQ) -> dict:
    built = build_tracks(bundle, ppq)
    conductor = _chunk(built["conductor"])
    tracks = [conductor]
    for port in sorted(built["ports"]):
        for events in built["ports"][port]:
            tracks.append(_chunk(events))
    data = _file(tracks, ppq)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)

    stems: list[str] = []
    if stems_dir is not None:
        stems_dir.mkdir(parents=True, exist_ok=True)
        for port in sorted(built["ports"]):
            stem_tracks = [conductor]
            for events in built["ports"][port]:
                stem_tracks.append(_chunk(_strip_port_meta(events)))
            path = stems_dir / f"port{port}.mid"
            path.write_bytes(_file(stem_tracks, ppq))
            stems.append(str(path))

    stats = built["stats"]
    return {
        "out": str(out), "bytes": len(data), "tracks": len(tracks), "ppq": ppq,
        "pitchless_notes": 0, "notes": stats["notes"], "drum_notes": stats["drums"],
        "cc_events": stats["cc_events"], "tempo_points": len(built["tempo_points"]),
        "distinct_velocities": len(stats["velocities"]),
        "ports": {str(k): v for k, v in sorted(stats["ports"].items())},
        "stems": stems,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="管弦乐多端口 MIDI 导出")
    ap.add_argument("bundle")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--stems-dir", default=None, help="同时写出分端口 stem（portN.mid）")
    ap.add_argument("--ppq", type=int, default=PPQ)
    args = ap.parse_args(argv)
    bundle = IRBundle.from_dict(json.loads(Path(args.bundle).read_text(encoding="utf-8")))
    result = export(bundle, Path(args.out),
                    Path(args.stems_dir) if args.stems_dir else None, ppq=args.ppq)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

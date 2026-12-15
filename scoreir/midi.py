# -*- coding: utf-8 -*-
"""零依赖 Standard MIDI File（Type 1）导出：IRBundle -> .mid。

设计边界
--------
- 只依赖标准库；不调用 MuseScore，也不读外部音色表。
- 时间基准：`ppq=480`，全音符 = `4*ppq` ticks；节点 `d` 是"全音符的分数"。
- 每个 voice 一轨；轨道按 GM program 分配通道（跳过 10 号打击乐通道），
  同 program 的多个 voice 共用一个通道，避免 16 通道上限把管弦乐截断。
- 力度取节点 `dyn`（ppp..fff），未标注时沿用该 voice 上一个力度，缺省 mf。
- 已知未做：连音线（tie）会重新起音；装饰音按普通时值写出；调式仅写调号元事件，
  不转调、不做等音重写。这些限制写在 `LIMITATIONS`，不假装支持。
"""
from __future__ import annotations

import re
import struct
from fractions import Fraction

from .model import IRBundle

PPQ = 480
TICKS_PER_WHOLE = PPQ * 4

LIMITATIONS = (
    "ties are re-articulated",
    "more than 15 distinct programs share channels",
    "grace notes use their written duration",
    "instrument mapping is a fixed GM table",
)

DYN_VELOCITY = {
    "ppp": 24, "pp": 40, "p": 52, "mp": 64, "mf": 80,
    "f": 96, "ff": 112, "fff": 124, "sfz": 112,
}

# 常见声部名 -> GM program（0-based）。没命中的一律 0（Acoustic Grand Piano）。
GM_PROGRAMS = {
    "piano": 0, "pno": 0, "rh": 0, "lh": 0, "pf": 0,
    "vn": 40, "vn1": 40, "vn2": 40, "violin": 40,
    "va": 41, "viola": 41,
    "vc": 42, "cello": 42,
    "cb": 43, "bass": 43, "db": 43,
    "fl": 73, "flute": 73, "pic": 72,
    "ob": 68, "oboe": 68, "cl": 71, "clarinet": 71,
    "bn": 70, "bassoon": 70, "fg": 70,
    "hn": 60, "horn": 60, "tp": 56, "tr": 56, "trumpet": 56,
    "tb": 57, "trombone": 57, "tba": 58, "tuba": 58,
    "timp": 47, "timpani": 47, "perc": 47,
    "hp": 46, "harp": 46,
    "org": 19, "organ": 19, "cemb": 6, "harpsichord": 6,
    "gtr": 24, "guitar": 24,
}

KEY_SIGNATURE = {
    "cb": -7, "gb": -6, "db": -5, "ab": -4, "eb": -3, "bb": -2, "f": -1,
    "c": 0, "g": 1, "d": 2, "a": 3, "e": 4, "b": 5, "f#": 6, "c#": 7,
}


def _vlq(value: int) -> bytes:
    if value < 0:
        raise ValueError("negative delta")
    out = bytearray([value & 0x7F])
    value >>= 7
    while value:
        out.insert(0, 0x80 | (value & 0x7F))
        value >>= 7
    return bytes(out)


def _track_chunk(events: list[tuple[int, bytes]]) -> bytes:
    payload = bytearray()
    last = 0
    for tick, data in sorted(events, key=lambda e: e[0]):
        payload += _vlq(tick - last) + data
        last = tick
    payload += _vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(payload)) + bytes(payload)


def _meta(kind: int, data: bytes) -> bytes:
    return bytes([0xFF, kind]) + _vlq(len(data)) + data


def _text(kind: int, text: str) -> bytes:
    return _meta(kind, text.encode("utf-8"))


def _program(voice: str) -> int:
    key = re.sub(r"[^a-z0-9]", "", voice.lower())
    if key in GM_PROGRAMS:
        return GM_PROGRAMS[key]
    for prefix in ("vn", "va", "vc", "cb", "fl", "ob", "cl", "bn", "hn", "tp", "tb"):
        if key.startswith(prefix):
            return GM_PROGRAMS[prefix]
    return 0


def _key_signature(text: str) -> int:
    s = (text or "").lower().replace(" ", "")
    s = s.replace("-sharp", "#").replace("-flat", "b")
    minor = "minor" in s or s.endswith("m")
    s = s.replace("minor", "").replace("major", "").rstrip("m")
    sf = KEY_SIGNATURE.get(s, 0)
    if minor and s in ("a", "e", "b", "f#", "c#", "g#", "d#", "a#"):
        sf = {"a": 0, "e": 1, "b": 2, "f#": 3, "c#": 4, "g#": 5, "d#": 6, "a#": 7}[s]
    return sf


def _time_signature(text: str) -> tuple[int, int]:
    m = re.search(r"(\d+)\s*/\s*(\d+)", text or "")
    return (int(m.group(1)), int(m.group(2))) if m else (4, 4)


def _tempo_bpm(text: str) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*$", text or "") or re.search(r"[=＝]\s*(\d+(?:\.\d+)?)", text or "")
    bpm = float(m.group(1)) if m else 80.0
    return bpm if bpm > 0 else 80.0


def _velocity(dyn: str | None, fallback: int) -> int:
    return DYN_VELOCITY.get((dyn or "").strip().lower(), fallback)


def _node_duration(node) -> Fraction:
    d = node.analysis.get("d")
    if isinstance(d, str) and "/" in d:
        return Fraction(d)
    return Fraction(0)


def bundle_to_midi(bundle: IRBundle, ppq: int = PPQ) -> bytes:
    """把 IRBundle 写成 SMF Type-1 字节串；同一 bundle 输出恒定。"""
    headers: dict[str, str] = {}
    for node in bundle.nodes:
        if node.type == "header":
            key = str(node.analysis.get("key", "")).strip()
            if key and node.analysis.get("voice") is None:
                headers[key] = str(node.analysis.get("value", ""))

    voices: list[str] = []
    declared = headers.get("voices", "")
    if declared:
        voices = [v.strip() for v in declared.split(",") if v.strip()]
    for node in bundle.nodes:
        if node.type in ("note", "rest"):
            v = str(node.analysis.get("voice") or "voice")
            if v not in voices:
                voices.append(v)

    num, den = _time_signature(headers.get("time", "4/4"))
    bpm = _tempo_bpm(headers.get("tempo", ""))
    ticks_per_whole = ppq * 4

    conductor = [(0, _text(0x03, headers.get("title", "ScoreIR")))]
    conductor.append((0, _meta(0x51, int(60_000_000 / bpm).to_bytes(3, "big"))))
    conductor.append((0, _meta(0x58, bytes([num, den.bit_length() - 1, 24, 8]))))
    conductor.append((0, _meta(0x59, struct.pack(">bB", _key_signature(headers.get("key", "C")), 1 if "minor" in headers.get("key", "").lower() else 0))))
    tracks = [_track_chunk(conductor)]

    # program -> channel（跳过 9）
    channel_of: dict[int, int] = {}
    next_channel = 0

    for voice in voices:
        program = _program(voice)
        if program not in channel_of:
            used = set(channel_of.values())
            free = [c for c in range(16) if c != 9 and c not in used]
            # 超过 15 个 program 时只能复用通道；记在 LIMITATIONS 里，不静默丢声部。
            channel_of[program] = free[0] if free else program % 15
        channel = channel_of[program]

        events: list[tuple[int, int, bytes]] = []
        tick = 0
        velocity = 80
        for node in bundle.nodes:
            if node.type not in ("note", "rest"):
                continue
            if str(node.analysis.get("voice") or "voice") != voice:
                continue
            duration = int(round(float(_node_duration(node)) * ticks_per_whole))
            velocity = _velocity(node.analysis.get("dyn"), velocity)
            if node.type == "note":
                stack = node.analysis.get("stack")
                if isinstance(stack, list) and stack:
                    pitches = [int(item["midi"]) for item in stack if isinstance(item, dict) and "midi" in item]
                else:
                    pitches = [int(node.analysis["midi"])]
                for pitch in sorted(set(pitches)):
                    events.append((tick, 2, bytes([0x90 | channel, pitch & 0x7F, velocity & 0x7F])))
                    events.append((tick + max(duration, 1), 0, bytes([0x80 | channel, pitch & 0x7F, 0])))
            tick += duration

        track: list[tuple[int, bytes]] = [(0, _text(0x03, voice))]
        track.append((0, bytes([0xC0 | channel, program & 0x7F])))
        track.extend((t, data) for t, _, data in sorted(events, key=lambda e: (e[0], e[1])))
        tracks.append(_track_chunk(track))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ppq)
    return header + b"".join(tracks)


def write_midi(bundle: IRBundle, path, ppq: int = PPQ) -> dict:
    from pathlib import Path
    data = bundle_to_midi(bundle, ppq=ppq)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return {"out": str(p), "bytes": len(data), "tracks": struct.unpack(">H", data[10:12])[0], "ppq": ppq}

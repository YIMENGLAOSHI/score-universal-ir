# -*- coding: utf-8 -*-
"""零依赖 Standard MIDI File（Type 1）导出：IRBundle -> .mid。

设计边界
--------
- 只依赖标准库；不调用 MuseScore，也不读外部音色表。
- 时间基准：`ppq=480`，全音符 = `4*ppq` ticks；节点 `d` 是"全音符的分数"
  （`d=1` 是全音符，`d=3/8` 是附点四分音符），整数写法同样按全音符计。
- 时间轴按**小节**定位：barline 把该 voice 的时钟拨到下一小节起点（按该小节所属
  乐章的拍号），小节内再按时值累加 —— 与渲染器一致。小节时值写错的声部因此只
  影响它自己的小节，不会把后面整条轨带偏。
- 每个 voice 一轨；轨道按 GM program 分配通道（跳过 10 号打击乐通道），
  同 program 的多个 voice 共用一个通道，避免 16 通道上限把管弦乐截断。
- 力度取节点 `dyn`（ppp..fff），未标注时沿用该 voice 上一个力度，缺省 mf。
- header 有 `movements`（`序号|名|调|拍|速度|起始小节`，`;` 分隔）时，按小节边界
  在各乐章起点写速度与拍号元事件；`♩.=NN` 这类附点拍换算成四分音符速度。
- IR 里没有音高的 note 节点一律报错（那是编译器的 bug，导出层不替它兜底成休止）。
- 已知未做：连音线（tie）会重新起音；装饰音按普通时值写出；调式仅写调号元事件，
  不转调、不做等音重写；移调乐器按记谱音高写出，不做移调。这些限制写在
  `LIMITATIONS`，不假装支持。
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
    "transposing parts are written at written pitch",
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
    if bpm <= 0:
        return 80.0
    # `♩.=NN` 的拍点单位是附点四分音符，MIDI 速度按四分音符计，须 ×1.5。
    if re.search(r"[♩♪♫♬]\.\s*[=＝]", text or ""):
        bpm *= 1.5
    return bpm


def _movements(text: str) -> list[dict]:
    """解析 header `movements`：`序号|名|调|拍|速度|起始小节`，`;` 分隔。"""
    rows = []
    for row in (text or "").split(";"):
        cols = [c.strip() for c in row.split("|")]
        if len(cols) < 6:
            continue
        try:
            start_bar = int(cols[5])
        except ValueError:
            continue
        rows.append({"index": cols[0], "label": cols[1], "key": cols[2],
                     "time": cols[3], "tempo": cols[4], "start_bar": start_bar})
    return rows


def _velocity(dyn: str | None, fallback: int) -> int:
    return DYN_VELOCITY.get((dyn or "").strip().lower(), fallback)


_FALSE = {"0", "false", "no", "off", "none", "-", ""}


def _flag(value) -> bool:
    """`tieStart=true` 这类开关属性的真值判断。"""
    return value is not None and str(value).strip().lower() not in _FALSE


def _node_duration(node) -> Fraction:
    """节点时值，单位是全音符。`d=1` / `d=3/8` / `d=1.5` 都按字面解析。

    整数写法（`"1"`）是全音符而不是"零"——总谱里整小节休止与长音都这么写，
    早期按 `"/" in d` 判断会把它们全部压成 0 时长。
    """
    d = node.analysis.get("d")
    if isinstance(d, str):
        d = d.strip()
        if not d:
            return Fraction(0)
        try:
            return Fraction(d)
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"unparsable duration d={d!r} in node {node.id}") from exc
    if isinstance(d, (int, float)) and not isinstance(d, bool):
        return Fraction(d)
    return Fraction(0)


_SURFACE_PITCH = re.compile(r"^([A-Ga-g])([#b♯♭]*)(-?\d+)$")
_SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_ALTER = {"#": 1, "♯": 1, "b": -1, "♭": -1}


def _surface_pitches(surface: str, node_id: str = "") -> list[int]:
    """从字面音名（`F♯5`、`Bb3`、`F#5+A5`）补算 MIDI 音高。

    规则层对 Unicode 升降号会留 `midi=None` 并只保留 `_surface`，
    导出层不能因为拿不到音高就崩，也不能把这些音悄悄丢掉。
    """
    out = []
    for token in (surface or "").split("+"):
        m = _SURFACE_PITCH.match(token.strip())
        if not m:
            raise ValueError(f"cannot derive pitch from surface {surface!r} in node {node_id}")
        letter, accidentals, octave = m.group(1).upper(), m.group(2), int(m.group(3))
        alter = sum(_ALTER[c] for c in accidentals)
        out.append(12 * (octave + 1) + _SEMITONES[letter] + alter)
    if not out:
        raise ValueError(f"cannot derive pitch from surface {surface!r} in node {node_id}")
    return out


def _node_pitches(node) -> list[int]:
    """节点音高列表；空列表表示这是个没有音高的 note 节点（调用方必须报错）。"""
    analysis = node.analysis
    surface = analysis.get("_surface") or node.surface or ""
    tokens = [token for token in surface.split() if "=" not in token]
    stack = analysis.get("stack")
    if isinstance(stack, list) and stack:
        items = [item for item in stack if isinstance(item, dict)]
        pitches = [item.get("midi") for item in items]
        if any(p is None for p in pitches):
            if not tokens:
                return []
            fallback = _surface_pitches("+".join(tokens), node.id)
            if len(fallback) != len(pitches):
                raise ValueError(
                    f"stack of {len(pitches)} note(s) does not match surface "
                    f"{surface!r} in node {node.id}")
            pitches = [p if p is not None else f for p, f in zip(pitches, fallback)]
        return [int(p) for p in pitches]
    midi = analysis.get("midi")
    if midi is None:
        if not tokens:
            return []
        parsed = _surface_pitches("+".join(tokens), node.id)
        if len(parsed) != 1:
            raise ValueError(
                f"note node has {len(parsed)} pitches but no stack: {surface!r} in node {node.id}")
        midi = parsed[0]
    return [int(midi)]


def _bar_ticks(time_signature: str, ppq: int) -> Fraction:
    num, den = _time_signature(time_signature)
    return Fraction(num * 4 * ppq, den)


def _tick_at_bar(bar: int, movements: list[dict], default_time: str, ppq: int) -> int:
    """小节号（0 起）-> 绝对 tick：按各乐章拍号累加小节长度。"""
    if not movements:
        return int(bar * _bar_ticks(default_time, ppq))
    total = Fraction(0)
    for idx, mv in enumerate(movements):
        start = mv["start_bar"]
        if start >= bar:
            break
        end = movements[idx + 1]["start_bar"] if idx + 1 < len(movements) else bar
        span = min(end, bar) - start
        if span > 0:
            total += span * _bar_ticks(mv["time"], ppq)
    return int(total)


def _meter_at(bar: int, movements: list[dict], default_time: str) -> str:
    meter = default_time
    for mv in movements:
        if mv["start_bar"] <= bar:
            meter = mv["time"]
    return meter


def bundle_to_midi(bundle: IRBundle, ppq: int = PPQ, report: dict | None = None) -> bytes:
    """把 IRBundle 写成 SMF Type-1 字节串；同一 bundle 输出恒定。

    `report` 传入 dict 时回填 `pitchless_notes`：IR 里没有音高的 note 节点数。
    只要这个数不为 0 就抛错 —— 没有音高的 note 是编译器的 bug，导出层不替它兜底。
    """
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

    ticks_per_whole = ppq * 4
    default_time = headers.get("time", "4/4")
    movements = _movements(headers.get("movements", ""))
    pitchless_notes = 0
    pitchless_sample = ""
    # 单遍扫描：按 voice 归集事件。原来每个 voice 重扫一遍全谱，60 个声部要扫 60 遍。
    # 时间轴按**小节**定位：barline 把该 voice 的时钟拨到下一小节的起点，
    # 小节内再按时值累加 —— 与渲染器（render_orchestra 在 barline 处把 onset 归零）
    # 一致。按时值一路累加的话，一个小节时值写错的声部会把后面所有音整体带偏。
    events_by_voice: dict[str, list[tuple[int, int, int, int]]] = {}
    bar_by_voice: dict[str, int] = {}
    bar_start_by_voice: dict[str, int] = {}
    onset_by_voice: dict[str, int] = {}
    velocity_by_voice: dict[str, int] = {}
    # 连线：{voice: {pitch: deque[{"end": tick}]}}，FIFO 匹配续段。
    open_ties: dict[str, dict[int, list[dict]]] = {}
    current_voice: str | None = None
    for node in bundle.nodes:
        voice = node.analysis.get("voice")
        if voice is not None:
            current_voice = str(voice)
        if node.type == "barline":
            if current_voice is not None:
                if current_voice not in bar_by_voice:
                    bar_by_voice[current_voice] = 0
                    bar_start_by_voice[current_voice] = 0
                bar_by_voice[current_voice] += 1
                bar_start_by_voice[current_voice] += int(
                    _bar_ticks(_meter_at(bar_by_voice[current_voice] - 1, movements, default_time), ppq))
                onset_by_voice[current_voice] = 0
            continue
        if node.type not in ("note", "rest"):
            continue
        voice = str(node.analysis.get("voice") or "voice")
        if voice not in bar_by_voice:
            bar_by_voice[voice] = 0
            bar_start_by_voice[voice] = 0
            onset_by_voice[voice] = 0
            velocity_by_voice[voice] = 80
            events_by_voice[voice] = []
            open_ties[voice] = {}
            if voice not in voices:
                voices.append(voice)
        # 连线续段（tieEnd）落在小节线处、不占本小节时值，也不重新触发；
        # late 事件在本小节线之后才起音，位置由 at= 显式给出，同样不占本小节时值。
        continuation = _flag(node.analysis.get("tieEnd"))
        tie_start = _flag(node.analysis.get("tieStart"))
        late = _flag(node.analysis.get("late"))
        duration = int(round(float(_node_duration(node)) * ticks_per_whole))
        if continuation:
            # 续段不改力度状态：note-on 的力度在连线起点就已经定了。
            velocity = velocity_by_voice[voice]
            tick = bar_start_by_voice[voice]
        elif late:
            velocity = _velocity(node.analysis.get("dyn"), velocity_by_voice[voice])
            velocity_by_voice[voice] = velocity
            at = node.analysis.get("at")
            offset = int(round(float(Fraction(str(at))) * ticks_per_whole)) if at not in (None, "") else 0
            tick = bar_start_by_voice[voice] + offset
        else:
            velocity = _velocity(node.analysis.get("dyn"), velocity_by_voice[voice])
            velocity_by_voice[voice] = velocity
            tick = bar_start_by_voice[voice] + onset_by_voice[voice]
        if node.type == "note":
            pitches = _node_pitches(node)
            if not pitches:
                pitchless_notes += 1
                pitchless_sample = pitchless_sample or (
                    f"{node.id} surface={node.analysis.get('_surface')!r}")
            for pitch in sorted(set(pitches)):
                if continuation:
                    chain = open_ties[voice].get(pitch)
                    if not chain:
                        raise ValueError(
                            f"tie continuation for pitch {pitch} in voice {voice} has no "
                            f"open tie (node {node.id})")
                    head = chain.pop(0)
                    head["end"] = tick + max(duration, 1)
                    if tie_start:
                        chain.append(head)               # 仍然开着，排回队尾等下一段
                    else:
                        events_by_voice[voice].append((head["end"], 0, pitch, 0))
                    continue
                events_by_voice[voice].append((tick, 2, pitch, velocity))
                if tie_start:
                    open_ties[voice].setdefault(pitch, []).append(
                        {"end": tick + max(duration, 1)})
                else:
                    events_by_voice[voice].append((tick + max(duration, 1), 0, pitch, 0))
        if not continuation and not late:
            onset_by_voice[voice] += duration

    if report is not None:
        report["pitchless_notes"] = pitchless_notes
    if pitchless_notes:
        # 没有音高的 note 节点是编译器的 bug，不该由导出层悄悄当成休止。
        raise ValueError(
            f"{pitchless_notes} note node(s) have no pitch (first: {pitchless_sample}); "
            f"the compiler must not emit pitch-less notes")
    dangling = [(voice, pitch) for voice, chains in open_ties.items()
                for pitch, chain in chains.items() if chain]
    if dangling:
        raise ValueError(
            f"tie started but never closed: {dangling[:5]} — 谱面里的连线缺收尾")

    conductor = [(0, _text(0x03, headers.get("title", "ScoreIR")))]
    if movements:
        total_bars = max(bar_by_voice.values()) + 1 if bar_by_voice else 0
        for mv in movements:
            if mv["start_bar"] >= total_bars:
                raise ValueError(
                    f"movement {mv['index']} starts at bar {mv['start_bar']} but the score "
                    f"has only {total_bars} bar(s)")
            tick = _tick_at_bar(mv["start_bar"], movements, default_time, ppq)
            bpm = _tempo_bpm(mv["tempo"])
            num, den = _time_signature(mv["time"])
            conductor.append((tick, _meta(0x51, int(60_000_000 / bpm).to_bytes(3, "big"))))
            conductor.append((tick, _meta(0x58, bytes([num, den.bit_length() - 1, 24, 8]))))
    else:
        num, den = _time_signature(default_time)
        bpm = _tempo_bpm(headers.get("tempo", ""))
        conductor.append((0, _meta(0x51, int(60_000_000 / bpm).to_bytes(3, "big"))))
        conductor.append((0, _meta(0x58, bytes([num, den.bit_length() - 1, 24, 8]))))
    conductor.append((0, _meta(0x59, struct.pack(">bB", _key_signature(headers.get("key", "C")), 1 if "minor" in headers.get("key", "").lower() else 0))))
    tracks = [_track_chunk(conductor)]

    # program -> channel（跳过 9）
    channel_of: dict[int, int] = {}

    for voice in voices:
        program = _program(voice)
        if program not in channel_of:
            used = set(channel_of.values())
            free = [c for c in range(16) if c != 9 and c not in used]
            # 超过 15 个 program 时只能复用通道；记在 LIMITATIONS 里，不静默丢声部。
            channel_of[program] = free[0] if free else program % 15
        channel = channel_of[program]

        events = [
            (tick, order, bytes([(0x90 if order == 2 else 0x80) | channel,
                                 pitch & 0x7F, velocity & 0x7F]))
            for tick, order, pitch, velocity in events_by_voice.get(voice, [])
        ]
        track: list[tuple[int, bytes]] = [(0, _text(0x03, voice))]
        track.append((0, bytes([0xC0 | channel, program & 0x7F])))
        track.extend((t, data) for t, _, data in sorted(events, key=lambda e: (e[0], e[1])))
        tracks.append(_track_chunk(track))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), ppq)
    return header + b"".join(tracks)


def write_midi(bundle: IRBundle, path, ppq: int = PPQ) -> dict:
    from pathlib import Path
    report: dict = {}
    data = bundle_to_midi(bundle, ppq=ppq, report=report)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return {"out": str(p), "bytes": len(data), "tracks": struct.unpack(">H", data[10:12])[0],
            "ppq": ppq, "pitchless_notes": report.get("pitchless_notes", 0)}

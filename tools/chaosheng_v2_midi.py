# -*- coding: utf-8 -*-
"""《潮生》score.txt → 多端口 MIDI（供采样音源渲染）。

- 每声部一条轨，按 15 个旋律通道分端口（port 0..3），无音高打击乐走 Channel 10；
- 音色取 tools/orch_map.py 的 GM_PROGRAM / DRUM_NOTE（与仓库既有管弦 MIDI 一致）；
- 力度取 dyn 阶梯 + artic=accent 加重 + artic=staccato 缩短时值；
- 速度/拍号按 # movements: 头写，每乐章一份 MIDI + 一份全曲 MIDI。

用法：python tools/chaosheng_midi.py [--out artifacts/chaosheng/master/midi]
"""
from __future__ import annotations

import argparse
import re
import struct
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import instruments as I  # noqa: E402
from tools import orch_map as M  # noqa: E402

PPQ = 480
LADDER = ("ppp", "pp", "p", "mp", "mf", "f", "ff", "fff")
VEL = (34, 46, 58, 72, 86, 100, 114, 126)
DRUM_CH = 9


def vlq(v: int) -> bytes:
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80)
        v >>= 7
    return bytes(reversed(out))


def track_chunk(events: list[tuple[int, bytes]]) -> bytes:
    events = sorted(events, key=lambda x: x[0])
    body = bytearray()
    last = 0
    for tick, msg in events:
        body += vlq(tick - last) + msg
        last = tick
    body += vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(body)) + bytes(body)


def meta(kind: int, data: bytes) -> bytes:
    return bytes([0xFF, kind]) + vlq(len(data)) + data


def parse_movements(lines):
    for ln in lines:
        if ln.startswith("# movements:"):
            out = []
            for seg in ln.split(":", 1)[1].split(";"):
                f = seg.strip().split("|")
                if len(f) >= 6:
                    beats = int(f[3].split("/")[0])
                    bpm = float(re.search(r"[\d.]+", f[4]).group(0))
                    out.append({"start": int(f[5]), "beats": beats, "bpm": bpm,
                                "time": f[3], "name": f[1]})
            return sorted(out, key=lambda x: x["start"])
    raise SystemExit("找不到 # movements: 头")


def parse_score(lines):
    parts = []
    events = []
    cur = None
    bar = -1
    pos = 0.0
    dyn_i = 4
    for ln in lines:
        if ln.startswith("# part:"):
            cur = ln.split(":", 1)[1].strip()
            parts.append({"id": cur, "inst": None})
            bar = -1
            pos = 0.0
            dyn_i = 4
            continue
        if ln.startswith("# instrument:") and parts:
            parts[-1]["inst"] = ln.split(":", 1)[1].strip()
            continue
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if s == "|":
            bar += 1
            pos = 0.0
            continue
        if cur is None:
            continue
        toks = s.split()
        dm = re.search(r"d=([\d/\.]+)", s)
        try:
            # score.txt 的 d= 以全音符为单位（1 = 全音符，1/8 = 八分音符），
            # 这里统一换算成四分音符数（1 个四分音符 = PPQ tick）
            dur_q = float(Fraction(dm.group(1))) * 4.0 if dm else 4.0
        except Exception:
            dur_q = 4.0
        m2 = re.search(r"dyn=(\w+)", s)
        if m2 and m2.group(1) in LADDER:
            dyn_i = LADDER.index(m2.group(1))
        if toks[0].startswith("R"):
            pos += dur_q
            continue
        hp = None
        if "cresc=true" in s:
            hp = "cresc"
        elif "dim=true" in s:
            hp = "dim"
        events.append({"part": cur, "inst": parts[-1]["inst"], "bar": bar,
                       "pos": pos, "dur": dur_q, "pitches": toks[0].split("+"),
                       "vel": VEL[dyn_i], "dyn_i": dyn_i, "hp": hp,
                       "hp_end": "hairpinEnd=true" in s,
                       "stacc": "artic=staccato" in s,
                       "accent": "artic=accent" in s})
        pos += dur_q
    apply_hairpins(events)
    return parts, events


def apply_hairpins(events):
    """把 cresc/dim 发卡线展开成逐音力度斜坡（起点 dyn 到相邻一档）。"""
    by_part = {}
    for ev in events:
        by_part.setdefault(ev["part"], []).append(ev)
    for pid, evs in by_part.items():
        start = None
        for i, ev in enumerate(evs):
            if ev["hp"] in ("cresc", "dim") and start is None:
                start = i
            if ev["hp_end"] and start is not None:
                i0 = evs[start]["dyn_i"]
                d = evs[start]["hp"]
                i1 = min(len(LADDER) - 1, i0 + 1) if d == "cresc" else max(0, i0 - 1)
                v0, v1 = VEL[i0], VEL[i1]
                span = i - start
                for j in range(start, i + 1):
                    t = (j - start) / span if span else 1.0
                    evs[j]["vel"] = int(round(v0 + t * (v1 - v0)))
                start = None


def hz_midi(name: str) -> int | None:
    a = I.name_to_alter(name)
    if a is None:
        return None
    letter, alter, octave = a
    return 12 * (octave + 1) + I.LETTER_SEMITONE[letter] + alter


def assign_channels(parts):
    """返回 part_id -> (port, chan, program, drum_note)。"""
    pitched = [p for p in parts if not (I.resolve(p["inst"]).unpitched
                                        if I.resolve(p["inst"]) else False)]
    drums = [p for p in parts if p not in pitched]
    out = {}
    chans = [c for c in range(16) if c != DRUM_CH]
    for i, p in enumerate(pitched):
        port = i // len(chans)
        chan = chans[i % len(chans)]
        prog = M.gm_program(p["inst"])
        out[p["id"]] = (port, chan, prog, None)
    for p in drums:
        out[p["id"]] = (0, DRUM_CH, 0, M.drum_note(p["inst"]))
    return out


def build_midi(parts, events, mvs, bar_from: int, bar_to: int,
               title: str, port_only: int | None = None) -> bytes:
    chmap = assign_channels(parts)
    # 时间轴：tick = 每小节按拍号累加
    def bar_ticks(b):
        mv = mvs[0]
        for m in mvs:
            if b >= m["start"]:
                mv = m
        return int(PPQ * mv["beats"])

    # 每小节起始 tick
    tick_at = {}
    t = 0
    for b in range(bar_from, bar_to + 1):
        tick_at[b] = t
        t += bar_ticks(b)
    total_ticks = t

    def tick_of(bar, pos_q):
        mv = mvs[0]
        for m in mvs:
            if bar >= m["start"]:
                mv = m
        return tick_at[bar] + int(round(pos_q * PPQ))

    # 速度/拍号轨
    tempo_ev = [(0, meta(0x03, title.encode("utf-8")))]
    for m in mvs:
        if m["start"] < bar_from or m["start"] >= bar_to:
            continue
        tk = tick_at[m["start"]]
        tempo_ev.append((tk, meta(0x51, struct.pack(">I", int(60e6 / m["bpm"]))[1:])))
        num, den = m["time"].split("/")
        tempo_ev.append((tk, meta(0x58, bytes([int(num), int(den).bit_length() - 1,
                                               24, 8]))))
    tracks = [track_chunk(tempo_ev)]

    by_part: dict[str, list] = {}
    for ev in events:
        if bar_from <= ev["bar"] < bar_to:
            by_part.setdefault(ev["part"], []).append(ev)

    for p in parts:
        port, chan, prog, drum = chmap[p["id"]]
        if port_only is not None and port != port_only:
            continue
        evs = [(0, meta(0x21, bytes([port]))),
               (0, meta(0x03, p["id"].encode("utf-8"))),
               (0, bytes([0xC0 | chan, prog])),
               (0, bytes([0xB0 | chan, 7, 100])),
               (0, bytes([0xB0 | chan, 11, 127])),
               (0, bytes([0xB0 | chan, 10, 64]))]
        for ev in by_part.get(p["id"], []):
            if drum is not None:
                key = drum
            else:
                keys = [k for k in (hz_midi(x) for x in ev["pitches"]) if k]
                if not keys:
                    continue
                key = keys[0]
            t0 = tick_of(ev["bar"], ev["pos"])
            full = ev["dur"] * PPQ
            if ev["stacc"]:
                dur = int(round(full * 0.45))
            else:
                # 连奏：只留一个固定的短气口（约 18 tick），长音不再按比例被截短
                dur = int(round(max(full - 18.0, full * 0.88)))
            dur = max(dur, 20)
            vel = ev["vel"] + (14 if ev["accent"] else 0)
            vel = max(1, min(127, vel))
            evs.append((int(t0), bytes([0x90 | int(chan), int(key), int(vel)])))
            evs.append((int(t0 + dur), bytes([0x80 | int(chan), int(key), 0])))
        tracks.append(track_chunk(evs))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
    return header + b"".join(tracks)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", default=str(ROOT / "artifacts/chaosheng-v2/score.txt"))
    ap.add_argument("--out", default=str(ROOT / "artifacts/chaosheng-v2/master/midi"))
    a = ap.parse_args()
    lines = Path(a.score).read_text(encoding="utf-8").splitlines()
    mvs = parse_movements(lines)
    parts, events = parse_score(lines)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    total_bars = max(e["bar"] for e in events) + 1
    for i, m in enumerate(mvs):
        end = mvs[i + 1]["start"] if i + 1 < len(mvs) else total_bars
        data = build_midi(parts, events, mvs, m["start"], end,
                          f"潮生 {m['name']}")
        p = out / f"chaosheng-mv{i + 1}.mid"
        p.write_bytes(data)
        print(f"{p} bars={m['start']}..{end} bpm={m['bpm']} bytes={len(data)}")
    data = build_midi(parts, events, mvs, 0, total_bars, "潮生")
    p = out / "chaosheng.mid"
    p.write_bytes(data)
    print(f"{p} bars={total_bars} bytes={len(data)}")
    # 渲染用：按端口拆成 4 份单端口 MIDI（tinysoundfont 只有 16 通道）
    for i, m in enumerate(mvs):
        end = mvs[i + 1]["start"] if i + 1 < len(mvs) else total_bars
        for port in range(4):
            d = build_midi(parts, events, mvs, m["start"], end,
                           f"潮生 {m['name']} port{port}", port_only=port)
            q = out / f"chaosheng-mv{i + 1}-port{port}.mid"
            q.write_bytes(d)
    # 渲染清单：每个端口用了哪些通道、什么音色
    chmap = assign_channels(parts)
    man = {}
    for pid, (port, chan, prog, drum) in chmap.items():
        man.setdefault(str(port), []).append(
            {"part": pid, "chan": chan, "program": prog, "drums": drum is not None})
    (out / "channels.json").write_text(
        __import__("json").dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print("port stems written")


if __name__ == "__main__":
    main()

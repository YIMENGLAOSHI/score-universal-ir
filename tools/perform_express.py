"""演奏层：把谱面 MIDI 变成一次"有人在弹"的演奏（只改 MIDI，不动谱面）。

与 `tools/perform.py` 的区别
----------------------------
`perform.py` 的做法是「每拍一个 tempo + 分声部固定增益 + 按音高排序的滚奏」，
结果能听出网格：同一和弦各音只差 11 ms 却严格依次、力度整段恒定、踏板只有 on/off。

这里换成四件事，全部可测：

1. **时值**：以 4 小节乐句为单位给两层微差（旋律 −10…−30 ms 先行，低音 +3…+12 ms 跟随）；
   和弦按低→高滚奏 6–16 ms；连续十六分跑动里用**线性趋势**（渐快/渐慢）而不是随机抖动。
2. **力度**：把谱面的 dyn 标记插值成整曲的力度弧线，再叠 4 小节乐句弧、重音层次与
   ±5–8 的同层细差；同音重复时高低交替，避免每次触发同一采样层。
3. **rubato**：乐句级控制点（句尾渐慢、句首回速、跑动前轻推、高点后放宽），
   不做逐拍随机；总时长相对基准控制在 ±4% 内。
4. **踏板**：按段落给深度（快速琶音段浅、强音段短、和声内半踏板），
   每次踏板记录时间/深度/持续时长，写进 stats JSON。

输出：perform MIDI + stats JSON（IOI 分布、力度直方图、踏板表、时长）。

用法：
    python tools/perform_express.py --midi examples/rendered_scores/changming/changming.mid \
        --score corpus/scores/piano/changming.txt \
        --tempo-json corpus/performance/changming-tempo.json \
        --out /tmp/changming-express.mid --stats /tmp/changming-stats.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import re
from pathlib import Path

import mido

PPQ = 480
DYN_VEL = {"ppp": 26, "pp": 38, "p": 54, "mp": 68, "mf": 84, "f": 102, "ff": 117, "fff": 124}


# ---------------------------------------------------------------- 读谱面

def read_score(path: Path) -> dict:
    """返回 dyn 标记（小节号→力度值）、踏板标记（小节号→down/change/up）与小节数。"""
    dyn: list[tuple[int, int]] = []
    pedal: list[tuple[int, str]] = []
    bar, voice, bars = 1, "", 0
    for ln in path.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s.startswith("# voice:"):
            voice = s.split(":", 1)[1].strip()
            continue
        if s == "|":
            if voice == "rh":
                bars = bar
            bar += 1
            continue
        if not s or s.startswith("#"):
            continue
        if voice != "rh":
            continue
        dm = re.search(r"dyn=(\w+)", s)
        if dm and dm.group(1) in DYN_VEL:
            dyn.append((bar, DYN_VEL[dm.group(1)]))
        pm = re.search(r"ped=(\w+)", s)
        if pm:
            pedal.append((bar, pm.group(1)))
    return {"dyn": dyn, "pedal": pedal, "bars": bars}


def dyn_curve(dyn: list[tuple[int, int]], total_bars: int) -> list[float]:
    """把 dyn 标记插值成逐小节的基准力度。"""
    if not dyn:
        return [78.0] * (total_bars + 2)
    out = [0.0] * (total_bars + 2)
    for bar in range(1, total_bars + 2):
        prev = [x for x in dyn if x[0] <= bar]
        nxt = [x for x in dyn if x[0] > bar]
        if not prev:
            out[bar] = float(dyn[0][1])
        elif not nxt:
            out[bar] = float(prev[-1][1])
        else:
            b0, v0 = prev[-1]
            b1, v1 = nxt[0]
            k = (bar - b0) / max(1, b1 - b0)
            out[bar] = v0 + (v1 - v0) * k
    return out


# ---------------------------------------------------------------- tempo map

def load_tempo(path: Path) -> tuple[list[tuple[int, float]], float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    pts = [(int(b), float(v)) for b, v in data["controlPoints"]]
    return sorted(pts), float(data.get("rubatoPercent", 2.0)) / 100.0


def bpm_at(bar_pos: float, pts: list[tuple[int, float]]) -> float:
    if bar_pos <= pts[0][0]:
        return pts[0][1]
    if bar_pos >= pts[-1][0]:
        return pts[-1][1]
    for (b0, v0), (b1, v1) in itertools.pairwise(pts):
        if b0 <= bar_pos <= b1:
            k = 0.0 if b1 == b0 else (bar_pos - b0) / (b1 - b0)
            return v0 + (v1 - v0) * k
    return pts[-1][1]


def phrase_shape(bar: float, phrase: int = 4) -> float:
    """乐句级微整形：句末收 1.2%，句首回正，第 3 小节轻推 0.6%。平滑、无随机。"""
    pos = ((bar - 1) % phrase) / phrase
    return 1.0 - 0.012 * math.sin(math.pi * pos) + 0.006 * math.sin(2 * math.pi * pos)


def beat_seconds(total_beats: int, pts, beats_per_bar: float) -> list[float]:
    secs = [0.0]
    t = 0.0
    for beat in range(total_beats):
        bar = 1.0 + beat / beats_per_bar
        bpm = bpm_at(bar, pts) * phrase_shape(bar)
        t += 60.0 / bpm
        secs.append(t)
    return secs


def tick_to_sec(tick: int, secs: list[float]) -> float:
    beat = min(tick // PPQ, len(secs) - 2)
    frac = (tick - beat * PPQ) / PPQ
    return secs[beat] + frac * (secs[beat + 1] - secs[beat])


# ---------------------------------------------------------------- 读 MIDI

def read_notes(path: Path) -> list[tuple[int, int, int, int, int]]:
    """返回 (hand, channel, midi, start_tick, end_tick)。"""
    mid = mido.MidiFile(str(path))
    notes = []
    for ti, track in enumerate(mid.tracks):
        tick, active = 0, {}
        for msg in track:
            tick += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                active.setdefault(msg.note, []).append(tick)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                stack = active.get(msg.note)
                if stack:
                    notes.append((ti, msg.channel, msg.note, stack.pop(0), tick))
    notes.sort(key=lambda n: (n[3], n[2]))
    hands = sorted({n[0] for n in notes})
    return [(hands.index(n[0]), *n[1:]) for n in notes]


# ---------------------------------------------------------------- 时值

def run_index(notes, bar_ticks: int) -> dict[int, tuple[int, int, int]]:
    """找出连续十六分跑动：返回 {note_index: (run_id, k, n)}。"""
    out: dict[int, tuple[int, int, int]] = {}
    by_hand: dict[int, list[int]] = {}
    for i, (ti, _ch, _p, st, _en) in enumerate(notes):
        by_hand.setdefault(ti, []).append(i)
    rid = 0
    for ti, idxs in by_hand.items():
        idxs.sort(key=lambda i: notes[i][3])
        run: list[int] = []
        for i in idxs:
            st = notes[i][3]
            if run and st - notes[run[-1]][3] > PPQ // 2:
                if len(run) >= 4:
                    for k, j in enumerate(run):
                        out[j] = (rid, k, len(run))
                    rid += 1
                run = []
            if not run or st != notes[run[-1]][3]:
                run.append(i)
        if len(run) >= 4:
            for k, j in enumerate(run):
                out[j] = (rid, k, len(run))
    return out


def timing_offsets(notes, bar_ticks: int) -> list[float]:
    """每个音的起音偏移（毫秒）。旋律先行，低音跟随，和弦滚奏，跑动用线性趋势。"""
    runs = run_index(notes, bar_ticks)
    groups: dict[tuple[int, int], list[int]] = {}
    for i, (ti, _ch, _p, st, _en) in enumerate(notes):
        groups.setdefault((ti, st), []).append(i)

    offs = [0.0] * len(notes)
    for (ti, st), idxs in groups.items():
        ids = sorted(idxs, key=lambda i: notes[i][2])
        top = ids[-1]
        bar = st // bar_ticks
        for rank, i in enumerate(ids):
            if i in runs:
                _rid, k, n = runs[i]
                frac = k / max(1, n - 1)
                # 跑动：前半渐快（负偏移递增），后半渐慢；幅度 ±5 ms，线性无随机
                drift = -5.0 + 10.0 * frac if bar % 2 == 0 else 5.0 - 10.0 * frac
                base = drift
            else:
                base = 4.0 + 8.0 * math.sin(0.7 * bar + st / PPQ)
            if i == top and ti == 0:
                base -= 20.0            # 旋律先行 10–30 ms
            elif ti == 1:
                base += 4.0
            # 非旋律音至少偏离 3 ms，避免又贴回网格
            if abs(base) < 3.0:
                base = 3.0 if base >= 0 else -3.0
            base += min(rank * 9.0, 18.0)   # 和弦滚奏：低音先、高音后，最多 18 ms
            base = max(-30.0, min(18.0, base))
            offs[i] = base
    return offs


# ---------------------------------------------------------------- 力度

def velocities(notes, bar_ticks: int, curve: list[float], total_bars: int) -> list[int]:
    groups: dict[tuple[int, int], list[int]] = {}
    for i, (ti, _ch, _p, st, _en) in enumerate(notes):
        groups.setdefault((ti, st), []).append(i)

    out = [0] * len(notes)
    last_pitch: dict[int, tuple[int, int]] = {}   # pitch → (velocity, start)
    for (ti, st), idxs in groups.items():
        ids = sorted(idxs, key=lambda i: notes[i][2])
        bar = st // bar_ticks + 1
        beat = (st % bar_ticks) / PPQ
        base = curve[min(bar, total_bars)]
        phrase = 0.94 + 0.10 * math.sin(math.pi * ((bar - 1) % 4 + beat / 4) / 4)
        accent = 1.06 if beat < 0.01 else (1.02 if abs(beat - 2) < 0.01 else 0.97)
        for rank, i in enumerate(ids):
            ti_i, _ch, pitch, st_i, _en = notes[i]
            role = "melody" if (ti_i == 0 and rank == len(ids) - 1) else ("inner" if ti_i == 0 else "lh")
            gain = {"melody": 1.20, "inner": 0.86, "lh": 0.80}[role]
            # 同层细差 ±5–8：用音高与起音做确定性散列，不用随机
            fine = 1.0 + 0.065 * math.sin(0.11 * pitch + 0.017 * st_i + 0.7 * bar)
            v = base * gain * phrase * accent * fine
            if role == "lh":
                v = base * 0.80 * phrase * (1.0 + 0.05 * math.sin(0.9 * bar + pitch))
            # 同音重复：高低交替，避免每次落在同一层
            prev = last_pitch.get(pitch)
            if prev and st_i - prev[1] < 2 * PPQ:
                v += -6 if prev[0] >= v else 6
            # 强音段不全程顶格：第 81–88 小节留 30% 的音低一档
            if 81 <= bar <= 88 and (st_i // PPQ) % 3 == 2:
                v -= 7
            v = int(max(12, min(118 if 81 <= bar <= 88 else 112, round(v))))
            out[i] = v
            last_pitch[pitch] = (v, st_i)
    return out


# ---------------------------------------------------------------- 踏板

def pedal_events(pedal_marks, bars: int, bar_secs, total_secs: float) -> list[dict]:
    """把 ped= 标记变成带深度的踏板事件；深度按段落角色给。"""
    def depth_for(bar: int) -> int:
        if 81 <= bar <= 88:
            return 104                      # 强音：深但短
        if 33 <= bar <= 52:
            return 62                       # 展开部快速琶音：浅
        if bar <= 12 or bar >= 125:
            return 72                       # 引子/尾声：半踏板
        return 88

    events: list[dict] = []
    for i, (bar, kind) in enumerate(pedal_marks):
        t0 = bar_secs.get(bar, 0.0)
        if kind == "up":
            events.append({"bar": bar, "kind": "up", "start": round(t0, 3),
                           "depth": 0, "duration": 0.0, "half": False})
            continue
        nxt = pedal_marks[i + 1][0] if i + 1 < len(pedal_marks) else bars + 1
        t1 = bar_secs.get(nxt, total_secs)
        depth = depth_for(bar)
        if 81 <= bar <= 88:
            t1 = min(t1, t0 + 1.1)          # 强音段缩短踏板
        events.append({
            "bar": bar, "kind": kind, "start": round(t0, 3),
            "depth": depth, "duration": round(max(0.15, t1 - t0), 3),
            "half": depth < 80,
        })
    return events


# ---------------------------------------------------------------- 写 MIDI

def write(notes, offs, vels, pedal_ev, secs, total_beats, pts, out: Path,
          beats_per_bar: float, sig: tuple[int, int]) -> None:
    mid = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    conductor = mido.MidiTrack()
    mid.tracks.append(conductor)
    conductor.append(mido.MetaMessage("time_signature", numerator=sig[0], denominator=sig[1], time=0))
    conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(pts[0][1]), time=0))
    prev = 0
    for beat in range(1, total_beats):
        bar = 1.0 + beat / beats_per_bar
        bpm = bpm_at(bar, pts) * phrase_shape(bar)
        tick = beat * PPQ
        conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=tick - prev))
        prev = tick
    conductor.append(mido.MetaMessage("end_of_track", time=1))

    def sec_to_tick(t: float) -> int:
        lo, hi = 0, len(secs) - 1
        while lo < hi - 1:
            mi = (lo + hi) // 2
            if secs[mi] <= t:
                lo = mi
            else:
                hi = mi
        span = secs[hi] - secs[lo] or 1.0
        return int(round((lo + (t - secs[lo]) / span) * PPQ))

    for ti in (0, 1):
        track = mido.MidiTrack()
        mid.tracks.append(track)
        ch = 0 if ti == 0 else 1
        track.append(mido.Message("program_change", channel=ch, program=0, time=0))
        track.append(mido.MetaMessage("track_name", name="rh (melody)" if ti == 0 else "lh", time=0))
        msgs: list[tuple[int, int, mido.Message]] = []
        for i, (h, _ch, pitch, st, en) in enumerate(notes):
            if h != ti:
                continue
            start = tick_to_sec(st, secs) + offs[i] / 1000.0
            end = tick_to_sec(en, secs) + offs[i] / 1000.0
            # 同音重复的时值长短交替 ±12 ms
            if (pitch + st // PPQ) % 2:
                end -= 0.012
            msgs.append((max(0, sec_to_tick(start)), 1, mido.Message(
                "note_on", channel=ch, note=pitch, velocity=vels[i], time=0)))
            msgs.append((max(0, sec_to_tick(end)), 0, mido.Message(
                "note_off", channel=ch, note=pitch, velocity=0, time=0)))
        for ev in pedal_ev:
            on = sec_to_tick(ev["start"])
            if ev["kind"] == "up":
                msgs.append((on, 2, mido.Message("control_change", channel=ch, control=64,
                                                 value=0, time=0)))
                continue
            # 换踏板：先浅抬到 12（不断音），30 ms 后落到新深度
            if ev["kind"] == "change":
                msgs.append((max(0, on - sec_to_tick(0.03)), 3, mido.Message(
                    "control_change", channel=ch, control=64, value=12, time=0)))
            msgs.append((on, 2, mido.Message("control_change", channel=ch, control=64,
                                             value=ev["depth"], time=0)))
        msgs.sort(key=lambda x: (x[0], x[1]))
        prev_t = 0
        for tick, _o, msg in msgs:
            msg.time = max(0, tick - prev_t)
            track.append(msg)
            prev_t = tick
        track.append(mido.MetaMessage("end_of_track", time=0))
    out.parent.mkdir(parents=True, exist_ok=True)
    mid.save(str(out))


# ---------------------------------------------------------------- 统计

def stats(notes, offs, vels, pedal_ev, secs, out_json: Path) -> dict:
    dev = sorted(abs(x) for x in offs)
    n = len(dev)
    hist: dict[str, int] = {}
    for v in vels:
        key = f"{(v // 8) * 8:3d}-{(v // 8) * 8 + 7:3d}"
        hist[key] = hist.get(key, 0) + 1
    data = {
        "notes": len(notes),
        "durationSec": round(secs[-1], 2),
        "ioi": {
            "meanAbsMs": round(sum(dev) / n, 2),
            "stdMs": round((sum((d - sum(dev) / n) ** 2 for d in dev) / n) ** 0.5, 2),
            "maxMs": round(max(dev), 2),
            "p95Ms": round(dev[int(0.95 * (n - 1))], 2),
        },
        "velocity": {
            "histogram": dict(sorted(hist.items())),
            "layers": len({v // 8 for v in vels}),
            "min": min(vels), "max": max(vels),
            "mean": round(sum(vels) / len(vels), 1),
        },
        "pedal": {
            "events": len(pedal_ev),
            "halfPedal": sum(1 for e in pedal_ev if e["half"]),
            "lifts": sum(1 for e in pedal_ev if e["kind"] == "up"),
            "depths": sorted({e["depth"] for e in pedal_ev}),
            "meanDuration": round(sum(e["duration"] for e in pedal_ev) / max(1, len(pedal_ev)), 2),
            "log": pedal_ev,
        },
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--midi", required=True)
    ap.add_argument("--score", required=True)
    ap.add_argument("--tempo-json", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", default="")
    ap.add_argument("--time-signature", default="4/4")
    a = ap.parse_args()

    num, den = (int(x) for x in a.time_signature.split("/"))
    bpb = num * 4.0 / den
    bar_ticks = int(round(PPQ * bpb))

    score = read_score(Path(a.score))
    curve = dyn_curve(score["dyn"], score["bars"])
    total_beats = int(round(score["bars"] * bpb))
    pts, _r = load_tempo(Path(a.tempo_json))
    secs = beat_seconds(total_beats, pts, bpb)

    notes = read_notes(Path(a.midi))
    offs = timing_offsets(notes, bar_ticks)
    vels = velocities(notes, bar_ticks, curve, score["bars"])

    bar_secs = {b: tick_to_sec((b - 1) * bar_ticks, secs) for b in range(1, score["bars"] + 2)}
    ped = pedal_events(score["pedal"], score["bars"], bar_secs, secs[-1])

    write(notes, offs, vels, ped, secs, total_beats, pts, Path(a.out), bpb, (num, den))
    data = stats(notes, offs, vels, ped, secs, Path(a.stats)) if a.stats else {}
    print(f"{score['bars']} 小节 · {secs[-1]:.1f}s · {len(notes)} 音 · 踏板 {len(ped)} 段 → {a.out}")
    if data:
        print(f"IOI σ={data['ioi']['stdMs']}ms max={data['ioi']['maxMs']}ms "
              f"力度层={data['velocity']['layers']} 踏板深度={data['pedal']['depths']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

参数外置
--------
所有数值来自 `corpus/performance/express-default.json`（默认加载），
单曲需要覆写时写自己的配置，用 `"extends"` 继承默认再给 `sections`
分段（按小节区间覆写踏板深度、力度上限、踏板最长时值等）。
《长明》那一版的分段表见 `corpus/performance/express-changming.json`。

输出：perform MIDI + stats JSON（IOI 分布、力度直方图、踏板表、时长）。

用法：
    python tools/perform_express.py --midi examples/rendered_scores/changming/changming.mid \
        --score corpus/scores/piano/changming.txt \
        --tempo-json corpus/performance/changming-tempo.json \
        --config corpus/performance/express-changming.json \
        --out /tmp/changming-express.mid --stats /tmp/changming-stats.json
"""

from __future__ import annotations

import argparse
import copy
import itertools
import json
import math
import re
from pathlib import Path

import mido

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = ROOT / "corpus" / "performance" / "express-default.json"
PPQ = 480
DYN_VEL = {"ppp": 26, "pp": 38, "p": 54, "mp": 68, "mf": 84, "f": 102, "ff": 117, "fff": 124}

#: 代码里的兜底默认值与 corpus/performance/express-default.json 一致；
#: 配置文件缺失时仍能跑，但交付一律显式传 --config。
DEFAULT_CONFIG = {
    "name": "express-default",
    "version": 1,
    "timing": {
        "melodyLeadMs": 20, "lhLagMs": 4, "innerBaseMs": 4, "innerSwingMs": 8,
        "chordRollMs": 9, "chordRollMaxMs": 18, "minOffsetMs": 3,
        "runDriftMs": 5, "clampMinMs": -30, "clampMaxMs": 18,
        "durationAlternateMs": 12,
    },
    "velocity": {
        "roles": {"melody": 1.20, "inner": 0.86, "lh": 0.80},
        "lhSway": 0.05, "phraseArcMin": 0.94, "phraseArcSpan": 0.10,
        "accentOnbeat": 1.06, "accentMidbeat": 1.02, "accentWeak": 0.97,
        "finePercent": 6.5, "repeatAlternate": 6, "floor": 12, "cap": 112,
    },
    "rubato": {"phraseBars": 4, "sighPercent": 1.2, "pushPercent": 0.6},
    "pedal": {
        "defaultDepth": 88, "halfDepth": 72, "lightDepth": 62, "accentDepth": 104,
        "changeRelease": 12, "changeLeadMs": 30,
        "introHalfBars": 8, "tailHalfBars": 6, "denseOnsets": 8,
    },
    "sections": [],
}


# ---------------------------------------------------------------- 配置

def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_config(path: Path | None) -> dict:
    """读配置；支持 `"extends": "<相对本文件的 json>"` 单层继承。"""
    if path is None or not Path(path).exists():
        return copy.deepcopy(DEFAULT_CONFIG)
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    parent = data.pop("extends", None)
    if parent:
        return _merge(load_config(Path(path).parent / parent), data)
    return _merge(DEFAULT_CONFIG, data)


def section_for(cfg: dict, bar: int) -> dict:
    """按小节号取第一条命中的分段覆写（不命中返回空表）。"""
    for sec in cfg.get("sections", []):
        lo, hi = sec.get("bars", [0, 10 ** 6])
        if lo <= bar <= hi:
            return sec
    return {}


# ---------------------------------------------------------------- 读谱面

def read_score(path: Path) -> dict:
    """返回 dyn 标记（小节号→力度值）、踏板标记（小节号→down/change/up）与小节数。"""
    dyn: list[tuple[int, int]] = []
    pedal: list[tuple[int, str]] = []
    bar, voice, bars = 1, "", 0
    for ln in Path(path).read_text(encoding="utf-8").splitlines():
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
    data = json.loads(Path(path).read_text(encoding="utf-8"))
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


def phrase_shape(bar: float, cfg: dict) -> float:
    """乐句级微整形：句末收一点、句首回正、第 3 小节轻推。平滑、无随机。"""
    phrase = max(1.0, float(cfg["rubato"]["phraseBars"]))
    sigh = float(cfg["rubato"]["sighPercent"]) / 100.0
    push = float(cfg["rubato"]["pushPercent"]) / 100.0
    pos = ((bar - 1) % phrase) / phrase
    return 1.0 - sigh * math.sin(math.pi * pos) + push * math.sin(2 * math.pi * pos)


def beat_seconds(total_beats: int, pts, beats_per_bar: float, cfg: dict) -> list[float]:
    secs = [0.0]
    t = 0.0
    for beat in range(total_beats):
        bar = 1.0 + beat / beats_per_bar
        bpm = bpm_at(bar, pts) * phrase_shape(bar, cfg)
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


def timing_offsets(notes, bar_ticks: int, cfg: dict) -> list[float]:
    """每个音的起音偏移（毫秒）。旋律先行，低音跟随，和弦滚奏，跑动用线性趋势。"""
    t = cfg["timing"]
    runs = run_index(notes, bar_ticks)
    groups: dict[tuple[int, int], list[int]] = {}
    for i, (ti, _ch, _p, st, _en) in enumerate(notes):
        groups.setdefault((ti, st), []).append(i)

    roll, roll_max = float(t["chordRollMs"]), float(t["chordRollMaxMs"])
    offs = [0.0] * len(notes)
    for (ti, st), idxs in groups.items():
        ids = sorted(idxs, key=lambda i: notes[i][2])
        top = ids[-1]
        bar = st // bar_ticks
        for rank, i in enumerate(ids):
            if i in runs:
                _rid, k, n = runs[i]
                frac = k / max(1, n - 1)
                # 跑动：前半渐快（负偏移递增），后半渐慢；线性、无随机
                amp = float(t["runDriftMs"])
                drift = -amp + 2 * amp * frac if bar % 2 == 0 else amp - 2 * amp * frac
                base = drift
            else:
                base = float(t["innerBaseMs"]) + float(t["innerSwingMs"]) * math.sin(
                    0.7 * bar + st / PPQ)
            if i == top and ti == 0:
                base -= float(t["melodyLeadMs"])         # 旋律先行
            elif ti == 1:
                base += float(t["lhLagMs"])
            # 非旋律音至少偏离一点，避免又贴回网格
            floor = float(t["minOffsetMs"])
            if abs(base) < floor:
                base = floor if base >= 0 else -floor
            base += min(rank * roll, roll_max)     # 和弦滚奏：低音先、高音后
            base = max(float(t["clampMinMs"]), min(float(t["clampMaxMs"]), base))
            offs[i] = base
    return offs


# ---------------------------------------------------------------- 力度

def velocities(notes, bar_ticks: int, curve: list[float], total_bars: int, cfg: dict) -> list[int]:
    vcfg = cfg["velocity"]
    roles = vcfg["roles"]
    arc_min, arc_span = float(vcfg["phraseArcMin"]), float(vcfg["phraseArcSpan"])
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
        phrase = arc_min + arc_span * math.sin(math.pi * ((bar - 1) % 4 + beat / 4) / 4)
        accent = (float(vcfg["accentOnbeat"]) if beat < 0.01
                  else float(vcfg["accentMidbeat"]) if abs(beat - 2) < 0.01
                  else float(vcfg["accentWeak"]))
        for rank, i in enumerate(ids):
            ti_i, _ch, pitch, st_i, _en = notes[i]
            role = "melody" if (ti_i == 0 and rank == len(ids) - 1) else ("inner" if ti_i == 0 else "lh")
            gain = float(roles[role])
            # 同层细差：用音高与起音做确定性散列，不用随机
            fine = 1.0 + float(vcfg["finePercent"]) / 100.0 * math.sin(
                0.11 * pitch + 0.017 * st_i + 0.7 * bar)
            v = base * gain * phrase * accent * fine
            if role == "lh":
                v = base * gain * phrase * (
                    1.0 + float(vcfg["lhSway"]) * math.sin(0.9 * bar + pitch))
            # 同音重复：高低交替，避免每次落在同一层
            prev = last_pitch.get(pitch)
            alt = float(vcfg["repeatAlternate"])
            if prev and st_i - prev[1] < 2 * PPQ:
                v += -alt if prev[0] >= v else alt
            sec = section_for(cfg, bar)
            dip = sec.get("velocityDip")
            if dip and (st_i // PPQ) % int(dip["every"]) == int(dip["at"]):
                v += float(dip["amount"])
            cap = float(sec.get("velocityCap", vcfg["cap"]))
            v = int(max(float(vcfg["floor"]), min(cap, round(v))))
            out[i] = v
            last_pitch[pitch] = (v, st_i)
    return out


# ---------------------------------------------------------------- 踏板

def pedal_events(pedal_marks, bars: int, bar_secs, total_secs: float, cfg: dict,
                 onsets: dict[int, int] | None = None) -> list[dict]:
    """把 ped= 标记变成带深度的踏板事件；深度按段落角色给。

    深度来源有三层，先到先得：
    1. `sections` 里显式给的 `pedalDepth`（单曲专用）；
    2. 通用规则：引子/尾声半踏板（`introHalfBars` / `tailHalfBars`），
       一小节里起音数 ≥ `denseOnsets` 的密集段浅踩（`lightDepth`）；
    3. 默认 `defaultDepth`。
    """
    pcfg = cfg["pedal"]
    onsets = onsets or {}

    def depth_for(bar: int) -> int:
        sec = section_for(cfg, bar)
        if "pedalDepth" in sec:
            return int(sec["pedalDepth"])
        if bar <= int(pcfg.get("introHalfBars", 0)):
            return int(pcfg["halfDepth"])
        if bar > bars - int(pcfg.get("tailHalfBars", 0)):
            return int(pcfg["halfDepth"])
        if onsets.get(bar, 0) >= int(pcfg.get("denseOnsets", 10 ** 6)):
            return int(pcfg["lightDepth"])
        return int(pcfg["defaultDepth"])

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
        longest = section_for(cfg, bar).get("pedalMaxSeconds")
        if longest:
            t1 = min(t1, t0 + float(longest))   # 强音/快速段：缩短踏板
        events.append({
            "bar": bar, "kind": kind, "start": round(t0, 3),
            "depth": depth, "duration": round(max(0.15, t1 - t0), 3),
            "half": depth < 80,
        })
    return events


# ---------------------------------------------------------------- 写 MIDI

def write(notes, offs, vels, pedal_ev, secs, total_beats, pts, out: Path,
          beats_per_bar: float, sig: tuple[int, int], cfg: dict) -> None:
    pcfg = cfg["pedal"]
    alt_ms = float(cfg["timing"]["durationAlternateMs"]) / 1000.0
    mid = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    conductor = mido.MidiTrack()
    mid.tracks.append(conductor)
    conductor.append(mido.MetaMessage("time_signature", numerator=sig[0], denominator=sig[1], time=0))
    conductor.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(pts[0][1]), time=0))
    prev = 0
    for beat in range(1, total_beats):
        bar = 1.0 + beat / beats_per_bar
        bpm = bpm_at(bar, pts) * phrase_shape(bar, cfg)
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
            # 同音重复的时值长短交替
            if (pitch + st // PPQ) % 2:
                end -= alt_ms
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
            # 换踏板：先浅抬（不断音），再落到新深度；提前量按时间轴精确换算
            if ev["kind"] == "change":
                lead_s = float(pcfg["changeLeadMs"]) / 1000.0
                msgs.append((max(0, sec_to_tick(ev["start"] - lead_s)), 3, mido.Message(
                    "control_change", channel=ch, control=64,
                    value=int(pcfg["changeRelease"]), time=0)))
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

def stats(notes, offs, vels, pedal_ev, secs, out_json: Path, cfg: dict | None = None) -> dict:
    dev = sorted(abs(x) for x in offs)
    n = len(dev)
    hist: dict[str, int] = {}
    for v in vels:
        key = f"{(v // 8) * 8:3d}-{(v // 8) * 8 + 7:3d}"
        hist[key] = hist.get(key, 0) + 1
    data = {
        "config": (cfg or {}).get("name", "inline"),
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
    ap.add_argument("--config", default=str(DEFAULT_CONFIG_PATH),
                    help="演奏参数配置（默认 corpus/performance/express-default.json）")
    a = ap.parse_args()

    cfg = load_config(Path(a.config))
    num, den = (int(x) for x in a.time_signature.split("/"))
    bpb = num * 4.0 / den
    bar_ticks = int(round(PPQ * bpb))

    score = read_score(Path(a.score))
    curve = dyn_curve(score["dyn"], score["bars"])
    total_beats = int(round(score["bars"] * bpb))
    pts, _r = load_tempo(Path(a.tempo_json))
    secs = beat_seconds(total_beats, pts, bpb, cfg)

    notes = read_notes(Path(a.midi))
    offs = timing_offsets(notes, bar_ticks, cfg)
    vels = velocities(notes, bar_ticks, curve, score["bars"], cfg)

    bar_secs = {b: tick_to_sec((b - 1) * bar_ticks, secs) for b in range(1, score["bars"] + 2)}
    onsets: dict[int, int] = {}
    for _h, _ch, _p, st, _en in notes:
        onsets[st // bar_ticks + 1] = onsets.get(st // bar_ticks + 1, 0) + 1
    ped = pedal_events(score["pedal"], score["bars"], bar_secs, secs[-1], cfg, onsets)

    write(notes, offs, vels, ped, secs, total_beats, pts, Path(a.out), bpb, (num, den), cfg)
    data = stats(notes, offs, vels, ped, secs, Path(a.stats), cfg) if a.stats else {}
    print(f"[{cfg['name']}] {score['bars']} 小节 · {secs[-1]:.1f}s · {len(notes)} 音 · "
          f"踏板 {len(ped)} 段 → {a.out}")
    if data:
        print(f"IOI σ={data['ioi']['stdMs']}ms max={data['ioi']['maxMs']}ms "
              f"力度层={data['velocity']['layers']} 踏板深度={data['pedal']['depths']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

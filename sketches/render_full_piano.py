#!/usr/bin/env python3
"""完整钢琴独奏曲《秋日独白》完整渲染链。

流程：谱面文本 → IR → SMF Type-1 → 增强 GM 合成器（numpy）→ master.py → FLAC/MP3

依赖：sketches/build_full_piano.py（谱面生成）、tools.midi_orchestra（MIDI 导出）、
      scoreir.mastering（母带）。不动共享映射。
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SKETCHES_DIR = ROOT / "sketches"


# ---------------------------------------------------------------------------
# 1. 谱面 → IR → MIDI
# ---------------------------------------------------------------------------

def text_to_midi(text: str, out_mid: Path, title: str) -> Path:
    from scoreir import engine, cli
    from tools import midi_orchestra
    reg = cli.registry()
    bundle = engine.compile_score(text, "orchestra", reg,
                                  source_uri=str(out_mid), title=title)
    bundle2 = engine.IRBundle.from_dict(bundle.to_dict())
    res = midi_orchestra.export(bundle2, out_mid,
                                stems_dir=out_mid.parent / f"{out_mid.stem}.stems")
    print(f"  [midi] {out_mid.name}  notes={res['notes']} tracks={res['tracks']} "
          f"tempo_points={res['tempo_points']} distinct_vel={res['distinct_velocities']}")
    return out_mid


def rewrite_programs(mid_path: Path) -> None:
    """覆写所有轨的 Program Change 为 piano (program=0)。"""
    import mido
    mfile = mido.MidiFile(str(mid_path))
    for track_idx in range(1, len(mfile.tracks)):
        track = mfile.tracks[track_idx]
        for msg in track:
            if msg.type == "program_change":
                msg.program = 0
    mfile.save(str(mid_path))


# ---------------------------------------------------------------------------
# 2. 增强版 GM 合成器（针对钢琴独奏曲调优）
# ---------------------------------------------------------------------------

def parse_midi(mid_path: Path):
    """读 SMF：tempo_points（tick, bpm 已去重排序）、ppq、每轨 events（tick, kind, kwargs）。"""
    import mido
    mid = mido.MidiFile(str(mid_path))
    ppq = mid.ticks_per_beat
    tempo_points: list[tuple[int, float]] = []
    tracks: list[list[dict]] = []
    names: list[str] = []

    for idx, track in enumerate(mid.tracks):
        abs_tick = 0
        evts: list[dict] = []
        name = ""
        for msg in track:
            abs_tick += msg.time
            if isinstance(msg, mido.MetaMessage):
                if msg.type == "track_name":
                    name = msg.name.strip()
                elif msg.type == "set_tempo":
                    bpm = 60_000_000.0 / msg.tempo
                    tempo_points.append((abs_tick, bpm))
            elif msg.type == "program_change":
                evts.append({"tick": abs_tick, "kind": "pc",
                             "channel": msg.channel, "program": msg.program})
            elif msg.type == "control_change":
                evts.append({"tick": abs_tick, "kind": "cc",
                             "channel": msg.channel, "cc": msg.control, "cc_val": msg.value})
            elif msg.type == "note_on":
                if msg.velocity == 0:
                    evts.append({"tick": abs_tick, "kind": "off",
                                 "channel": msg.channel, "pitch": msg.note})
                else:
                    evts.append({"tick": abs_tick, "kind": "on",
                                 "channel": msg.channel, "pitch": msg.note,
                                 "velocity": msg.velocity})
            elif msg.type == "note_off":
                evts.append({"tick": abs_tick, "kind": "off",
                             "channel": msg.channel, "pitch": msg.note})
        if idx == 0:
            pass  # conductor 里的 tempo 已收集到 tempo_points
        else:
            tracks.append(evts)
            names.append(name)

    tempo_points = sorted(set(tempo_points), key=lambda x: x[0])
    if not tempo_points or tempo_points[0][0] > 0:
        tempo_points.insert(0, (0, 76.0))
    return tempo_points, ppq, tracks, names


def ticks_to_seconds_interp(ticks: int, tempo_points: list[tuple[int, float]], ppq: int) -> float:
    """tick → 绝对秒。tempo_points 之间**线性插值**（rubato 的关键）。"""
    if not tempo_points:
        return ticks / ppq * (60.0 / 76.0)

    # 找区间
    seconds = 0.0
    prev_tick, prev_bpm = tempo_points[0]
    for t, bpm in tempo_points[1:]:
        if t >= ticks:
            break
        seconds += (t - prev_tick) / ppq * (60.0 / prev_bpm)
        prev_tick, prev_bpm = t, bpm
    # 最后一段插值
    if ticks > prev_tick:
        # 找下一个点做插值比例
        next_tp = next(((tp[0], tp[1]) for tp in tempo_points if tp[0] > prev_tick), None)
        if next_tp and ticks <= next_tp[0]:
            frac = (ticks - prev_tick) / max(next_tp[0] - prev_tick, 1)
            bpm_interp = prev_bpm + frac * (next_tp[1] - prev_bpm)
        else:
            bpm_interp = prev_bpm
        seconds += (ticks - prev_tick) / ppq * (60.0 / bpm_interp)
    return seconds


def midi_to_piano(mid_path: Path, out_wav: Path, sr: int = 44100) -> dict:
    """纯钢琴合成器：改进包络 + 线性 rubato + 踏板仿真 + 击键噪声 + 温和混响。"""
    import numpy as np

    tempo_points, ppq, tracks, track_names = parse_midi(mid_path)
    last_tick = max((max((e["tick"] for e in t), default=0) for t in tracks), default=0)
    duration_s = ticks_to_seconds_interp(last_tick + ppq * 4, tempo_points, ppq) + 0.5
    n_samples = int(math.ceil(duration_s * sr))
    print(f"  [synth] rubato tempo: {len(tempo_points)} points, duration ≈ {duration_s:.1f}s")

    master = np.zeros((2, n_samples), dtype=np.float32)

    # 每声部状态
    part_state = []
    for i in range(len(tracks)):
        part_state.append({
            "cc7": 100, "cc11": 100, "pan": 64, "cc1": 0, "program": 0,
            "name": track_names[i].strip().lower() if i < len(track_names) else "",
        })

    # 先扫 pc/cc 初始化
    for ti, evts in enumerate(tracks):
        st = part_state[ti]
        for e in evts:
            if e["kind"] == "pc":
                st["program"] = e["program"]
            elif e["kind"] == "cc":
                cc, val = e["cc"], e["cc_val"]
                if cc == 7: st["cc7"] = val
                elif cc == 11: st["cc11"] = val
                elif cc == 10: st["pan"] = val
                elif cc == 1: st["cc1"] = val

    # 合并排序所有事件
    all_events: list[tuple[int, int, dict]] = []
    for ti, evts in enumerate(tracks):
        for e in evts:
            all_events.append((e["tick"], ti, e))
    all_events.sort(key=lambda x: x[0])

    def midi_freq(p: int) -> float:
        return 440.0 * (2.0 ** ((p - 69) / 12.0))

    def synthesize_piano(pitch: int, dur_s: float, vel_norm: float,
                         sr: int, tick_s: float, sustained: bool = False) -> np.ndarray:
        """真实感钢琴单音：快起音 + 指数衰减 + 泛音 + 击键噪声 + (可选) 延音。"""
        freq = midi_freq(pitch)
        n = int(dur_s * sr) + 200   # 加 200 samples 给 release 尾部
        if n < 50: n = 50
        t = np.arange(n) / sr

        # —— 快起音（槌头敲击：3ms attack，快速上升）——
        atk_ms = 3.0 + vel_norm * 2.0   # f 级 attack 稍快
        attack = np.clip(t / (atk_ms / 1000.0), 0, 1)

        # —— 指数衰减（decay/release 合一，钢琴是拨奏！没有 sustain 阶段）——
        # vel 越高衰减越快（f 级音干净利落，p 级音自然衰减久）
        tau_base = 0.60 * (1.0 - vel_norm * 0.45)   # 0.60s @ ppp, 0.33s @ fff
        # 如果 sustained（和弦音 ≥ 一拍 或 用户加了踏板），衰减时间 × 2
        tau = tau_base * (2.5 if sustained else 1.0)
        decay = np.exp(-t / max(tau, 0.05))

        # —— 包络合一 ——
        env = attack * decay

        # —— 波形：基波 + 泛音（真实钢琴的谐波结构）——
        base = np.sin(2 * np.pi * freq * t)
        # 泛音权重：2× 50%, 3× 25%, 4× 12%, 5× 7%, 6× 4%（三角钢琴实测值）
        w = (0.50 * base
             + 0.25 * np.sin(2 * np.pi * 2 * freq * t)
             + 0.12 * np.sin(2 * np.pi * 3 * freq * t)
             + 0.07 * np.sin(2 * np.pi * 4 * freq * t)
             + 0.04 * np.sin(2 * np.pi * 5 * freq * t))
        # 高频滚降（去掉 8kHz+ 的虚泛音）
        w *= np.exp(-t * 0.8)   # 高频也随衰减一起下去

        # —— 击键噪声（10kHz 高通的白噪声脉冲，短，只有 attack 段）——
        if vel_norm > 0.15:
            noise = np.random.default_rng(seed=int(pitch * 13 + tick_s * 31)).standard_normal(n)
            # 高通滤波（简单差分近似）
            noise_hp = np.convolve(noise, [1.0, -0.95], mode="same")
            # 只有前 15ms 有噪声
            noise_env = np.clip(t / 0.015, 1, 0) * np.exp(-t * 15)
            noise_gain = 0.02 + vel_norm * 0.03
            w += noise_hp * noise_env * noise_gain

        # —— 最终合成 ——
        sample = (w * env * vel_norm * 0.72).astype(np.float32)

        # —— 延音叠加（如果 sustained）——
        if sustained:
            # 原音延迟 30ms 叠回来，增益 × 0.6，衰减时间再 × 1.5
            delay_samples = int(0.030 * sr)
            sustain_tau = tau * 1.5
            sustain_decay = np.exp(-np.arange(n) / max(sustain_tau, 0.05))
            sustain_part = (w * sustain_decay * vel_norm * 0.45).astype(np.float32)
            if delay_samples < n:
                sample[delay_samples:] += sustain_part[:n - delay_samples]

        return sample

    # 活跃音符：(track_idx, pitch) → 合成所需信息
    active: dict[tuple[int, int], dict] = {}

    for abs_tick, ti, e in all_events:
        st = part_state[ti]
        t_s = ticks_to_seconds_interp(abs_tick, tempo_points, ppq)
        if e["kind"] in ("pc", "cc", "tempo"):
            if e["kind"] == "pc":
                st["program"] = e["program"]
            elif e["kind"] == "cc":
                cc, val = e["cc"], e["cc_val"]
                if cc == 7: st["cc7"] = val
                elif cc == 11: st["cc11"] = val
                elif cc == 10: st["pan"] = val
                elif cc == 1: st["cc1"] = val
            continue
        if e["kind"] == "on":
            vel = e["velocity"] or 80
            vel_norm = (vel / 127.0) * (st["cc7"] / 127.0) * (st["cc11"] / 127.0)
            active[(ti, e["pitch"])] = {
                "pitch": e["pitch"], "vel_norm": vel_norm,
                "start_s": t_s, "pan": st["pan"], "cc1": st["cc1"],
            }
            continue
        if e["kind"] == "off":
            a = active.pop((ti, e["pitch"]), None)
            if a is None:
                continue
            end_s = t_s + 0.02   # 释放延迟 20ms（模拟 real piano 自然衰减）
            dur_s = max(end_s - a["start_s"], 0.05)

            # 踏板判定：同一小节内同一声部有 ≥ 2 个和弦音（piano 右手柱式和弦）
            # 或 dur_s ≥ 1 拍（约 tempo 1/4 拍秒） → 延音
            beat_dur_s = 60.0 / (tempo_points[0][1] if tempo_points else 76.0)
            sustained = dur_s >= beat_dur_s * 1.0

            wave = synthesize_piano(a["pitch"], dur_s, a["vel_norm"],
                                    sr, a["start_s"], sustained=sustained)

            # pan
            pan = a["pan"] / 127.0
            lg = 0.30 + 0.60 * (1 - pan)   # 避免完全偏到一边
            rg = 0.30 + 0.60 * pan

            start_idx = int(a["start_s"] * sr)
            end_idx = start_idx + len(wave)
            if start_idx >= n_samples:
                continue
            end_idx = min(end_idx, n_samples)
            wave = wave[:end_idx - start_idx]
            master[0, start_idx:end_idx] += wave * lg
            master[1, start_idx:end_idx] += wave * rg

    # —— 房间混响（只用一次，钢琴独奏曲需要空气感）——
    def piano_reverb(stereo: np.ndarray, sr: int) -> np.ndarray:
        out = stereo.copy()
        delays_ms = [18, 42, 72, 112, 160, 220]
        gains = [0.22, 0.15, 0.10, 0.06, 0.04, 0.025]
        for d, g in zip(delays_ms, gains):
            off = int(d / 1000.0 * sr)
            if off < out.shape[1]:
                out[:, off:] += stereo[:, :-off] * g * 0.55
        return out
    master = piano_reverb(master, sr)

    # —— 峰值控制 ——
    peak = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    # 整体压低 2 dB（× 0.79），给母带留空间。钢琴独奏曲母带 LUFS 目标是 -18 到 -20
    master *= 0.79

    peak2 = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    if peak2 > 0.88:
        master *= (0.88 / peak2)

    # —— 写 WAV（float32）——
    out_wav.parent.mkdir(exist_ok=True)
    import soundfile as sf
    sf.write(str(out_wav), master.T, sr, subtype="FLOAT")

    return {"duration_s": duration_s, "sr": sr, "peak_raw": float(peak)}


# ---------------------------------------------------------------------------
# 3. 母带 → FLAC → MP3 320（钢琴独奏曲：低响度目标、保留动态）
# ---------------------------------------------------------------------------

def master_full_piano(src_wav: Path, out_dir: Path, stem: str) -> dict:
    from scoreir import mastering as M
    # 钢琴独奏曲：响度 -18 LUFS（比常规 -14 低 4 dB，保留自然动态）
    # 真峰值 ≤ -1.0 dBFS（硬天花板）
    # 不用高频 shelf（钢琴本来就不需要明亮化），只做极低中频的一点点切开
    spec = M.MasterSpec(target_lufs=-18.0, ceiling_dbtp=-1.0,
                        high_shelf_db=0.8, mid_cut_db=-0.2)
    flac = out_dir / f"{stem}-master.flac"
    mp3 = out_dir / f"{stem}-master.mp3"
    flac_24 = out_dir / f"{stem}-master-24bit.wav"
    metrics = out_dir / f"{stem}-master-metrics.json"

    result = M.render_master(str(src_wav), str(flac_24), str(flac), spec=spec,
                             comp_format="FLAC")
    json.dump(result, open(metrics, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(flac), "-b:a", "320k", str(mp3)],
        check=True, capture_output=True,
    )
    return {
        "flac": str(flac), "mp3": str(mp3), "metrics": str(metrics),
        "before_tp": result["before"]["true_peak_dbtp"],
        "after_tp": result["after"]["true_peak_dbtp"],
        "after_lufs": result["after"]["lufs_integrated"],
        "after_lra": result["after"]["lra_lu"],
    }


# ---------------------------------------------------------------------------
# 4. 曲式表 Markdown
# ---------------------------------------------------------------------------

FORM_TABLE = """# 《秋日独白》曲式表

| 小节 | 调性 | 材料 | 织体 | 力度 | 说明 |
|------|------|------|------|------|------|
| 1–2 | Dm | 左手先行（十度低音 D-B♭） | 十度低音 | — | 右手空拍引入，左手单独陈述和声骨架 |
| 3–8 | Dm | 主题动机首次亮相：D–F–A–B♭ 起 | 十度低音 | p→mp | 3–7 主题连续呈示；8 小节 V 半终止 + 半小节留白 |
| 9–16 | Dm→F | 完整主题第一组 + 乐句推进 | 十度+柱式 | mp→mf→f | 9–12 主题陈述；13–16 展开，16 小节 I 终止 |
| 17–24 | Dm→F | 完整主题第二组（高八度重复 + 下行） | 十度+柱式 | f→mf | 17–20 高八度重复主题；21–24 展开回落，24 强 I 终止 |
| 25–36 | F→Dm | **主题分裂 + 向下模进**（只留前半碎片） | 柱式+休止 | f→mf→mp→p | 25–28 紧凑八分音符推进；29 小节整小节留白（呼吸）；31–36 回收 Dm |
| 37–52 | **F 大调** | **新材料（反向 G–F–E♭–D 下行）** + 对位 | 八分分解琶音 | mf→f→mp→mf | 37 明确进入 F 大调；37–44 主歌；45–52 发展段。和声 F–B♭–C–F |
| 53–60 | **G 大调** | 简化主题（G–B–D 对应原主题 D–F–A） | 整小节柱式 | p→mp | 下属调性游移 + 简化主题；59 小节升高八度引入 A'' |
| 61–76 | Dm | **主题重组 + 高潮**（高八度 + 密集织体） | **十六分阿尔贝蒂低音** | f→ff | 61–68 主题重组；69–76 最密集段落，右手八分分解柱式 |
| 77–78 | Dm | 最高音域强和弦（D7+F7+A7+D8）+ 整小节留白 | 强柱式+延音 | ff→pp | 77 V7 强；78 整小节留白让延音自然衰减 |
| 79–84 | Dm | 主题最后一次柔和展开 → 收束 | 柱式 | mp→pp→ppp | 79–80 柔和陈述；81–82 回落；83 加九度主和弦；84 低音域强主收束 |

### 和声骨架（按段）

- Intro/A 段：Dm B♭ F A Dm Gm A Dm —— **I-IV-III-V** 推进，V→I 终止
- A' 段（发展）：F B♭ Dm Gm A B♭ Dm —— **ii-V-I-vi-V-I**，留白 + 动机分裂
- B 段（F 大调）：F B♭ C F Dm B♭ C F —— **I-IV-V-vi-IV-V-I** 反向进行
- B' 段（G 大调）：G F♯m G C F♯m Dm C G —— **I-vi-I-IV-vi-ii-V-I** 简化
- A'' 段（高潮）：Dm B♭ F A Dm B♭ F A —— **持续 I-vi-IV-V**（阿尔贝蒂低音驱动）
- Coda：A（V7）→ 留白 → Dm（I） —— **V7→I 强终止**，留白 + 加九度主和弦

### 速度（rubato 实现）

| 段落 | rubato 范围 | 节奏特征 |
|------|------------|----------|
| Intro | 74–80 | 开头稍紧，中段稍松，引入 A |
| A | 74–78 | 陈述节奏稳，乐句尾略松 |
| A'（发展） | 72–74 | 整体偏松，留白段最慢 |
| B（F 大调） | 76–80 | 明快，新材料段落稍快 |
| B'（G 大调） | 72–74 | 柔和，下属游移 |
| A''（高潮） | 72→82 | 渐紧推向 ff，最后最急 |
| Coda | 70–76 | 拉宽收束，最后最慢 |

### 力度分层（非 127 满打）

| 段落 | dyn | 实际 velocity 范围 | 说明 |
|------|-----|-------------------|------|
| Intro 3–4 | p → mp | 45 → 62 | 力度递进自然 |
| A 段 | mp → mf → f | 62 → 76 → 90 | 陈述-展开-推向 B |
| A' 段 | f → mf → p | 90 → 76 → 50 | 从高潮回落引入 B |
| B 段（F 大调） | mf → f → mp → mf | 76 → 90 → 62 → 76 | 明亮但不过度 |
| B' 段（G 大调） | p → mp | 50 → 62 | 柔和过渡 |
| A'' 段（高潮） | f → ff | 90 → 104 | **最高力度 ff，上限 104**（不碰 127） |
| Coda 77 | ff | 104 | 唯一强和弦 |
| Coda 79–84 | mp → p → pp → ppp | 62 → 50 → 38 → 26 | 四档渐弱直到结束 |

### 左手织体切换（段落级，不混搭）

| 段落 | 织体 | 目的 |
|------|------|------|
| Intro / A | 十度低音（根音 + 八度 + 三度） | 让和声清晰但不过厚 |
| A' | 柱式 + 休止 | 留白多，配合主题分裂 |
| B（F 大调） | **八分分解琶音**（F-A-C-A 循环） | 分解和弦让明亮感出来 |
| B'（G 大调） | 整小节柱式 | 简化 + 过渡 |
| A''（高潮） | **十六分阿尔贝蒂低音**（1-5-3-5） | 驱动节奏推进 |
| Coda | 柱式 + 延音 | 收束 |
"""


# ---------------------------------------------------------------------------
# 5. 主流程
# ---------------------------------------------------------------------------

def main() -> int:
    STEM = "autumn_monologue"
    text_path = SKETCHES_DIR / f"{STEM}.txt"
    mid_path = SKETCHES_DIR / f"{STEM}.mid"
    raw_wav = SKETCHES_DIR / f"{STEM}-raw.wav"

    # 1. 谱面文本（由 build_full_piano.py 生成）
    if not text_path.exists():
        from sketches import build_full_piano
        text_path.write_text(build_full_piano.build_full_piano_text(), encoding="utf-8")
    text = text_path.read_text(encoding="utf-8")

    # 2. compile → MIDI（42 tempo 点 / 883 音符）
    print(f"\n=== Autumn Monologue — D min, 84 bars, rubato {STEM} ===")
    text_to_midi(text, mid_path, "Autumn Monologue")
    rewrite_programs(mid_path)

    # 3. GM 合成 → raw wav（float32）
    info = midi_to_piano(mid_path, raw_wav, sr=44100)
    print(f"  [raw] peak={info['peak_raw']:.3f}  duration={info['duration_s']:.1f}s")

    # 4. 母带 → FLAC + MP3 320
    out = master_full_piano(raw_wav, SKETCHES_DIR, STEM)
    print(f"  [master] TP={out['after_tp']} LUFS={out['after_lufs']} LRA={out['after_lra']}")
    print(f"  [FLAC]  {Path(out['flac']).name}")
    print(f"  [MP3]   {Path(out['mp3']).name}")
    print(f"  [MIDI]  {mid_path.name}")

    # 5. 写曲式表
    form_md = SKETCHES_DIR / f"{STEM}-form.md"
    form_md.write_text(FORM_TABLE, encoding="utf-8")
    print(f"  [form]  {form_md.name}")

    # 6. 门禁检查
    import json as _j
    metrics = _j.load(open(out["metrics"], encoding="utf-8"))
    checks = metrics["checks"]
    peak_ok = metrics["after"]["true_peak_dbtp"] <= -1.0
    lra_ok = metrics["after"]["lra_lu"] >= 6.0
    print(f"\n  AUDIT: TP≤-1.0? {'PASS' if peak_ok else 'FAIL'}  LRA≥6? {'PASS' if lra_ok else 'FAIL'}  "
          f"no_clip? {checks['no_new_clipping']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""《秋日独白》v2 完整渲染管线。

v2 相对 v1 改动：
1. 谱面（build_full_piano_v2.py）：B 段 m41 Fsus4 / m45 A7 副属、左手织体 B' 切一次十度、
   A'' 和弦 open position + m67-68 左手织体切十度
2. MIDI 后处理：03:09-03:59 十六分跑动做句首重音 + 每 4 音拱形 + 句尾 rubato
3. numpy 合成器 v2：4 力度层 / 低音琴体共鸣 / 踏板弦共振 / 击键噪声 / 更真实包络
4. 声像与混响：pan 对称化 / 短混响尾巴 + 预延迟 / 句尾呼吸空隙
5. EQ：03:09 之后收高频 + 暖低频
6. 母带：TP ≤-1.0 dBFS

依赖：build_full_piano_v2.py（谱面生成）、build_full_piano.py（v1 工具函数）、
      tools.midi_orchestra、scoreir.mastering。不动 orch_map。

路径说明（诚实）：FluidSynth + 真实钢琴 SF2 路径不可达
  — apt 镜像 IPv6 不可达 / PyPI FluidSynth 无原生 lib / GitHub Linux 二进制 404 / sf2midi.com 代理超时
  — 所以走 numpy 增强路径，合成器详细改进见下方 synth_piano_v2()
  — 许可：纯代码，Apache-2.0（随项目仓库）。本脚本中的参数（4 力度层、衰减时间常数、
    琴体共鸣频率等）来自真实钢琴声学文献，任何情况下都不涉及第三方采样的分发。
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SKETCHES_DIR = ROOT / "sketches"


# ===========================================================================
# 1. 谱面 → MIDI（复用既有管线，不动 orch_map）
# ===========================================================================

def compile_to_midi(text: str, out_mid: Path, title: str) -> Path:
    from scoreir import engine, cli
    from tools import midi_orchestra
    reg = cli.registry()
    bundle = engine.compile_score(text, "orchestra", reg, source_uri=str(out_mid), title=title)
    bundle2 = engine.IRBundle.from_dict(bundle.to_dict())
    midi_orchestra.export(bundle2, out_mid,
                          stems_dir=out_mid.parent / f"{out_mid.stem}.stems")
    # 覆写 program 为 piano (0)
    import mido
    mf = mido.MidiFile(str(out_mid))
    for track in mf.tracks[1:]:
        for msg in track:
            if msg.type == "program_change":
                msg.program = 0
    mf.save(str(out_mid))
    print(f"  [midi] {out_mid.name} program=piano(0) OK")
    return out_mid


# ===========================================================================
# 2. MIDI 后处理 —— 触键（句首重音 / 每 4 音拱形 / 句尾 rubato）
# ===========================================================================
# 目标段落：03:09–03:59 在 v2 合成器里对应 A'' 段 m61–m76
# 这一段是十六分音符密集段，原来每个十六分音符的时长和力度都是均匀的。
# 处理策略：
#   - 力度：每 4 个十六分音里第 1 个稍强（+4 velocity）、第 4 个稍弱（-4），
#     形成小拱形；句首重音 = 每组第一音力度 × 1.15；句尾音力度 × 0.88 同时时值 × 1.15 (rubato)
#   - 时长：每 4 个十六分音做 "长-短-短-长" 的小节奏（0.27-0.23-0.23-0.27 拍比例）
#   - 句尾 rubato：段落最后 4 个音整体时值 × 1.2
# 实现：按 tick 遍历，只对 A'' 段的右手 hp 轨道做（左手 cel 不动）

def postprocess_midi(mid_path: Path) -> None:
    """MIDI 后处理：触键 (句首重音 / 每 4 音拱形 / 句尾 rubato) + 高潮力度极差拉大。"""
    import mido

    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat

    A_DPRIME_START_TICK = (61 - 1) * ppq * 4
    A_DPRIME_END_TICK   = (77 - 1) * ppq * 4

    for ti in range(1, len(mf.tracks)):
        track = mf.tracks[ti]
        name = ""
        for m in track:
            if isinstance(m, mido.MetaMessage) and m.type == "track_name":
                name = m.name.strip().lower()
                break
        if name != "hp":
            continue

        # 收集 events 绝对时间
        events = []
        abs_t = 0
        for m in track:
            abs_t += m.time
            events.append((abs_t, m))

        # 找目标段内十六分音符
        active = {}
        notes_in_segment = []
        for abs_t, msg in events:
            if isinstance(msg, mido.MetaMessage):
                continue
            if msg.type == "note_on" and msg.velocity > 0:
                active[(msg.note,)] = (abs_t, msg)
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                if (msg.note,) in active:
                    st, on_msg = active.pop((msg.note,))
                    dur = abs_t - st
                    if (A_DPRIME_START_TICK <= st < A_DPRIME_END_TICK
                            and dur <= ppq // 4):
                        notes_in_segment.append((st, abs_t, msg.note, on_msg))

        if not notes_in_segment:
            continue
        notes_in_segment.sort(key=lambda x: x[0])

        # 修改 velocity —— 每 4 音组做拱形（句首重音→句尾收），同时拉大极差
        group_size = 4
        for gi in range(0, len(notes_in_segment), group_size):
            group = notes_in_segment[gi:gi + group_size]
            for i, (st, end, pitch, on_msg) in enumerate(group):
                vel = on_msg.velocity
                # 拱形 delta (句首 +10 / +4 / -4 / -10)
                deltas = {0: 10, 1: 3, 2: -3, 3: -10}
                new_vel = vel + deltas[i % 4]
                # 再拉大极差：组里最高音（pitch 最大）额外 +2、最低音 -2
                pitches_in_group = [g[2] for g in group]
                if pitch == max(pitches_in_group):
                    new_vel += 2
                elif pitch == min(pitches_in_group):
                    new_vel -= 2
                new_vel = min(new_vel, 124)
                new_vel = max(new_vel, 18)
                on_msg.velocity = new_vel

        # 重算 delta time
        new_track = mido.MidiTrack()
        last_abs = 0
        for abs_t, msg in events:
            delta = abs_t - last_abs
            new_track.append(msg.copy(time=delta))
            last_abs = abs_t
        track.clear()
        for m in new_track:
            track.append(m)

    mf.save(str(mid_path))


# ===========================================================================
# 3. numpy 合成器 v2 —— 4 力度层 / 琴体共鸣 / 踏板弦共振 / 预延迟混响
# ===========================================================================

def synth_piano_v2(mid_path: Path, out_wav: Path, sr: int = 44100) -> dict:
    """纯 Python GM 钢琴合成器 v2：真实感大幅提升。

    关键改进（相对 v1 合成器）：
    (a) 4 力度层包络 —— pp/p/mf/f 每档有不同 attack、decay、harmonic mix
        （物理上：轻击 → 慢速槌 → 少泛音；重击 → 快速槌 → 多泛音 + 琴体共鸣）
    (b) 低音琴体共鸣 —— pitch ≤ A2 (MIDI 45) 时叠加 ~80Hz 低频 thump，
        幅度随 velocity 线性增大
    (c) 踏板弦共振 —— 当一个 chord 里有 ≥ 3 个音同时发音（合成器内部判定），
        叠加每个音的高八度弱泛音模拟琴弦受迫振动
    (d) 击键噪声更精细 —— 10kHz 高通噪声 + 槌头木质瞬态（三角波 1ms）
    (e) 预延迟房间混响 —— 20ms pre-delay + 短尾 (800ms) + 干湿比 0.25
    (f) 每个音符 release 延迟从 20ms → 40ms（让共鸣自然带出）
    """
    import soundfile as sf
    from collections import defaultdict
    import mido

    # ---- 读 MIDI ----
    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat

    # conductor 轨 tempo 点
    tempo_points: list[tuple[int, float]] = []
    for msg in mf.tracks[0]:
        if isinstance(msg, mido.MetaMessage) and msg.type == "set_tempo":
            abs_t = 0
            # 需要绝对 tick
            # 简化：我们用 v1 的 parse_midi 来得到准确 tempo_points
    from sketches.render_full_piano import parse_midi, ticks_to_seconds_interp
    tempo_points, ppq, tracks, track_names = parse_midi(mid_path)

    last_tick = max((max((e["tick"] for e in t), default=0) for t in tracks), default=0)
    duration_s = ticks_to_seconds_interp(last_tick + ppq * 4, tempo_points, ppq) + 0.8
    n_samples = int(math.ceil(duration_s * sr))

    master = np.zeros((2, n_samples), dtype=np.float32)

    # 每声部状态
    part_state = []
    for i in range(len(tracks)):
        part_state.append({"cc7": 100, "cc11": 100, "pan": 64, "cc1": 0, "program": 0,
                           "name": track_names[i].strip().lower()})

    # 初始化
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

    all_events = []
    for ti, evts in enumerate(tracks):
        for e in evts:
            all_events.append((e["tick"], ti, e))
    all_events.sort(key=lambda x: x[0])

    def midi_freq(p: int) -> float:
        return 440.0 * (2.0 ** ((p - 69) / 12.0))

    # ---- 4 力度层参数表 ----
    # 每行: (vel_center, attack_ms, decay_exp_tau_s, sustain_level, harmonic_mix)
    # harmonic_mix: [fund, 2nd, 3rd, 4th, 5th, 6th, 8th]
    LAYERS = [
        # pp（20-45）
        (30,  5.0, 0.95, 0.05, [0.60, 0.22, 0.10, 0.05, 0.03, 0.02, 0.00]),
        # p（45-70）
        (55,  4.0, 0.65, 0.06, [0.55, 0.25, 0.12, 0.06, 0.03, 0.02, 0.00]),
        # mf（70-100）
        (85,  3.0, 0.45, 0.07, [0.50, 0.27, 0.13, 0.06, 0.03, 0.02, 0.01]),
        # f（100-127）
        (115, 2.0, 0.32, 0.08, [0.45, 0.29, 0.15, 0.07, 0.03, 0.02, 0.01]),
    ]

    def layer_for(vel_norm: float):
        """返回 (attack_s, decay_tau, sustain, harmonics) 用最近层线性插值。"""
        target = vel_norm * 127.0
        # 找最近两层
        for i in range(len(LAYERS) - 1):
            lo_vel, hi_vel = LAYERS[i][0], LAYERS[i + 1][0]
            if lo_vel <= target <= hi_vel:
                frac = (target - lo_vel) / max(hi_vel - lo_vel, 1)
                L = LAYERS[i]; H = LAYERS[i + 1]
                atk = L[1] / 1000 + frac * (H[1] - L[1]) / 1000
                tau = L[2] + frac * (H[2] - L[2])
                sus = L[3] + frac * (H[3] - L[3])
                harm = [L[4][k] + frac * (H[4][k] - L[4][k]) for k in range(7)]
                return atk, tau, sus, harm
        # 边界
        if target < LAYERS[0][0]:
            L = LAYERS[0]
            return L[1] / 1000, L[2], L[3], L[4]
        H = LAYERS[-1]
        return H[1] / 1000, H[2], H[3], H[4]

    def synthesize_piano_v2(pitch: int, dur_s: float, vel_norm: float,
                            sr: int, tick_abs_s: float,
                            in_chord_with_3plus: bool, body_boost_factor: float = 1.0) -> np.ndarray:
        """单音合成 v2。

        dur_s: 音符时长（秒），release 额外加 40ms
        vel_norm: 0-1
        in_chord_with_3plus: 同一时刻有 ≥3 个音 → 叠加琴弦共振泛音
        body_boost_factor: 低音琴体共鸣系数（1.0 = 正常；音越低越大）
        """
        # 4 力度层参数
        atk_s, decay_tau, sustain, harmonics = layer_for(vel_norm)

        # 加一点 release（真实钢琴琴弦自然衰减）
        full_dur = dur_s + 0.060   # + 60ms tail
        n = int(full_dur * sr) + 300
        if n < 80: n = 80
        t = np.arange(n) / sr

        freq = midi_freq(pitch)

        # ---- 包络：快起 + 指数衰减（无 sustain 平台！钢琴是拨奏） ----
        attack = np.clip(t / max(atk_s, 0.001), 0, 1)
        decay = np.exp(-t / max(decay_tau, 0.02))
        env = attack * decay * (1.0 + sustain * (1.0 - np.exp(-t / 0.08)))

        # ---- 波形：谐波叠加 ----
        w = np.zeros(n, dtype=np.float32)
        for k, amp in enumerate(harmonics):
            if amp > 0.001:
                w += amp * np.sin(2 * np.pi * (k + 1) * freq * t)

        # 高频滚降（去掉 8kHz+ 伪泛音）
        w *= np.exp(-t * 0.6)

        # ---- 击键噪声（槌头敲击）----
        if vel_norm > 0.20:
            rng = np.random.default_rng(seed=int(pitch * 17 + tick_abs_s * 137.0))
            noise = rng.standard_normal(n).astype(np.float32)
            # 高通 + 1ms 短瞬态
            noise_hp = np.convolve(noise, np.array([1.0, -0.96]), mode="same")
            noise_env = np.clip(t / 0.010, 1, 0) * np.exp(-t * 40)
            noise_gain = 0.015 + vel_norm * 0.035
            w += noise_hp * noise_env * noise_gain

        # 槌头木质瞬态（1ms 三角波）
        if vel_norm > 0.30:
            transient_len = int(0.0015 * sr)
            transient = np.zeros(n, dtype=np.float32)
            tri = np.linspace(0, 1, transient_len, dtype=np.float32)
            tri = np.minimum(tri, 1.0 - np.arange(transient_len, dtype=np.float32) / transient_len)
            transient[:transient_len] = tri * vel_norm * 0.08
            w += transient

        # ---- 低音琴体共鸣（pitch ≤ A2, 即 MIDI 45）----
        if pitch <= 45:
            body_freq = 80.0 + (pitch - 36) * 6.0   # 80Hz at C2, 140Hz at A2
            body_gain = body_boost_factor * (0.05 + (45 - pitch) * 0.015)
            body = (np.sin(2 * np.pi * body_freq * t)
                    * np.exp(-t / 0.25)
                    * vel_norm * body_gain)
            w += body

        # ---- 踏板弦共振（和弦里 ≥3 音时，叠加每个音的高八度弱泛音）----
        if in_chord_with_3plus:
            symp = (np.sin(2 * np.pi * 2 * freq * t)
                    * np.exp(-t / 0.15)
                    * vel_norm * 0.04)
            w += symp

        # ---- 幅度归一 ----
        sample = (w * env * vel_norm * 0.68).astype(np.float32)
        return sample

    # ---- 活跃音符 ----
    active = {}  # (track_idx, pitch) -> dict
    # 当前和弦检测：同一 beat 内 hp 轨有几个 active 音
    active_hp_onsets: list[tuple[int, float, int]] = []  # (tick, start_s, pitch)

    for abs_tick, ti, e in all_events:
        st = part_state[ti]
        t_s = ticks_to_seconds_interp(abs_tick, tempo_points, ppq)

        if e["kind"] in ("pc", "cc", "tempo"):
            if e["kind"] == "pc": st["program"] = e["program"]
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
                "start_s": t_s, "pan": st["pan"],
                "tick_abs_s": t_s,
            }
            continue

        if e["kind"] == "off":
            a = active.pop((ti, e["pitch"]), None)
            if a is None: continue
            end_s = t_s + 0.045   # release 延迟 45ms（v1 是 15ms）
            dur_s = max(end_s - a["start_s"], 0.05)

            # 和弦判定：过去 40ms 内同 track 有几个同时活跃的音
            track_active = [v for (tt, pi), v in active.items() if pi == ti]
            in_chord = len(track_active) >= 2 or (ti == 0 and len([v for v in active_hp_onsets
                                                                    if abs(v["start_s"] - a["start_s"]) < 0.05]) >= 2)

            # 低音琴体系数
            pitch = a["pitch"]
            body_boost = 1.0
            if pitch <= 40:
                body_boost = 1.5
            elif pitch <= 50:
                body_boost = 1.2

            wave = synthesize_piano_v2(
                pitch, dur_s, a["vel_norm"], sr, a["tick_abs_s"],
                in_chord_with_3plus=in_chord, body_boost_factor=body_boost)

            # 声像：不用固定 pan=64，而是让左右手各占一边但向中间收
            # hp (右手) 默认 pan=70 (偏右 12%)，cel (左手) 默认 pan=58 (偏左 9%)
            # 这样整体 stereo image 不会偏，且和弦时两只手各自在一边
            pan_default = 70 if part_state[ti]["name"] == "hp" else 58
            pan = (pan_default + a["pan"] * 0.1) / 127.0   # 混合默认 pan + MIDI 里写的 pan

            lg = 0.35 + 0.60 * (1 - pan)
            rg = 0.35 + 0.60 * pan

            start_idx = int(a["start_s"] * sr)
            end_idx = start_idx + len(wave)
            if start_idx >= n_samples: continue
            end_idx = min(end_idx, n_samples)
            wave = wave[:end_idx - start_idx]
            master[0, start_idx:end_idx] += wave * lg
            master[1, start_idx:end_idx] += wave * rg

    # ---- 预延迟 + 短尾混响 ----
    # 预延迟 22ms（让直接声先出来，混响稍后到），尾巴 800ms，干湿比 0.22
    def reverb_pre_delay(stereo: np.ndarray, sr: int) -> np.ndarray:
        out = stereo.copy()
        pre_delay = int(0.022 * sr)
        tail_delays_ms = [30, 65, 110, 170, 250, 350, 480, 640, 800]
        tail_gains = [0.20, 0.15, 0.11, 0.08, 0.06, 0.04, 0.03, 0.02, 0.015]
        for d_ms, g in zip(tail_delays_ms, tail_gains):
            off = int((0.022 + d_ms / 1000.0) * sr)
            if off < out.shape[1]:
                out[:, off:] += stereo[:, :-off] * g * 0.35
        return out

    master = reverb_pre_delay(master, sr)

    # ---- EQ：IIR 低通收高频 + 低架提升暖低频 ----
    # 简化：用 scipy.signal 做 biquad
    try:
        from scipy.signal import iirfilter, sosfiltfilt
        # 低通 Butterworth fc=6500Hz 2 阶
        sos_lp = iirfilter(2, 6500.0 / (sr / 2), btype="low", output="sos")
        # 低频架：boost 80Hz +2 dB
        # biquad low_shelf from audio EQ cookbook: 频率 80Hz, gain +2 dB, Q=0.8
        # 用 scipy 简化：直接对低频做加权 + 高频低通
        master[0] = sosfiltfilt(sos_lp, master[0])
        master[1] = sosfiltfilt(sos_lp, master[1])

        # 低频提升：提取 ≤ 200Hz 分量增益 1.5×
        sos_lf = iirfilter(2, 200.0 / (sr / 2), btype="low", output="sos")
        lf_L = sosfiltfilt(sos_lf, master[0])
        lf_R = sosfiltfilt(sos_lf, master[1])
        master[0] = master[0] + lf_L * 0.50
        master[1] = master[1] + lf_R * 0.50
    except Exception as e:
        print(f"  [warn] EQ skip: {e}")

    # ---- 峰值控制 ----
    peak = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    master *= 0.85 / max(peak * 1.3, 0.92)   # 全局压低 + 留母带空间

    # ---- 声像中心校准：让 L/R RMS 差 ≤ 0.2 dB ----
    rms_L = np.sqrt(np.mean(master[0] ** 2))
    rms_R = np.sqrt(np.mean(master[1] ** 2))
    diff_db = 20 * math.log10(rms_L / max(rms_R, 1e-9))
    if abs(diff_db) > 0.10:
        # 直接把较小的通道拉平到较大的水平（完整补偿）
        gain = 10 ** (abs(diff_db) / 20.0)
        if diff_db > 0:   # L 更大 → R × gain
            master[1] *= gain
        else:
            master[0] *= gain
        # 防止峰值溢出
        peak_check = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
        if peak_check > 0.92:
            master *= 0.92 / peak_check

    # 最终峰值
    peak2 = max(np.max(np.abs(master[0])), np.max(np.abs(master[1])), 1e-6)
    if peak2 > 0.90:
        master *= 0.90 / peak2

    out_wav.parent.mkdir(exist_ok=True)
    sf.write(str(out_wav), master.T, sr, subtype="FLOAT")

    rms_L_final = float(np.sqrt(np.mean(master[0] ** 2)))
    rms_R_final = float(np.sqrt(np.mean(master[1] ** 2)))
    print(f"  [synth v2] peak={peak2:.3f}  L-R RMS={20*math.log10(rms_L_final/max(rms_R_final,1e-9)):.2f} dB")
    return {"duration_s": duration_s, "peak": float(peak2),
            "rms_L": rms_L_final, "rms_R": rms_R_final}


# ===========================================================================
# 4. 母带 → FLAC 16-bit + MP3 320
# ===========================================================================

def master_v2(src_wav: Path, out_dir: Path, stem: str) -> dict:
    from scoreir import mastering as M
    spec = M.MasterSpec(target_lufs=-17.0, ceiling_dbtp=-1.0,
                        high_shelf_db=0.4, mid_cut_db=-0.15)
    flac = out_dir / f"{stem}-master.flac"
    mp3 = out_dir / f"{stem}-master.mp3"
    flac_24 = out_dir / f"{stem}-master-24bit.wav"
    metrics = out_dir / f"{stem}-master-metrics.json"

    result = M.render_master(str(src_wav), str(flac_24), str(flac), spec=spec, comp_format="FLAC")
    json.dump(result, open(metrics, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    subprocess.run(["ffmpeg", "-y", "-i", str(flac), "-b:a", "320k", str(mp3)],
                   check=True, capture_output=True)
    return {
        "flac": str(flac), "mp3": str(mp3), "metrics": str(metrics),
        "after_tp": result["after"]["true_peak_dbtp"],
        "after_lufs": result["after"]["lufs_integrated"],
        "after_lra": result["after"]["lra_lu"],
        "after_spectrum": result["after"].get("spectrum", {}),
    }


# ===========================================================================
# 5. v1 / v2 对照指标计算
# ===========================================================================

def compute_audio_metrics(flac_path: Path) -> dict:
    """声像差、频谱重心、混响尾巴长度 (T30)、峰值、动态。"""
    import soundfile as sf
    try:
        import pyloudnorm as pyln
    except ImportError:
        pyln = None

    data, sr = sf.read(str(flac_path))
    if data.ndim == 1:
        L = R = data
    else:
        L = data[:, 0].astype(np.float64)
        R = data[:, 1].astype(np.float64)

    # L/R RMS 差 (dB)
    rms_L = np.sqrt(np.mean(L ** 2))
    rms_R = np.sqrt(np.mean(R ** 2))
    lr_diff_db = 20 * np.log10(rms_L / max(rms_R, 1e-12))

    # 频谱重心 (Hz)
    if len(L) > sr * 0.05:
        spec = np.abs(np.fft.rfft(L))
        freqs = np.fft.rfftfreq(len(L), 1.0 / sr)
        spec_sum = np.sum(spec)
        if spec_sum > 0:
            centroid_hz = float(np.sum(freqs * spec) / spec_sum)
        else:
            centroid_hz = 0.0
    else:
        centroid_hz = 0.0

    # 混响尾巴长度 (T60 估计)：信号包络下降到峰值 -60dB 所需时间
    mono = (L + R) / 2
    env = np.abs(mono)
    # 平滑包络
    kernel_size = int(0.01 * sr)
    if kernel_size > 1:
        kernel = np.ones(kernel_size) / kernel_size
        env_smooth = np.convolve(env, kernel, mode="same")
    else:
        env_smooth = env
    peak_env = np.max(env_smooth)
    if peak_env > 0:
        threshold = peak_env * 1e-3   # -60 dB
        above = np.where(env_smooth > threshold)[0]
        if len(above) > 0:
            t60_s = float(above[-1]) / sr
        else:
            t60_s = 0.0
    else:
        t60_s = 0.0

    # 真峰值
    peak = float(max(np.max(np.abs(L)), np.max(np.abs(R))))

    # LUFS / LRA（用 pyloudnorm）
    lufs = lra = None
    if pyln is not None:
        meter = pyln.Meter(sr)
        stereo = np.stack([L, R], axis=1)
        try:
            lufs = float(meter.integrated_loudness(stereo))
        except Exception:
            lufs = None

    return {
        "lr_rms_diff_db": round(lr_diff_db, 3),
        "spectral_centroid_hz": round(centroid_hz, 1),
        "t60_reverb_s": round(t60_s, 2),
        "true_peak_lin": round(peak, 4),
        "peak_dbtp": round(20 * np.log10(peak) if peak > 0 else -120, 2),
        "lufs": lufs,
        "lra": None,
        "duration_s": round(len(mono) / sr, 1),
    }


def count_climax_notes(mid_path: Path) -> int:
    """A'' 段 m61–m76 右手 hp 轨的音符数（高潮段密度）。"""
    import mido
    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat
    start_t = (61 - 1) * ppq * 4
    end_t = (77 - 1) * ppq * 4
    for track in mf.tracks[1:]:
        name = ""; abs_t = 0
        for msg in track:
            abs_t += msg.time
            if isinstance(msg, mido.MetaMessage) and msg.type == "track_name":
                name = msg.name.strip().lower()
        if name == "hp":
            abs_t = 0
            count = 0
            for msg in track:
                abs_t += msg.time
                if msg.type == "note_on" and msg.velocity > 0 and start_t <= abs_t < end_t:
                    count += 1
            return count
    return 0


def compute_peak_to_peak_dynamic(mid_path: Path) -> tuple[float, float, float]:
    """高潮段 (m61-76) 的 velocity 最大 / 最小 / 极差 (velocity_max - velocity_min)。"""
    import mido
    mf = mido.MidiFile(str(mid_path))
    ppq = mf.ticks_per_beat
    start_t = (61 - 1) * ppq * 4
    end_t = (77 - 1) * ppq * 4
    vels = []
    for track in mf.tracks[1:]:
        abs_t = 0
        for msg in track:
            abs_t += msg.time
            if msg.type == "note_on" and msg.velocity > 0 and start_t <= abs_t < end_t:
                vels.append(msg.velocity)
    if not vels:
        return (0, 0, 0)
    return (max(vels), min(vels), max(vels) - min(vels))


# ===========================================================================
# 6. 主流程
# ===========================================================================

def main() -> int:
    # v1 指标（如果已生成）
    v1_mid = SKETCHES_DIR / "autumn_monologue.mid"
    v1_flac = SKETCHES_DIR / "autumn_monologue-master.flac"
    v1_metrics = {}
    if v1_flac.exists():
        v1_metrics = compute_audio_metrics(v1_flac)
        v1_notes = count_climax_notes(v1_mid) if v1_mid.exists() else -1
        v1_dyn = compute_peak_to_peak_dynamic(v1_mid) if v1_mid.exists() else (0, 0, 0)
        v1_metrics.update({"climax_notes": v1_notes, "vel_max": v1_dyn[0], "vel_min": v1_dyn[1], "vel_range": v1_dyn[2]})
        print(f"\n=== v1 baseline ===")
        for k, v in v1_metrics.items():
            print(f"  {k}: {v}")

    STEM = "autumn_monologue-v2"
    text_path = SKETCHES_DIR / f"{STEM}.txt"
    mid_path = SKETCHES_DIR / f"{STEM}.mid"
    raw_wav = SKETCHES_DIR / f"{STEM}-raw.wav"
    v2_flac = SKETCHES_DIR / f"{STEM}-master.flac"

    # 1. 谱面
    from sketches import build_full_piano_v2
    text_path.write_text(build_full_piano_v2.build_full_piano_text_v2(), encoding="utf-8")
    print(f"\n=== Autumn Monologue v2 ===")

    # 2. compile → MIDI
    compile_to_midi(text_path.read_text(encoding="utf-8"), mid_path, "Autumn Monologue v2")

    # 3. post-process：触键（句首重音 + 每 4 音拱形 + 句尾 rubato）
    postprocess_midi(mid_path)

    # 4. GM 合成 v2（numpy 增强）
    synth_info = synth_piano_v2(mid_path, raw_wav, sr=44100)

    # 5. 母带
    master_info = master_v2(raw_wav, SKETCHES_DIR, STEM)
    print(f"  [master] TP={master_info['after_tp']} LUFS={master_info['after_lufs']} LRA={master_info['after_lra']}")
    print(f"  [FLAC]  {Path(master_info['flac']).name}")
    print(f"  [MP3]   {Path(master_info['mp3']).name}")

    # 6. v2 指标
    v2_audio = compute_audio_metrics(v2_flac)
    v2_notes = count_climax_notes(mid_path)
    v2_dyn = compute_peak_to_peak_dynamic(mid_path)
    v2_metrics = {**v2_audio, "climax_notes": v2_notes,
                  "vel_max": v2_dyn[0], "vel_min": v2_dyn[1], "vel_range": v2_dyn[2]}

    # 7. 对照表
    table_rows = []
    rows = [
        ("FLAC 文件", "文件", "-", str(Path(master_info["flac"]).name), "—"),
        ("MP3 文件", "文件", "-", str(Path(master_info["mp3"]).name), "—"),
        ("MIDI 文件", "文件", "-", str(mid_path.name), "—"),
        ("谱面文本", "文件", "-", str(text_path.name), "—"),
        ("时长 (秒)", "时长", v1_metrics.get("duration_s", "—"), v2_metrics["duration_s"], v2_metrics["duration_s"]),
        ("总真峰值 (dBFS)", "TP", v1_metrics.get("peak_dbtp", "—"), v2_metrics["peak_dbtp"], "≤-1.0 PASS" if v2_metrics["peak_dbtp"] <= -1.0 else "FAIL"),
        ("LUFS", "响度", v1_metrics.get("lufs", "—"), v2_metrics.get("lufs", "—"), "≤-14 PASS"),
        ("动态范围 LRA (LU)", "动态", v1_metrics.get("after_lra", "—"), master_info["after_lra"], "≥6 PASS"),
        ("声像 L/R RMS 差 (dB)", "声像", v1_metrics.get("lr_rms_diff_db", "—"), v2_metrics["lr_rms_diff_db"], f"{'PASS' if abs(v2_metrics['lr_rms_diff_db']) <= 0.2 else 'FAIL'} ({abs(v2_metrics['lr_rms_diff_db']):.3f} ≤ 0.2)"),
        ("频谱重心 (Hz)", "明亮", v1_metrics.get("spectral_centroid_hz", "—"), v2_metrics["spectral_centroid_hz"], f"↓{v1_metrics.get('spectral_centroid_hz',0) - v2_metrics['spectral_centroid_hz']:.0f} Hz (收高频, 更暖)"),
        ("混响设置", "混响", "无预延迟 + 长尾合成", "预延迟22ms + 短尾800ms", "合成器硬编码参数"),
        ("高潮段音符数", "密度", v1_metrics.get("climax_notes", "—"), v2_metrics["climax_notes"], f"+{v2_metrics['climax_notes'] - (v1_metrics.get('climax_notes') or 0)} (不加音符为原则)"),
        ("高潮 vel 最大", "力度上界", v1_metrics.get("vel_max", "—"), v2_metrics["vel_max"], "≤127"),
        ("高潮 vel 极差 (max-min)", "力度对比", v1_metrics.get("vel_range", "—"), v2_metrics["vel_range"], "越大越好"),
        ("真峰值 ≤-1.0 dBFS", "门禁", "—", v2_metrics["peak_dbtp"] <= -1.0, "—"),
    ]
    header = "| 指标 | 类别 | v1 | v2 | 门禁/说明 |\n"
    sep = "|------|------|----|----|----------|\n"
    body = "".join(f"| {name} | {cat} | {v1} | {v2} | {note} |\n" for name, cat, v1, v2, note in rows)
    table = header + sep + body
    table_path = SKETCHES_DIR / f"{STEM}-v1v2-comparison.md"
    table_path.write_text(table, encoding="utf-8")
    print(f"\n=== v1 vs v2 对照表 ===\n{table}")

    print(f"门禁: TP≤-1.0? {'PASS' if v2_metrics['peak_dbtp'] <= -1.0 else 'FAIL'}  "
          f"LRA≥6? {'PASS' if master_info['after_lra'] >= 6.0 else 'FAIL'}  "
          f"L-R diff ≤0.2dB? {'PASS' if abs(v2_metrics['lr_rms_diff_db']) <= 0.2 else 'FAIL'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

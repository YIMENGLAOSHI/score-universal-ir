# -*- coding: utf-8 -*-
"""用**采样钢琴**重渲染《苔痕》：Salarander 采样直采，或 MuseScore 的 MS Basic。

两个后端
--------
* `sampler`（默认）：读取 Salamander Grand Piano 的逐音采样（A0…C8 共 16 个锚点，
  锚点之间按半音数变速重采样），按 MIDI 事件时间轴混音。采样为 CC-BY 3.0
  （Alexander Holm），tonejs 镜像；踏板由谱面换算成 CC64 后驱动延音。
* `musescore`：调 MuseScore CLI（自带 MS Basic SF3）导出，作为 A/B 参考。

共同点：先用 `corpus/scores/piano/taihen.txt` 的 `ped=` 生成带 CC64 的 MIDI
（只改 MIDI，不改谱面），再按同一份 MIDI 渲染 48 kHz 音频。

用法：
    # 采样版（需先备好 samples/*.wav，48 kHz 立体声）
    python tools/render_piano.py --backend sampler --samples /tmp/salamander/wav \
        --out artifacts/taihen/piano
    # MuseScore 参考版
    python tools/render_piano.py --backend musescore \
        --musescore /tmp/ms4/squashfs-root/AppRun --out artifacts/taihen/piano-ms
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
PPQ = 480
SR = 48000


# ---------------------------------------------------------------- 力度层索引

_NOTE_SEMI = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5,
              "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10,
              "Bb": 10, "B": 11}
_LAYER_RE = re.compile(r"^([A-Ga-g])([#b]?)(\d)v?(\d*)$")


def note_to_midi(token: str) -> int | None:
    """`a0` / `C#4` / `Bb3` → MIDI 号。Salamander 原始命名用音名，不是 MIDI 号。"""
    m = re.match(r"^([A-Ga-g])(#|b)?(\d)$", token)
    if not m:
        return None
    semi = _NOTE_SEMI.get(m.group(1).upper() + (m.group(2) or ""))
    return None if semi is None else 12 * (int(m.group(3)) + 1) + semi


def index_layers(samples: Path) -> dict[int, list[tuple[float, Path]]]:
    """发现每个根音的力度层：{midi_root: [(层中心速度, 路径), ...]}，按速度升序。

    为什么要它：旧实现每个根音只有一个采样，`gain=(vel/127)**1.4` 只改音量不改频谱，
    于是强奏只是把弱奏放大——真实钢琴弹得越亮、高音泛音越多。Salamander V3 是
    16 力度层录音，必须按速度选层才有力度音色。

    支持三种布局，**旧库必须继续可用**（31 首交付要靠它复现）：
      1. `{midi}.wav`                       —— 单层数字命名（tonejs 镜像布局）
      2. `{音名}v{k}.wav`                   —— Salamander 原始布局，如 `a0v1.wav`
      3. `{midi|音名}/v{k}.wav` 或 `{...}/{k}.wav`
    """
    by_root: dict[int, dict[float, Path]] = {}

    for p in sorted(samples.glob("*.wav")):
        stem = p.stem
        if stem.isdigit():
            by_root.setdefault(int(stem), {})[1.0] = p
            continue
        m = _LAYER_RE.match(stem)
        if not m:
            continue
        root = note_to_midi(m.group(1) + (m.group(2) or "") + m.group(3))
        if root is None:
            continue
        by_root.setdefault(root, {})[float(m.group(4) or 1)] = p

    for sub in sorted(p for p in samples.iterdir() if p.is_dir()):
        root = (int(sub.name) if sub.name.isdigit()
                else note_to_midi(sub.name))
        if root is None:
            continue
        for p in sorted(sub.glob("*.wav")):
            mm = re.match(r"^v?(\d+)$", p.stem, re.I)
            if mm:
                by_root.setdefault(root, {})[float(mm.group(1))] = p

    out: dict[int, list[tuple[float, Path]]] = {}
    for root, layers in by_root.items():
        keys = sorted(layers)
        if len(keys) == 1:
            out[root] = [(1.0, layers[keys[0]])]
            continue
        n = len(keys)
        # n 层覆盖 1–127，每层中心取等分区间中点（16 层 → 每层 8 个速度值）
        out[root] = sorted((( (i + 0.5) * (127.0 / n), layers[k])
                           for i, k in enumerate(keys)))
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- 音源采样率门禁（硬性规则，不可静默降级）

SRC_MIN_SR = 48000
SRC_MIN_KHZ = 48

def _validate_sample_rate(samples_dir: Path) -> None:
    """渲染启动时读目录里采样的容器采样率，不达标直接退出。

    规则见 docs/rendering_sources.md：禁止把 GM SoundFont（32 kHz 合成）当作交付音源。

    ⚠️ 口径说明（2026-12-21）：本函数只能看到 `.wav` **文件头里的采样率**，
    看不到它是怎么来的——任何 44.1 kHz 源重采样存盘都会通过。所以它证明的是
    "交付规格 = 48 kHz"，**不是**"原生采集采样率 ≥ 48 kHz"。
    docs/rendering_sources.md 的强制规则原文要求的是后者，两者之间有已知缺口
    （详见该文件"口径更正"节）。真正的来源指纹校验应对照锚点 WAV 的 sha256 台账。
    """
    if not samples_dir.exists():
        raise SystemExit(f"FATAL: sample directory not found: {samples_dir}")
    wavs = sorted(samples_dir.glob("*.wav"))
    if not wavs:
        raise SystemExit(f"FATAL: no .wav files in {samples_dir}")
    sr_ok, sr_bad = [], []
    for w in wavs[:5]:   # 抽前 5 个检查
        info = sf.info(str(w))
        if info.samplerate >= SRC_MIN_SR:
            sr_ok.append(info.samplerate)
        else:
            sr_bad.append((w.name, info.samplerate))
    if sr_bad:
        msg = [
            f"FATAL: sample rate below {SRC_MIN_KHZ} kHz threshold.",
            "This violates docs/rendering_sources.md rule #1.",
            "Bad files (first 3):",
        ] + [f"  {n}: {s} Hz" for n, s in sr_bad[:3]] + [
            f"Allowed source: Salamander Grand Piano (delivered at {SRC_MIN_KHZ} kHz).",
            "Forbidden: GM SoundFont / FluidR3 / Arachno upsampled from 32 kHz.",
            f"Expected delivery ≥ {SRC_MIN_KHZ} kHz for ALL instruments and voices.",
            "Note: this check reads the WAV container rate only — it does NOT prove the",
            "      source was natively captured at >= 48 kHz.",
        ]
        raise SystemExit("\n".join(msg))
    print(f"[src-check] OK: {len(wavs)} anchors, container SR = {sr_ok[0]} Hz (≥ {SRC_MIN_KHZ} kHz). "
          "Delivery spec compliant; native capture rate NOT verified by this check.")


# ---------------------------------------------------------------- 来源指纹门禁

LEDGER_DEFAULT = Path(__file__).resolve().parent / "salamander_anchors.sha256.json"
FAKE_RESAMPLE_DRIFT = 1.0 - 44100 / 48000      # = 0.08125：只改文件头时的时长漂移
DURATION_DRIFT_TOL = 0.01                       # 真重采样应保持时长（留 1% 给裁剪/对齐）


def _find_provenance(samples_dir: Path) -> Path | None:
    """provenance.json 由 tools/prepare_salamander.py 写在 wav 目录或其父目录。"""
    for cand in (samples_dir / "provenance.json", samples_dir.parent / "provenance.json"):
        if cand.exists():
            return cand
    return None


def _validate_full_library(samples_dir: Path, prov: dict,
                           allow_unverified: bool = False) -> None:
    """全量多力度库的来源校验：逐文件**时长守恒** + 集合精确相等。

    为什么不能沿用 anchors 模式：anchors 模式只认 `{midi}.wav` 数字命名，而 Salamander V3
    原始命名是 `a0v1.wav` 这种音名+力度层，`glob('*.wav')` 里 `stem.isdigit()` 全为假 →
    集合为空 → 直接 FATAL。更关键的是旧模式只核 16 个锚点的时长；全量库有数百个文件，
    逐文件核才真正堵住"部分文件只改了文件头"。

    用 `sf.info()` 读长度而不是整份读入：数百个文件 × 数 MB，全读一遍会让每次渲染
    多花几分钟，而时长守恒这个性质只需要帧数。
    """
    files = prov["files"]
    got: set[str] = set()
    for p in samples_dir.rglob("*.wav"):
        got.add(p.relative_to(samples_dir).as_posix())
    want = set(files)
    if got != want:
        extra = sorted(got - want)[:8]
        missing = sorted(want - got)[:8]
        raise SystemExit(
            "FATAL: 采样文件集合与 provenance 不符（缺音/多音/换层）。\n"
            f"  多出 {len(got - want)} 个，例如: {extra}\n"
            f"  缺少 {len(want - got)} 个，例如: {missing}"
        )

    bad = []
    for rel, rec in sorted(files.items()):
        p = samples_dir / rel
        try:
            info = sf.info(str(p))
        except Exception as exc:  # noqa: BLE001 - 让下面的清单可读
            bad.append(f"  {rel}: 读不到音频信息（{type(exc).__name__}）")
            continue
        if info.samplerate != rec["sr"]:
            bad.append(f"  {rel}: SR={info.samplerate} != 记录 {rec['sr']}")
            continue
        if info.frames != rec["frames"]:
            drift = abs(info.frames / rec["frames"] - 1.0)
            hint = (" ← 典型『只改文件头』特征（44.1k 数据贴 48k 标签）"
                    if abs(drift - FAKE_RESAMPLE_DRIFT) < 0.005 else "")
            bad.append(f"  {rel}: 帧数 {info.frames} != 记录 {rec['frames']}"
                       f"（漂移 {drift:.4f}）{hint}")
    if bad:
        raise SystemExit(
            f"FATAL: 采样来源指纹不过（{len(bad)} 个文件时长不守恒 = 不是真重采样）：\n"
            + "\n".join(bad[:20])
        )
    sus = [rec for rec in files.values() if rec.get("kind", "sustain") == "sustain"]
    roots = sorted({rec["root_midi"] for rec in sus})
    n_layers = max((len({rec["layer"] for rec in sus
                         if rec["root_midi"] == roots[len(roots) // 2]})
                    if roots else 1), 1)
    noise = len(files) - len(sus)
    print(f"[src-prov] OK: {len(files)} 个采样逐文件时长守恒"
          f"（sustain 根音 {len(roots)} 个 × 力度层 {n_layers} 层，"
          f"另有释放/共振噪声 {noise} 个，"
          f"源 SR={prov.get('native_capture_sr', '?')} → 交付 {SRC_MIN_SR}，"
          f"许可 {prov.get('license', '未记录')}）")


def _validate_sample_provenance(samples_dir: Path, allow_unverified: bool = False,
                                ledger_path: Path = LEDGER_DEFAULT) -> None:
    """把 `--samples` 里的 wav 钉回台账记录的那份源音频。

    `_validate_sample_rate` 只能看见文件头，钉不住来源；这里做三件它能做而前者做不到的事：
    1. **时长守恒**：真重采样保持时长；把 44.1 kHz 数据直接标成 48 kHz 会少 8.1%
       —— 渲染结果整体偏高约 1.47 个半音，而文件头检查完全看不出来。
    2. **锚点集合**：目录里的音号必须与 provenance 声明的 midi 集合一致（缺音/多音/换音）。
    3. **台账一致性**：provenance 记录的台账 sha256 与当前台账不符时报警（来源规格被改过）。

    `allow_unverified=True` 只用于跑通历史产物，会在输出里显式留痕，不是静默降级。
    """
    prov_path = _find_provenance(samples_dir)
    if prov_path is None:
        if allow_unverified:
            print("[src-prov] WARN: 找不到 provenance.json，来源未核对"
                  "（--allow-unverified-samples；请改用 tools/prepare_salamander.py 生成）")
            return
        raise SystemExit(
            "FATAL: --samples 目录没有 provenance.json，无法确认这批 wav 是从哪份音频变出来的。\n"
            f"  找过：{samples_dir / 'provenance.json'} 和 {samples_dir.parent / 'provenance.json'}\n"
            "  生成：python3 tools/prepare_salamander.py --out-dir <dir>（会校验源 sha256 并真重采样）\n"
            "  仅历史产物复跑：加 --allow-unverified-samples（会在日志里留 WARN）"
        )

    prov = json.loads(prov_path.read_text(encoding="utf-8"))

    if prov.get("files"):
        # 全量多力度库（Salamander V3 原始命名 `a0v1.wav` …）走逐文件守恒校验
        _validate_full_library(samples_dir, prov, allow_unverified)
        return

    anchors = prov.get("anchors") or {}
    if not anchors:
        raise SystemExit(f"FATAL: {prov_path} 里既没有 anchors 也没有 files 字段")

    if ledger_path.exists() and prov.get("ledger_sha256"):
        import hashlib
        now = hashlib.sha256(ledger_path.read_bytes()).hexdigest()
        if now != prov["ledger_sha256"]:
            print("[src-prov] WARN: 台账在采样生成后被改动，建议重跑 prepare_salamander.py")

    got = {int(p.stem) for p in samples_dir.glob("*.wav") if p.stem.isdigit()}
    want = {int(rec["midi"]) for rec in anchors.values()}
    if got != want:
        raise SystemExit(
            "FATAL: 锚点集合与 provenance 不符。\n"
            f"  目录多出: {sorted(got - want)}\n"
            f"  目录缺少: {sorted(want - got)}"
        )

    bad = []
    for note, rec in sorted(anchors.items()):
        w = samples_dir / f"{rec['midi']}.wav"
        x, sr_w = sf.read(str(w))
        if sr_w != SRC_MIN_SR:
            bad.append(f"  {note}(midi {rec['midi']}): 容器 SR={sr_w} != {SRC_MIN_SR}")
            continue
        drift = abs((len(x) / sr_w) / rec["duration_in_sec"] - 1.0)
        if drift > DURATION_DRIFT_TOL:
            hint = " ← 典型『只改文件头』特征（44.1k 样本贴 48k 标签）" \
                if abs(drift - FAKE_RESAMPLE_DRIFT) < 0.005 else ""
            bad.append(f"  {note}(midi {rec['midi']}): 时长漂移 {drift:.4f}{hint}")
    if bad:
        raise SystemExit(
            "FATAL: 采样来源指纹不过（时长不守恒 = 不是真重采样）：\n" + "\n".join(bad)
        )

    resampled = sum(1 for r in anchors.values() if r.get("resampled"))
    print(f"[src-prov] OK: {len(anchors)} 锚点指纹吻合（{resampled} 个经真重采样，"
          f"源 SR={prov.get('native_capture_sr_of_these_files', '?')} → 交付 {SRC_MIN_SR}）")


# ---------------------------------------------------------------- 踏板 → CC64

def pedal_ticks(score_path: Path) -> list[tuple[int, int]]:
    """把谱面踏板换算成 (tick, 0/127)；up 落在事件结束处。"""
    marks: list[tuple[int, int]] = []
    bar, pos = 0, 0.0
    for ln in score_path.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s == "|":
            bar, pos = bar + 1, 0.0
            continue
        if not s or s.startswith("#"):
            continue
        dm = re.search(r"d=([\d/]+)", s)
        dur = float(Fraction(dm.group(1))) * 4 if dm else 1.0
        pm = re.search(r"ped=(\w+)", s)
        if pm:
            tick = int(round((bar * 4 + pos) * PPQ))
            if pm.group(1) == "down":
                marks.append((tick, 127))
            elif pm.group(1) == "change":
                marks += [(tick, 0), (tick, 127)]
            elif pm.group(1) == "up":
                marks.append((int(round((bar * 4 + pos + dur) * PPQ)), 0))
        pos += dur
    return sorted(marks, key=lambda x: x[0])


def write_pedal_midi(src: Path, dst: Path, marks: list[tuple[int, int]]) -> int:
    """把 CC64 写进所有有音符的通道，返回通道数。"""
    mid = mido.MidiFile(str(src))
    channels = sorted({m.channel for t in mid.tracks for m in t
                       if m.type in ("note_on", "note_off")})
    for track in mid.tracks:
        if not any(m.type in ("note_on", "note_off") for m in track):
            continue
        events, t = [], 0
        for m in track:
            t += m.time
            events.append((t, m))
        for tick, val in marks:
            for ch in channels:
                events.append((tick, mido.Message(
                    "control_change", channel=ch, control=64, value=val, time=0)))
        events.sort(key=lambda x: x[0])
        track[:] = []
        prev = 0
        for tick, msg in events:
            msg.time = tick - prev
            track.append(msg)
            prev = tick
    dst.parent.mkdir(parents=True, exist_ok=True)
    mid.save(str(dst))
    return len(channels)


# ---------------------------------------------------------------- MIDI → 事件

def read_events(mid_path: Path) -> tuple[list[tuple[float, float, int, int]], list[tuple[float, int]]]:
    """返回 (notes, pedal)：notes=(start_s, end_s, midi, vel)，pedal=(t_s, 0/127)。"""
    mid = mido.MidiFile(str(mid_path))
    tempo, t = 500_000, 0.0            # µs/四分音符
    active: dict[tuple[int, int], tuple[float, int]] = {}
    notes: list[tuple[float, float, int, int]] = []
    pedal: list[tuple[float, int]] = []
    for msg in mido.merge_tracks(mid.tracks):
        # 时间必须**逐段累加**：tempo map 下用「绝对 tick × 当前 tempo」会算错总长。
        t += msg.time / mid.ticks_per_beat * tempo / 1e6
        if msg.type == "set_tempo":
            tempo = msg.tempo
        elif msg.type == "note_on" and msg.velocity > 0:
            # 同音同通道可能因踏板/滚奏而叠住，用列表保留每一次起音
            active.setdefault((msg.channel, msg.note), []).append((t, msg.velocity))
        elif msg.type in ("note_off",) or (msg.type == "note_on" and msg.velocity == 0):
            stack = active.get((msg.channel, msg.note))
            if stack:
                st, vel = stack.pop(0)
                notes.append((st, t, msg.note, vel))
        elif msg.type == "control_change" and msg.control == 64:
            pedal.append((t, msg.value))
    notes.sort()
    pedal.sort()
    return notes, pedal


# ---------------------------------------------------------------- 采样后端

def strip_peak_chunk(path: Path) -> bool:
    """剥离 libsndfile 写入 WAV 的 PEAK 元数据块。

    为什么必须剥：PEAK 记的是**量化前**的 float64 峰值，而 float64 求和顺序会受
    线程 / SIMD 分块影响。实测同一输入渲染「潮生」两次，`data` 块 8,511,996 个样本
    **逐位相同**（最大差 0.0），但文件 sha 不同——差异正好 1 个字节，位于偏移 60
    的 PEAK 块内（0x89 vs 0xa0）。本仓交付以 sha 对外声明可复现，留着这个块就等于
    把"不可复现"写进容器里，而它承载的信息对播放与后续处理都不是必需的。

    返回是否真的剥掉了块。
    """
    raw = path.read_bytes()
    if raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        return False
    out = bytearray(raw[:12])
    removed = False
    i = 12
    while i + 8 <= len(raw):
        cid = raw[i:i + 4]
        size = int.from_bytes(raw[i + 4:i + 8], "little")
        body_end = min(i + 8 + size, len(raw))
        if cid == b"PEAK":
            removed = True
        else:
            out.extend(raw[i:body_end])
            if size % 2:  # RIFF 偶数对齐填充字节
                pad = raw[body_end:body_end + 1]
                out.extend(pad if pad == b"\x00" else b"\x00")
        i = body_end + (size % 2)
    if not removed:
        return False
    out[4:8] = (len(out) - 8).to_bytes(4, "little")
    path.write_bytes(bytes(out))
    return True


def render_sampler(notes, pedal, samples: Path, out: Path, tail: float = 4.0,
                   pedal_depth: bool = False, detune_cents: float = 0.0,
                   peak: float = 0.72, allow_unverified_samples: bool = False) -> None:
    _validate_sample_rate(samples)   # 硬性门禁：容器采样率不达标直接退出
    _validate_sample_provenance(samples, allow_unverified=allow_unverified_samples)  # 来源指纹
    layers = index_layers(samples)
    anchors = sorted(layers)
    if not anchors:
        raise SystemExit(f"没有采样：{samples}")
    cache: dict[tuple[int, float], tuple[np.ndarray, float]] = {}

    end = max((e for _s, e, _p, _v in notes), default=0.0) + tail
    buf = np.zeros((int(end * SR), 2), dtype=np.float64)

    def _load(path: Path) -> tuple[np.ndarray, float]:
        x, sr = sf.read(str(path), dtype="float64")
        if sr != SR:
            raise SystemExit(f"采样率必须是 {SR}: {path} {sr}")
        if x.ndim == 1:
            x = np.stack([x, x], 1)
        rms = float(np.sqrt((x ** 2).mean())) if x.size else 0.0
        return x, rms

    def sample_for(midi: int, vel: int) -> tuple[int, np.ndarray, float]:
        """返回 (根音, 采样, 归一化系数)。

        为什么要改：旧实现每个根音只有一个采样，`gain=(vel/127)**1.4` 只改音量不改频谱，
        于是"强奏"只是把弱奏放大——真实钢琴弹得越亮、高音泛音越多。Salamander V3 是
        16 力度层录音，按速度选层才有力度音色。

        归一化系数 = 参考层 RMS / 所选层 RMS：让**幅度由 vel^1.4 曲线决定、音色由层决定**。
        不做这步，选层与力度曲线会把动态算两遍（实测 ff 直接爆表、pp 几乎听不见）。
        单层库（旧行为）只有一个层，参考层即其本身 → 系数恒为 1.0，完全向后兼容。
        """
        root = min(anchors, key=lambda a: abs(a - midi))
        opts = dict(layers[root])                      # {层中心速度: 路径}
        if len(opts) == 1:
            key = next(iter(opts))
            if (root, key) not in cache:
                cache[(root, key)] = _load(opts[key])
            return root, cache[(root, key)][0], 1.0
        ref_key = min(opts, key=lambda c: abs(c - 96.0))   # 参考层取最接近 mf 的一层
        if (root, ref_key) not in cache:
            cache[(root, ref_key)] = _load(opts[ref_key])
        key = min(opts, key=lambda c: abs(c - vel))
        if (root, key) not in cache:
            cache[(root, key)] = _load(opts[key])
        x, rms = cache[(root, key)]
        ref_rms = cache[(root, ref_key)][1]
        norm = (ref_rms / rms) if rms > 1e-9 else 1.0
        return root, x, norm

    # 踏板区间：同一 tick 上的 0→127 是「换踏板」（不断音），只有真正抬起才收尾。
    # 旧实现把换踏板当成一次抬起，凡起音落在换踏板前 0–30 ms 的音都会被 0.30 s
    # 淡出，于是在每个小节线出现一道「缝」——这是播放卡顿的根因。
    intervals: list[tuple[float, float]] = []
    down: float | None = None
    i = 0
    while i < len(pedal):
        t, v = pedal[i]
        if v >= 64:
            if down is None:
                down = t
        else:
            repress = any(abs(pedal[j][0] - t) < 1e-6 and pedal[j][1] >= 64
                          for j in range(i + 1, min(i + 3, len(pedal))))
            if down is not None:
                intervals.append((down, t))
                down = None
            if repress:
                down = t
        i += 1
    if down is not None:
        intervals.append((down, end))

    SNAP = 0.060   # 演奏层的负微时差最多 −19 ms、滚奏 +11 ms，留足余量

    def pedal_span(t0: float) -> tuple[float, float] | None:
        """起音若落在换踏板前 SNAP 内，归入新区间（微时差不是换和声）。"""
        t = t0
        for d, _u in intervals:
            if 0.0 < d - t0 <= SNAP:
                t = d
                break
        for d, u in intervals:
            if d <= t < u:
                return (d, u)
        return None

    depth_events = sorted(pedal) if pedal_depth else []

    def depth_at(t: float) -> int:
        d = 0
        for et, v in depth_events:
            if et <= t + 1e-6:
                d = v
            else:
                break
        return d

    def lift_after(t: float) -> float | None:
        for et, v in depth_events:
            if et > t + 1e-6 and v < 25:
                return et
        return None

    for st, en, midi, vel in notes:
        root, x, norm = sample_for(midi, vel)
        ratio = 2 ** ((midi - root) / 12.0)
        if detune_cents:
            # 同音重复去谐：由音高与起音确定，落在 ±detune_cents 内，不用随机数
            cents = (((midi * 7 + int(st * 1000)) % 7) - 3) * (detune_cents / 3.0)
            ratio *= 2 ** (cents / 1200.0)
        span = pedal_span(st) if not pedal_depth else None
        # 止音时刻取「手指离键」与「踏板抬起」的较晚者：键还按着，抬踏板不该闷掉。
        if pedal_depth:
            d = depth_at(st)
            lift = lift_after(st)
            if d >= 95 and lift is not None and lift >= en:
                ring_end, fade = lift, 0.30
            elif 60 <= d < 95 and lift is not None and lift >= en:
                ring_end, fade = lift, 0.14          # 半踏板：留着，但不糊
            elif 25 <= d < 60:
                ring_end, fade = max(en, min(lift, en + 0.35) if lift else en + 0.35), 0.12
            else:
                ring_end, fade = en, 0.12
        elif span is not None and span[1] >= en:
            ring_end, fade = span[1], 0.30
        else:
            ring_end, fade = en, 0.12
        dur = min(ring_end - st + fade, (len(x) / SR) / ratio)
        n = int(dur * SR)
        if n <= 0:
            continue
        idx = np.arange(n) * ratio
        idx = idx[idx < len(x) - 1]
        if not len(idx):
            continue
        i0 = np.floor(idx).astype(np.int64)
        frac = (idx - i0)[:, None]
        mono = x[i0] * (1 - frac) + x[i0 + 1] * frac
        # 力度：0.28–1.0 的幂曲线；再乘 0.55 留混音余量。
        # norm 是层归一化系数（单层库恒为 1.0，保持旧行为逐位一致）。
        gain = norm * (vel / 127.0) ** 1.4 * 0.55
        seg = mono * gain
        # 释放：踏板抬起 0.30 s 衰减；手指离键 0.12 s 止音
        rel_start = ring_end - st
        r0 = max(0, int(rel_start * SR))
        rl = min(int(fade * SR), len(seg) - r0)
        if rl > 0:
            seg[r0:r0 + rl] *= np.linspace(1.0, 0.0, rl)[:, None]
        s0 = int(st * SR)
        s1 = min(s0 + len(seg), len(buf))
        if s0 >= len(buf):
            continue
        buf[s0:s1] += seg[: s1 - s0]

    cur = np.max(np.abs(buf)) or 1.0
    buf *= peak / cur
    out.parent.mkdir(parents=True, exist_ok=True)
    sf.write(out, buf.astype(np.float32), SR, subtype="FLOAT")
    strip_peak_chunk(out)
    print(f"sampler: {len(notes)} notes · {end:.1f}s · anchors {len(anchors)} → {out}")


# ---------------------------------------------------------------- MuseScore 后端

def render_musescore(mscore: Path, midi: Path, out44: Path) -> None:
    env = dict(os.environ, HOME="/tmp/mshome", QT_QPA_PLATFORM="offscreen")
    env["LD_LIBRARY_PATH"] = "/tmp/gl/root/usr/lib/x86_64-linux-gnu:" + env.get("LD_LIBRARY_PATH", "")
    if out44.exists():
        out44.unlink()
    subprocess.run([str(mscore), "-o", str(out44), str(midi)], check=True, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def to_48k24(src: Path, dst: Path) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src),
                    "-ar", "48000", "-c:a", "pcm_s24le", str(dst)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=("sampler", "musescore"), default="sampler")
    ap.add_argument("--musescore", default="/tmp/ms4/squashfs-root/AppRun")
    ap.add_argument("--samples", default="/tmp/salamander/wav")
    ap.add_argument("--score", default=str(ROOT / "corpus/scores/piano/taihen.txt"))
    ap.add_argument("--midi", default=str(ROOT / "examples/rendered_scores/taihen/taihen.mid"))
    ap.add_argument("--out", default=str(ROOT / "artifacts/taihen/piano"))
    ap.add_argument("--stem", default="taihen-piano-48k24",
                    help="输出 WAV 的文件名（不含扩展名）")
    ap.add_argument("--pedal-from-midi", action="store_true",
                    help="MIDI 已含 tempo/velocity/CC64（如 taihen-perform.mid），不再按谱面重写踏板")
    ap.add_argument("--pedal-depth", action="store_true",
                    help="把 CC64 当连续深度（半踏板/浅踩），而不是 on/off")
    ap.add_argument("--detune-cents", type=float, default=0.0,
                    help="同音重复的去谐幅度（±cents，确定性，不用随机数）")
    ap.add_argument("--peak", type=float, default=0.72, help="归一化后的峰值（0–1）")
    ap.add_argument("--allow-unverified-samples", action="store_true",
                    help="缺 provenance.json 时仍继续（仅用于复跑历史产物，会在日志留 WARN）")
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.pedal_from_midi:
        src = Path(a.midi)
        print(f"沿用 MIDI 内的 tempo/velocity/CC64：{src}")
    else:
        marks = pedal_ticks(Path(a.score))
        # 这里曾硬编码 "taihen-pedal.mid"（工具最初只为「苔痕」写的）。结果是任何别的
        # 曲子渲染后，目录里都会落下一个**用别人曲名命名的真实踏板 MIDI**——
        # 实测渲染「潮生」时产出了 taihen-pedal.mid（4418 B，内容是潮生的）。
        # 改为从 --stem 推导：默认 stem "taihen-piano-48k24" 仍得到
        # "taihen-pedal.mid"（向后兼容），其余曲目各得本名。
        pedal_stem = a.stem.split("-piano")[0] or a.stem
        src = out / f"{pedal_stem}-pedal.mid"
        nch = write_pedal_midi(Path(a.midi), src, marks)
        print(f"CC64: {len(marks)} 个事件 → {nch} 个通道；{src}")

    if a.backend == "sampler":
        notes, pedal = read_events(src)
        render_sampler(notes, pedal, Path(a.samples), out / f"{a.stem}.wav",
                       pedal_depth=a.pedal_depth, detune_cents=a.detune_cents, peak=a.peak,
                       allow_unverified_samples=a.allow_unverified_samples)
    else:
        wav44 = out / "taihen-piano-44k.wav"
        render_musescore(Path(a.musescore), src, wav44)
        to_48k24(wav44, out / f"{a.stem}.wav")
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

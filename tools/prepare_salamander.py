#!/usr/bin/env python3
"""准备 Salamander 钢琴锚点采样：下载/校验 → **真重采样**到 48 kHz → 落来源指纹。

为什么需要这个脚本：`docs/rendering_sources.md` 的门禁只看 wav 文件头的采样率，
任何 44.1 kHz 源被"改成 48000 的标签"都能过关，而且渲染结果会整体偏高约 1.5 个半音。

⚠️ 关键坑：**soundfile 不做重采样**。`sf.write(path, data, 48000)` 只改写文件头的
   rate 字段，样本一个都不动 —— 等于把 44.1 kHz 的数据贴上 48 kHz 的标签，
   播放时快 48000/44100 = 1.0884 倍、音高抬高约 1.47 个半音。
   所以本脚本用 `scipy.signal.resample_poly(x, 48000, 44100)` 做严格有理数多相重采样，
   并在最后用基频实测证伪/证实（锚点 A4=69 → 440 Hz，C4=60 → 261.63 Hz）。

用法：
    python3 tools/prepare_salamander.py --out-dir /tmp/salamander
    python3 tools/prepare_salamander.py --out-dir /tmp/salamander --mp3-dir /tmp/salamander_mp3 --no-download
    python3 tools/prepare_salamander.py --out-dir /tmp/salamander --verify-only

输出：<out-dir>/wav/<midi>.wav （48 kHz 立体声 PCM_16）
      <out-dir>/provenance.json （逐锚点源 mp3 的 sha256 + 采样率 + 变换链，供门禁比对）

许可证：本脚本 MIT。Salamander 采样本身 CC BY 3.0，署名 Alexander Holm。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent.parent
LEDGER_DEFAULT = ROOT / "tools" / "salamander_anchors.sha256.json"
DELIVERY_SR = 48000
SEMITONE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi_of(note: str) -> int:
    """'A4' -> 69。与 docs/rendering_sources.md 的命名规则一致。"""
    return 12 * (int(note[1:]) - 4) + 60 + SEMITONE[note[0]]


def freq_of(midi: int) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(url: str, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "scoreir-prepare-salamander/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dst, "wb") as fh:
        fh.write(resp.read())


def autocorr_f0(x: np.ndarray, sr: int, f_exp: float | None = None) -> float:
    """自相关基频估计，用来证伪"贴标签式假重采样"。

    搜索带默认 20–2000 Hz；传入 `f_exp` 时收紧到其 ±1.5 半音——
    这样低音 A0(27.5 Hz)、高音 C8(4186 Hz) 不会被固定带夹出倍频/次倍频假象，
    而"只改文件头"造成的 48000/44100 = +1.47 半音偏移恰好落在带外，必被抓到。
    """
    if x.ndim > 1:
        x = x.mean(axis=1)
    x = x - float(np.mean(x))
    # 取最稳定的 3 秒窗（按标准差挑，避开起音冲击与尾音衰减）
    win = int(sr * 3)
    if len(x) > win:
        idx = int(np.argmax([np.std(x[i:i + win]) for i in range(0, len(x) - win, win)]))
        x = x[idx:idx + win]
    corr = np.correlate(x, x, mode="full")[len(x) - 1:]
    if f_exp is not None:
        f_lo, f_hi = f_exp * 2 ** (-1.5 / 12), f_exp * 2 ** (1.5 / 12)
    else:
        f_lo, f_hi = 20.0, 2000.0
    lo, hi = max(2, int(sr / f_hi)), min(len(corr) - 1, int(sr / f_lo))
    if hi <= lo:
        return float("nan")
    lag = lo + int(np.argmax(corr[lo:hi + 1]))
    return sr / lag if lag > 0 else float("nan")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=str(LEDGER_DEFAULT))
    ap.add_argument("--out-dir", default="/tmp/salamander", help="将写 out-dir/wav/*.wav + provenance.json")
    ap.add_argument("--mp3-dir", default=None, help="mp3 缓存目录，默认 out-dir/mp3")
    ap.add_argument("--no-download", action="store_true", help="只用本地 mp3，缺失即报错")
    ap.add_argument("--verify-only", action="store_true", help="只校验已生成的 wav + provenance，不重写")
    a = ap.parse_args()

    ledger = json.loads(Path(a.ledger).read_text(encoding="utf-8"))
    src = ledger["source_mp3"]
    base_url = src["base_url"].rstrip("/") + "/"
    exp_sr = int(ledger["expected_delivery"]["sample_rate_hz"])
    out_dir = Path(a.out_dir)
    wav_dir = out_dir / "wav"
    mp3_dir = Path(a.mp3_dir) if a.mp3_dir else out_dir / "mp3"

    if a.verify_only:
        prov_path = out_dir / "provenance.json"
        if not prov_path.exists():
            print(f"FATAL: 没有 {prov_path}，先跑 prepare_salamander.py", file=sys.stderr)
            return 2
        prov = json.loads(prov_path.read_text(encoding="utf-8"))
        if prov.get("ledger_sha256") != sha256_of(Path(a.ledger)):
            print("WARN: 台账文件在本批采样生成后被改动，建议重跑 prepare_salamander.py", file=sys.stderr)
        bad = []
        for note, rec in prov["anchors"].items():
            w = wav_dir / f"{rec['midi']}.wav"
            if not w.exists():
                bad.append((note, "wav missing"))
                continue
            x, sr_w = sf.read(str(w))
            if sr_w != exp_sr:
                bad.append((note, f"container SR={sr_w}"))
            # 硬判据 1：时长守恒。贴标签式假重采样会少掉 8.1% 时长。
            dur_ratio = (len(x) / sr_w) / rec["duration_in_sec"]
            if abs(dur_ratio - 1.0) > 0.01:
                bad.append((note, f"duration_ratio={dur_ratio:.4f}（假重采样会是 {44100/48000:.4f}）"))
            # 旁证 2：基频。阈值 100 cents —— 容忍真实钢琴高音区的非谐性，
            # 仍能抓住 147 cents 的标签偏移。
            f0 = autocorr_f0(x, sr_w, freq_of(rec["midi"]))
            if not np.isfinite(f0) or abs(1200 * np.log2(f0 / freq_of(rec["midi"]))) > 100:
                bad.append((note, f"F0={f0:.1f} Hz 应为 {freq_of(rec['midi']):.1f} Hz"))
            # 硬判据 3：源指纹仍在（若 mp3 缓存还在，逐字节复核）
            mp3 = mp3_dir / f"{note}.mp3"
            if mp3.exists() and sha256_of(mp3) != rec["mp3_sha256"]:
                bad.append((note, "source mp3 sha256 mismatch"))
        if bad:
            print("verify FAIL:", bad, file=sys.stderr)
            return 1
        print(f"verify OK: {len(prov['anchors'])} 锚点，容器 SR={exp_sr} Hz，"
              f"时长守恒且基频与音号一致")
        return 0

    wav_dir.mkdir(parents=True, exist_ok=True)
    anchors: dict[str, dict] = {}
    mismatches = []
    for note, meta in sorted(src["anchors"].items(), key=lambda kv: kv[1]["midi"]):
        midi = int(meta["midi"])
        mp3 = mp3_dir / f"{note}.mp3"
        if not mp3.exists():
            if a.no_download:
                print(f"FATAL: 缺少 {mp3} 且 --no-download", file=sys.stderr)
                return 2
            fetch(base_url + f"{note}.mp3", mp3)
        got = sha256_of(mp3)
        if got != meta["sha256"]:
            mismatches.append((note, got, meta["sha256"]))
            continue
        data, sr_in = sf.read(str(mp3), dtype="float64")
        src_data = data            # 重采样前的样本数组，用于时长判据
        if sr_in != int(src["decoded_sample_rate_hz"]):
            print(f"WARN: {note}.mp3 解码 SR={sr_in}，台账记 {src['decoded_sample_rate_hz']}", file=sys.stderr)
        if sr_in != DELIVERY_SR:
            # 真重采样：严格有理比，多相 + 抗混叠
            g = np.gcd(int(sr_in), DELIVERY_SR)
            data = resample_poly(data, DELIVERY_SR // g, int(sr_in) // g, axis=0)
        sf.write(str(wav_dir / f"{midi}.wav"), data, DELIVERY_SR, subtype="PCM_16")
        f0 = autocorr_f0(data, DELIVERY_SR, freq_of(midi))
        dur_in = len(src_data) / sr_in
        dur_out = len(data) / DELIVERY_SR
        # 真重采样保持时长；"只改文件头"会让时长缩成 441/480 = −8.1%，
        # 这条判据与音高估计无关，是抓假重采样的硬证据。
        dur_ratio = dur_out / dur_in if dur_in > 0 else float("nan")
        anchors[note] = {
            "midi": midi,
            "mp3_sha256": got,
            "mp3_bytes": mp3.stat().st_size,
            "source_url": base_url + f"{note}.mp3",
            "decoded_sr": int(sr_in),
            "delivered_sr": DELIVERY_SR,
            "resampled": sr_in != DELIVERY_SR,
            "channels": int(data.shape[1]) if data.ndim > 1 else 1,
            "duration_in_sec": round(dur_in, 4),
            "duration_out_sec": round(dur_out, 4),
            "duration_ratio": round(dur_ratio, 6),
            "f0_measured_hz": round(float(f0), 2),
            "f0_expected_hz": round(freq_of(midi), 2),
            # 高音区真实钢琴有非谐性，音分判据只作旁证（阈值 100 cents，
            # 仍足以抓 147 cents 的贴标签偏移）
            "pitch_error_cents": round(1200 * float(np.log2(f0 / freq_of(midi))), 1) if np.isfinite(f0) else None,
        }

    if mismatches:
        print("FATAL: 以下锚点 sha256 与台账不符（可能被替换/截断）：", file=sys.stderr)
        for n, g, e in mismatches:
            print(f"  {n}: got={g} expected={e}", file=sys.stderr)
        return 1

    worst = max((abs(v["pitch_error_cents"]) for v in anchors.values() if v["pitch_error_cents"] is not None), default=None)
    worst_dur = max((abs(v["duration_ratio"] - 1.0) for v in anchors.values()), default=None)
    if worst_dur is not None and worst_dur > 0.01:
        print(f"FATAL: 时长不守恒（最大偏离 {worst_dur:.4f}），重采样没真的发生", file=sys.stderr)
        return 1
    prov = {
        "ledger": Path(a.ledger).name,
        "ledger_sha256": sha256_of(Path(a.ledger)),
        "transform": f"mp3({src['decoded_sample_rate_hz']} Hz) -> scipy.signal.resample_poly -> {DELIVERY_SR} Hz stereo PCM_16",
        "native_capture_sr_of_these_files": src["decoded_sample_rate_hz"],
        "note": "这些 wav 的原生采集率是 44.1 kHz（tonejs 镜像再版），48 kHz 是重采样交付；不是原生 48k 证据。",
        "max_abs_pitch_error_cents": worst,
        "max_abs_duration_drift": worst_dur,
        "anchors": anchors,
    }
    (out_dir / "provenance.json").write_text(json.dumps(prov, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"OK: {len(anchors)} 锚点 -> {wav_dir}")
    print(f"    时长最大漂移 = {worst_dur:.5f}（真重采样应 ≈0；只改标签会是 0.0812）")
    print(f"    基频最大偏差 = {worst} cents（高音区非谐性本身就有几十 cents，硬判据是时长）")
    print(f"    provenance -> {out_dir / 'provenance.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

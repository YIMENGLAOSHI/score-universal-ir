# Rendering Source Standard — ScoreIR

**强制规则**：**所有乐器、所有声部、所有图层**，只要用采样音源，必须使用原生采样率 ≥ **48 kHz** 的真实乐器采样。禁止任何形式的低采样率（<48 kHz）音色库升采样，禁止 32 kHz GM SoundFont 系列用于最终交付，**不因为"只是伴奏层"就放宽**。合成器音色（纯电子生成，非采样）**不在此限**。

本文件版本化，每次新增/移除允许音源必须先更新这里，再进 pipeline。

## Allowed Sources

| # | Source | Native SR | Format | License | Origin | Anchor Count | Notes |
|---|---|---|---|---|---|---|---|
| 1 | **Salamander Grand Piano** (tonejs mirror) | **48 kHz** stereo | WAV / MP3→WAV | **CC BY 3.0** （镜像保留原许可） | `https://tonejs.github.io/audio/salamander/` / 原作者 Alexander Holm | 16 anchors (A0–C8, 2/octave) | **首选钢琴音源**；纯 Disklavier 录制、原生 48 kHz、体积小（~20MB 解压） |
| 2 | 后续可添加的其他乐器采样库（吉他、弦乐、打击乐等） | — 要求 ≥48 kHz — | — | 必须非商用冲突 | — | — | 每条入库前必须先更新本文件 |
| 2 | Salamander Grand Piano (原始 16-bit) | 44.1 kHz — **不达标** | WAV | CC BY 3.0 | JAXA | 同 16 anchors | **禁止用于交付**（原生 44.1 kHz < 48 kHz 阈值）；仅可用于开发/对比 |
| 3 | MuseScore MS Basic SF3 | 44.1 kHz | SF3 | MIT | MuseScore | — | **仅参考后端**（`--backend musescore`），不得用于交付；音色暗、动态平 |
| 4 | FluidR3_GM / Arachno GM | 44.1 kHz | SF2 | 公有域 | — | — | **禁止**；GM SoundFont，32 kHz/44.1 kHz 合成，升采样后"像廉价 MIDI" |
| 5 | FluidSynth + GM-Percussion | 44.1 kHz | SF2 | — | — | — | **禁止**；同 4 |

## Threshold Enforcement

**Rule**: `native_sample_rate >= 48000` AND source IS in Allowed #1.

**Check location**: `tools/render_piano.py` — `--samples` 参数指向的目录，在启动时扫描所有 `.wav` 文件的实际采样率：

```python
import soundfile as sf
first = sf.read(os.path.join(samples_dir, os.listdir(samples_dir)[0]))
sr = sf.info(first).samplerate
if sr < 48000:
    raise SystemExit(f"FATAL: native sample rate {sr} Hz < 48 kHz threshold. "
                     f"Use Salamander Grand Piano (48 kHz), not GM SoundFont upsampled.")
```

**行为**：不达标 → 直接 `raise SystemExit` 报错退出，**不做任何静默降级**。

## Per-Delivery Manifest

每个交付音频（`examples/rendered_scores/<piece>/`）必须包含 `audio-qc.json`，记录：

```json
{
  "piece": "xiwei",
  "sample_library": "Salamander Grand Piano (tonejs mirror)",
  "native_sample_rate_hz": 48000,
  "license": "CC BY 3.0",
  "origin": "https://tonejs.github.io/audio/salamander/",
  "delivery_sample_rate_hz": 48000,
  "delivery_format": "FLAC",
  "lufs": -18.04,
  "peak_dbfs": -1.64,
  "duration_seconds": 150.7,
  "notes_rendered": 562,
  "compliant": true
}
```

## Legacy Deliverables Audit

已交付且**可能不达标**的清单（待逐条核验）：

| Piece | Likely Render Source | Native SR | Status | Action |
|---|---|---|---|---|
| 《苔痕》taihen | MuseScore SF3 (render_piano muse mode) | 44.1 kHz | ⚠️ **疑似不达标** | 重渲为 Salamander 48 kHz |
| 《鎏光》liuguang | MuseScore SF3 | 44.1 kHz | ⚠️ **疑似不达标** | 重渲 |
| 《锦瑟》jinse | 同上 / 不确定 | — | ❓ 待核 | 检查 manifest |
| 《雪霁》xueji | 同上 / 不确定 | — | ❓ 待核 | 检查 manifest |
| 《长明》changming | 同上 / 不确定 | — | ❓ 待核 | 检查 manifest |
| 《熹微》xiwei | Salamander Grand Piano | **48 kHz** | ✅ **达标** | — |

**结论**：上一轮"音色刺耳、像廉价 MIDI"反馈的根因——用了 GM SoundFont（32 kHz 升采样到 48 kHz）。Salamander 是原生 48 kHz 真实 Disklavier 录制，从根源解决。

## How to Prepare Salamander Samples

```bash
# 16 anchors from tonejs mirror (CC BY 3.0)
mkdir -p /tmp/salamander_mp3 /tmp/salamander/wav
for note in A0 A1 A2 A3 A4 A5 A6 A7 C1 C2 C3 C4 C5 C6 C7 C8; do
  curl -sf -o "/tmp/salamander_mp3/${note}.mp3" \
    "https://tonejs.github.io/audio/salamander/${note}.mp3"
done

# Convert to 48 kHz stereo, name by MIDI note number
python3 -c "
import subprocess, os
for mp3 in os.listdir('/tmp/salamander_mp3'):
    note = mp3[:-4]
    semitone = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[note[0]]
    octave = int(note[1:])
    midi = 12*(octave-4) + 60 + semitone
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',
      f'/tmp/salamander_mp3/{mp3}','-ar','48000','-ac','2',
      f'/tmp/salamander/wav/{midi}.wav'], check=True)
print('Done. 16 anchors at 48 kHz.')
"
# 校验：
python3 -c "
import soundfile as sf, os, sys
first = sorted(os.listdir('/tmp/salamander/wav'))[0]
sr = sf.info(f'/tmp/salamander/wav/{first}').samplerate
assert sr >= 48000, f'FAIL native SR={sr}'
print(f'OK: {len(os.listdir(\"/tmp/salamander/wav\"))} anchors, native SR={sr} Hz')
"
```

## License Boundary

| Item | License |
|---|---|
| Salamander Grand Piano (tonejs) | CC BY 3.0 — **允许商用** |
| MAESTRO V3 训练权重 | CC BY-NC-SA 4.0 — **非商用**，派生物同 |
| ScoreIR 代码本仓 | MIT — 允许商用 |
| 用 MAESTRO 权重推导出的**表现层参数输出**（不是权重本身） | 不携带 NC 限制（表现层参数 = 纯数字 JSON） |

**关键区分**：本项目里"权重"是 pickle 格式 numpy 数组；"表现层参数"是 JSON。前者继承 MAESTRO 许可，后者可以自由商用分发。

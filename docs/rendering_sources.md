# Rendering Source Standard — ScoreIR

**强制规则**：**所有乐器、所有声部、所有图层**，只要用采样音源，必须使用原生采样率 ≥ **48 kHz** 的真实乐器采样。禁止任何形式的低采样率（<48 kHz）音色库升采样，禁止 32 kHz GM SoundFont 系列用于最终交付，**不因为"只是伴奏层"就放宽**。合成器音色（纯电子生成，非采样）**不在此限**。

本文件版本化，每次新增/移除允许音源必须先更新这里，再进 pipeline。

## Allowed Sources

| # | Source | Native SR | Format | License | Origin | Anchor Count | Notes |
|---|---|---|---|---|---|---|---|
| 1 | **Salamander Grand Piano** (tonejs mirror) | **44.1 kHz 实测**（镜像 mp3 解码即 44100 Hz），交付重采样到 48 kHz | MP3→WAV | **CC BY 3.0** （镜像保留原许可） | `https://tonejs.github.io/audio/salamander/` / 原作者 Alexander Holm | 16 anchors (A0–C8, 2/octave) | **当前唯一允许的钢琴音源**；纯 Disklavier 录制、体积小。⚠️ 本行此前写"原生 48 kHz"，2026-12-21 用 soundfile 逐文件实测为 **44100 Hz**，见下节"口径更正" |
| 2 | 后续可添加的其他乐器采样库（吉他、弦乐、打击乐等） | — 要求 ≥48 kHz — | — | 必须非商用冲突 | — | — | 每条入库前必须先更新本文件 |
| 2 | Salamander Grand Piano (原始 16-bit) | 44.1 kHz — **不达标** | WAV | CC BY 3.0 | JAXA | 同 16 anchors | **禁止用于交付**（原生 44.1 kHz < 48 kHz 阈值）；仅可用于开发/对比 |
| 3 | MuseScore MS Basic SF3 | 44.1 kHz | SF3 | MIT | MuseScore | — | **仅参考后端**（`--backend musescore`），不得用于交付；音色暗、动态平 |
| 4 | FluidR3_GM / Arachno GM | 44.1 kHz | SF2 | 公有域 | — | — | **禁止**；GM SoundFont，32 kHz/44.1 kHz 合成，升采样后"像廉价 MIDI" |
| 5 | FluidSynth + GM-Percussion | 44.1 kHz | SF2 | — | — | — | **禁止**；同 4 |

## Threshold Enforcement

**Rule**: `container_sample_rate >= 48000` AND source IS in Allowed #1.

**Check location**: `tools/render_piano.py::_validate_sample_rate` — `--samples` 指向的目录，启动时抽样前 5 个 `.wav` 读其容器采样率：

```python
import soundfile as sf
info = sf.info(os.path.join(samples_dir, wavs[0]))
if info.samplerate < 48000:
    raise SystemExit(f"FATAL: sample rate {info.samplerate} Hz < 48 kHz threshold.")
```

**行为**：不达标 → 直接 `raise SystemExit` 报错退出，**不做任何静默降级**。

### 口径更正（2026-12-21 实测）

本节此前把这条门禁描述成"检查**原生**采样率"，实测对不上，据此更正三点：

1. **门禁检的是容器/交付采样率，不是原生采集采样率。** `render_piano.py` 读的是本地 `.wav` 头里的
   `samplerate`。只要把任何文件重采样成 48 kHz 存盘，这条检查就会通过——它拦不住"44.1 kHz 升采样"这件事本身，
   而本文件开头的强制规则恰恰写着"禁止任何形式的低采样率音色库升采样"。
   也就是说：**规则与门禁之间有一道已知缺口，门禁目前只是交付规格的兜底，不是原生性的证明。**
2. **唯一允许音源（Allowed #1）按本规则的字面口径并不达标**：tonejs 镜像的 16 个 mp3 解码后都是
   `44100 Hz`（soundfile 逐文件实测），"原生 48 kHz"是误记。当前流水线先 mp3 → 重采样 48 kHz WAV 再入库，
   属于本文件禁止的"低采样率升采样"，只是它比 GM SoundFont（32 kHz 合成）干净得多。
3. **因此现在的真实声称边界是**："交付物是 48 kHz 立体声、来源是 Disklavier 实录的 Salamander 采样（CC BY 3.0），
   不是 GM 音色库升采样"；**不能**声称"原生采样率 ≥48 kHz"。历史 `audio-qc.json` 里的
   `native_sample_rate_hz: 48000` 字段名沿用的是这个误记，实际语义是交付采样率。

**要真正闭合"原生采样率"这一条，仍需二选一**（本分支只做了口径更正，没有替换音源）：
- 取得 Salamander 的 **48 kHz / 24-bit 原始发行**（该录音确实是 48k/24bit 录的，
  tonejs 镜像只是 44.1k/16bit 再版的 mp3 派生物），把该压缩包 sha256 钉进台账后本规则字面成立；或
- 把本文件的强制规则改写为"交付 48 kHz + 来源为真实乐器实录"，并显式登记本次 44.1→48 kHz 重采样。

### 来源指纹门禁（已落地）

`tools/salamander_anchors.sha256.json` 钉住 16 个源 mp3 的 sha256 / 字节数 / 解码采样率，
`tools/prepare_salamander.py` 负责"下载或复核 → 真重采样 → 写 `provenance.json`"，
`tools/render_piano.py::_validate_sample_provenance` 在渲染前把 `--samples` 目录钉回这份台账：

| 判据 | 抓得住什么 | 阈值 |
|---|---|---|
| 时长守恒 `len(x)/SR ÷ 源时长 ≈ 1` | **只改文件头的假重采样**（44.1k 样本贴 48k 标签会漂 0.0812） | 1% |
| 锚点集合与 provenance 声明的 MIDI 音号一致 | 缺音 / 多音 / 偷换锚点 | 精确匹配 |
| 容器 SR = 48000 | 规格回退 | 精确匹配 |
| provenance 记录的台账 sha256 vs 当前台账 | 来源规格被事后改动 | WARN |
| 源 mp3 仍在缓存时逐字节复核 sha256 | 源文件被替换/截断 | 精确匹配 |

⚠️ **soundfile 不做重采样**：`sf.write(path, data, 48000)` 只改文件头，样本一动不动，
播放时快 1.0884 倍、音高抬高约 1.47 个半音。无 ffmpeg 环境必须用
`scipy.signal.resample_poly`（`prepare_salamander.py` 即如此），并靠上面的时长判据兜住。

默认**缺 `provenance.json` 即硬失败**（不做静默降级）；复跑历史产物可加
`--allow-unverified-samples`，但会在日志里留 WARN。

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

**结论**：上一轮"音色刺耳、像廉价 MIDI"反馈的根因——用了 GM SoundFont（32 kHz 升采样到 48 kHz）。Salamander 是真实 Disklavier 实录，从根源解决"合成 GM 音色"的问题。**但"原生 48 kHz"这一句是误记**：2026-12-21 对 tonejs 镜像 16 个 mp3 逐文件 `soundfile.info` 实测为 44100 Hz（见上方"口径更正"）。所以本条结论成立的部分是"来源换成真实乐器实录"，不成立的部分是"原生采样率达标"。上表《熹微》xiwei 的"✅ 达标"同样只到交付 48 kHz 这一层。

## How to Prepare Salamander Samples

```bash
# 16 anchors from tonejs mirror (CC BY 3.0)
mkdir -p /tmp/salamander_mp3 /tmp/salamander/wav
for note in A0 A1 A2 A3 A4 A5 A6 A7 C1 C2 C3 C4 C5 C6 C7 C8; do
  curl -sf -o "/tmp/salamander_mp3/${note}.mp3" \
    "https://tonejs.github.io/audio/salamander/${note}.mp3"
done

# Convert to 48 kHz stereo (容器/交付采样率，非原生), name by MIDI note number
# 注意：这一步是 44.1→48 kHz 重采样，只满足交付规格，不构成"原生 ≥48 kHz"的证据。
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
print('Done. 16 anchors at 48 kHz (resampled).')
"
```

**推荐路径（不依赖 ffmpeg，且自带指纹）**：

```bash
python3 tools/prepare_salamander.py --out-dir /tmp/salamander
# 校验已生成的一批：
python3 tools/prepare_salamander.py --out-dir /tmp/salamander --verify-only
```

⚠️ **不要手写 `sf.write(path, data, 48000)` 来"转 48 kHz"**：soundfile 不做重采样，
它只把 44100 的样本贴上 48000 的标签，结果快 1.0884 倍、音高偏高约 1.47 个半音，
而文件头检查完全看不出来。真要手写，必须像下面这样显式重采样：

```bash
python3 -c "
import soundfile as sf, numpy as np
from scipy.signal import resample_poly
semi = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
for mp3 in sorted(os.listdir('/tmp/salamander_mp3')):
    note = mp3[:-4]
    midi = 12*(int(note[1])-4) + 60 + semi[note[0]]
    data, sr = sf.read(f'/tmp/salamander_mp3/{mp3}', dtype='float64')   # sr = 44100
    g = np.gcd(int(sr), 48000)
    data = resample_poly(data, 48000//g, int(sr)//g, axis=0)            # 真的换样本
    sf.write(f'/tmp/salamander/wav/{midi}.wav', data, 48000, subtype='PCM_16')
"
```

```bash
# 校验（记录容器采样率 + 逐锚点 sha256 台账，供 --samples 门禁比对来源指纹）
python3 -c "
import soundfile as sf, os
d = '/tmp/salamander/wav'
files = sorted(os.listdir(d), key=lambda p: int(p.split('.')[0]))
srs = {sf.info(os.path.join(d, f)).samplerate for f in files}
assert srs == {48000}, f'FAIL container SR set={srs}'
print(f'OK: {len(files)} anchors, container SR=48000 Hz（源 mp3 为 44100 Hz 重采样而来）')
"
```
```

## Full Multilayer Library（2026-12-23 起，真实音源）

`prepare_salamander.py` 那条链用的是 **tonejs 镜像**：44.1 kHz/16-bit 再版 mp3 的派生物，
每音**只有一个力度层**，且我们只握有 16 个锚点。渲染器 `sample_for()` 取最近锚点变调，
锚点间隔最大 9 个半音 → 部分键被拉伸 4–5 个半音；力度只走
`gain=(vel/127)**1.4`，**只改音量不改频谱**，于是"强奏"等于把弱奏放大。

`tools/prepare_salamander_full.py` 改用 **Alexander Holm 的原始发布**：

| 项 | 值 |
|---|---|
| 内容 | 30 根音（minor thirds，A0–C8）× 16 力度层 = 480 sustain，另 88 逐键击键噪声、69 弦共振释放、4 踏板机械声 |
| 原生规格 | **48 kHz / 24-bit**，2× AKG C414 AB 制式，弦上方约 12 cm |
| 许可 | **CC-BY-3.0**，署名 "Salamander Grand Piano V3 by Alexander Holm" |
| 来源 | `https://archive.org/details/SalamanderGrandPianoV3` |
| 校验 | 归档 size 1,448,107,335 B / md5 `44c5be2c774aeb968cf9bc09952511dd` / sha1 `90dfa11f…c918aa`，运行时与在线元数据交叉核对 |

```bash
python3 tools/prepare_salamander_full.py \
    --archive SalamanderGrandPianoV3_48khz24bit.tar.bz2 --out-dir <dir>
```

渲染侧配套改动（`tools/render_piano.py`）：

- `index_layers()` 发现三种布局（`{midi}.wav` 单层 / `{音名}v{k}.wav` / `{根音}/{k}.wav`），
  **旧单层库行为逐位不变**，31 首交付仍可复现；
- `sample_for(midi, vel)` 按速度选层，并乘**层归一化系数**（参考层 RMS / 所选层 RMS），
  使幅度仍由 `vel^1.4` 决定、音色由层决定——不做这步会把动态算两遍；
- `_validate_full_library()` 把来源指纹从"16 个锚点"升级为**逐文件时长守恒**
  （641 个文件，用 `sf.info()` 读帧数，不整份载入）。

同一份谱面、同一条链，两版实测：`air_db` −55.87 → **−38.29**（+17.6 dB 高频），
`centroid_p95` 731 → 799 Hz，`lra_lu_after` 14.2 → **19.2 LU**，
`timbre_homogeneity_rate` 0.944 → 0.778。

**声称口径因此改变**：全量库这一批**可以**声称音源原生采集率 = 48 kHz/24-bit；
旧的 tonejs 镜像批次**不可以**，只能声称"交付容器 48 kHz + 来源指纹吻合"。
两批不可混用同一句话。

尚未接入：88 个击键噪声、69 个弦共振、4 个踏板声已入账但 `index_layers` 只取 sustain，
接入需改释放逻辑，留作下一步。

## License Boundary

| Item | License |
|---|---|
| Salamander Grand Piano (tonejs) | CC BY 3.0 — **允许商用** |
| Salamander Grand Piano V3（原始全量多力度库） | CC BY 3.0 — **允许商用**，须署名 Alexander Holm |
| MAESTRO V3 训练权重 | CC BY-NC-SA 4.0 — **非商用**，派生物同 |
| ScoreIR 代码本仓 | MIT — 允许商用 |
| 用 MAESTRO 权重推导出的**表现层参数输出**（不是权重本身） | 不携带 NC 限制（表现层参数 = 纯数字 JSON） |

**关键区分**：本项目里"权重"是 pickle 格式 numpy 数组；"表现层参数"是 JSON。前者继承 MAESTRO 许可，后者可以自由商用分发。

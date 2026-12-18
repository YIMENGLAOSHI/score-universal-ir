# 《苔痕》音频说明（采样钢琴版）

结论先说：**主交付改为 Salamander Grand Piano 采样渲染**（真实钢琴录音，CC-BY 3.0），
48 kHz / 24-bit，母带 −18 LUFS。加法合成版保留为 A/B 对照，不再作为主版本。

## 1. 音源与许可

| 项 | 值 |
|---|---|
| 音源 | Salamander Grand Piano（Alexander Holm 录制，**CC-BY 3.0**） |
| 取样形态 | tonejs 镜像的逐音 mp3，A0…C8 共 **16 个锚点**，锚点间按半音变速重采样（最大 ±1.5 半音） |
| 许可 | CC-BY 3.0：允许渲染、改编与分发，需署名（本文件与 `report.json` 即署名） |
| 备选 | MuseScore 4 自带 `MS Basic.sf3`（MuseScore_General 派生，MIT）；只作 A/B 参考 |
| 未使用 | 任何 SoundFont + fluidsynth 链（原因见第 4 节） |

## 2. 渲染链

```text
corpus/scores/piano/taihen.txt
   │  ped=down/change/up → tick（56 个 CC64 事件）
   ▼
artifacts/…/taihen-pedal.mid      只改 MIDI，谱面不动
   │  tools/render_piano.py --backend sampler
   │    · 16 个采样，最近锚点 + 变速重采样（线性插值）
   │    · 力度 (vel/127)^1.4；note-off 后按 CC64 决定止音（0.12 s）或延音
   ▼
taihen-piano-48k24.wav            48 kHz / float32 / 立体声
   │  tools/master.py --lufs -18 --ceiling -1.0 --high-shelf 1.0 --mid-cut -0.5
   ▼
24-bit WAV 母版 → FLAC 24-bit → MP3 320 kbps
```

## 3. 音频参数（实测）

| 项 | 值 |
|---|---|
| 采样率 / 位深 | 48 000 Hz / 24-bit PCM（WAV、FLAC），MP3 320 kbps CBR |
| 时长 | 243.999 s（乐谱 240.0 s + 尾音） |
| 综合响度 | **−18.14 LUFS**（目标 −18.0） |
| 真峰值 | **−1.64 dBTP**（门限 ≤ −1.0，未削波） |
| 动态 | LRA **14.9 LU**；RMS −20.60 dBFS |
| 立体声相关 | 0.141（采样本身较宽；非人为加宽） |
| 母带 | 有：高架 +1.0 dB @6 kHz、中频 −0.5 dB @1.2 kHz、增益/限幅迭代 |
| 踏板 | CC64 共 56 个事件，1 个通道；延音使平均帧电平 +0.8 dB、p10 底噪 +1.7 dB |
| 门禁 | peak_ok / no_new_clipping / loudness_in_range / dynamic_preserved 全 PASS |

频谱（128–140 s 高潮段，功率占比）：250–1 k −4.5 dB、1–3 k −17.9 dB、3–6 k −34.0 dB、
6–12 k **−60.7 dB**，95% 能量滚降点 883 Hz。音色偏暖，是采样源（网页版 mp3）带宽有限所致。

## 4. 为什么不是 SoundFont / fluidsynth（试过什么）

| 尝试 | 结果 |
|---|---|
| `pip install tinysoundfont` | 本机**没有 C 编译器**，扩展构建失败（还连带 pyaudio 构建失败） |
| `fluidsynth` / `timidity` | 系统未安装；`apt-get download` 无可用包列表；官方 release 无 Linux 二进制 |
| FluidR3_GM / GeneralUser GS | musical-artifacts 被 Cloudflare 拦截；archive.org 返回的是 HTML 页面，拿不到 sf2 |
| MuseScore 3 AppImage | 可下载，但 Qt5 依赖缺失（libxcb 等），启动即中止 |
| MuseScore 4 AppImage | **可用**，但自带 MS Basic 采样很暗（6–12 k −45.5 dB），且无 SF2 加载 CLI |
| Salamander 原始 WAV | 体积近 1 GB，且源站不可达；改用 tonejs 的 16 锚点 mp3（约 1 MB） |

因此：**没有用低质量合成器冒充钢琴**。主版本是真钢琴录音采样；合成版只作对照，并在
`report.json` 的 `audio.disclosure` 里明确标注。

## 5. A/B 对比（同一份 MIDI，同一母带目标）

| 指标 | Salamander 采样 | 加法合成 | MS Basic（参考） |
|---|---:|---:|---:|
| 综合响度 LUFS | −18.14 | −18.0 | −18.0 |
| 真峰值 dBTP | −1.64 | −3.93 | −1.80 |
| LRA LU | 14.9 | 7.9 | 18.3 |
| 频谱质心 Hz | 335 | 723 | 620 |
| 95% 滚降 Hz | 883 | 1 663 | 1 111 |
| 6–12 kHz 能量 | −60.7 dB | −28.6 dB | −45.5 dB |
| 立体声相关 | 0.141 | 0.965 | 0.505 |
| 4 s 尾音 | −53.5 dBFS | −39.1 dBFS | −52.9 dBFS |

读法：
- **音色**：采样版有真实琴弦/击弦的瞬态与不谐和，但高频被网页 mp3 截掉，听感偏闷；
  合成版反而“亮”，但那是谐波堆出来的假亮，颗粒感统一。
- **动态**：采样版 LRA 14.9 LU，弱段能真弱下去；合成版 7.9 LU，靠力度阶梯硬做。
- **踏板**：CC64 已注入并生效（+0.8 dB 平均电平），但采样器没有做共鸣建模，
  踏板深度不如真钢琴明显。
- **噪声**：采样版底噪 −34.3 dBFS（10 百分位），合成版 −24.3 dBFS（更“干净”但更死）。

## 6. 限制

- 16 个锚点变速重采样，极端音区（A0、C8 附近）会有轻微共振峰偏移。
- 网页 mp3 采样带宽有限（6–12 k −60 dB），不是录音室级钢琴库。
- 踏板只做“延音/止音”二态，没有半踏板、没有共鸣弦。
- 未做混响；立体声宽度来自采样本身。
- MIDI 仍是原版（无 CC64）；带踏板的 `taihen-pedal.mid` 只作为渲染输入单独交付。

# 《苔痕》音频说明（采样钢琴 + 演奏层，v2）

结论先说：主交付是 **Salamander Grand Piano 采样渲染**（真实钢琴录音，CC-BY 3.0），
48 kHz / 24-bit，母带 **−18.02 LUFS / −1.07 dBTP**。与 v1 的区别不在音源，而在
**演奏层**：谱面之外多了一份带 tempo map、分声部力度和 CC64 的 MIDI，
音频是从那份 MIDI 渲染的，不是按 ♩=62 机械等分。

## 1. 音源与许可

| 项 | 值 |
|---|---|
| 音源 | Salamander Grand Piano（Alexander Holm 录制，**CC-BY 3.0**） |
| 取样形态 | tonejs 镜像的逐音 mp3，A0…C8 共 **16 个锚点**，锚点间按半音变速重采样（最大 ±1.5 半音） |
| 许可 | CC-BY 3.0：允许渲染、改编与分发，需署名（本文件与 `report.json` 即署名） |
| 备选 | MuseScore 4 自带 `MS Basic.sf3`（MuseScore_General 派生，MIT）；只作 A/B 参考，音色更暗 |
| 未使用 | 任何 SoundFont + fluidsynth 链（原因见第 6 节） |

## 2. 渲染链

```text
corpus/scores/piano/taihen.txt（80 小节，ped= 记号）
   │
   ├─ scoreir.midi ──────────────► examples/rendered_scores/taihen/taihen.mid（谱面直出）
   │                                   │
   │  tools/taihen_perform.py          │  tempo map 45 控制点 / 320 个 set_tempo
   │    · 分声部 velocity（旋律/内声部/左手）
   │    · 小节重音 + 乐句弧 + ±4% 抖动
   │    · CC64（80 事件，抬起 +25 ms）
   │    · 微时差（左手提前 10–25 ms、旋律 +4 ms、和弦 11 ms 滚奏）
   ▼                                   ▼
examples/rendered_scores/taihen/taihen-perform.mid
   │  tools/render_piano.py --backend sampler --pedal-from-midi
   │    · 16 个采样，最近锚点 + 变速重采样（线性插值）
   │    · 力度 (vel/127)^1.4；note-off 后按 CC64 决定止音（0.12 s）或延音（0.30 s 释放）
   ▼
taihen-piano-48k24.wav            48 kHz / float32 / 立体声
   │  tools/master.py --lufs -18 --ceiling -1.0 --high-shelf 1.0 --mid-cut -0.5
   │    → 实测 −19.15 LUFS / −1.64 dBTP（软限制器为真峰值归一，会整体回退响度）
   │  ffmpeg: volume=+1.2 dB → alimiter(limit=0.880, attack 5 ms, release 40 ms)
   ▼
−18.02 LUFS / −1.07 dBTP → 24-bit WAV → FLAC 24-bit → MP3 320 kbps
```

两段式母带是**如实写出来的**：仓库的 `master.py` 用"整体增益 + 真峰值归一"守 TP，
遇到这首动态很大的曲子会把响度退回到 −19.1；为了满足 −18 LUFS 又守 TP ≤ −1，
后面加了 ffmpeg 的 look-ahead 限幅（只削掉约 0.5 dB 的峰）。两步都可复现，不是一次成型。

## 3. 演奏层（v2 新增）

| 项 | 值 |
|---|---|
| tempo map | **45 个控制点**，写入 **320 个 `set_tempo` 事件**（逐拍） |
| 速度范围 | ♩=62（A）→ 66（A′）→ 60（B）→ 62–72（发展段加速）→ 65（高潮放宽）→ 60（A″）→ 53→47.5（尾声） |
| ritardando | 8、16、30、46、64、74、80 小节句尾收速（如 16 小节 59→55、64 小节 61→52、80 小节落到 47.5） |
| rubato | 全曲再叠 **±2.5%**、4 小节周期的正弦呼吸（评审要求 ±2–4%） |
| velocity | 旋律 ×1.22（+1.7 dB）、内声部 ×0.95、**左手 ×0.79（−2.1 dB）**；左手跟随右手当小节力度 |
| 实测力度 | 右手 411 音：均值 71.1 / 25–126 / σ 19.4；左手 431 音：均值 48.6 / 15–90 / σ 13.8 |
| CC64 | **80 个事件**（每两小节换一次，抬起比记谱晚 25 ms） |
| 微时差 | 左手 −19…−5 ms、旋律 +10 ms（相对提前 15–29 ms）、和弦自下而上 11 ms 滚奏 |
| 确定性 | 全部抖动由小节/拍的正弦与音高哈希算出，跑两次逐字节一致 |

## 4. 音频参数（实测）

| 项 | 值 |
|---|---|
| 采样率 / 位深 | 48 000 Hz / 24-bit PCM（WAV、FLAC），MP3 320 kbps CBR |
| 时长 | **319.44 s**（谱面 315.4 s + 4 s 尾音） |
| 综合响度 | **−18.02 LUFS**（目标 −18.0） |
| 真峰值 | **−1.07 dBTP**（门限 ≤ −1.0，未削波） |
| 动态 | LRA 近似 **11.9 LU**（v1 为 4.9）；分段响度 −23.8 → −15.3 → −25.9 LUFS |
| 谱心 / 滚降 95% | 416 Hz / 885 Hz（v1：280 Hz / 744 Hz） |
| 6–12 kHz 能量 | **−54.2 dB**（v1：−61.4 dB；采样源是 128 kbps mp3，高频有限） |
| 立体声相关 | −0.02（宽音区八度织体使两声道更不相关，非人为加宽） |
| 母带 | 高架 +1.0 dB @6 kHz、中频 −0.5 dB @1.2 kHz、增益/限幅迭代 + 发行级限幅 |
| 门禁 | peak_ok / no_new_clipping / loudness_in_range / dynamic_preserved 全 PASS |

分段响度（母带后）：A −23.8 / A′ −19.8 / B −16.7 / Dev −15.3 / A″ −18.6 / Coda −25.9 LUFS。
climax 落在 3:23–3:30（第 54–55 小节，全曲 67.5%）。

## 5. A/B（与 v1 同一音源、同一母带链）

| 指标 | v1（56 小节） | v2（80 小节） |
|---|---|---|
| 时长 | 4:04 | 5:19 |
| 响度 / TP | −18.14 LUFS / −1.65 dBTP | −18.02 LUFS / −1.07 dBTP |
| LRA（近似） | 4.9 LU | 11.9 LU |
| 谱心 | 280 Hz | 416 Hz |
| 6–12 kHz | −61.4 dB | −54.2 dB |
| 发声音高 | 484 | 842 |
| CC64 | 56 | 80 |

v2 更亮不是加了 EQ，而是织体更宽（八度旋律、内声部）与力度层次更多；
高频仍受 mp3 采样源限制。

## 6. 为什么不是 SoundFont / fluidsynth（试过什么）

| 尝试 | 结果 |
|---|---|
| `pip install tinysoundfont` | 本机**没有 C 编译器**，扩展构建失败（还连带 pyaudio 构建失败） |
| `fluidsynth` / `timidity` | 系统未安装；`apt-get download` 无可用包列表；官方 release 无 Linux 二进制 |
| FluidR3_GM / GeneralUser GS | musical-artifacts 被 Cloudflare 拦截；archive.org 返回的是 HTML 页面，拿不到 sf2 |
| MuseScore 3 AppImage | 可下载，但 Qt5 依赖缺失（libxcb 等），启动即中止 |
| MuseScore 4 AppImage | **可用**，但自带 MS Basic 采样很暗（6–12 k −45.5 dB），且无 SF2 加载 CLI |
| Salamander 原始 WAV | 体积近 1 GB，且源站不可达；改用 tonejs 的 16 锚点 mp3（约 1 MB） |

## 7. 已知限制

1. **单力度层**：16 个锚点、每锚点一份录音，没有 p/mf/f 分层；层次靠 velocity 曲线 +
   力度分层 + EQ + 踏板做出来，**不是多力度采样**。
2. **mp3 源带宽有限**：6–12 kHz 只有 −54.2 dB，泛音不如无损采样库。
3. **锚点间变速重采样**：C♯6、D2 等音区会有轻微共振峰偏移。
4. **踏板只有二态**：CC64 0/127，没有半踏板。
5. **rubato 是设计出来的**：正弦 + 控制点，可复现但不具备真人演奏的不对称。
6. **母带两段式**：`master.py` + ffmpeg `alimiter`，不是单链一次成型。
7. **PDF/PNG 由 headless Chrome 从 SVG 转换**，不是 LilyPond/MuseScore 刻版。

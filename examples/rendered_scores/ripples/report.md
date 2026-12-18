# 《涟漪》 · 交付报告

- 调性：G 大调；拍号：3/4；速度：♩=100
- 曲式：A(16)-A'(16)-B(16)-A''(16)-Coda(13)
- 音频时长：2′23″（143.3 s）
- 织体：左手六连八分流动琶音 + 右手六音波纹；B 段转 E 小调

## 渲染链

1. `compositions/` 生成 `corpus/scores/piano/` 谱面（确定性，重跑逐字节一致）。
2. `scoreir.cli compile` → `corpus/ir/piano__*.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `scoreir.render_piano.render_grand_pages` → A4 SVG；cairosvg → PNG(300 dpi)/PDF；`pdfmerge` 合并并 `verify`。
4. `tools/perform.py` + `corpus/performance/*-tempo.json` → perform MIDI（tempo map / velocity / CC64 / 微时差）。
5. `tools/render_piano.py --backend sampler`（Salamander Grand Piano，16 锚点）→ 48 kHz WAV。
6. `ffmpeg` 编码 FLAC / 320k MP3 / 44.1k·16-bit 源 MP3 / 30 秒片段。

## 文件

| 文件 | 字节 |
|---|---|
| `report.md` | 1666 |
| `ripples-30s.mp3` | 721649 |
| `ripples-320k.mp3` | 5733164 |
| `ripples-44k1-16.mp3` | 5733398 |
| `ripples-perform.mid` | 11784 |
| `ripples.flac` | 19854417 |
| `ripples.mid` | 9164 |
| `ripples.pdf` | 527448 |
| `ripples_p1.pdf` | 212354 |
| `ripples_p1.png` | 361209 |
| `ripples_p1.svg` | 223887 |
| `ripples_p2.pdf` | 161463 |
| `ripples_p2.png` | 330347 |
| `ripples_p2.svg` | 202831 |
| `ripples_p3.pdf` | 152393 |
| `ripples_p3.png` | 266728 |
| `ripples_p3.svg` | 138157 |

## 备注

- 音频为离线采样渲染，非实录；踏板与截音沿用已修复的 `render_piano.py` / `perform.py`。
- 演奏层（rubato、分声部力度、微时差）不写进谱面，只存在于 perform MIDI。

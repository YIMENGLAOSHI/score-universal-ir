# 《流萤》 · 交付报告

- 调性：E 小调；拍号：4/4；速度：♩=116
- 曲式：A(16)-B(16)-A'(16)-B'(16)-Coda(8)
- 音频时长：2′35″（155.7 s）
- 织体：高音区点描，左手四分骨架；B 段 C 大调、B′ 段 A 小调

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
| `fireflies-30s.mp3` | 721649 |
| `fireflies-320k.mp3` | 6229484 |
| `fireflies-44k1-16.mp3` | 6229724 |
| `fireflies-perform.mid` | 11428 |
| `fireflies.flac` | 22120850 |
| `fireflies.mid` | 8938 |
| `fireflies.pdf` | 525628 |
| `fireflies_p1.pdf` | 203828 |
| `fireflies_p1.png` | 340073 |
| `fireflies_p1.svg` | 172141 |
| `fireflies_p2.pdf` | 163900 |
| `fireflies_p2.png` | 366095 |
| `fireflies_p2.svg` | 228264 |
| `fireflies_p3.pdf` | 156661 |
| `fireflies_p3.png` | 349611 |
| `fireflies_p3.svg` | 174535 |
| `report.md` | 1698 |

## 备注

- 音频为离线采样渲染，非实录；踏板与截音沿用已修复的 `render_piano.py` / `perform.py`。
- 演奏层（rubato、分声部力度、微时差）不写进谱面，只存在于 perform MIDI。

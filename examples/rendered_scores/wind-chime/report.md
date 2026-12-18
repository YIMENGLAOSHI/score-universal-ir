# 《风铃》 · 交付报告

- 调性：A 大调；拍号：6/8；速度：♩.=60
- 曲式：A(16)-B(16)-A'(24)-Coda(9)
- 音频时长：3′23″（203.8 s）
- 织体：6/8 六连音分解，A′ 段左手晚一小节卡农回声；B 段 F♯ 小调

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
| `report.md` | 1713 |
| `wind-chime-30s.mp3` | 721649 |
| `wind-chime-320k.mp3` | 8155244 |
| `wind-chime-44k1-16.mp3` | 8155471 |
| `wind-chime-perform.mid` | 7342 |
| `wind-chime.flac` | 26351485 |
| `wind-chime.mid` | 5623 |
| `wind-chime.pdf` | 493620 |
| `wind-chime_p1.pdf` | 198650 |
| `wind-chime_p1.png` | 284993 |
| `wind-chime_p1.svg` | 151780 |
| `wind-chime_p2.pdf` | 150918 |
| `wind-chime_p2.png` | 305818 |
| `wind-chime_p2.svg` | 192171 |
| `wind-chime_p3.pdf` | 143087 |
| `wind-chime_p3.png` | 244505 |
| `wind-chime_p3.svg` | 129867 |

## 备注

- 音频为离线采样渲染，非实录；踏板与截音沿用已修复的 `render_piano.py` / `perform.py`。
- 演奏层（rubato、分声部力度、微时差）不写进谱面，只存在于 perform MIDI。

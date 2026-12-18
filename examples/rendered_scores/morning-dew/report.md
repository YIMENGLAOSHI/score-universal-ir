# 《晨露》 · 交付报告

- 调性：B 大调；拍号：4/4；速度：♩=92
- 曲式：A(16)-B(16)-A'(16)-B'(16)-Coda(16)
- 音频时长：3′36″（216.2 s）
- 织体：二声部模仿：左手低两个八度晚一小节复述右手；B 段 G♯ 小调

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
| `morning-dew-30s.mp3` | 721649 |
| `morning-dew-320k.mp3` | 8650604 |
| `morning-dew-44k1-16.mp3` | 8650753 |
| `morning-dew-perform.mid` | 13612 |
| `morning-dew.flac` | 29842152 |
| `morning-dew.mid` | 10883 |
| `morning-dew.pdf` | 663830 |
| `morning-dew_p1.pdf` | 204403 |
| `morning-dew_p1.png` | 348394 |
| `morning-dew_p1.svg` | 147176 |
| `morning-dew_p2.pdf` | 156024 |
| `morning-dew_p2.png` | 337548 |
| `morning-dew_p2.svg` | 143631 |
| `morning-dew_p3.pdf` | 156254 |
| `morning-dew_p3.png` | 324940 |
| `morning-dew_p3.svg` | 144316 |
| `morning-dew_p4.pdf` | 145513 |
| `morning-dew_p4.png` | 251626 |
| `morning-dew_p4.svg` | 87595 |
| `report.md` | 1842 |

## 备注

- 音频为离线采样渲染，非实录；踏板与截音沿用已修复的 `render_piano.py` / `perform.py`。
- 演奏层（rubato、分声部力度、微时差）不写进谱面，只存在于 perform MIDI。

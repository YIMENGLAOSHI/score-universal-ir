# 《晴窗》 · 交付报告

- 调性：D 大调；拍号：2/4；速度：♩=126
- 曲式：A(24)-B(24)-A'(24)-C(16)-Coda(8)
- 音频时长：1′36″（96.7 s）
- 织体：2/4 短句，右手四音回环、左手根音—五度；C 段 G 大调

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
| `report.md` | 1758 |
| `sunlit-window-30s.mp3` | 721649 |
| `sunlit-window-320k.mp3` | 3870764 |
| `sunlit-window-44k1-16.mp3` | 3871390 |
| `sunlit-window-perform.mid` | 7792 |
| `sunlit-window.flac` | 13558608 |
| `sunlit-window.mid` | 6077 |
| `sunlit-window.pdf` | 497185 |
| `sunlit-window_p1.pdf` | 195265 |
| `sunlit-window_p1.png` | 285519 |
| `sunlit-window_p1.svg` | 110818 |
| `sunlit-window_p2.pdf` | 151249 |
| `sunlit-window_p2.png` | 291195 |
| `sunlit-window_p2.svg` | 134383 |
| `sunlit-window_p3.pdf` | 149425 |
| `sunlit-window_p3.png` | 285997 |
| `sunlit-window_p3.svg` | 118643 |

## 备注

- 音频为离线采样渲染，非实录；踏板与截音沿用已修复的 `render_piano.py` / `perform.py`。
- 演奏层（rubato、分声部力度、微时差）不写进谱面，只存在于 perform MIDI。

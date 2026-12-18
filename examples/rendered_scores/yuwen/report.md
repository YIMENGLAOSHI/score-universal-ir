# 《余温》 · 交付报告

- 调性：F 小调 → A♭ 大调（第 37 小节）→ D♭ 大调留白（第 53 小节）→ F 小调（第 65 小节）→ 同主音 F 大调（第 77 小节）
- 拍号：4/4；速度：♩≈66（乐句级 tempo map，见 `corpus/performance/yuwen-tempo.json`）
- 曲式：引子(8) – A1(16) – A2(12) – 转暖(16) – 留白(12) – 回归(12) – 尾声(12)，共 88 小节
- 音频时长：5′18″（318.3 s，48 kHz 采样渲染）
- 材料：M1「温」C–A♭–G–F（倚音式下行）；M2「升」A♭–B♭–C–D♭ 级进上行

## 这一首针对前作改了什么

| 问题 | 这首的做法 | 可核对的数 |
|---|---|---|
| 左手整首机械分解和弦 | 左手是低音 + 内声部，逐小节换音型：长音、晚进、后半拍才落低音、附点、中间留空、三音走句、整小节休止 | 88 小节里 10 种节奏型，占比最高的只有 23% |
| 一小节一换的方块结构 | 和声两小节一换，终止与转调处才一小节一换 | 相邻小节低音换音率 38% |
| 靠织体层层加密硬堆高潮 | 全曲声部数始终为 2，没有任何一段加密；情绪转折是**转调**：第 37 小节 F 小调转 A♭ 大调，同名音 F 留在低音上，色彩先变、力度后到 | 声部数 2 |
| 每个音都压在拍点上 | 旋律切分（3/8+1/8）、左手近三成小节从弱位起；演奏层叠 rubato 与微时差 | perform MIDI：88 个 CC64、逐拍 tempo |

情绪走向：F 小调（压抑）→ 第 37 小节转暖到 A♭ 大调（第一次真正的转折）→
第 53 小节 D♭ 大调留白，把织体抽空 → 第 65 小节回到 F 小调（不是简单重复 A1，
左手改成更低的音区）→ 第 77 小节同主音 F 大调收束，全曲唯一一次大三和弦。

## 渲染链

1. `compositions/yuwen.py` 生成 `corpus/scores/piano/yuwen.txt`（确定性，重跑逐字节一致）。
2. `scoreir.cli compile` → `corpus/ir/piano__yuwen.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `scoreir.render_piano.render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px)/分页 PDF；`pdfmerge` 合并并 `verify`（4 页，对象图自检 True）。
4. `tools/perform.py` + tempo map → perform MIDI。
5. `tools/render_piano.py --backend sampler`（Salamander Grand Piano，16 锚点）→ 48 kHz WAV；
   起音吸附与踏板区间沿用 `--pedal-from-midi` 路径。
6. `ffmpeg` 编码 FLAC / 320k MP3 / 44.1k·16-bit MP3 / 30 秒片段。

## 文件

| 文件 | 字节 |
|---|---|
| `yuwen-30s.mp3` | 721196 |
| `yuwen-320k.mp3` | 12736364 |
| `yuwen-44k1-16.mp3` | 12736304 |
| `yuwen-perform.mid` | 6894 |
| `yuwen.flac` | 11803064 |
| `yuwen.mid` | 3571 |
| `yuwen.pdf` | 3160375 |
| `yuwen_p1.pdf` | 196886 |
| `yuwen_p1.png` | 234324 |
| `yuwen_p1.svg` | 61596 |
| `yuwen_p2.pdf` | 988306 |
| `yuwen_p2.png` | 236514 |
| `yuwen_p2.svg` | 66414 |
| `yuwen_p3.pdf` | 987653 |
| `yuwen_p3.png` | 239645 |
| `yuwen_p3.svg` | 65872 |
| `yuwen_p4.pdf` | 984849 |
| `yuwen_p4.png` | 199292 |
| `yuwen_p4.svg` | 50600 |

30 秒片段取自 126.9 s（第 37 小节转暖处），是这首的转折点。

## 备注

- 音频是离线采样渲染，不是实录；峰值 0.72（无削波）、无中途掉零，结尾保留 1.2 s 衰减后裁齐。
- rubato、句尾渐慢、微时差只在 perform MIDI 与音频里，不写进谱面。
- 分页 PDF 第 2–4 页各约 0.98 MB，是 cairosvg 在含变音记号的页上整份内嵌
  Bravura 子集所致，不影响显示；合并件 3.1 MB。

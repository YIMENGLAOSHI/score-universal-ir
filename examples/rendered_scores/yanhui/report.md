# 《雁回》 · 交付报告

- 调性：D 大调（第 41–54 小节转 B 小调，第 55 小节回 D 大调）
- 拍号：4/4；速度：♩≈76（乐句级 tempo map，见 `corpus/performance/yanhui-tempo.json`）
- 曲式：引子(8) – A1(8) – A2(8) – B1(8) – B2(8) – 转折(14) – 回岸(10) – A3(8) – 尾声(12)，共 84 小节
- 音频时长：4′47″（286.9 s，48 kHz 采样渲染）
- 材料：M1「雁」F♯–A–B–A（上行三度再回落）；M2「回」D–E–F♯–A 逐级上行收句

## 这一首针对前作改了什么

前两批十首被否掉的四个毛病，逐条对着改：

| 问题 | 这首的做法 | 可核对的数 |
|---|---|---|
| 左手整首机械分解和弦 | 左手只有"低音 + 内声部"两条线，逐小节换音型：整小节长音、晚进、第二拍后半、附点、中间留空、后半拍落低音、三音走句 | 84 小节里出现 10 种不同节奏型，占比最高的只有 25% |
| 一小节一换的方块结构 | 和声按乐句（两小节）换，只在终止处才一小节一换 | 相邻小节低音换音率 47%（不是 100%） |
| 靠织体层层加密硬堆高潮 | 全曲没有加声部、没有加音型密度；B 段只是音区上行，真正的顶点在第 55 小节"回岸"——B 小调解决回 D 大调 | 声部数始终 2 |
| 每个音都压在拍点上 | 旋律大量 3/8+1/8 切分，左手近三成小节不是从正拍进；演奏层再叠 rubato 与微时差 | perform MIDI：108 个 CC64、逐拍 tempo |

情绪转折写在第 41–54 小节：旋律掉进 B 小调、左手退到长音与休止，
第 55 小节 D 大调回来时才是高点。转折靠**调性与和声解决**，不靠堆音符。

## 渲染链

1. `compositions/yanhui.py` 生成 `corpus/scores/piano/yanhui.txt`（确定性，重跑逐字节一致）。
2. `scoreir.cli compile` → `corpus/ir/piano__yanhui.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `scoreir.render_piano.render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px)/分页 PDF；`pdfmerge` 合并并 `verify`（4 页，对象图自检 True）。
4. `tools/perform.py` + tempo map → perform MIDI（逐拍速度、分声部力度、CC64、微时差）。
5. `tools/render_piano.py --backend sampler`（Salamander Grand Piano，16 锚点）→ 48 kHz WAV；
   起音吸附与踏板区间沿用 `--pedal-from-midi` 路径。
6. `ffmpeg` 编码 FLAC / 320k MP3 / 44.1k·16-bit MP3 / 30 秒片段。

## 文件

| 文件 | 字节 |
|---|---|
| `yanhui-30s.mp3` | 721196 |
| `yanhui-320k.mp3` | 11478764 |
| `yanhui-44k1-16.mp3` | 11478247 |
| `yanhui-perform.mid` | 6469 |
| `yanhui.flac` | 10855712 |
| `yanhui.mid` | 3100 |
| `yanhui.pdf` | 644271 |
| `yanhui_p1.pdf` | 195711 |
| `yanhui_p1.png` | 218662 |
| `yanhui_p1.svg` | 53774 |
| `yanhui_p2.pdf` | 149392 |
| `yanhui_p2.png` | 223388 |
| `yanhui_p2.svg` | 59541 |
| `yanhui_p3.pdf` | 148984 |
| `yanhui_p3.png` | 231108 |
| `yanhui_p3.svg` | 62389 |
| `yanhui_p4.pdf` | 147495 |
| `yanhui_p4.png` | 202422 |
| `yanhui_p4.svg` | 52473 |

30 秒片段取自 179.8 s 起的"回岸"（第 55 小节起），不是随机截取。

## 备注

- 音频是离线采样渲染，不是实录；踏板与收尾检查过：峰值 0.72（无削波）、
  全曲无中途掉零，结尾保留 1.2 s 衰减后裁齐。
- rubato、分句呼吸、微时差不在谱面里，只存在于 perform MIDI 与音频；
  谱面本身只是"骨架 + 踏板 + 力度"。
- 排版字体本次修了一处仓库级缺陷：`engrave.py` 的谱号/变音记号改用 `.smufl`
  类（Bravura 优先），数字仍走 `.mus`，否则 4/4 会被 Bravura 渲染成缺字方块。

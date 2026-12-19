# 《纸鸢》 · 交付报告

- 调性：Bb 大调；拍号：3/8；速度：♪=128（tempo map 见 `corpus/performance/zhiyuan-tempo.json`）
- 曲式：引子(4)-A1(24)-A2(24)-B1(24)-B2(24)-A3(24)-尾声(12)，共 136 小节
- 音频时长：3′19″（198.8 s，48 kHz）
- 声部：两行谱是对等声部，没有"伴奏声部"

## 方向

一个卡农。右手起句，左手晚一小节在下八度模仿；中段（B1）角色互换 —— 左手在低音区起句、
右手在上方接句；B2 回到卡农但延迟放宽到两小节；A3 再收回到一小节；尾声两句收拢到同度。

## 和声与节奏设计

- **和声**：两小节一换（一个卡农句 = 两小节），根音级数走 I–V–vi–IV 一类的功能进行，
  中段换成 vi–IV–ii–V 的关系小调色彩，尾声 IV–V–I 收束。
- **节奏**：每小节三个八分音符；句型里第一拍常留休止做弱起，句尾用四分音符或休止换气。
  卡农延迟一小节，所以两条线始终落在同一个和声里。
- **音高**：旋律按"相对和弦根音的音阶级数"写，模进时拼写留在 Bb 大调内；
  卡农出来的第二声部逐音检查与上声部的音程，强音之间要求协和、任何位置不许出现
  小二度/三全音/大七度，不合格处就近改到协和音级（`compositions/_duo.py::consonance_fix`）。
- **音域**：右手 62–82（D4–Bb5），左手 43–72（G2–C5）。

## 渲染链

1. `compositions/zhiyuan.py` → `corpus/scores/piano/zhiyuan.txt`（确定性，重跑逐字节一致）。
2. `scoreir.cli compile` → `corpus/ir/piano__zhiyuan.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px) 与分页 PDF；`pdfmerge` 合并并 `verify`（5 页，True）。
4. `tools/perform.py --time-signature 3/8` + tempo map → perform MIDI（684 音、272 个 CC64 事件、逐拍 set_tempo）。
5. `tools/render_piano.py --backend sampler`（Salamander Grand Piano，19 个锚点）→ 48 kHz WAV，走 `--pedal-from-midi`。
6. `ffmpeg` 编码 FLAC / 320k MP3 / 44.1k·16 MP3 / 30 秒片段（取自第 29 小节起的 A2，38.6 s 处）。

## 文件

| 文件 | 字节 |
|---|---|
| `zhiyuan.pdf` | 823059 |
| `zhiyuan_p1.svg` / `zhiyuan_p1.png` | 90669 / 287686 |
| `zhiyuan_p2.svg` / `zhiyuan_p2.png` | 92796 / 285014 |
| `zhiyuan_p3.svg` / `zhiyuan_p3.png` | 88868 / 278563 |
| `zhiyuan_p4.svg` / `zhiyuan_p4.png` | 96128 / 288257 |
| `zhiyuan_p5.svg` / `zhiyuan_p5.png` | 75583 / 232726 |
| `zhiyuan.flac` | 8329560 |
| `zhiyuan-320k.mp3` | 7952684 |
| `zhiyuan-44k1-16.mp3` | 7952761 |
| `zhiyuan-30s.mp3` | 721196 |
| `zhiyuan.mid` | 6339 |
| `zhiyuan-perform.mid` | 8829 |

## 校验

- 语义审计：serious=0、warn=0；结构审计 hard=0、warn=0
- 对位检查：强音之间不协和或出现刺耳音程的处数 = 0
- 音频：峰值 0.72（无削波）、5 ms 窗口内无突降到零、结尾留 1.2 s 衰减后裁齐
- 缺字探针（按 cairo 只认首个字体家族的口径）：5 页、1480 个字形，0 缺字

## 备注

rubato、句尾渐慢与触键微差只在 perform MIDI 与音频里，谱面只写骨架、踏板与力度。

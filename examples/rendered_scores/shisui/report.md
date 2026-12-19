# 《拾穗》 · 交付报告

- 调性：F 大调；拍号：2/2；速度：♩=77（tempo map 见 `corpus/performance/shisui-tempo.json`）
- 曲式：引子(4)-A1(16)-A2(16)-B(16)-尾声(12)，共 64 小节
- 音频时长：3′25″（205.2 s，48 kHz）
- 声部：两条都能唱的线，角色可互换

## 方向

可逆对位。A1 右手奏主题 X、左手奏对句 Y；A2 把 X 交给左手、Y 提到右手 —— 同一对旋律上下互换
仍然成立；B 段换一组句型再走一遍；尾声用 X 的碎片收拢。

## 和声与节奏设计

- **和声**：两小节一换；A1 走 I–V–vi–IV–I–V–IV–I，A2 走 I–ii–V–I–vi–IV–V–I，
  B 段换成 vi–IV–ii–V 的小调色彩，尾声 IV–V–I。
- **节奏**：2/2 以二分音符为脉动；X 的句型是「四分 + 八分 + 附点四分 + 四分」，
  Y 的节奏与 X 互补（X 长音处 Y 走动）；句尾留休止换气，句首常从弱起进入。
- **音高**：按音阶级数写，拼写留在 F 大调内；A2 换手后由 `consonance_fix` 检查上声部
  （强音之间协和、任何位置不许小二度/三全音/大七度），不达标处就近改音级。
- **音域**：右手 60–86（C4–D6），左手 41–72（F2–C5）。

## 渲染链

1. `compositions/shisui.py` → `corpus/scores/piano/shisui.txt`（确定性）。
2. `scoreir.cli compile` → `corpus/ir/piano__shisui.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px) 与分页 PDF；`pdfmerge` 合并并 `verify`（3 页，True）。
4. `tools/perform.py --time-signature 2/2` + tempo map → perform MIDI（455 音、128 个 CC64 事件、逐拍 set_tempo）。
5. `tools/render_piano.py --backend sampler`（Salamander Grand Piano，19 个锚点）→ 48 kHz WAV，走 `--pedal-from-midi`。
6. `ffmpeg` 编码 FLAC / 320k MP3 / 44.1k·16 MP3 / 30 秒片段（取自第 21 小节起的换手段，61.2 s 处）。

## 文件

| 文件 | 字节 |
|---|---|
| `shisui.pdf` | 2194172 |
| `shisui_p1.svg` / `shisui_p1.png` | 99616 / 274007 |
| `shisui_p2.svg` / `shisui_p2.png` | 91281 / 252548 |
| `shisui_p3.svg` / `shisui_p3.png` | 82198 / 238195 |
| `shisui.flac` | 8255267 |
| `shisui-320k.mp3` | 8209964 |
| `shisui-44k1-16.mp3` | 8209806 |
| `shisui-30s.mp3` | 721196 |
| `shisui.mid` | 4283 |
| `shisui-perform.mid` | 6701 |

## 校验

- 语义审计：serious=0、warn=0；结构审计 hard=0、warn=0
- 对位检查：强音之间不协和或出现刺耳音程的处数 = 0
- 音频：峰值 0.72（无削波）、5 ms 窗口内无突降到零、结尾留 1.2 s 衰减后裁齐
- 缺字探针：3 页、797 个字形，0 缺字

## 备注

合并 PDF 2.19 MB，是 cairosvg 在含变音记号的页上整份内嵌 Bravura 子集所致，不影响显示。

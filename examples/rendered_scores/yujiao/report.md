# 《雨后街角》 · 交付报告

- 调性：Eb 大调；拍号：5/4（3+2）；速度：♩=96（tempo map 见 `corpus/performance/yujiao-tempo.json`）
- 曲式：引子(4)-A(16)-B(16)-A2(16)-尾声(12)，共 64 小节
- 音频时长：3′27″（206.6 s，48 kHz）
- 声部：两行谱一问一答，没有"伴奏声部"

## 方向

切分对答。右手主题在弱位起音、用附点四分音符跨拍；左手专挑右手长音的空隙接句。
中段（B）左手在低音区奏主题、右手在上方对答；再现段（A2）回到卡农（左手晚一小节在下八度模仿）；
尾声用主题碎片收拢。

## 和声与节奏设计

- **和声**：两小节一换；A 段 I–IV–V–I 与 vi–IV–V–I 交替，B 段走 vi–IV–ii–V 的小调色彩，尾声 IV–V–I。
- **节奏**：5/4 按 3+2 分组；主题句型是「休止弱起 → 附点四分跨拍 → 八分 → 四分 → 附点四分」，
  左手接句句型在右手长音处留休止、在右手空隙处走八分音符，两条线的起音位置互补。
- **音高**：旋律按音阶级数写，拼写留在 Eb 大调内；切分音落在弱位，但强音之间仍要求协和、
  任何位置不许出现小二度/三全音/大七度（`consonance_fix` 就近改音级）。
- **音域**：右手 60–86（C4–D6），左手 43–74（G2–D5）。

## 渲染链

1. `compositions/yujiao.py` → `corpus/scores/piano/yujiao.txt`（确定性）。
2. `scoreir.cli compile` → `corpus/ir/piano__yujiao.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px) 与分页 PDF；`pdfmerge` 合并并 `verify`（4 页，True）。
4. `tools/perform.py --time-signature 5/4` + tempo map → perform MIDI（519 音、128 个 CC64 事件、逐拍 set_tempo）。
5. `tools/render_piano.py --backend sampler`（Salamander Grand Piano，19 个锚点）→ 48 kHz WAV，走 `--pedal-from-midi`。
6. `ffmpeg` 编码 FLAC / 320k MP3 / 44.1k·16 MP3 / 30 秒片段（取自第 21 小节起的 B 段，61.3 s 处）。

## 文件

| 文件 | 字节 |
|---|---|
| `yujiao.pdf` | 663719 |
| `yujiao_p1.svg` / `yujiao_p1.png` | 79079 / 261049 |
| `yujiao_p2.svg` / `yujiao_p2.png` | 80455 / 261568 |
| `yujiao_p3.svg` / `yujiao_p3.png` | 92018 / 258957 |
| `yujiao_p4.svg` / `yujiao_p4.png` | 98568 / 262609 |
| `yujiao.flac` | 8406104 |
| `yujiao-320k.mp3` | 8267564 |
| `yujiao-44k1-16.mp3` | 8268320 |
| `yujiao-30s.mp3` | 721196 |
| `yujiao.mid` | 4926 |
| `yujiao-perform.mid` | 7865 |

## 校验

- 语义审计：serious=0、warn=0；结构审计 hard=0、warn=0
- 对位检查：强音之间不协和或出现刺耳音程的处数 = 0
- 音频：峰值 0.72（无削波）、5 ms 窗口内无突降到零、结尾留 1.2 s 衰减后裁齐
- 缺字探针：4 页、1013 个字形，0 缺字

## 备注

符杠按四分音符分组（渲染器的既有规则），5/4 里会出现 2+2+1 的连杠，与 3+2 的听感分组不完全一致，
读谱时以拍号与句型为准。

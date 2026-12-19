# 《暗涌》 · 交付报告

- 调性：D 小调；拍号：12/8（四个附点四分脉动）；速度：♩=96（tempo map 见 `corpus/performance/anyong-tempo.json`）
- 曲式：引子(4)-A1(12)-A2(12)-B(16)-A3(12)-尾声(4)，共 60 小节
- 音频时长：3′50″（229.8 s，48 kHz）
- 声部：两条对等的线，一正一反互为对句

## 方向

对等声部 + 卡农 + 可逆对位。A1 右手起句、左手晚一小节在下四度应答；A2 把两条线**上下互换**
（右手奏原来左手那条、左手奏原来右手那条），同一对旋律换位后仍然成立；B 段左手在低音区
领句、右手在上方跟句；A3 再见时卡农推后两小节、同度进入。没有伴奏音型。

## 和声与节奏设计

- **和声**：两小节一换。A1 走 i–v–VI–III–i–iv，A2 走 i–iv–VII–III–VI–v，
  B 段换成 VI–III–iv–i 的调式色彩，A3 回到 i–v–VI–iv。D 自然小调。
- **节奏**：12/8 以附点四分为脉动，句型在「三音一组」与「长音 + 八分跑动」之间交替；
  `hover` / `breath` 这类句型专门留出换气口，避免十二个八分音符一路到底。
- **音高**：可逆段先把两条线各写好，再整体换八度互换，换位后重新检查音程（`settle`）；
  最终残留 0 处。B 段以左手为领句，修音落在左手（保留右手的跟句轮廓）。
- **音域**：右手 57–84（A3–C6），左手 41–74（F2–D5）；B 段左手领句下探到 F2，A2 换位后左手接过原来右手那条线，会走到 D5。

## 演奏层（`corpus/performance/express-default.json`）

与《经纬》同一套默认参数（源自《长明》重做版）：旋律先行 20 ms、左手 +4 ms、
和弦滚奏 9 ms、力度弧 0.94–1.04、同音交替、分段踏板深度、换踏板提前 30 ms。

实测：526 音；IOI 平均绝对偏离 12.53 ms、σ 7.11、最大 25.0、p95 23.97；
力度 36–110（均值 69.7，10 个分层）；踏板 36 段，半踏板 27 段、全抬 6 次，
深度 {0,62,72,88}，平均每段 5.70 s（12/8 一小节 3.75 s，和声两小节一换，所以踏板段更长）。

## 渲染链

1. `compositions/anyong.py` → `corpus/scores/piano/anyong.txt`（确定性）。
2. `scoreir.cli compile` → `corpus/ir/piano__anyong.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px) 与分页 PDF；`pdfmerge.merge` + `verify`（4 页，True）。
4. `tools/perform_express.py --time-signature 12/8`（默认配置）→ perform MIDI + stats。
5. `tools/render_piano.py --backend sampler --pedal-depth --detune-cents 3.0 --peak 0.72` → 48 kHz。
6. `ffmpeg` 编码 FLAC / 320k / 44.1k·16 / 30 秒片段（取自 A2 换手段，87.32 s 处）。

## 文件

| 文件 | 字节 |
|---|---|
| `anyong.pdf` | 673256 |
| `anyong_p1..p4.svg` / `.png` | 94354/80413/73302/77683 · 273657/236743/231342/236916 |
| `anyong.flac` | 9381207 |
| `anyong-320k.mp3` | 9193964 |
| `anyong-44k1-16.mp3` | 9194100 |
| `anyong-30s.mp3` | 721196 |
| `anyong.mid` | 4908 |
| `anyong-perform.mid` | 8020 |
| `performance-stats.json` / `audio-qc.json` | 5073 / 310 |

## 校验

- 语义审计：serious=0、warn=0；小节 60、事件 534。
- 对位检查：不协和或刺耳音程 0 处（含换位后的 A2）。
- 音频：LUFS −18.9、真峰值 −2.9 dBFS、削波样本 0、5 ms 窗口突降 0；2–8 kHz 占比 −21.6 dB，谱质心 466 Hz。
- 采样源 8 kHz 以上已衰减约 100 dB；高频一项以 2–8 kHz 占比与谱质心作代理指标。

# 《经纬》 · 交付报告

- 调性：G 小调；拍号：7/8（2+2+3）；速度：♩=96（tempo map 见 `corpus/performance/jingwei-tempo.json`）
- 曲式：引子(6)-A1(24)-A2(24)-B(20)-A3(24)-尾声(6)，共 104 小节
- 音频时长：3′51″（231.3 s，48 kHz）
- 声部：两条都能独立成句的线，没有哪只手是伴奏

## 方向

对等声部 + 卡农。右手投梭起句，左手晚一小节在下八度原样递回；B 段左手在低音区领句、
右手在上方应答；A3 把进入推后到两小节，让两句话错开叠住，最后收在同一个音上。
全曲没有分解和弦音型，也没有"右手旋律 + 左手固定音型"的分工。

## 和声与节奏设计

- **和声**：两小节一换（一个卡农句 = 两小节）。A1 走 i–v–VI–III–i–iv–v–i–VI–III–iv–i，
  B 段换成 VI–III–iv–i 的调式色彩，A3 回到 i–v–VI–iv。用 G 自然小调，不用和声小调导音，
  免得 F# 与卡农里的 F 撞成小二度。
- **节奏**：7/8 按 2+2+3 分组，句型在「三音一组的走动」与「附点四分 + 四分的长呼吸」之间交替；
  句尾常留八分或四分休止换气，句首多从弱起进入。
- **音高**：句型按音阶级数写，模进时拼写留在调内；卡农的第二声部逐音检查音程
  （强拍/长音必须协和，任何位置不许小二度、三全音、大七度），不达标处就近改音级，
  改完再查一遍（`settle`），最终残留 0 处。
- **音域**：右手 55–82（G3–Bb5），左手 50–67（D3–G4），B 段左手领句时下探到 41（F2）。
  相邻乐句按上一句的平均音高挑八度位置，避免一句在 Bb5、下一句掉到 C4。

## 演奏层（`corpus/performance/express-default.json`）

《长明》那一版重做的演奏参数已经外置成配置，本曲默认启用：

- 旋律先行 20 ms、左手 +4 ms；和弦按低→高滚奏 9 ms（上限 18 ms）；非旋律音至少偏离 3 ms。
- 力度＝谱面 dyn 插值 × 乐句弧（0.94–1.04）× 重音层次（1.06/1.02/0.97）× ±6.5% 确定性细差，
  同音重复高低交替；上限 112。
- 踏板按段落给深度：引子/尾声半踏板 72，一小节起音 ≥ 8 的密集段浅踩 62，其余 88；
  换踏板先浅抬到 12 再落到新深度，提前 30 ms。

实测：691 音；IOI 平均绝对偏离 12.26 ms、σ 6.67、最大 25.0、p95 23.82；
力度 35–112（均值 69.0，11 个 8 宽分层）；踏板 58 段，其中半踏板 26 段、全抬 6 次，深度 {0,62,72,88}，平均每段 3.73 s。

## 渲染链

1. `compositions/jingwei.py` → `corpus/scores/piano/jingwei.txt`（确定性）。
2. `scoreir.cli compile` → `corpus/ir/piano__jingwei.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px) 与分页 PDF；`pdfmerge.merge` + `verify`（5 页，True）。
4. `tools/perform_express.py --time-signature 7/8`（默认配置）→ perform MIDI + stats。
5. `tools/render_piano.py --backend sampler --pedal-depth --detune-cents 3.0 --peak 0.72`
   （Salamander Grand Piano，19 个锚点）→ 48 kHz。
6. `ffmpeg` 编码 FLAC / 320k / 44.1k·16 / 30 秒片段（取自第 42 小节起的 A2 段，87.88 s 处）。

## 文件

| 文件 | 字节 |
|---|---|
| `jingwei.pdf` | 820286 |
| `jingwei_p1..p5.svg` / `.png` | 80126/88950/85228/80035/62349 · 263643/266202/263313/258851/208686 |
| `jingwei.flac` | 9727377 |
| `jingwei-320k.mp3` | 9252524 |
| `jingwei-44k1-16.mp3` | 9252614 |
| `jingwei-30s.mp3` | 721196 |
| `jingwei.mid` | 6395 |
| `jingwei-perform.mid` | 9887 |
| `performance-stats.json` / `audio-qc.json` | 7897 / 314 |

## 校验

- 语义审计：serious=0、warn=0；小节 104。
- 对位检查：不协和或刺耳音程 0 处。
- 音频：LUFS −18.8、真峰值 −2.9 dBFS、削波样本 0、5 ms 窗口突降 0；2–8 kHz 频段占比 −20.6 dB，谱质心 539 Hz。
- 采样源本身的 8 kHz 以上已衰减约 100 dB（tonejs 的 mp3 镜像），所以"高频刺耳"不可能由本渲染链引入；
  这一条改用 2–8 kHz 占比与谱质心作为代理指标上报。

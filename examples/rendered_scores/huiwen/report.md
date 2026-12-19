# 《回文》 · 交付报告

- 调性：B 小调；拍号：5/8（2+3 与 3+2 交替）；速度：♩=80（tempo map 见 `corpus/performance/huiwen-tempo.json`）
- 曲式：引子(8)-A(24)-B(16)-C(24)-A2(24)-尾声(8)，共 104 小节
- 音频时长：3′22″（201.5 s，48 kHz）
- 声部：同一条线的两个方向

## 方向

镜像卡农。B 段右手把一条 8 小节的乐句正着说完，左手再把**同一条线倒过来说**：
小节顺序倒过来、小节内的音序也倒过来，一个音都不改（因此逆行是严格的、可核对的）。
C 段先让两只手各说一遍（正读 / 倒读），再把这条材料并成卡农。其余段落是晚一小节 /
两小节的卡农，A2 把进入推后到两小节。

## 和声与节奏设计

- **和声**：两小节一换，回文段刻意写成 i–VI–iv–i（倒过来还是同一条进行），
  这样左手倒读时不至于和右手撞在别的和弦上；卡农段走 i–v–VI–III 与 i–iv–VII–III。
- **节奏**：5/8 按 2+3 与 3+2 交替分组，句尾留八分或四分休止换气；`w6` / `w10`
  两句是专门留白给另一只手的。
- **音高**：倒读段是精确逆行（`retro()`，交付测试逐音比对）；卡农段逐音检查音程后
  就近改音级（`settle`），改动量按段记录：

| 段落 | 检修前问题处 | 实际改音 |
|---|---|---|
| A | 12 | 12 个（都改 1–4 个半音，多数 2 个） |
| C | 3 | 3 |
| A2 | 24 | 22 |
| 尾声 | 3 | 3 |

- **音域**：右手 62–79（D4–G5），左手 43–67（G2–G4）；倒读时随材料走低，最高不超过 G4，两条线大部分时间在同一条带里。

## 演奏层（`corpus/performance/express-default.json`）

与《经纬》《暗涌》同一套默认参数：旋律先行 20 ms、左手 +4 ms、和弦滚奏 9 ms、
乐句弧 0.94–1.04、同音交替、分段踏板深度、换踏板提前 30 ms。

实测：398 音；IOI 平均绝对偏离 12.70 ms、σ 7.18、最大 25.0、p95 23.99；
力度 38–112（均值 72.9，11 个分层）；踏板 57 段，半踏板 8 段、全抬 6 次，深度 {0,62,72,88}，平均每段 3.31 s。

## 渲染链

1. `compositions/huiwen.py` → `corpus/scores/piano/huiwen.txt`（确定性，逆行段由 `retro()` 生成）。
2. `scoreir.cli compile` → `corpus/ir/piano__huiwen.json`；`scoreir.cli midi` → 谱面 MIDI。
3. `render_grand_pages` → A4 SVG；cairosvg → PNG(2480 px) 与分页 PDF；`pdfmerge.merge` + `verify`（4 页，True）。
4. `tools/perform_express.py --time-signature 5/8`（默认配置）→ perform MIDI + stats。
5. `tools/render_piano.py --backend sampler --pedal-depth --detune-cents 3.0 --peak 0.72` → 48 kHz。
6. `ffmpeg` 编码 FLAC / 320k / 44.1k·16 / 30 秒片段（取自 C 段并成卡农处，76.59 s 处）。

## 文件

| 文件 | 字节 |
|---|---|
| `huiwen.pdf` | 657579 |
| `huiwen_p1..p4.svg` / `.png` | 79358/63263/62853/71710 · 256136/217645/199404/215084 |
| `huiwen.flac` | 8128927 |
| `huiwen-320k.mp3` | 8064044 |
| `huiwen-44k1-16.mp3` | 8064565 |
| `huiwen-30s.mp3` | 721196 |
| `huiwen.mid` | 3757 |
| `huiwen-perform.mid` | 6464 |
| `performance-stats.json` / `audio-qc.json` | 7775 / 310 |

## 校验

- 语义审计：serious=0、warn=0；小节 104。
- 对位检查：不协和或刺耳音程 0 处；B/C 段的逆行由测试逐音比对，确认未被改音。
- 音频：LUFS −20.0、真峰值 −2.9 dBFS、削波样本 0、5 ms 窗口突降 0；2–8 kHz 占比 −19.3 dB，谱质心 574 Hz。
- 采样源 8 kHz 以上已衰减约 100 dB；高频一项以 2–8 kHz 占比与谱质心作代理指标。

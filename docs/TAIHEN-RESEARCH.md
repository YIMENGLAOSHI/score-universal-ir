# 《苔痕》研究备忘（动笔之前）

对象：`score-universal-ir`（142 commits）、`bloom-scores`（61 commits）、`seam-audit`（4 commits），
三仓均完整克隆（非 shallow）。本文只记**可复用的事实**与**短板**，不重复 README 的自我描述。

## 1. 现有作品的体量与曲式（实测）

钢琴独奏（`corpus/scores/piano/`，16 首）：

| 作品 | 小节 | 曲式 | 速度 |
|---|---:|---|---|
| 琉璃夜 | 50 | Intro(4)-A(8)-A'(8)-B(12)-A''(8)-Coda(10) | ♩=66, 3/4 |
| 十二月的雨 v4 | 77 | Intro(8)-A(8)-A'(8)-B(9)-C(16)-A''(8)-A'''(8)-Coda | ♩≈60 |
| 夜航 | 92 | Intro(6)-A(12)-A'(8)-T(4)-B(12)-B'(10)-P(6)-P'(6)-A''(12)-Coda(16) | ♩=52 |
| 长庚 | 212 | Prelude(4)-Prelude'(10)-A(20)-A'(16)-T(8)-B(20)-B'(14)-E(14)-D1-D2-A''-B''-Coda×4 | Adagio |
| 踏板小品 / 巴洛克小品 / 交错 | 16 | A(4)-A'(4)-B(4)-Coda(4) | ♩=72–76 |

交响套件（`bloom-scores/suites/`，14 套）：490–1800 小节，MIDI 实测 **8.7–125.6 分钟**
（点 490 小节 ≈ 8.7 min；承 1800 小节 ≈ 50 min；山河四季 ≈ 126 min）。每套件 = 1 个 `.mid`
+ 总谱 `.pdf` + `report.json`（`电` 无 PDF），母带 FLAC 不入库、只在 Zenodo。

**结论**：4 分钟量级正是这套语料里“完整钢琴作品”的常规尺度（琉璃夜 50 小节 ≈ 2:44），
不是片段；再短到十几小节才是练习/示例。

## 2. 作曲语法（`compositions/glazed_night.py`、`night_voyage.py`、`evening_star.py`）

- **和声表即数据**：每个和弦给三样东西 —— `bass`（低音）、`block`（内声部柱式）、`arp`（分解音型）。
  织体函数 `_lh(chord, texture)` 只做排列组合，不在写曲时临时想音。
- **织体是有名字的**：`hush`（引子，低音撑满、和弦后两拍轻补）、`nocturne`（六连八分波浪）、
  `wide`（八度低音 + 柱式）、`chorale`（合唱式 block）、`waves`（模进上行）、
  `surge`（发展段推进）、`finale`（尾声一小节一次和声）。同一材料换织体就换性格。
- **动机纪律**：夜航全曲只用两个动机 —— M1「叹息」（长音 + 下行级进）、M2「呼唤」（上行纯四/五度）。
  每段以呼唤开口、以叹息收束；`motif_report()` 把原型/模进/倒影/碎片与覆盖率数出来，覆盖率是硬指标。
- **调性弧**：f → Ab（III 级共同音）→ Db（Ab 是 Db 的五音）→ c（F 为枢轴）→ f → F（皮卡第三度）。
  转调靠**共同音**，不硬切。
- **再现不是复制**：A'' 把旋律叠低八度、左手换八度低音，同一句话用更重的力气说第二遍。
- **表情层先过语义审计**：圆滑线只在句内、换气点上结束；发卡线必须落到一个力度记号上；
  引子的整小节休止上不画线。力度记号按 p→mp→mf→f 阶梯写，不连续重复同一记号。

## 3. 音频与母带链（实测）

- `docs/AUDIO-MASTERING-PIPELINE.md` + `tools/master.py` + `scoreir/mastering.py`：
  **measure → gain-stage → EQ(high-shelf + mid-cut) → soft-limit → export**，
  纯 numpy/scipy/soundfile；`pyloudnorm` 可用时按 BS.1770-4 算 LUFS，否则退回 RMS 近似。
- 目标：真峰值 ≤ −1 dBTP、响度 −13 ~ −18 LUFS（交响 −13，独奏可更保守）、LRA ≥ 6 LU、
  24-bit/48 kHz WAV 母版 + FLAC 发行版 + `metrics.json`。
- **发布物里没有音频**：bloom-scores 只有 MIDI/PDF/report；母带 FLAC 在 Zenodo。
- MIDI 链（`scoreir/midi.py`）零依赖，ppq=480，`dyn`→velocity（ppp..fff），每 voice 一轨；
  已知限制写在 `LIMITATIONS`：连音线重新起音、装饰音按写出时值、无踏板 CC、移调乐器不转调。

## 4. 工具链现状与缺口（本机实测）

| 需要 | 状态 | 影响 |
|---|---|---|
| fluidsynth / timidity / 任何 `.sf2` | **都没有** | 无法用 SoundFont 渲染；MuseScore 也未安装 |
| MuseScore 4 | 无 | 官方 float WAV 导出链不可用 |
| Inkscape / Pillow / rsvg | 无 | `render-pages` 只能出 SVG；PNG/PDF 需外部转换 |
| Chrome（headless）+ ffmpeg（含 flac/libmp3lame） | **有** | 可 SVG→PNG/PDF、WAV→FLAC/MP3 |
| numpy/scipy/soundfile/pyloudnorm | 可装（venv） | 母带链与自研合成可用 |

**替代方案（明确标注，不冒充钢琴）**：仓库自带 `tools/wei_synth.py`、`tools/shuangxu_synth.py`
就是**自研加法合成**（8 谐波 + 指数衰减），用于绕开 MS4 量化；本作品沿用同一路线写
`tools/taihen_synth.py`（8 谐波 + 轻微非谐性 + 频率相关衰减），输出 float WAV 再进母带。
没有采样、没有踏板共鸣、没有琴槌噪声 —— 听感是“电子钢琴/合成键盘”，不是真钢琴。

## 5. 现有做法的短板（不回避）

- **已发布套件并非零缺陷**：`report.json` 里 `电` 74 条、`衍` 49 条、`丝路行` 271 条
  defect codes —— 发布不等于判据全过。
- 音频链的制度化程度高于音频本身：指标齐全，但缺 soundfont/采样源，试听质量受限于合成器。
- MIDI 不表达踏板与装饰音的实际演奏，试听与谱面存在差距。
- PDF 链依赖 Inkscape（README 明说），本机只能换 Chrome/Skia，对象图能过 `pdfmerge.verify`，
  但不是同一条渲染路径。
- 没有自动“好不好听”的判据；`aesthetics` 只量张力/拥挤/惊异度，不能替代听觉判断。

## 6. 对《苔痕》的具体决定

1. **长度由材料决定**：主题 10 小节 + 过渡 4 + 变奏 10 + 中段 10 + 回归过渡 4 + 再现 8 + 尾声 10
   = **56 小节 / 4:00**（♩=56，4/4）。落在语料里“完整钢琴作品”的常规区间。
2. **曲式**：A(10) – T(4) – A′(10) – B(10) – T′(4) – A″(8) – Coda(10)；两段过渡用共同音
   （A↔F♯m 的 C♯、E 属持续）而不是硬切。
3. **材料**：保留三音细胞（E–F♯–E）与上四度回跳；B 段走 F♯ 小调，全曲唯一高点 B5 只出现一次
   （第 31 小节），A″ 不再回到它。
4. **织体**：A = 低音+柱式；A′ = 八分琶音；B = 二分和弦（chorale）；A″ = 加厚柱式；Coda = 逐层抽空。
5. **表情**：力度 p→mp→mf→f→mp→p→pp；两条发卡线都在端点写目标力度；踏板每两小节换、不跨段。
6. **交付**：谱面/IR/MIDI + 3 页 A4 总谱 PDF/PNG/SVG + 音频（WAV 24bit/48k 母带、FLAC、MP3 320k），
   音频明确标注“自研加法合成，非采样钢琴”，并给出 LUFS/TP/LRA 实测。

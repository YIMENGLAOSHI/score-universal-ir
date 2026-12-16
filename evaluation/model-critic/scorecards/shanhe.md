# 模型评分卡 · 山河四季 dist（`shanhe`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/shanhe.mid`
- 时长：音频 NOT_MEASURED s / MIDI 3688.116 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：3 / 5（raw 3.478；六维 MIDI 共同核 raw 3.478；百分制 69.5/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.28 | `motif_interval_repeat_4gram`=0.6773 → 4.902 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.3844 → 3.429 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.23 | `harmonic_changes_per_s`=0.8948 → 3.763 (w=0.35)<br>`tonal_clarity`=0.1797 → 2.797 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.0888 → 2.674 (w=0.25)<br>`harmonic_segment_cv`=0.5881 → 3.64 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 2 | 1.89 | `tempo_stability_cv`=0.3632 → 1.6 (w=0.35)<br>`event_density_per_s`=29.2 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.68 | `part_count`=55 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 22.159, "poly_p95": 43.0, "poly_max": 77} → 1.6 (w=0.3)<br>`register_span_semitones`=31.0 → 4.388 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.68 | `velocity_arc_p95_p5`=48.0 → 4.987 (w=0.25)<br>`tempo_rubato_range_bpm`=102.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.11 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=31.0 → 4.05 (w=0.15)<br>`velocity_arc_p95_p5`=48.0 → 4.987 (w=0.15)<br>`tempo_rubato_range_bpm`=102.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 3 | 3.48 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.275, "harmonic_direction": 3.231, "rhythmic_groove": 1.891, "orchestration_balance": 2.677, "dynamics_breath": 4.682, "emotion_communication": 4.11} → 3.478 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.173；套路化指数 0.457；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0119,
  "eight_bar_near_loop_ratio": 0.8802,
  "eight_bar_block_count": 168,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 55,
      "block_b_1based": 59,
      "cosine": 1.0
    },
    {
      "block_a_1based": 68,
      "block_b_1based": 72,
      "cosine": 1.0
    },
    {
      "block_a_1based": 54,
      "block_b_1based": 58,
      "cosine": 0.9975
    },
    {
      "block_a_1based": 61,
      "block_b_1based": 62,
      "cosine": 0.9975
    },
    {
      "block_a_1based": 142,
      "block_b_1based": 143,
      "cosine": 0.9974
    },
    {
      "block_a_1based": 66,
      "block_b_1based": 69,
      "cosine": 0.9964
    },
    {
      "block_a_1based": 53,
      "block_b_1based": 56,
      "cosine": 0.996
    },
    {
      "block_a_1based": 66,
      "block_b_1based": 68,
      "cosine": 0.9954
    }
  ],
  "bass_root_top_share": 0.2343,
  "bass_root_adjacent_repeat_rate": 0.1135,
  "rhythm_bar_pattern_repeat_rate": 0.8507,
  "rhythm_bar_4gram_repeat_rate": 0.4061,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.4701,
    "bigram_commonness": 0.3017,
    "trigram_coverage": 0.8631,
    "bar_chord_root_count": 1340,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>4",
        "own_count": 88,
        "other_corpus_count": 1016
      },
      {
        "bigram_pc": "11>2",
        "own_count": 77,
        "other_corpus_count": 459
      },
      {
        "bigram_pc": "4>6",
        "own_count": 59,
        "other_corpus_count": 489
      },
      {
        "bigram_pc": "9>2",
        "own_count": 53,
        "other_corpus_count": 530
      },
      {
        "bigram_pc": "2>2",
        "own_count": 47,
        "other_corpus_count": 396
      }
    ],
    "method": "leave-one-out：当前作品的小节根音二/三 gram 不计入对照语料计数"
  }
}
```

## 关键测量特征

| 组 | 数值 |
| --- | --- |
| 响度/动态 | LUFS None；帧动态范围 None dB；crest None dB；峰值 None dBFS；削波样本占比 None；响度范围代理 None LU；静音帧 None |
| 频谱 | 中心 None Hz；带宽 None Hz；rolloff95 None Hz；平坦度 None；低/中/高(250/4k) None/None/None%；>6kHz 空气带 None% |
| 声场 | 相关系数 None；M/S 宽度 None；L-R None dB；MIDI 声像跨轨标准差 None（CC10） |
| 节拍 | 音频估计 BPM None（全局 None）；周期清晰度 None；分窗 CV None；起音密度 None/s |
| MIDI 速度图 | 4 个速度事件；58.0–160.0 BPM，中位 94.0，CV 0.3632 |
| 音符/声部 | 107693 音符，密度 29.2/s；55 个有声部；复音均值/p95/max = 22.159/43.0/77 |
| 旋律 | 主奏轨 40（602 音）；级进占比 0.3844；音程 4-gram 重复 0.6773；节奏重复 1.0（时值熵 0.0）；分句留白 7 次/1967.25s |
| 和声 | 变化 3300 次，0.8948/s；平均段长 1.117s，段长 CV 0.5881；调性清晰度 0.1797（熵 2.9407 bit）；低音四五度进行 0.0888 |
| 力度/张力 | 小节力度弧 p95-p5 48.0；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [52.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 732 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 64–124（均 106.99） |
| 2 | fl1 | 6646 | Flute ([73]) | [1] | None | 71–83 | 52–124（均 100.83） |
| 3 | fl2 | 4679 | Flute ([73]) | [1] | None | 71–83 | 64–124（均 108.42） |
| 4 | fl3 | 340 | Flute ([73]) | [1] | None | 62–86 | 96–112（均 106.78） |
| 5 | fl4 | 340 | Flute ([73]) | [1] | None | 62–86 | 96–112（均 106.78） |
| 6 | ob1 | 6530 | Oboe ([68]) | [2] | None | 71–83 | 52–124（均 101.2） |
| 7 | ob2 | 4679 | Oboe ([68]) | [2] | None | 71–83 | 64–124（均 108.42） |
| 8 | ob3 | 340 | Oboe ([68]) | [2] | None | 62–83 | 96–112（均 106.78） |
| 9 | ob4 | 340 | Oboe ([68]) | [2] | None | 62–83 | 96–112（均 106.78） |
| 10 | eh | 340 | AcousticGrandPiano ([0]) | [0] | None | 57–78 | 96–112（均 106.78） |
| 11 | ebcl | 340 | AcousticGrandPiano ([0]) | [0] | None | 62–83 | 96–112（均 106.78） |
| 12 | cl1 | 6530 | Clarinet ([71]) | [3] | None | 71–83 | 52–124（均 101.2） |
| 13 | cl2 | 4679 | Clarinet ([71]) | [3] | None | 71–83 | 64–124（均 108.42） |
| 14 | cl3 | 340 | Clarinet ([71]) | [3] | None | 57–78 | 96–112（均 106.78） |
| 15 | cl4 | 340 | Clarinet ([71]) | [3] | None | 57–78 | 96–112（均 106.78） |
| 16 | bcl | 340 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 96–112（均 106.78） |
| 17 | fg1 | 840 | AcousticGrandPiano ([0]) | [0] | None | 42–66 | 52–124（均 101.8） |
| 18 | fg2 | 983 | AcousticGrandPiano ([0]) | [0] | None | 43–66 | 64–124（均 104.71） |
| 19 | fg3 | 340 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 96–112（均 106.78） |
| 20 | fg4 | 356 | AcousticGrandPiano ([0]) | [0] | None | 45–67 | 96–112（均 107.01） |
| 21 | cfg | 356 | AcousticGrandPiano ([0]) | [0] | None | 33–54 | 96–112（均 107.01） |
| 22 | hn1 | 6849 | FrenchHorn ([60]) | [4] | None | 64–77 | 64–124（均 97.3） |
| 23 | hn2 | 6849 | FrenchHorn ([60]) | [4] | None | 64–77 | 64–124（均 97.3） |
| 24 | hn3 | 6849 | FrenchHorn ([60]) | [4] | None | 64–77 | 64–124（均 97.3） |
| 25 | hn4 | 6849 | FrenchHorn ([60]) | [4] | None | 64–77 | 64–124（均 97.3） |
| 26 | tp1 | 2280 | Trumpet ([56]) | [5] | None | 71–81 | 80–112（均 84.84） |
| 27 | tp2 | 2280 | Trumpet ([56]) | [5] | None | 71–81 | 80–112（均 84.84） |
| 28 | tp3 | 2203 | Trumpet ([56]) | [5] | None | 69–81 | 80–112（均 83.89） |
| 29 | tp4 | 2203 | Trumpet ([56]) | [5] | None | 69–81 | 80–112（均 83.89） |
| 30 | tbn1 | 2256 | Trombone ([57]) | [6] | None | 47–62 | 80–112（均 84.81） |
| 31 | tbn2 | 2179 | Trombone ([57]) | [6] | None | 47–62 | 80–112（均 83.85） |
| 32 | tbn3 | 2179 | Trombone ([57]) | [6] | None | 47–62 | 80–112（均 83.85） |
| 33 | tba | 2153 | program_58 ([58]) | [7] | None | 26–55 | 64–124（均 95.93） |
| 34 | timp | 1563 | program_47 ([47]) | [8] | None | 38–59 | 52–124（均 91.85） |
| 35 | sd | 466 | AcousticGrandPiano ([0]) | [0] | None | 52–76 | 80–124（均 90.31） |
| 36 | bd | 466 | AcousticGrandPiano ([0]) | [0] | None | 52–76 | 80–124（均 90.31） |
| 37 | cym | 466 | AcousticGrandPiano ([0]) | [0] | None | 52–76 | 80–124（均 90.31） |
| 38 | tri | 938 | AcousticGrandPiano ([0]) | [0] | None | 52–76 | 64–124（均 91.24） |
| 39 | tam | 466 | AcousticGrandPiano ([0]) | [0] | None | 52–76 | 80–124（均 90.31） |
| 40 | glock | 602 | AcousticGrandPiano ([0]) | [0] | None | 93–107 | 52–124（均 105.0） |
| 41 | xylo | 598 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 52–124（均 105.65） |
| 42 | tb | 818 | Trombone ([57]) | [6] | None | 57–78 | 64–124（均 101.83） |
| 43 | vib | 822 | AcousticGrandPiano ([0]) | [0] | None | 58–83 | 52–124（均 101.53） |
| 44 | mar | 838 | AcousticGrandPiano ([0]) | [0] | None | 58–82 | 52–124（均 100.7） |
| 45 | hp | 843 | OrchestralHarp ([46]) | [10] | None | 50–74 | 52–124（均 100.42） |
| 46 | cel | 835 | AcousticGrandPiano ([0]) | [0] | None | 78–102 | 52–124（均 100.62） |
| 52 | sop | 770 | AcousticGrandPiano ([0]) | [0] | None | 71–83 | 80–124（均 103.06） |
| 53 | alt | 766 | AcousticGrandPiano ([0]) | [0] | None | 66–76 | 80–124（均 103.14） |
| 54 | ten | 770 | AcousticGrandPiano ([0]) | [0] | None | 57–69 | 80–124（均 103.06） |
| 55 | bs | 315 | AcousticGrandPiano ([0]) | [0] | None | 40–62 | 80–124（均 97.93） |
| 56 | vn1 | 6271 | Violin ([40]) | [11] | None | 71–83 | 64–124（均 102.92） |
| 57 | vn2 | 1777 | Violin ([40]) | [11] | None | 71–83 | 96–124（均 107.82） |
| 58 | va | 505 | Viola ([41]) | [12] | None | 57–79 | 64–124（均 94.71） |
| 59 | vc | 730 | Cello ([42]) | [13] | None | 47–72 | 64–124（均 98.2） |
| 60 | cb | 529 | Contrabass ([43]) | [14] | None | 30–60 | 64–124（均 101.75） |

## 来源校验

```json
{
  "midi_sha256_expected": "0fe98c2a7c75afe89810c1829d1d63937f64dad6349b1c220d3b97f3b437404c",
  "midi_sha256_actual": "0fe98c2a7c75afe89810c1829d1d63937f64dad6349b1c220d3b97f3b437404c",
  "midi_match": true
}
```

## 效度声明（每维）

- **旋律记忆性 `melody_memorability`**：low：重复动机是记忆性的必要非充分条件；音色、曝光、文化熟悉度均未建模，不能替代人耳哼唱测试。
- **和声方向感 `harmonic_direction`**：medium-low：能识别停滞/混乱等极端形态，但无法判断和弦色彩、转调说服力与终止的审美效果。
- **节奏律动 `rhythmic_groove`**：medium：周期稳定可测，但『摇摆/弹性/身体跟随』等人耳律动维度无法从自相关峰推出；本批素材无打击乐，证据更弱。
- **配器平衡 `orchestration_balance`**：medium：能发现声部拥挤、单声道堆叠、左右失衡；但主旋律是否被淹没、织体色彩是否恰当仍需人耳。
- **音色舒适度 `timbral_comfort`**：low-medium：本批为 GM 合成渲染且频带受限，规则能捕捉闷/刺耳/削波等技术问题，但无法评价真实乐器质感、混响品味与合成器音色设计。
- **动态与呼吸 `dynamics_breath`**：medium：能量化起伏与留白时长，但乐句呼吸是否自然、留白是否有表现力仍属人耳判断。
- **情绪传达 `emotion_communication`**：very-low：规则无法识别情绪类别、真实感染力或共鸣；悲伤的音乐也可能得高分，本维分数不得解读为『模型听出了感情』。
- **整体喜好 `overall_liking`**：low：合成指标继承当前可用独立维的全部效度缺陷，且不含任何独立喜好证据；MIDI-only 作品还缺少音色维。

---
本评分卡由 `python -m evaluation.model_critic run` 生成，数值可由来源 FLAC/MIDI 与规则版本复算；
它是模型代理评审记录，**不是人类听觉评分**。

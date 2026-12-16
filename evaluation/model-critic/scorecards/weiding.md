# 模型评分卡 · 未定域 v1（`weiding`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/weiding.mid`
- 时长：音频 NOT_MEASURED s / MIDI 400.0 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.896；六维 MIDI 共同核 raw 3.896；百分制 77.9/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.72 | `motif_interval_repeat_4gram`=0.8252 → 5.0 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.942, "duration_class_entropy_norm": 0.2483} → 4.458 (w=0.25)<br>`melody_stepwise_ratio`=0.5837 → 4.535 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.86 | `harmonic_changes_per_s`=0.5425 → 4.515 (w=0.35)<br>`tonal_clarity`=0.334 → 4.172 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.2231 → 3.39 (w=0.25)<br>`harmonic_segment_cv`=0.9255 → 2.623 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.61 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=22.1 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.77 | `part_count`=60 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 24.635, "poly_p95": 57.0, "poly_max": 59} → 1.6 (w=0.3)<br>`register_span_semitones`=50.0 → 4.733 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.20 | `velocity_arc_p95_p5`=62.36 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.21 | `dissonance_std`=0.0399 → 3.664 (w=0.1)<br>`pitch_range_span`=50.0 → 4.785 (w=0.15)<br>`velocity_arc_p95_p5`=62.36 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.90 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.725, "harmonic_direction": 3.864, "rhythmic_groove": 3.609, "orchestration_balance": 2.769, "dynamics_breath": 4.2, "emotion_communication": 4.208} → 3.896 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.119；套路化指数 0.470；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.1333,
  "eight_bar_near_loop_ratio": 0.7857,
  "eight_bar_block_count": 15,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 1,
      "block_b_1based": 2,
      "cosine": 1.0
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 14,
      "cosine": 1.0
    },
    {
      "block_a_1based": 3,
      "block_b_1based": 4,
      "cosine": 0.9949
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 15,
      "cosine": 0.9927
    },
    {
      "block_a_1based": 9,
      "block_b_1based": 10,
      "cosine": 0.989
    },
    {
      "block_a_1based": 1,
      "block_b_1based": 3,
      "cosine": 0.9881
    },
    {
      "block_a_1based": 5,
      "block_b_1based": 6,
      "cosine": 0.9867
    },
    {
      "block_a_1based": 7,
      "block_b_1based": 8,
      "cosine": 0.985
    }
  ],
  "bass_root_top_share": 0.3167,
  "bass_root_adjacent_repeat_rate": 0.4034,
  "rhythm_bar_pattern_repeat_rate": 0.6333,
  "rhythm_bar_4gram_repeat_rate": 0.3932,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.4936,
    "bigram_commonness": 0.2765,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 120,
    "top_shared_bigrams": [
      {
        "bigram_pc": "9>9",
        "own_count": 23,
        "other_corpus_count": 238
      },
      {
        "bigram_pc": "4>4",
        "own_count": 14,
        "other_corpus_count": 291
      },
      {
        "bigram_pc": "9>4",
        "own_count": 13,
        "other_corpus_count": 326
      },
      {
        "bigram_pc": "4>2",
        "own_count": 12,
        "other_corpus_count": 437
      },
      {
        "bigram_pc": "2>2",
        "own_count": 12,
        "other_corpus_count": 431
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
| MIDI 速度图 | 1 个速度事件；72.0–72.0 BPM，中位 72.0，CV 0.0 |
| 音符/声部 | 8840 音符，密度 22.1/s；60 个有声部；复音均值/p95/max = 24.635/57.0/59 |
| 旋律 | 主奏轨 40（210 音）；级进占比 0.5837；音程 4-gram 重复 0.8252；节奏重复 0.942（时值熵 0.2483）；分句留白 4 次/34.17s |
| 和声 | 变化 217 次，0.5425/s；平均段长 1.835s，段长 CV 0.9255；调性清晰度 0.334（熵 2.3875 bit）；低音四五度进行 0.2231 |
| 力度/张力 | 小节力度弧 p95-p5 62.36；刺耳音程比例均值/波动 0.0122/0.0399；p5–p95 音域 [45.0, 95.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 268 | AcousticGrandPiano ([0]) | [0] | None | 81–107 | 24–80（均 77.85） |
| 2 | fl1 | 165 | Flute ([73]) | [1] | None | 69–76 | 24–112（均 79.47） |
| 3 | fl2 | 131 | Flute ([73]) | [1] | None | 67–83 | 24–80（均 71.15） |
| 4 | fl3 | 131 | Flute ([73]) | [1] | None | 69–83 | 24–80（均 70.29） |
| 5 | fl4 | 266 | Flute ([73]) | [1] | None | 62–86 | 24–80（均 75.49） |
| 6 | ob1 | 163 | Oboe ([68]) | [2] | None | 69–76 | 24–112（均 79.26） |
| 7 | ob2 | 127 | Oboe ([68]) | [2] | None | 64–81 | 24–80（均 70.24） |
| 8 | ob3 | 123 | Oboe ([68]) | [2] | None | 64–81 | 24–80（均 70.7） |
| 9 | ob4 | 118 | Oboe ([68]) | [2] | None | 64–79 | 24–80（均 71.05） |
| 10 | eh | 238 | AcousticGrandPiano ([0]) | [0] | None | 55–79 | 24–80（均 77.38） |
| 11 | ebcl | 223 | AcousticGrandPiano ([0]) | [0] | None | 64–91 | 24–80（均 76.88） |
| 12 | cl1 | 156 | Clarinet ([71]) | [3] | None | 69–76 | 24–112（均 80.41） |
| 13 | cl2 | 384 | Clarinet ([71]) | [3] | None | 62–79 | 64–96（均 80.0） |
| 14 | cl3 | 389 | Clarinet ([71]) | [3] | None | 62–74 | 24–96（均 78.25） |
| 15 | cl4 | 117 | Clarinet ([71]) | [3] | None | 62–74 | 24–80（均 70.22） |
| 16 | bcl | 96 | AcousticGrandPiano ([0]) | [0] | None | 50–57 | 52–96（均 66.0） |
| 17 | fg1 | 96 | AcousticGrandPiano ([0]) | [0] | None | 47–57 | 52–96（均 66.0） |
| 18 | fg2 | 96 | AcousticGrandPiano ([0]) | [0] | None | 47–55 | 52–96（均 66.0） |
| 19 | fg3 | 352 | AcousticGrandPiano ([0]) | [0] | None | 50–67 | 64–96（均 81.45） |
| 20 | fg4 | 96 | AcousticGrandPiano ([0]) | [0] | None | 43–52 | 52–96（均 66.0） |
| 21 | cfg | 96 | AcousticGrandPiano ([0]) | [0] | None | 31–40 | 52–96（均 66.0） |
| 22 | hn1 | 96 | FrenchHorn ([60]) | [4] | None | 52–62 | 52–96（均 66.0） |
| 23 | hn2 | 96 | FrenchHorn ([60]) | [4] | None | 55–62 | 52–96（均 66.0） |
| 24 | hn3 | 96 | FrenchHorn ([60]) | [4] | None | 52–62 | 52–96（均 66.0） |
| 25 | hn4 | 96 | FrenchHorn ([60]) | [4] | None | 52–62 | 52–96（均 66.0） |
| 26 | tp1 | 396 | Trumpet ([56]) | [5] | None | 62–81 | 24–96（均 78.59） |
| 27 | tp2 | 110 | Trumpet ([56]) | [5] | None | 62–76 | 24–80（均 71.71） |
| 28 | tp3 | 106 | Trumpet ([56]) | [5] | None | 62–76 | 24–80（均 72.15） |
| 29 | tp4 | 102 | Trumpet ([56]) | [5] | None | 62–76 | 24–80（均 72.16） |
| 30 | tbn1 | 136 | Trombone ([57]) | [6] | None | 50–62 | 24–80（均 69.65） |
| 31 | tbn2 | 133 | Trombone ([57]) | [6] | None | 50–64 | 24–80（均 69.59） |
| 32 | tbn3 | 124 | Trombone ([57]) | [6] | None | 50–64 | 24–80（均 71.35） |
| 33 | tba | 96 | program_58 ([58]) | [7] | None | 31–40 | 52–96（均 66.0） |
| 34 | timp | 96 | program_47 ([47]) | [8] | None | 40–50 | 52–96（均 66.0） |
| 35 | sd | 70 | AcousticGrandPiano ([0]) | [0] | None | 60–60 | 24–96（均 74.06） |
| 36 | bd | 74 | AcousticGrandPiano ([0]) | [0] | None | 53–53 | 24–96（均 73.3） |
| 37 | cym | 5 | AcousticGrandPiano ([0]) | [0] | None | 69–69 | 24–96（均 64.0） |
| 38 | tri | 130 | AcousticGrandPiano ([0]) | [0] | None | 76–76 | 24–96（均 75.69） |
| 39 | tam | 3 | AcousticGrandPiano ([0]) | [0] | None | 62–62 | 64–96（均 85.33） |
| 40 | glock | 210 | AcousticGrandPiano ([0]) | [0] | None | 91–117 | 24–80（均 75.89） |
| 41 | xylo | 205 | AcousticGrandPiano ([0]) | [0] | None | 81–107 | 24–80（均 73.4） |
| 42 | tb | 4 | Trombone ([57]) | [6] | None | 69–69 | 64–96（均 80.0） |
| 43 | vib | 107 | AcousticGrandPiano ([0]) | [0] | None | 62–76 | 24–80（均 71.85） |
| 44 | mar | 113 | AcousticGrandPiano ([0]) | [0] | None | 62–76 | 24–80（均 70.73） |
| 45 | hp | 140 | OrchestralHarp ([46]) | [10] | None | 62–86 | 24–80（均 76.23） |
| 46 | cel | 179 | AcousticGrandPiano ([0]) | [0] | None | 81–105 | 24–80（均 75.04） |
| 47 | ep | 122 | AcousticGrandPiano ([0]) | [0] | None | 57–71 | 24–80（均 70.95） |
| 48 | eg | 381 | AcousticGrandPiano ([0]) | [0] | None | 74–88 | 24–96（均 79.06） |
| 49 | eb | 112 | AcousticGrandPiano ([0]) | [0] | None | 38–52 | 24–80（均 72.0） |
| 50 | ro | 118 | AcousticGrandPiano ([0]) | [0] | None | 57–74 | 24–80（均 70.92） |
| 51 | tqp | 168 | AcousticGrandPiano ([0]) | [0] | None | 81–107 | 24–80（均 74.0） |
| 52 | sop | 97 | AcousticGrandPiano ([0]) | [0] | None | 69–76 | 24–112（均 95.26） |
| 53 | alt | 99 | AcousticGrandPiano ([0]) | [0] | None | 69–76 | 24–112（均 92.2） |
| 54 | ten | 93 | AcousticGrandPiano ([0]) | [0] | None | 57–64 | 24–112（均 94.02） |
| 55 | bs | 90 | AcousticGrandPiano ([0]) | [0] | None | 45–52 | 24–112（均 93.69） |
| 56 | vn1 | 152 | Violin ([40]) | [11] | None | 69–88 | 24–112（均 80.84） |
| 57 | vn2 | 366 | Violin ([40]) | [11] | None | 71–86 | 24–96（均 78.3） |
| 58 | va | 96 | Viola ([41]) | [12] | None | 62–71 | 52–96（均 66.0） |
| 59 | vc | 96 | Cello ([42]) | [13] | None | 45–55 | 52–96（均 66.0） |
| 60 | cb | 96 | Contrabass ([43]) | [14] | None | 38–45 | 52–96（均 66.0） |

## 来源校验

```json
{
  "midi_sha256_expected": "e19eb576fe1cfe6bcaa85696253f417471865899f2f1ad47ece3a5eb0c48f5d9",
  "midi_sha256_actual": "e19eb576fe1cfe6bcaa85696253f417471865899f2f1ad47ece3a5eb0c48f5d9",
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

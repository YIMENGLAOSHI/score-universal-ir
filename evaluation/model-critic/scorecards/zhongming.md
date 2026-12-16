# 模型评分卡 · 编钟·华夏 dist（`zhongming`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/zhongming.mid`
- 时长：音频 NOT_MEASURED s / MIDI 2476.189 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.683；六维 MIDI 共同核 raw 3.683；百分制 73.7/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.57 | `motif_interval_repeat_4gram`=0.6184 → 4.855 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.9928, "duration_class_entropy_norm": 0.9199} → 4.989 (w=0.25)<br>`melody_stepwise_ratio`=0.4412 → 3.808 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.67 | `harmonic_changes_per_s`=0.7673 → 4.065 (w=0.35)<br>`tonal_clarity`=0.3422 → 4.238 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1011 → 2.739 (w=0.25)<br>`harmonic_segment_cv`=0.6822 → 3.353 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 2 | 2.10 | `tempo_stability_cv`=0.2174 → 1.926 (w=0.35)<br>`event_density_per_s`=15.04 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.76 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 25.74, "poly_p95": 42.0, "poly_max": 61} → 1.6 (w=0.3)<br>`register_span_semitones`=36.0 → 4.7 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.69 | `velocity_arc_p95_p5`=60.0 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=30.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.30 | `dissonance_std`=0.0232 → 3.275 (w=0.1)<br>`pitch_range_span`=36.0 → 4.3 (w=0.15)<br>`velocity_arc_p95_p5`=60.0 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=30.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.68 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.574, "harmonic_direction": 3.67, "rhythmic_groove": 2.098, "orchestration_balance": 2.76, "dynamics_breath": 4.689, "emotion_communication": 4.305} → 3.683 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.716；套路化指数 0.571；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0341,
  "eight_bar_near_loop_ratio": 0.931,
  "eight_bar_block_count": 88,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 48,
      "block_b_1based": 54,
      "cosine": 1.0
    },
    {
      "block_a_1based": 63,
      "block_b_1based": 69,
      "cosine": 1.0
    },
    {
      "block_a_1based": 73,
      "block_b_1based": 79,
      "cosine": 1.0
    },
    {
      "block_a_1based": 20,
      "block_b_1based": 21,
      "cosine": 0.9994
    },
    {
      "block_a_1based": 8,
      "block_b_1based": 28,
      "cosine": 0.9984
    },
    {
      "block_a_1based": 47,
      "block_b_1based": 60,
      "cosine": 0.9982
    },
    {
      "block_a_1based": 47,
      "block_b_1based": 72,
      "cosine": 0.9979
    },
    {
      "block_a_1based": 25,
      "block_b_1based": 27,
      "cosine": 0.997
    }
  ],
  "bass_root_top_share": 0.3086,
  "bass_root_adjacent_repeat_rate": 0.3734,
  "rhythm_bar_pattern_repeat_rate": 0.9571,
  "rhythm_bar_4gram_repeat_rate": 0.6844,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5956,
    "bigram_commonness": 0.4223,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 700,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>4",
        "own_count": 86,
        "other_corpus_count": 1018
      },
      {
        "bigram_pc": "4>6",
        "own_count": 76,
        "other_corpus_count": 472
      },
      {
        "bigram_pc": "11>2",
        "own_count": 60,
        "other_corpus_count": 476
      },
      {
        "bigram_pc": "6>9",
        "own_count": 57,
        "other_corpus_count": 314
      },
      {
        "bigram_pc": "9>11",
        "own_count": 47,
        "other_corpus_count": 379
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
| MIDI 速度图 | 2 个速度事件；54.0–84.0 BPM，中位 69.0，CV 0.2174 |
| 音符/声部 | 37243 音符，密度 15.04/s；51 个有声部；复音均值/p95/max = 25.74/42.0/61 |
| 旋律 | 主奏轨 40（418 音）；级进占比 0.4412；音程 4-gram 重复 0.6184；节奏重复 0.9928（时值熵 0.9199）；分句留白 2 次/440.63s |
| 和声 | 变化 1900 次，0.7673/s；平均段长 1.303s，段长 CV 0.6822；调性清晰度 0.3422（熵 2.3582 bit）；低音四五度进行 0.1011 |
| 力度/张力 | 小节力度弧 p95-p5 60.0；刺耳音程比例均值/波动 0.0037/0.0232；p5–p95 音域 [50.0, 86.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 640 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 52–124（均 81.53） |
| 2 | fl1 | 2829 | Flute ([73]) | [1] | None | 71–83 | 52–124（均 81.52） |
| 3 | fl2 | 2829 | Flute ([73]) | [1] | None | 71–83 | 52–124（均 81.52） |
| 4 | fl3 | 274 | Flute ([73]) | [1] | None | 64–86 | 80–124（均 85.96） |
| 5 | fl4 | 274 | Flute ([73]) | [1] | None | 64–86 | 80–124（均 85.96） |
| 6 | ob1 | 2829 | Oboe ([68]) | [2] | None | 71–83 | 52–124（均 81.52） |
| 7 | ob2 | 2829 | Oboe ([68]) | [2] | None | 71–83 | 52–124（均 81.52） |
| 8 | ob3 | 274 | Oboe ([68]) | [2] | None | 64–86 | 80–124（均 85.96） |
| 9 | ob4 | 274 | Oboe ([68]) | [2] | None | 64–86 | 80–124（均 85.96） |
| 10 | eh | 274 | AcousticGrandPiano ([0]) | [0] | None | 59–78 | 80–124（均 85.96） |
| 11 | ebcl | 274 | AcousticGrandPiano ([0]) | [0] | None | 64–83 | 80–124（均 85.96） |
| 12 | cl1 | 2829 | Clarinet ([71]) | [3] | None | 71–83 | 52–124（均 81.52） |
| 13 | cl2 | 2829 | Clarinet ([71]) | [3] | None | 71–83 | 52–124（均 81.52） |
| 14 | cl3 | 274 | Clarinet ([71]) | [3] | None | 59–83 | 80–124（均 85.96） |
| 15 | cl4 | 274 | Clarinet ([71]) | [3] | None | 59–83 | 80–124（均 85.96） |
| 16 | bcl | 274 | AcousticGrandPiano ([0]) | [0] | None | 40–62 | 80–124（均 85.96） |
| 17 | fg1 | 640 | AcousticGrandPiano ([0]) | [0] | None | 45–74 | 52–124（均 81.53） |
| 18 | fg2 | 640 | AcousticGrandPiano ([0]) | [0] | None | 45–74 | 52–124（均 81.53） |
| 19 | fg3 | 274 | AcousticGrandPiano ([0]) | [0] | None | 40–66 | 80–124（均 85.96） |
| 20 | fg4 | 306 | AcousticGrandPiano ([0]) | [0] | None | 35–66 | 52–124（均 82.41） |
| 21 | cfg | 274 | AcousticGrandPiano ([0]) | [0] | None | 26–54 | 80–124（均 85.96） |
| 22 | hn1 | 964 | FrenchHorn ([60]) | [4] | None | 54–76 | 80–124（均 83.3） |
| 23 | hn2 | 964 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–124（均 83.3） |
| 24 | hn3 | 964 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–124（均 83.3） |
| 25 | hn4 | 964 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–124（均 83.3） |
| 26 | tp1 | 187 | Trumpet ([56]) | [5] | None | 71–81 | 96–124（均 108.73） |
| 27 | tp2 | 187 | Trumpet ([56]) | [5] | None | 71–81 | 96–124（均 108.73） |
| 28 | tp3 | 187 | Trumpet ([56]) | [5] | None | 69–81 | 96–124（均 108.73） |
| 29 | tp4 | 187 | Trumpet ([56]) | [5] | None | 69–81 | 96–124（均 108.73） |
| 30 | tbn1 | 181 | Trombone ([57]) | [6] | None | 47–62 | 96–124（均 108.69） |
| 31 | tbn2 | 181 | Trombone ([57]) | [6] | None | 47–62 | 96–124（均 108.69） |
| 32 | tbn3 | 181 | Trombone ([57]) | [6] | None | 47–62 | 96–124（均 108.69） |
| 33 | tba | 463 | program_58 ([58]) | [7] | None | 26–54 | 80–124（均 86.88） |
| 34 | timp | 620 | program_47 ([47]) | [8] | None | 38–59 | 64–124（均 83.64） |
| 35 | sd | 44 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–124（均 108.73） |
| 36 | bd | 44 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–124（均 108.73） |
| 37 | cym | 44 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–124（均 108.73） |
| 38 | tri | 44 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–124（均 108.73） |
| 39 | tam | 44 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–124（均 108.73） |
| 40 | glock | 418 | AcousticGrandPiano ([0]) | [0] | None | 93–107 | 52–124（均 80.88） |
| 41 | xylo | 426 | AcousticGrandPiano ([0]) | [0] | None | 78–102 | 52–124（均 80.56） |
| 42 | tb | 426 | Trombone ([57]) | [6] | None | 54–78 | 52–124（均 80.56） |
| 43 | vib | 424 | AcousticGrandPiano ([0]) | [0] | None | 59–83 | 52–124（均 80.64） |
| 44 | mar | 556 | AcousticGrandPiano ([0]) | [0] | None | 50–81 | 52–124（均 73.67） |
| 45 | hp | 550 | OrchestralHarp ([46]) | [10] | None | 50–80 | 52–124（均 73.77） |
| 46 | cel | 519 | AcousticGrandPiano ([0]) | [0] | None | 73–102 | 52–124（均 75.08） |
| 56 | vn1 | 3047 | Violin ([40]) | [11] | None | 71–83 | 52–124（均 80.27） |
| 57 | vn2 | 809 | Violin ([40]) | [11] | None | 69–90 | 80–124（均 82.55） |
| 58 | va | 496 | Viola ([41]) | [12] | None | 50–80 | 52–124（均 74.77） |
| 59 | vc | 496 | Cello ([42]) | [13] | None | 40–80 | 52–124（均 74.77） |
| 60 | cb | 412 | Contrabass ([43]) | [14] | None | 28–59 | 52–124（均 79.42） |

## 来源校验

```json
{
  "midi_sha256_expected": "7e9389e1c60db767176ab0fb7345e6e665c7ffe8e1987508059c79c183a1670a",
  "midi_sha256_actual": "7e9389e1c60db767176ab0fb7345e6e665c7ffe8e1987508059c79c183a1670a",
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

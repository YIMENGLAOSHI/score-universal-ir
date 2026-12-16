# 模型评分卡 · 衡 dist（`heng`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/heng.mid`
- 时长：音频 NOT_MEASURED s / MIDI 1933.333 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.741；六维 MIDI 共同核 raw 3.741；百分制 74.8/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.31 | `motif_interval_repeat_4gram`=0.6514 → 4.881 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.4077 → 3.585 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.65 | `harmonic_changes_per_s`=0.8105 → 3.974 (w=0.35)<br>`tonal_clarity`=0.36 → 4.34 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.0613 → 2.527 (w=0.25)<br>`harmonic_segment_cv`=0.591 → 3.63 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.61 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=15.009 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.77 | `part_count`=39 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 20.125, "poly_p95": 40.0, "poly_max": 40} → 1.6 (w=0.3)<br>`register_span_semitones`=38.0 → 4.717 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.20 | `velocity_arc_p95_p5`=56.0 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.91 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=38.0 → 4.4 (w=0.15)<br>`velocity_arc_p95_p5`=56.0 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.74 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.312, "harmonic_direction": 3.652, "rhythmic_groove": 3.609, "orchestration_balance": 2.765, "dynamics_breath": 4.2, "emotion_communication": 3.909} → 3.741 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.344；套路化指数 0.414；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.1781,
  "eight_bar_near_loop_ratio": 0.9722,
  "eight_bar_block_count": 73,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 3,
      "block_b_1based": 9,
      "cosine": 1.0
    },
    {
      "block_a_1based": 18,
      "block_b_1based": 24,
      "cosine": 1.0
    },
    {
      "block_a_1based": 48,
      "block_b_1based": 54,
      "cosine": 1.0
    },
    {
      "block_a_1based": 59,
      "block_b_1based": 60,
      "cosine": 1.0
    },
    {
      "block_a_1based": 62,
      "block_b_1based": 63,
      "cosine": 1.0
    },
    {
      "block_a_1based": 59,
      "block_b_1based": 65,
      "cosine": 1.0
    },
    {
      "block_a_1based": 65,
      "block_b_1based": 66,
      "cosine": 1.0
    },
    {
      "block_a_1based": 61,
      "block_b_1based": 67,
      "cosine": 1.0
    }
  ],
  "bass_root_top_share": 0.2655,
  "bass_root_adjacent_repeat_rate": 0.0484,
  "rhythm_bar_pattern_repeat_rate": 0.9948,
  "rhythm_bar_4gram_repeat_rate": 0.8752,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.1218,
    "bigram_commonness": 0.0151,
    "trigram_coverage": 0.3708,
    "bar_chord_root_count": 580,
    "top_shared_bigrams": [
      {
        "bigram_pc": "5>7",
        "own_count": 39,
        "other_corpus_count": 21
      },
      {
        "bigram_pc": "0>5",
        "own_count": 38,
        "other_corpus_count": 6
      },
      {
        "bigram_pc": "7>5",
        "own_count": 31,
        "other_corpus_count": 10
      },
      {
        "bigram_pc": "0>10",
        "own_count": 31,
        "other_corpus_count": 8
      },
      {
        "bigram_pc": "7>10",
        "own_count": 22,
        "other_corpus_count": 28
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
| 音符/声部 | 29018 音符，密度 15.009/s；39 个有声部；复音均值/p95/max = 20.125/40.0/40 |
| 旋律 | 主奏轨 40（440 音）；级进占比 0.4077；音程 4-gram 重复 0.6514；节奏重复 1.0（时值熵 0.0）；分句留白 1 次/466.67s |
| 和声 | 变化 1567 次，0.8105/s；平均段长 1.234s，段长 CV 0.591；调性清晰度 0.36（熵 2.2945 bit）；低音四五度进行 0.0613 |
| 力度/张力 | 小节力度弧 p95-p5 56.0；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [51.0, 89.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 440 | AcousticGrandPiano ([0]) | [0] | None | 82–103 | 80–96（均 91.64） |
| 2 | fl1 | 2465 | Flute ([73]) | [1] | None | 72–82 | 40–96（均 79.17） |
| 3 | fl2 | 1870 | Flute ([73]) | [1] | None | 72–82 | 80–96（均 91.64） |
| 4 | fl3 | 200 | Flute ([73]) | [1] | None | 63–84 | 96–96（均 96.0） |
| 5 | fl4 | 200 | Flute ([73]) | [1] | None | 63–84 | 96–96（均 96.0） |
| 6 | ob1 | 2465 | Oboe ([68]) | [2] | None | 70–82 | 40–96（均 79.17） |
| 7 | ob2 | 1870 | Oboe ([68]) | [2] | None | 70–82 | 80–96（均 91.64） |
| 8 | ob3 | 200 | Oboe ([68]) | [2] | None | 60–84 | 96–96（均 96.0） |
| 9 | ob4 | 200 | Oboe ([68]) | [2] | None | 60–84 | 96–96（均 96.0） |
| 10 | eh | 200 | AcousticGrandPiano ([0]) | [0] | None | 60–79 | 96–96（均 96.0） |
| 11 | ebcl | 200 | AcousticGrandPiano ([0]) | [0] | None | 60–84 | 96–96（均 96.0） |
| 12 | cl1 | 2465 | Clarinet ([71]) | [3] | None | 70–82 | 40–96（均 79.17） |
| 13 | cl2 | 1870 | Clarinet ([71]) | [3] | None | 70–82 | 80–96（均 91.64） |
| 14 | cl3 | 200 | Clarinet ([71]) | [3] | None | 60–79 | 96–96（均 96.0） |
| 15 | cl4 | 200 | Clarinet ([71]) | [3] | None | 60–79 | 96–96（均 96.0） |
| 16 | bcl | 200 | AcousticGrandPiano ([0]) | [0] | None | 41–65 | 96–96（均 96.0） |
| 17 | fg1 | 580 | AcousticGrandPiano ([0]) | [0] | None | 41–65 | 40–96（均 79.17） |
| 18 | fg2 | 440 | AcousticGrandPiano ([0]) | [0] | None | 41–65 | 80–96（均 91.64） |
| 19 | fg3 | 200 | AcousticGrandPiano ([0]) | [0] | None | 41–65 | 96–96（均 96.0） |
| 20 | fg4 | 340 | AcousticGrandPiano ([0]) | [0] | None | 46–67 | 40–96（均 72.94） |
| 21 | cfg | 200 | AcousticGrandPiano ([0]) | [0] | None | 24–53 | 96–96（均 96.0） |
| 22 | hn1 | 1020 | FrenchHorn ([60]) | [4] | None | 65–77 | 80–96（均 88.0） |
| 23 | hn2 | 1020 | FrenchHorn ([60]) | [4] | None | 65–77 | 80–96（均 88.0） |
| 24 | hn3 | 1020 | FrenchHorn ([60]) | [4] | None | 65–77 | 80–96（均 88.0） |
| 25 | hn4 | 1020 | FrenchHorn ([60]) | [4] | None | 65–77 | 80–96（均 88.0） |
| 33 | tba | 448 | program_58 ([58]) | [7] | None | 29–55 | 80–96（均 87.96） |
| 34 | timp | 440 | program_47 ([47]) | [8] | None | 39–58 | 80–96（均 91.64） |
| 40 | glock | 440 | AcousticGrandPiano ([0]) | [0] | None | 91–108 | 80–96（均 91.64） |
| 41 | xylo | 440 | AcousticGrandPiano ([0]) | [0] | None | 77–101 | 80–96（均 91.64） |
| 42 | tb | 440 | Trombone ([57]) | [6] | None | 53–77 | 80–96（均 91.64） |
| 43 | vib | 440 | AcousticGrandPiano ([0]) | [0] | None | 60–82 | 80–96（均 91.64） |
| 44 | mar | 440 | AcousticGrandPiano ([0]) | [0] | None | 60–82 | 80–96（均 91.64） |
| 45 | hp | 440 | OrchestralHarp ([46]) | [10] | None | 51–75 | 80–96（均 91.64） |
| 46 | cel | 440 | AcousticGrandPiano ([0]) | [0] | None | 77–101 | 80–96（均 91.64） |
| 56 | vn1 | 2465 | Violin ([40]) | [11] | None | 70–82 | 40–96（均 79.17） |
| 57 | vn2 | 612 | Violin ([40]) | [11] | None | 70–82 | 80–96（均 88.0） |
| 58 | va | 320 | Viola ([41]) | [12] | None | 58–79 | 40–96（均 79.8） |
| 59 | vc | 320 | Cello ([42]) | [13] | None | 51–72 | 40–96（均 79.8） |
| 60 | cb | 248 | Contrabass ([43]) | [14] | None | 39–60 | 80–96（均 91.35） |

## 来源校验

```json
{
  "midi_sha256_expected": "72a773e5418171fbac27f616d6594f7c1f9ac6706947ad4284a2bb62ce2c849e",
  "midi_sha256_actual": "72a773e5418171fbac27f616d6594f7c1f9ac6706947ad4284a2bb62ce2c849e",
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

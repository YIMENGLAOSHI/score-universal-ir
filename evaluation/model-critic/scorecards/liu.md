# 模型评分卡 · 流 dist（`liu`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/liu.mid`
- 时长：音频 NOT_MEASURED s / MIDI 2076.923 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.780；六维 MIDI 共同核 raw 3.780；百分制 75.6/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.78 | `motif_interval_repeat_4gram`=0.9349 → 5.0 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.991, "duration_class_entropy_norm": 0.9691} → 5.0 (w=0.25)<br>`melody_stepwise_ratio`=0.7854 → 4.258 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.58 | `harmonic_changes_per_s`=0.832 → 3.92 (w=0.35)<br>`tonal_clarity`=0.3576 → 4.33 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.0719 → 2.583 (w=0.25)<br>`harmonic_segment_cv`=0.7334 → 3.2 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.79 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=10.932 → 2.911 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.77 | `part_count`=27 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 15.437, "poly_p95": 28.0, "poly_max": 49} → 1.6 (w=0.3)<br>`register_span_semitones`=43.0 → 4.758 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.92 | `velocity_arc_p95_p5`=20.0 → 4.5 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.83 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=43.0 → 4.623 (w=0.15)<br>`velocity_arc_p95_p5`=20.0 → 4.5 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.78 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.777, "harmonic_direction": 3.58, "rhythmic_groove": 3.795, "orchestration_balance": 2.775, "dynamics_breath": 3.922, "emotion_communication": 3.834} → 3.78 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.803；套路化指数 0.549；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0531,
  "eight_bar_near_loop_ratio": 0.9286,
  "eight_bar_block_count": 113,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 6,
      "block_b_1based": 18,
      "cosine": 1.0
    },
    {
      "block_a_1based": 26,
      "block_b_1based": 29,
      "cosine": 1.0
    },
    {
      "block_a_1based": 23,
      "block_b_1based": 32,
      "cosine": 1.0
    },
    {
      "block_a_1based": 38,
      "block_b_1based": 47,
      "cosine": 1.0
    },
    {
      "block_a_1based": 86,
      "block_b_1based": 89,
      "cosine": 1.0
    },
    {
      "block_a_1based": 83,
      "block_b_1based": 92,
      "cosine": 1.0
    },
    {
      "block_a_1based": 98,
      "block_b_1based": 107,
      "cosine": 1.0
    },
    {
      "block_a_1based": 19,
      "block_b_1based": 31,
      "cosine": 0.9998
    }
  ],
  "bass_root_top_share": 0.2827,
  "bass_root_adjacent_repeat_rate": 0.1513,
  "rhythm_bar_pattern_repeat_rate": 0.9567,
  "rhythm_bar_4gram_repeat_rate": 0.9164,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5477,
    "bigram_commonness": 0.3539,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 863,
    "top_shared_bigrams": [
      {
        "bigram_pc": "4>6",
        "own_count": 73,
        "other_corpus_count": 475
      },
      {
        "bigram_pc": "9>4",
        "own_count": 69,
        "other_corpus_count": 270
      },
      {
        "bigram_pc": "4>9",
        "own_count": 68,
        "other_corpus_count": 395
      },
      {
        "bigram_pc": "2>4",
        "own_count": 64,
        "other_corpus_count": 1040
      },
      {
        "bigram_pc": "4>4",
        "own_count": 62,
        "other_corpus_count": 243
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
| MIDI 速度图 | 1 个速度事件；104.0–104.0 BPM，中位 104.0，CV 0.0 |
| 音符/声部 | 22705 音符，密度 10.932/s；27 个有声部；复音均值/p95/max = 15.437/28.0/49 |
| 旋律 | 主奏轨 40（1003 音）；级进占比 0.7854；音程 4-gram 重复 0.9349；节奏重复 0.991（时值熵 0.9691）；分句留白 3 次/3.46s |
| 和声 | 变化 1728 次，0.832/s；平均段长 1.201s，段长 CV 0.7334；调性清晰度 0.3576（熵 2.3028 bit）；低音四五度进行 0.0719 |
| 力度/张力 | 小节力度弧 p95-p5 20.0；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [57.0, 100.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 128 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 96–96（均 96.0） |
| 2 | fl1 | 2471 | Flute ([73]) | [1] | None | 71–83 | 96–96（均 96.0） |
| 3 | fl2 | 544 | Flute ([73]) | [1] | None | 71–83 | 96–96（均 96.0） |
| 6 | ob1 | 2471 | Oboe ([68]) | [2] | None | 71–83 | 96–96（均 96.0） |
| 7 | ob2 | 544 | Oboe ([68]) | [2] | None | 71–83 | 96–96（均 96.0） |
| 12 | cl1 | 2687 | Clarinet ([71]) | [3] | None | 71–83 | 80–96（均 91.68） |
| 13 | cl2 | 544 | Clarinet ([71]) | [3] | None | 71–83 | 96–96（均 96.0） |
| 17 | fg1 | 548 | AcousticGrandPiano ([0]) | [0] | None | 42–66 | 96–96（均 96.0） |
| 18 | fg2 | 128 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 96–96（均 96.0） |
| 22 | hn1 | 340 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 23 | hn2 | 340 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 24 | hn3 | 340 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 25 | hn4 | 340 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 33 | tba | 148 | program_58 ([58]) | [7] | None | 28–54 | 96–96（均 96.0） |
| 34 | timp | 600 | program_47 ([47]) | [8] | None | 38–59 | 96–96（均 96.0） |
| 40 | glock | 1603 | AcousticGrandPiano ([0]) | [0] | None | 93–107 | 64–96（均 81.63） |
| 41 | xylo | 600 | AcousticGrandPiano ([0]) | [0] | None | 78–102 | 96–96（均 96.0） |
| 42 | tb | 600 | Trombone ([57]) | [6] | None | 54–78 | 96–96（均 96.0） |
| 43 | vib | 600 | AcousticGrandPiano ([0]) | [0] | None | 59–83 | 96–96（均 96.0） |
| 44 | mar | 1705 | AcousticGrandPiano ([0]) | [0] | None | 59–83 | 64–96（均 80.59） |
| 45 | hp | 600 | OrchestralHarp ([46]) | [10] | None | 50–74 | 96–96（均 96.0） |
| 46 | cel | 600 | AcousticGrandPiano ([0]) | [0] | None | 78–102 | 96–96（均 96.0） |
| 56 | vn1 | 3104 | Violin ([40]) | [11] | None | 74–83 | 40–96（均 66.34） |
| 57 | vn2 | 296 | Violin ([40]) | [11] | None | 74–83 | 96–96（均 96.0） |
| 58 | va | 352 | Viola ([41]) | [12] | None | 57–78 | 96–96（均 96.0） |
| 59 | vc | 352 | Cello ([42]) | [13] | None | 50–71 | 96–96（均 96.0） |
| 60 | cb | 120 | Contrabass ([43]) | [14] | None | 38–59 | 96–96（均 96.0） |

## 来源校验

```json
{
  "midi_sha256_expected": "317c98ca2461feb891003485ce3d0750d67746cd0fc9d8ac195589fce30e55c7",
  "midi_sha256_actual": "317c98ca2461feb891003485ce3d0750d67746cd0fc9d8ac195589fce30e55c7",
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

# 模型评分卡 · 大河 dist（`river`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/river.mid`
- 时长：音频 NOT_MEASURED s / MIDI 2066.666 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.689；六维 MIDI 共同核 raw 3.689；百分制 73.8/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.19 | `motif_interval_repeat_4gram`=0.5649 → 4.812 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.3619 → 3.279 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.57 | `harmonic_changes_per_s`=0.9523 → 3.619 (w=0.35)<br>`tonal_clarity`=0.3129 → 4.003 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1091 → 2.782 (w=0.25)<br>`harmonic_segment_cv`=0.4715 → 4.028 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.69 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=12.685 → 2.619 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.68 | `part_count`=32 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 15.156, "poly_p95": 29.0, "poly_max": 40} → 1.6 (w=0.3)<br>`register_span_semitones`=31.0 → 4.388 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.20 | `velocity_arc_p95_p5`=54.63 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.81 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=31.0 → 4.05 (w=0.15)<br>`velocity_arc_p95_p5`=54.63 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.69 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.189, "harmonic_direction": 3.567, "rhythmic_groove": 3.689, "orchestration_balance": 2.677, "dynamics_breath": 4.2, "emotion_communication": 3.814} → 3.689 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.858；套路化指数 0.535；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0,
  "eight_bar_near_loop_ratio": 0.961,
  "eight_bar_block_count": 78,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 9,
      "block_b_1based": 15,
      "cosine": 0.9998
    },
    {
      "block_a_1based": 31,
      "block_b_1based": 47,
      "cosine": 0.9952
    },
    {
      "block_a_1based": 36,
      "block_b_1based": 46,
      "cosine": 0.9932
    },
    {
      "block_a_1based": 31,
      "block_b_1based": 33,
      "cosine": 0.9928
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 42,
      "cosine": 0.9927
    },
    {
      "block_a_1based": 19,
      "block_b_1based": 25,
      "cosine": 0.9921
    },
    {
      "block_a_1based": 8,
      "block_b_1based": 14,
      "cosine": 0.9919
    },
    {
      "block_a_1based": 35,
      "block_b_1based": 37,
      "cosine": 0.9916
    }
  ],
  "bass_root_top_share": 0.2742,
  "bass_root_adjacent_repeat_rate": 0.0533,
  "rhythm_bar_pattern_repeat_rate": 0.9968,
  "rhythm_bar_4gram_repeat_rate": 0.9206,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5239,
    "bigram_commonness": 0.3229,
    "trigram_coverage": 0.993,
    "bar_chord_root_count": 620,
    "top_shared_bigrams": [
      {
        "bigram_pc": "9>11",
        "own_count": 62,
        "other_corpus_count": 364
      },
      {
        "bigram_pc": "7>9",
        "own_count": 53,
        "other_corpus_count": 292
      },
      {
        "bigram_pc": "11>2",
        "own_count": 48,
        "other_corpus_count": 488
      },
      {
        "bigram_pc": "2>4",
        "own_count": 37,
        "other_corpus_count": 1067
      },
      {
        "bigram_pc": "4>7",
        "own_count": 35,
        "other_corpus_count": 303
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
| 音符/声部 | 26215 音符，密度 12.685/s；32 个有声部；复音均值/p95/max = 15.156/29.0/40 |
| 旋律 | 主奏轨 1（620 音）；级进占比 0.3619；音程 4-gram 重复 0.5649；节奏重复 1.0（时值熵 0.0）；分句留白 0 次/0.0s |
| 和声 | 变化 1968 次，0.9523/s；平均段长 1.05s，段长 CV 0.4715；调性清晰度 0.3129（熵 2.4633 bit）；低音四五度进行 0.1091 |
| 力度/张力 | 小节力度弧 p95-p5 54.63；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [52.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 620 | AcousticGrandPiano ([0]) | [0] | None | 79–103 | 40–96（均 72.71） |
| 2 | fl1 | 2469 | Flute ([73]) | [1] | None | 71–83 | 40–96（均 71.22） |
| 3 | fl2 | 2469 | Flute ([73]) | [1] | None | 71–83 | 40–96（均 71.22） |
| 4 | fl3 | 268 | Flute ([73]) | [1] | None | 64–86 | 40–96（均 72.51） |
| 5 | fl4 | 268 | Flute ([73]) | [1] | None | 64–86 | 40–96（均 72.51） |
| 6 | ob1 | 2469 | Oboe ([68]) | [2] | None | 71–83 | 40–96（均 71.22） |
| 7 | ob2 | 2469 | Oboe ([68]) | [2] | None | 71–83 | 40–96（均 71.22） |
| 8 | ob3 | 268 | Oboe ([68]) | [2] | None | 64–83 | 40–96（均 72.51） |
| 9 | ob4 | 268 | Oboe ([68]) | [2] | None | 64–83 | 40–96（均 72.51） |
| 10 | eh | 268 | AcousticGrandPiano ([0]) | [0] | None | 57–79 | 40–96（均 72.51） |
| 11 | ebcl | 268 | AcousticGrandPiano ([0]) | [0] | None | 64–83 | 40–96（均 72.51） |
| 12 | cl1 | 2469 | Clarinet ([71]) | [3] | None | 71–83 | 40–96（均 71.22） |
| 13 | cl2 | 2469 | Clarinet ([71]) | [3] | None | 71–83 | 40–96（均 71.22） |
| 14 | cl3 | 268 | Clarinet ([71]) | [3] | None | 57–79 | 40–96（均 72.51） |
| 15 | cl4 | 268 | Clarinet ([71]) | [3] | None | 57–79 | 40–96（均 72.51） |
| 16 | bcl | 268 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 40–96（均 72.51） |
| 17 | fg1 | 620 | AcousticGrandPiano ([0]) | [0] | None | 42–64 | 40–96（均 72.71） |
| 18 | fg2 | 620 | AcousticGrandPiano ([0]) | [0] | None | 42–64 | 40–96（均 72.71） |
| 19 | fg3 | 170 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 64–96（均 83.76） |
| 20 | fg4 | 268 | AcousticGrandPiano ([0]) | [0] | None | 38–67 | 40–96（均 72.51） |
| 21 | cfg | 268 | AcousticGrandPiano ([0]) | [0] | None | 28–52 | 40–96（均 72.51） |
| 22 | hn1 | 340 | FrenchHorn ([60]) | [4] | None | 64–76 | 64–64（均 64.0） |
| 23 | hn2 | 340 | FrenchHorn ([60]) | [4] | None | 64–76 | 64–64（均 64.0） |
| 24 | hn3 | 340 | FrenchHorn ([60]) | [4] | None | 64–76 | 64–64（均 64.0） |
| 25 | hn4 | 340 | FrenchHorn ([60]) | [4] | None | 64–76 | 64–64（均 64.0） |
| 33 | tba | 152 | program_58 ([58]) | [7] | None | 33–55 | 64–64（均 64.0） |
| 34 | timp | 620 | program_47 ([47]) | [8] | None | 38–59 | 80–96（均 93.94） |
| 56 | vn1 | 2469 | Violin ([40]) | [11] | None | 71–83 | 40–96（均 71.22） |
| 57 | vn2 | 888 | Violin ([40]) | [11] | None | 71–83 | 64–96（均 81.48） |
| 58 | va | 230 | Viola ([41]) | [12] | None | 57–79 | 64–96（均 82.78） |
| 59 | vc | 352 | Cello ([42]) | [13] | None | 38–71 | 40–96（均 72.86） |
| 60 | cb | 352 | Contrabass ([43]) | [14] | None | 31–59 | 40–96（均 72.86） |

## 来源校验

```json
{
  "midi_sha256_expected": "b62b47c4e63b63de588d8f6313c9f49055edda123ff60dac4f355f34557d1b78",
  "midi_sha256_actual": "b62b47c4e63b63de588d8f6313c9f49055edda123ff60dac4f355f34557d1b78",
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

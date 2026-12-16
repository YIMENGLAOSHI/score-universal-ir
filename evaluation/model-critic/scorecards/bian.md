# 模型评分卡 · 辩 dist（`bian`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/bian.mid`
- 时长：音频 NOT_MEASURED s / MIDI 1857.141 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.667；六维 MIDI 共同核 raw 3.667；百分制 73.3/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.81 | `motif_interval_repeat_4gram`=0.2791 → 3.527 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.4607 → 3.938 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.62 | `harmonic_changes_per_s`=0.938 → 3.655 (w=0.35)<br>`tonal_clarity`=0.3535 → 4.314 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.0905 → 2.683 (w=0.25)<br>`harmonic_segment_cv`=0.4923 → 3.959 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.82 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=10.496 → 2.984 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.71 | `part_count`=46 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 8.99, "poly_p95": 35.0, "poly_max": 61} → 1.6 (w=0.3)<br>`register_span_semitones`=33.0 → 4.513 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.20 | `velocity_arc_p95_p5`=58.54 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.84 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=33.0 → 4.15 (w=0.15)<br>`velocity_arc_p95_p5`=58.54 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.67 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 3.809, "harmonic_direction": 3.622, "rhythmic_groove": 3.821, "orchestration_balance": 2.71, "dynamics_breath": 4.2, "emotion_communication": 3.841} → 3.667 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.012；套路化指数 0.497；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0122,
  "eight_bar_near_loop_ratio": 0.8025,
  "eight_bar_block_count": 82,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 19,
      "block_b_1based": 25,
      "cosine": 1.0
    },
    {
      "block_a_1based": 33,
      "block_b_1based": 41,
      "cosine": 1.0
    },
    {
      "block_a_1based": 9,
      "block_b_1based": 15,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 64,
      "cosine": 0.9955
    },
    {
      "block_a_1based": 76,
      "block_b_1based": 78,
      "cosine": 0.9949
    },
    {
      "block_a_1based": 11,
      "block_b_1based": 12,
      "cosine": 0.9938
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 66,
      "cosine": 0.9923
    },
    {
      "block_a_1based": 47,
      "block_b_1based": 79,
      "cosine": 0.9922
    }
  ],
  "bass_root_top_share": 0.2385,
  "bass_root_adjacent_repeat_rate": 0.0616,
  "rhythm_bar_pattern_repeat_rate": 0.9831,
  "rhythm_bar_4gram_repeat_rate": 0.7342,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5143,
    "bigram_commonness": 0.3062,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 650,
    "top_shared_bigrams": [
      {
        "bigram_pc": "7>9",
        "own_count": 76,
        "other_corpus_count": 269
      },
      {
        "bigram_pc": "9>11",
        "own_count": 66,
        "other_corpus_count": 360
      },
      {
        "bigram_pc": "4>7",
        "own_count": 53,
        "other_corpus_count": 285
      },
      {
        "bigram_pc": "11>2",
        "own_count": 47,
        "other_corpus_count": 489
      },
      {
        "bigram_pc": "2>4",
        "own_count": 39,
        "other_corpus_count": 1065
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
| MIDI 速度图 | 1 个速度事件；84.0–84.0 BPM，中位 84.0，CV 0.0 |
| 音符/声部 | 19492 音符，密度 10.496/s；46 个有声部；复音均值/p95/max = 8.99/35.0/61 |
| 旋律 | 主奏轨 40（90 音）；级进占比 0.4607；音程 4-gram 重复 0.2791；节奏重复 1.0（时值熵 0.0）；分句留白 0 次/0.0s |
| 和声 | 变化 1742 次，0.938/s；平均段长 1.065s，段长 CV 0.4923；调性清晰度 0.3535（熵 2.3178 bit）；低音四五度进行 0.0905 |
| 力度/张力 | 小节力度弧 p95-p5 58.54；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [50.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 250 | AcousticGrandPiano ([0]) | [0] | None | 79–103 | 96–124（均 109.92） |
| 2 | fl1 | 1058 | Flute ([73]) | [1] | None | 71–83 | 96–124（均 109.94） |
| 3 | fl2 | 1058 | Flute ([73]) | [1] | None | 71–83 | 96–124（均 109.94） |
| 4 | fl3 | 42 | Flute ([73]) | [1] | None | 64–86 | 124–124（均 124.0） |
| 5 | fl4 | 42 | Flute ([73]) | [1] | None | 64–86 | 124–124（均 124.0） |
| 6 | ob1 | 1058 | Oboe ([68]) | [2] | None | 71–83 | 96–124（均 109.94） |
| 7 | ob2 | 1058 | Oboe ([68]) | [2] | None | 71–83 | 96–124（均 109.94） |
| 8 | ob3 | 42 | Oboe ([68]) | [2] | None | 64–83 | 124–124（均 124.0） |
| 9 | ob4 | 42 | Oboe ([68]) | [2] | None | 64–83 | 124–124（均 124.0） |
| 10 | eh | 42 | AcousticGrandPiano ([0]) | [0] | None | 57–79 | 124–124（均 124.0） |
| 11 | ebcl | 42 | AcousticGrandPiano ([0]) | [0] | None | 64–83 | 124–124（均 124.0） |
| 12 | cl1 | 1058 | Clarinet ([71]) | [3] | None | 71–83 | 96–124（均 109.94） |
| 13 | cl2 | 1058 | Clarinet ([71]) | [3] | None | 71–83 | 96–124（均 109.94） |
| 14 | cl3 | 42 | Clarinet ([71]) | [3] | None | 57–79 | 124–124（均 124.0） |
| 15 | cl4 | 42 | Clarinet ([71]) | [3] | None | 57–79 | 124–124（均 124.0） |
| 16 | bcl | 42 | AcousticGrandPiano ([0]) | [0] | None | 45–64 | 124–124（均 124.0） |
| 17 | fg1 | 250 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 96–124（均 109.92） |
| 18 | fg2 | 250 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 96–124（均 109.92） |
| 19 | fg3 | 42 | AcousticGrandPiano ([0]) | [0] | None | 45–64 | 124–124（均 124.0） |
| 20 | fg4 | 42 | AcousticGrandPiano ([0]) | [0] | None | 45–67 | 124–124（均 124.0） |
| 21 | cfg | 42 | AcousticGrandPiano ([0]) | [0] | None | 33–52 | 124–124（均 124.0） |
| 22 | hn1 | 1058 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 109.94） |
| 23 | hn2 | 1058 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 109.94） |
| 24 | hn3 | 1058 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 109.94） |
| 25 | hn4 | 1058 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 109.94） |
| 26 | tp1 | 381 | Trumpet ([56]) | [5] | None | 71–81 | 124–124（均 124.0） |
| 27 | tp2 | 381 | Trumpet ([56]) | [5] | None | 71–81 | 124–124（均 124.0） |
| 28 | tp3 | 381 | Trumpet ([56]) | [5] | None | 69–81 | 124–124（均 124.0） |
| 29 | tp4 | 381 | Trumpet ([56]) | [5] | None | 69–81 | 124–124（均 124.0） |
| 30 | tbn1 | 375 | Trombone ([57]) | [6] | None | 47–62 | 124–124（均 124.0） |
| 31 | tbn2 | 375 | Trombone ([57]) | [6] | None | 47–62 | 124–124（均 124.0） |
| 32 | tbn3 | 375 | Trombone ([57]) | [6] | None | 47–62 | 124–124（均 124.0） |
| 33 | tba | 465 | program_58 ([58]) | [7] | None | 28–55 | 96–124（均 110.13） |
| 34 | timp | 490 | program_47 ([47]) | [8] | None | 38–59 | 96–96（均 96.0） |
| 40 | glock | 90 | AcousticGrandPiano ([0]) | [0] | None | 91–107 | 96–96（均 96.0） |
| 41 | xylo | 90 | AcousticGrandPiano ([0]) | [0] | None | 79–100 | 96–96（均 96.0） |
| 42 | tb | 90 | Trombone ([57]) | [6] | None | 55–76 | 96–96（均 96.0） |
| 43 | vib | 90 | AcousticGrandPiano ([0]) | [0] | None | 67–83 | 96–96（均 96.0） |
| 44 | mar | 90 | AcousticGrandPiano ([0]) | [0] | None | 62–81 | 96–96（均 96.0） |
| 45 | hp | 250 | OrchestralHarp ([46]) | [10] | None | 55–74 | 64–124（均 85.6） |
| 46 | cel | 90 | AcousticGrandPiano ([0]) | [0] | None | 79–100 | 124–124（均 124.0） |
| 56 | vn1 | 2064 | Violin ([40]) | [11] | None | 71–83 | 64–124（均 92.71） |
| 57 | vn2 | 575 | Violin ([40]) | [11] | None | 71–83 | 96–124（均 110.19） |
| 58 | va | 136 | Viola ([41]) | [12] | None | 55–79 | 96–124（均 110.12） |
| 59 | vc | 281 | Cello ([42]) | [13] | None | 47–83 | 64–124（均 91.84） |
| 60 | cb | 208 | Contrabass ([43]) | [14] | None | 31–59 | 80–124（均 99.69） |

## 来源校验

```json
{
  "midi_sha256_expected": "45720a14c9837500f18a000e69183934f42a33ca9660abd01c10046b7b631f85",
  "midi_sha256_actual": "45720a14c9837500f18a000e69183934f42a33ca9660abd01c10046b7b631f85",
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

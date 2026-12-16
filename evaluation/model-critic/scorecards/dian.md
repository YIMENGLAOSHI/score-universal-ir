# 模型评分卡 · 点 dist（`dian`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/dian.mid`
- 时长：音频 NOT_MEASURED s / MIDI 1960.0 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.605；六维 MIDI 共同核 raw 3.605；百分制 72.1/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.34 | `motif_interval_repeat_4gram`=0.1429 → 2.543 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.45 → 3.867 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.73 | `harmonic_changes_per_s`=0.6235 → 4.353 (w=0.35)<br>`tonal_clarity`=0.3593 → 4.337 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1147 → 2.812 (w=0.25)<br>`harmonic_segment_cv`=0.8662 → 2.801 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.06 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=6.781 → 3.644 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.68 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 12.187, "poly_p95": 40.0, "poly_max": 54} → 1.6 (w=0.3)<br>`register_span_semitones`=31.0 → 4.388 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.07 | `velocity_arc_p95_p5`=27.2 → 4.764 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.75 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=31.0 → 4.05 (w=0.15)<br>`velocity_arc_p95_p5`=27.2 → 4.764 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.60 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 3.344, "harmonic_direction": 3.731, "rhythmic_groove": 4.061, "orchestration_balance": 2.677, "dynamics_breath": 4.069, "emotion_communication": 3.749} → 3.605 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.817；套路化指数 0.546；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0161,
  "eight_bar_near_loop_ratio": 0.8197,
  "eight_bar_block_count": 62,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 3,
      "block_b_1based": 9,
      "cosine": 1.0
    },
    {
      "block_a_1based": 5,
      "block_b_1based": 11,
      "cosine": 1.0
    },
    {
      "block_a_1based": 25,
      "block_b_1based": 43,
      "cosine": 0.9988
    },
    {
      "block_a_1based": 41,
      "block_b_1based": 47,
      "cosine": 0.9983
    },
    {
      "block_a_1based": 32,
      "block_b_1based": 36,
      "cosine": 0.9956
    },
    {
      "block_a_1based": 3,
      "block_b_1based": 21,
      "cosine": 0.9949
    },
    {
      "block_a_1based": 17,
      "block_b_1based": 33,
      "cosine": 0.9948
    },
    {
      "block_a_1based": 40,
      "block_b_1based": 46,
      "cosine": 0.9948
    }
  ],
  "bass_root_top_share": 0.2707,
  "bass_root_adjacent_repeat_rate": 0.273,
  "rhythm_bar_pattern_repeat_rate": 0.9796,
  "rhythm_bar_4gram_repeat_rate": 0.8193,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5733,
    "bigram_commonness": 0.3905,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 447,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>2",
        "own_count": 50,
        "other_corpus_count": 393
      },
      {
        "bigram_pc": "2>4",
        "own_count": 43,
        "other_corpus_count": 1061
      },
      {
        "bigram_pc": "6>2",
        "own_count": 39,
        "other_corpus_count": 273
      },
      {
        "bigram_pc": "2>6",
        "own_count": 30,
        "other_corpus_count": 232
      },
      {
        "bigram_pc": "4>6",
        "own_count": 28,
        "other_corpus_count": 520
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
| MIDI 速度图 | 1 个速度事件；60.0–60.0 BPM，中位 60.0，CV 0.0 |
| 音符/声部 | 13291 音符，密度 6.781/s；51 个有声部；复音均值/p95/max = 12.187/40.0/54 |
| 旋律 | 主奏轨 40（81 音）；级进占比 0.45；音程 4-gram 重复 0.1429；节奏重复 1.0（时值熵 0.0）；分句留白 21 次/1608.0s |
| 和声 | 变化 1222 次，0.6235/s；平均段长 1.603s，段长 CV 0.8662；调性清晰度 0.3593（熵 2.2968 bit）；低音四五度进行 0.1147 |
| 力度/张力 | 小节力度弧 p95-p5 27.2；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [52.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 194 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 96–96（均 96.0） |
| 2 | fl1 | 932 | Flute ([73]) | [1] | None | 71–83 | 80–96（均 89.63） |
| 3 | fl2 | 820 | Flute ([73]) | [1] | None | 71–83 | 96–96（均 96.0） |
| 4 | fl3 | 48 | Flute ([73]) | [1] | None | 69–88 | 96–96（均 96.0） |
| 5 | fl4 | 48 | Flute ([73]) | [1] | None | 69–88 | 96–96（均 96.0） |
| 6 | ob1 | 925 | Oboe ([68]) | [2] | None | 71–83 | 80–96（均 90.88） |
| 7 | ob2 | 820 | Oboe ([68]) | [2] | None | 71–83 | 96–96（均 96.0） |
| 8 | ob3 | 48 | Oboe ([68]) | [2] | None | 66–88 | 96–96（均 96.0） |
| 9 | ob4 | 48 | Oboe ([68]) | [2] | None | 66–88 | 96–96（均 96.0） |
| 10 | eh | 48 | AcousticGrandPiano ([0]) | [0] | None | 59–78 | 96–96（均 96.0） |
| 11 | ebcl | 48 | AcousticGrandPiano ([0]) | [0] | None | 66–83 | 96–96（均 96.0） |
| 12 | cl1 | 930 | Clarinet ([71]) | [3] | None | 71–83 | 80–96（均 89.62） |
| 13 | cl2 | 820 | Clarinet ([71]) | [3] | None | 71–83 | 96–96（均 96.0） |
| 14 | cl3 | 48 | Clarinet ([71]) | [3] | None | 59–83 | 96–96（均 96.0） |
| 15 | cl4 | 48 | Clarinet ([71]) | [3] | None | 59–83 | 96–96（均 96.0） |
| 16 | bcl | 48 | AcousticGrandPiano ([0]) | [0] | None | 47–66 | 96–96（均 96.0） |
| 17 | fg1 | 216 | AcousticGrandPiano ([0]) | [0] | None | 47–66 | 80–96（均 95.41） |
| 18 | fg2 | 194 | AcousticGrandPiano ([0]) | [0] | None | 45–74 | 96–96（均 96.0） |
| 19 | fg3 | 48 | AcousticGrandPiano ([0]) | [0] | None | 38–66 | 96–96（均 96.0） |
| 20 | fg4 | 108 | AcousticGrandPiano ([0]) | [0] | None | 35–66 | 96–96（均 96.0） |
| 21 | cfg | 48 | AcousticGrandPiano ([0]) | [0] | None | 23–54 | 96–96（均 96.0） |
| 22 | hn1 | 396 | FrenchHorn ([60]) | [4] | None | 52–76 | 96–96（均 96.0） |
| 23 | hn2 | 396 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 24 | hn3 | 396 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 25 | hn4 | 396 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 26 | tp1 | 296 | Trumpet ([56]) | [5] | None | 71–81 | 96–96（均 96.0） |
| 27 | tp2 | 296 | Trumpet ([56]) | [5] | None | 71–81 | 96–96（均 96.0） |
| 28 | tp3 | 296 | Trumpet ([56]) | [5] | None | 69–81 | 96–96（均 96.0） |
| 29 | tp4 | 296 | Trumpet ([56]) | [5] | None | 69–81 | 96–96（均 96.0） |
| 30 | tbn1 | 287 | Trombone ([57]) | [6] | None | 47–62 | 96–96（均 96.0） |
| 31 | tbn2 | 287 | Trombone ([57]) | [6] | None | 47–62 | 96–96（均 96.0） |
| 32 | tbn3 | 287 | Trombone ([57]) | [6] | None | 47–62 | 96–96（均 96.0） |
| 33 | tba | 233 | program_58 ([58]) | [7] | None | 26–54 | 96–96（均 96.0） |
| 34 | timp | 170 | program_47 ([47]) | [8] | None | 38–59 | 96–96（均 96.0） |
| 35 | sd | 50 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–96（均 96.0） |
| 36 | bd | 50 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–96（均 96.0） |
| 37 | cym | 50 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–96（均 96.0） |
| 38 | tri | 50 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–96（均 96.0） |
| 39 | tam | 50 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 96–96（均 96.0） |
| 40 | glock | 81 | AcousticGrandPiano ([0]) | [0] | None | 93–107 | 80–96（均 91.85） |
| 41 | xylo | 60 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 96–96（均 96.0） |
| 42 | tb | 81 | Trombone ([57]) | [6] | None | 57–78 | 80–96（均 91.85） |
| 43 | vib | 60 | AcousticGrandPiano ([0]) | [0] | None | 69–83 | 96–96（均 96.0） |
| 44 | mar | 81 | AcousticGrandPiano ([0]) | [0] | None | 69–81 | 80–96（均 91.85） |
| 45 | hp | 82 | OrchestralHarp ([46]) | [10] | None | 54–74 | 80–96（均 95.8） |
| 46 | cel | 81 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 80–96（均 91.85） |
| 56 | vn1 | 1088 | Violin ([40]) | [11] | None | 71–95 | 64–112（均 96.97） |
| 57 | vn2 | 246 | Violin ([40]) | [11] | None | 66–88 | 80–96（均 83.38） |
| 58 | va | 282 | Viola ([41]) | [12] | None | 52–83 | 80–96（均 84.99） |
| 59 | vc | 282 | Cello ([42]) | [13] | None | 38–83 | 80–96（均 84.99） |
| 60 | cb | 98 | Contrabass ([43]) | [14] | None | 28–59 | 96–96（均 96.0） |

## 来源校验

```json
{
  "midi_sha256_expected": "04ee88583ce04e80f95dfbcc62a7eaa2e16eb042391f886a3365025ca80fbd67",
  "midi_sha256_actual": "04ee88583ce04e80f95dfbcc62a7eaa2e16eb042391f886a3365025ca80fbd67",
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

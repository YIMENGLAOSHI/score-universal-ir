# 模型评分卡 · 承 dist（`cheng`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/cheng.mid`
- 时长：音频 NOT_MEASURED s / MIDI 7102.35 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.624；六维 MIDI 共同核 raw 3.624；百分制 72.5/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.55 | `motif_interval_repeat_4gram`=0.8215 → 5.0 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.9895, "duration_class_entropy_norm": 0.8502} → 4.964 (w=0.25)<br>`melody_stepwise_ratio`=0.3988 → 3.525 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.49 | `harmonic_changes_per_s`=0.83 → 3.925 (w=0.35)<br>`tonal_clarity`=0.2639 → 3.611 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.0981 → 2.723 (w=0.25)<br>`harmonic_segment_cv`=0.6063 → 3.581 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 2 | 2.19 | `tempo_stability_cv`=0.2195 → 1.905 (w=0.35)<br>`event_density_per_s`=12.231 → 2.695 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.69 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 19.791, "poly_p95": 38.0, "poly_max": 57} → 1.6 (w=0.3)<br>`register_span_semitones`=32.0 → 4.45 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.69 | `velocity_arc_p95_p5`=49.68 → 4.998 (w=0.25)<br>`tempo_rubato_range_bpm`=42.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.13 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=32.0 → 4.1 (w=0.15)<br>`velocity_arc_p95_p5`=49.68 → 4.998 (w=0.15)<br>`tempo_rubato_range_bpm`=42.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.62 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.548, "harmonic_direction": 3.494, "rhythmic_groove": 2.192, "orchestration_balance": 2.693, "dynamics_breath": 4.688, "emotion_communication": 4.127} → 3.624 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.838；套路化指数 0.540；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0085,
  "eight_bar_near_loop_ratio": 0.9573,
  "eight_bar_block_count": 235,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 3,
      "block_b_1based": 9,
      "cosine": 1.0
    },
    {
      "block_a_1based": 53,
      "block_b_1based": 59,
      "cosine": 1.0
    },
    {
      "block_a_1based": 212,
      "block_b_1based": 232,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 213,
      "block_b_1based": 233,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 124,
      "block_b_1based": 136,
      "cosine": 0.9998
    },
    {
      "block_a_1based": 214,
      "block_b_1based": 234,
      "cosine": 0.9998
    },
    {
      "block_a_1based": 120,
      "block_b_1based": 129,
      "cosine": 0.9996
    },
    {
      "block_a_1based": 177,
      "block_b_1based": 183,
      "cosine": 0.9996
    }
  ],
  "bass_root_top_share": 0.2206,
  "bass_root_adjacent_repeat_rate": 0.1617,
  "rhythm_bar_pattern_repeat_rate": 0.9851,
  "rhythm_bar_4gram_repeat_rate": 0.7709,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5604,
    "bigram_commonness": 0.3763,
    "trigram_coverage": 0.99,
    "bar_chord_root_count": 1822,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>4",
        "own_count": 190,
        "other_corpus_count": 914
      },
      {
        "bigram_pc": "4>6",
        "own_count": 98,
        "other_corpus_count": 450
      },
      {
        "bigram_pc": "9>2",
        "own_count": 95,
        "other_corpus_count": 488
      },
      {
        "bigram_pc": "0>2",
        "own_count": 88,
        "other_corpus_count": 260
      },
      {
        "bigram_pc": "4>9",
        "own_count": 69,
        "other_corpus_count": 394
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
| MIDI 速度图 | 5 个速度事件；46.0–88.0 BPM，中位 72.0，CV 0.2195 |
| 音符/声部 | 86869 音符，密度 12.231/s；51 个有声部；复音均值/p95/max = 19.791/38.0/57 |
| 旋律 | 主奏轨 40（861 音）；级进占比 0.3988；音程 4-gram 重复 0.8215；节奏重复 0.9895（时值熵 0.8502）；分句留白 11 次/1615.04s |
| 和声 | 变化 5895 次，0.83/s；平均段长 1.205s，段长 CV 0.6063；调性清晰度 0.2639（熵 2.639 bit）；低音四五度进行 0.0981 |
| 力度/张力 | 小节力度弧 p95-p5 49.68；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [52.0, 84.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 1296 | AcousticGrandPiano ([0]) | [0] | None | 81–103 | 64–124（均 83.16） |
| 2 | fl1 | 6734 | Flute ([73]) | [1] | None | 71–83 | 40–124（均 78.41） |
| 3 | fl2 | 5439 | Flute ([73]) | [1] | None | 71–83 | 64–124（均 83.35） |
| 4 | fl3 | 243 | Flute ([73]) | [1] | None | 62–86 | 80–124（均 97.19） |
| 5 | fl4 | 243 | Flute ([73]) | [1] | None | 62–86 | 80–124（均 97.19） |
| 6 | ob1 | 6314 | Oboe ([68]) | [2] | None | 71–83 | 40–124（均 80.17） |
| 7 | ob2 | 5439 | Oboe ([68]) | [2] | None | 71–83 | 64–124（均 83.35） |
| 8 | ob3 | 243 | Oboe ([68]) | [2] | None | 62–84 | 80–124（均 97.19） |
| 9 | ob4 | 243 | Oboe ([68]) | [2] | None | 62–84 | 80–124（均 97.19） |
| 10 | eh | 243 | AcousticGrandPiano ([0]) | [0] | None | 57–79 | 80–124（均 97.19） |
| 11 | ebcl | 243 | AcousticGrandPiano ([0]) | [0] | None | 62–84 | 80–124（均 97.19） |
| 12 | cl1 | 6314 | Clarinet ([71]) | [3] | None | 71–83 | 40–124（均 80.17） |
| 13 | cl2 | 5439 | Clarinet ([71]) | [3] | None | 71–83 | 64–124（均 83.35） |
| 14 | cl3 | 243 | Clarinet ([71]) | [3] | None | 57–79 | 80–124（均 97.19） |
| 15 | cl4 | 243 | Clarinet ([71]) | [3] | None | 57–79 | 80–124（均 97.19） |
| 16 | bcl | 243 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 80–124（均 97.19） |
| 17 | fg1 | 1532 | AcousticGrandPiano ([0]) | [0] | None | 43–74 | 40–124（均 86.72） |
| 18 | fg2 | 1296 | AcousticGrandPiano ([0]) | [0] | None | 43–74 | 64–124（均 89.88） |
| 19 | fg3 | 243 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 80–124（均 97.19） |
| 20 | fg4 | 411 | AcousticGrandPiano ([0]) | [0] | None | 40–67 | 40–124（均 81.4） |
| 21 | cfg | 240 | AcousticGrandPiano ([0]) | [0] | None | 30–54 | 80–124（均 97.4） |
| 22 | hn1 | 4003 | FrenchHorn ([60]) | [4] | None | 52–76 | 52–124（均 85.41） |
| 23 | hn2 | 4003 | FrenchHorn ([60]) | [4] | None | 64–76 | 52–124（均 85.41） |
| 24 | hn3 | 4003 | FrenchHorn ([60]) | [4] | None | 64–76 | 52–124（均 85.41） |
| 25 | hn4 | 4003 | FrenchHorn ([60]) | [4] | None | 64–76 | 52–124（均 85.41） |
| 26 | tp1 | 643 | Trumpet ([56]) | [5] | None | 71–81 | 80–124（均 101.03） |
| 27 | tp2 | 643 | Trumpet ([56]) | [5] | None | 71–81 | 80–124（均 101.03） |
| 28 | tp3 | 643 | Trumpet ([56]) | [5] | None | 69–81 | 80–124（均 101.03） |
| 29 | tp4 | 643 | Trumpet ([56]) | [5] | None | 69–81 | 80–124（均 101.03） |
| 30 | tbn1 | 622 | Trombone ([57]) | [6] | None | 47–62 | 80–124（均 100.95） |
| 31 | tbn2 | 622 | Trombone ([57]) | [6] | None | 47–62 | 80–124（均 100.95） |
| 32 | tbn3 | 622 | Trombone ([57]) | [6] | None | 47–62 | 80–124（均 100.95） |
| 33 | tba | 2019 | program_58 ([58]) | [7] | None | 24–55 | 52–124（均 85.77） |
| 34 | timp | 1484 | program_47 ([47]) | [8] | None | 38–59 | 80–96（均 91.69） |
| 35 | sd | 669 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 80–96（均 94.09） |
| 36 | bd | 669 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 80–96（均 94.09） |
| 37 | cym | 669 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 80–96（均 94.09） |
| 38 | tri | 669 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 80–96（均 94.09） |
| 39 | tam | 669 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 80–96（均 94.09） |
| 40 | glock | 861 | AcousticGrandPiano ([0]) | [0] | None | 91–108 | 80–96（均 90.05） |
| 41 | xylo | 861 | AcousticGrandPiano ([0]) | [0] | None | 79–102 | 80–96（均 90.05） |
| 42 | tb | 861 | Trombone ([57]) | [6] | None | 55–78 | 80–96（均 90.05） |
| 43 | vib | 861 | AcousticGrandPiano ([0]) | [0] | None | 60–83 | 80–96（均 90.05） |
| 44 | mar | 861 | AcousticGrandPiano ([0]) | [0] | None | 60–81 | 80–96（均 90.05） |
| 45 | hp | 860 | OrchestralHarp ([46]) | [10] | None | 55–74 | 40–112（均 76.63） |
| 46 | cel | 861 | AcousticGrandPiano ([0]) | [0] | None | 79–102 | 40–112（均 76.67） |
| 56 | vn1 | 6011 | Violin ([40]) | [11] | None | 71–95 | 40–124（均 80.9） |
| 57 | vn2 | 2246 | Violin ([40]) | [11] | None | 71–83 | 80–124（均 90.23） |
| 58 | va | 834 | Viola ([41]) | [12] | None | 52–79 | 40–124（均 86.37） |
| 59 | vc | 833 | Cello ([42]) | [13] | None | 38–72 | 40–124（均 86.28） |
| 60 | cb | 737 | Contrabass ([43]) | [14] | None | 31–60 | 64–124（均 89.7） |

## 来源校验

```json
{
  "midi_sha256_expected": "52288a02723c01dcefe7f193492baa7187038d815a3919e99fce74dd25e6ae73",
  "midi_sha256_actual": "52288a02723c01dcefe7f193492baa7187038d815a3919e99fce74dd25e6ae73",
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

# 模型评分卡 · 丝路行 dist（`silkroad`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/silkroad.mid`
- 时长：音频 NOT_MEASURED s / MIDI 4927.649 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：3 / 5（raw 3.426；六维 MIDI 共同核 raw 3.426；百分制 68.5/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.45 | `motif_interval_repeat_4gram`=0.7451 → 4.956 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.9126, "duration_class_entropy_norm": 0.9703} → 5.0 (w=0.25)<br>`melody_stepwise_ratio`=0.3524 → 3.216 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.14 | `harmonic_changes_per_s`=0.8302 → 3.925 (w=0.35)<br>`tonal_clarity`=0.1194 → 2.194 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1011 → 2.739 (w=0.25)<br>`harmonic_segment_cv`=0.6079 → 3.576 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 2 | 1.89 | `tempo_stability_cv`=0.4925 → 1.6 (w=0.35)<br>`event_density_per_s`=14.526 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.68 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 17.445, "poly_p95": 35.0, "poly_max": 71} → 1.6 (w=0.3)<br>`register_span_semitones`=31.0 → 4.388 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.38 | `velocity_arc_p95_p5`=18.84 → 4.442 (w=0.25)<br>`tempo_rubato_range_bpm`=150.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.02 | `dissonance_std`=0.0112 → 2.936 (w=0.1)<br>`pitch_range_span`=31.0 → 4.05 (w=0.15)<br>`velocity_arc_p95_p5`=18.84 → 4.442 (w=0.15)<br>`tempo_rubato_range_bpm`=150.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 3 | 3.43 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.445, "harmonic_direction": 3.143, "rhythmic_groove": 1.891, "orchestration_balance": 2.677, "dynamics_breath": 4.379, "emotion_communication": 4.023} → 3.426 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.176；套路化指数 0.456；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0188,
  "eight_bar_near_loop_ratio": 0.7311,
  "eight_bar_block_count": 213,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 8,
      "block_b_1based": 14,
      "cosine": 1.0
    },
    {
      "block_a_1based": 166,
      "block_b_1based": 175,
      "cosine": 1.0
    },
    {
      "block_a_1based": 176,
      "block_b_1based": 179,
      "cosine": 1.0
    },
    {
      "block_a_1based": 186,
      "block_b_1based": 195,
      "cosine": 1.0
    },
    {
      "block_a_1based": 9,
      "block_b_1based": 22,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 13,
      "block_b_1based": 26,
      "cosine": 0.9996
    },
    {
      "block_a_1based": 114,
      "block_b_1based": 120,
      "cosine": 0.9965
    },
    {
      "block_a_1based": 134,
      "block_b_1based": 146,
      "cosine": 0.9954
    }
  ],
  "bass_root_top_share": 0.1898,
  "bass_root_adjacent_repeat_rate": 0.1508,
  "rhythm_bar_pattern_repeat_rate": 0.9506,
  "rhythm_bar_4gram_repeat_rate": 0.8499,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.4096,
    "bigram_commonness": 0.2902,
    "trigram_coverage": 0.6883,
    "bar_chord_root_count": 1633,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>4",
        "own_count": 112,
        "other_corpus_count": 992
      },
      {
        "bigram_pc": "4>2",
        "own_count": 70,
        "other_corpus_count": 379
      },
      {
        "bigram_pc": "9>2",
        "own_count": 69,
        "other_corpus_count": 514
      },
      {
        "bigram_pc": "2>2",
        "own_count": 63,
        "other_corpus_count": 380
      },
      {
        "bigram_pc": "4>6",
        "own_count": 55,
        "other_corpus_count": 493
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
| MIDI 速度图 | 5 个速度事件；48.0–198.0 BPM，中位 88.0，CV 0.4925 |
| 音符/声部 | 71580 音符，密度 14.526/s；51 个有声部；复音均值/p95/max = 17.445/35.0/71 |
| 旋律 | 主奏轨 40（106 音）；级进占比 0.3524；音程 4-gram 重复 0.7451；节奏重复 0.9126（时值熵 0.9703）；分句留白 4 次/4550.68s |
| 和声 | 变化 4091 次，0.8302/s；平均段长 1.204s，段长 CV 0.6079；调性清晰度 0.1194（熵 3.1571 bit）；低音四五度进行 0.1011 |
| 力度/张力 | 小节力度弧 p95-p5 18.84；刺耳音程比例均值/波动 0.0009/0.0112；p5–p95 音域 [52.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 1416 | AcousticGrandPiano ([0]) | [0] | None | 78–103 | 64–124（均 93.08） |
| 2 | fl1 | 6233 | Flute ([73]) | [1] | None | 71–83 | 64–124（均 93.44） |
| 3 | fl2 | 6233 | Flute ([73]) | [1] | None | 71–83 | 64–124（均 93.44） |
| 4 | fl3 | 629 | Flute ([73]) | [1] | None | 61–88 | 80–124（均 93.85） |
| 5 | fl4 | 629 | Flute ([73]) | [1] | None | 61–88 | 80–124（均 93.85） |
| 6 | ob1 | 6233 | Oboe ([68]) | [2] | None | 71–83 | 64–124（均 93.44） |
| 7 | ob2 | 6233 | Oboe ([68]) | [2] | None | 71–83 | 64–124（均 93.44） |
| 8 | ob3 | 629 | Oboe ([68]) | [2] | None | 61–88 | 80–124（均 93.85） |
| 9 | ob4 | 629 | Oboe ([68]) | [2] | None | 61–88 | 80–124（均 93.85） |
| 10 | eh | 629 | AcousticGrandPiano ([0]) | [0] | None | 57–80 | 80–124（均 93.85） |
| 11 | ebcl | 629 | AcousticGrandPiano ([0]) | [0] | None | 61–85 | 80–124（均 93.85） |
| 12 | cl1 | 6488 | Clarinet ([71]) | [3] | None | 71–83 | 64–124（均 93.54） |
| 13 | cl2 | 6233 | Clarinet ([71]) | [3] | None | 71–83 | 64–124（均 93.44） |
| 14 | cl3 | 629 | Clarinet ([71]) | [3] | None | 57–84 | 80–124（均 93.85） |
| 15 | cl4 | 629 | Clarinet ([71]) | [3] | None | 57–84 | 80–124（均 93.85） |
| 16 | bcl | 629 | AcousticGrandPiano ([0]) | [0] | None | 38–66 | 80–124（均 93.85） |
| 17 | fg1 | 1416 | AcousticGrandPiano ([0]) | [0] | None | 42–74 | 64–124（均 93.08） |
| 18 | fg2 | 1416 | AcousticGrandPiano ([0]) | [0] | None | 42–74 | 64–124（均 93.08） |
| 19 | fg3 | 629 | AcousticGrandPiano ([0]) | [0] | None | 38–66 | 80–124（均 93.85） |
| 20 | fg4 | 629 | AcousticGrandPiano ([0]) | [0] | None | 36–68 | 80–124（均 93.85） |
| 21 | cfg | 629 | AcousticGrandPiano ([0]) | [0] | None | 24–54 | 80–124（均 93.85） |
| 22 | hn1 | 619 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 98.46） |
| 23 | hn2 | 619 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 98.46） |
| 24 | hn3 | 619 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 98.46） |
| 25 | hn4 | 619 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 98.46） |
| 26 | tp1 | 474 | Trumpet ([56]) | [5] | None | 69–81 | 96–124（均 104.1） |
| 27 | tp2 | 474 | Trumpet ([56]) | [5] | None | 69–81 | 96–124（均 104.1） |
| 28 | tp3 | 473 | Trumpet ([56]) | [5] | None | 68–81 | 96–124（均 104.12） |
| 29 | tp4 | 473 | Trumpet ([56]) | [5] | None | 68–81 | 96–124（均 104.12） |
| 30 | tbn1 | 467 | Trombone ([57]) | [6] | None | 47–62 | 96–124（均 104.07） |
| 31 | tbn2 | 467 | Trombone ([57]) | [6] | None | 47–62 | 96–124（均 104.07） |
| 32 | tbn3 | 467 | Trombone ([57]) | [6] | None | 47–62 | 96–124（均 104.07） |
| 33 | tba | 168 | program_58 ([58]) | [7] | None | 30–55 | 80–124（均 99.83） |
| 34 | timp | 1440 | program_47 ([47]) | [8] | None | 38–59 | 64–124（均 92.59） |
| 35 | sd | 284 | AcousticGrandPiano ([0]) | [0] | None | 51–76 | 96–124（均 98.23） |
| 36 | bd | 284 | AcousticGrandPiano ([0]) | [0] | None | 51–76 | 96–124（均 98.23） |
| 37 | cym | 284 | AcousticGrandPiano ([0]) | [0] | None | 51–76 | 96–124（均 98.23） |
| 38 | tri | 284 | AcousticGrandPiano ([0]) | [0] | None | 51–76 | 96–124（均 98.23） |
| 39 | tam | 284 | AcousticGrandPiano ([0]) | [0] | None | 51–76 | 96–124（均 98.23） |
| 40 | glock | 106 | AcousticGrandPiano ([0]) | [0] | None | 91–107 | 64–124（均 103.17） |
| 41 | xylo | 114 | AcousticGrandPiano ([0]) | [0] | None | 78–93 | 64–124（均 100.42） |
| 42 | tb | 114 | Trombone ([57]) | [6] | None | 54–69 | 64–124（均 100.42） |
| 43 | vib | 114 | AcousticGrandPiano ([0]) | [0] | None | 59–81 | 64–124（均 100.42） |
| 44 | mar | 114 | AcousticGrandPiano ([0]) | [0] | None | 59–81 | 64–124（均 100.42） |
| 45 | hp | 106 | OrchestralHarp ([46]) | [10] | None | 54–74 | 64–124（均 103.17） |
| 46 | cel | 98 | AcousticGrandPiano ([0]) | [0] | None | 78–93 | 96–124（均 106.37） |
| 56 | vn1 | 6298 | Violin ([40]) | [11] | None | 71–83 | 64–124（均 93.13） |
| 57 | vn2 | 3242 | Violin ([40]) | [11] | None | 55–88 | 52–124（均 91.63） |
| 58 | va | 1068 | Viola ([41]) | [12] | None | 48–80 | 52–124（均 81.0） |
| 59 | vc | 1068 | Cello ([42]) | [13] | None | 38–78 | 52–124（均 81.0） |
| 60 | cb | 890 | Contrabass ([43]) | [14] | None | 30–61 | 64–124（均 92.73） |

## 来源校验

```json
{
  "midi_sha256_expected": "33767d41ccf8f1c971666bbf8c2e5c9b58dd61be3fea8e61d87f5479050256e7",
  "midi_sha256_actual": "33767d41ccf8f1c971666bbf8c2e5c9b58dd61be3fea8e61d87f5479050256e7",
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

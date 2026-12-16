# 模型评分卡 · 节气八阕 dist（`jieqi`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/jieqi.mid`
- 时长：音频 NOT_MEASURED s / MIDI 4385.993 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.625；六维 MIDI 共同核 raw 3.625；百分制 72.5/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.66 | `motif_interval_repeat_4gram`=1.0 → 5.0 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.9888, "duration_class_entropy_norm": 1.0} → 5.0 (w=0.25)<br>`melody_stepwise_ratio`=0.449 → 3.86 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.66 | `harmonic_changes_per_s`=0.8347 → 3.913 (w=0.35)<br>`tonal_clarity`=0.3602 → 4.341 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.0913 → 2.687 (w=0.25)<br>`harmonic_segment_cv`=0.6065 → 3.58 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 2 | 1.95 | `tempo_stability_cv`=0.438 → 1.6 (w=0.35)<br>`event_density_per_s`=13.088 → 2.552 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.68 | `part_count`=50 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 15.519, "poly_p95": 29.0, "poly_max": 43} → 1.6 (w=0.3)<br>`register_span_semitones`=31.0 → 4.388 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.69 | `velocity_arc_p95_p5`=54.34 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=104.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.11 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=31.0 → 4.05 (w=0.15)<br>`velocity_arc_p95_p5`=54.34 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=104.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.62 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.658, "harmonic_direction": 3.664, "rhythmic_groove": 1.946, "orchestration_balance": 2.677, "dynamics_breath": 4.689, "emotion_communication": 4.114} → 3.625 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.822；套路化指数 0.545；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0063,
  "eight_bar_near_loop_ratio": 0.8726,
  "eight_bar_block_count": 158,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 73,
      "block_b_1based": 82,
      "cosine": 1.0
    },
    {
      "block_a_1based": 2,
      "block_b_1based": 7,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 3,
      "block_b_1based": 8,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 9,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 69,
      "block_b_1based": 78,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 120,
      "block_b_1based": 125,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 122,
      "block_b_1based": 127,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 1,
      "block_b_1based": 6,
      "cosine": 0.9998
    }
  ],
  "bass_root_top_share": 0.2774,
  "bass_root_adjacent_repeat_rate": 0.1292,
  "rhythm_bar_pattern_repeat_rate": 0.9738,
  "rhythm_bar_4gram_repeat_rate": 0.7995,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5909,
    "bigram_commonness": 0.4155,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 1215,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>4",
        "own_count": 148,
        "other_corpus_count": 956
      },
      {
        "bigram_pc": "11>2",
        "own_count": 104,
        "other_corpus_count": 432
      },
      {
        "bigram_pc": "4>6",
        "own_count": 76,
        "other_corpus_count": 472
      },
      {
        "bigram_pc": "2>2",
        "own_count": 76,
        "other_corpus_count": 367
      },
      {
        "bigram_pc": "4>11",
        "own_count": 67,
        "other_corpus_count": 254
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
| MIDI 速度图 | 8 个速度事件；48.0–152.0 BPM，中位 71.0，CV 0.438 |
| 音符/声部 | 57403 音符，密度 13.088/s；50 个有声部；复音均值/p95/max = 15.519/29.0/43 |
| 旋律 | 主奏轨 40（540 音）；级进占比 0.449；音程 4-gram 重复 1.0；节奏重复 0.9888（时值熵 1.0）；分句留白 2 次/1155.13s |
| 和声 | 变化 3661 次，0.8347/s；平均段长 1.198s，段长 CV 0.6065；调性清晰度 0.3602（熵 2.2935 bit）；低音四五度进行 0.0913 |
| 力度/张力 | 小节力度弧 p95-p5 54.34；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [52.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 720 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 64–80（均 72.0） |
| 2 | fl1 | 5390 | Flute ([73]) | [1] | None | 71–83 | 40–112（均 69.49） |
| 3 | fl2 | 2925 | Flute ([73]) | [1] | None | 71–83 | 64–80（均 72.37） |
| 4 | fl3 | 180 | Flute ([73]) | [1] | None | 66–86 | 80–80（均 80.0） |
| 5 | fl4 | 180 | Flute ([73]) | [1] | None | 66–86 | 80–80（均 80.0） |
| 6 | ob1 | 5220 | Oboe ([68]) | [2] | None | 71–83 | 40–96（均 68.1） |
| 7 | ob2 | 2925 | Oboe ([68]) | [2] | None | 71–83 | 64–80（均 72.37） |
| 8 | ob3 | 180 | Oboe ([68]) | [2] | None | 62–83 | 80–80（均 80.0） |
| 9 | ob4 | 180 | Oboe ([68]) | [2] | None | 62–83 | 80–80（均 80.0） |
| 10 | eh | 180 | AcousticGrandPiano ([0]) | [0] | None | 57–78 | 80–80（均 80.0） |
| 11 | ebcl | 180 | AcousticGrandPiano ([0]) | [0] | None | 62–83 | 80–80（均 80.0） |
| 12 | cl1 | 5220 | Clarinet ([71]) | [3] | None | 71–83 | 40–96（均 68.1） |
| 13 | cl2 | 2925 | Clarinet ([71]) | [3] | None | 71–83 | 64–80（均 72.37） |
| 14 | cl3 | 180 | Clarinet ([71]) | [3] | None | 57–78 | 80–80（均 80.0） |
| 15 | cl4 | 180 | Clarinet ([71]) | [3] | None | 57–78 | 80–80（均 80.0） |
| 16 | bcl | 180 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 80–80（均 80.0） |
| 17 | fg1 | 1260 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 40–96（均 68.0） |
| 18 | fg2 | 720 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 64–80（均 72.0） |
| 19 | fg3 | 180 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 80–80（均 80.0） |
| 20 | fg4 | 492 | AcousticGrandPiano ([0]) | [0] | None | 45–66 | 40–80（均 63.22） |
| 21 | cfg | 180 | AcousticGrandPiano ([0]) | [0] | None | 33–54 | 80–80（均 80.0） |
| 22 | hn1 | 2295 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–112（均 96.0） |
| 23 | hn2 | 2295 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–112（均 96.0） |
| 24 | hn3 | 2295 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–112（均 96.0） |
| 25 | hn4 | 2295 | FrenchHorn ([60]) | [4] | None | 66–76 | 80–112（均 96.0） |
| 26 | tp1 | 595 | Trumpet ([56]) | [5] | None | 71–81 | 112–112（均 112.0） |
| 27 | tp2 | 595 | Trumpet ([56]) | [5] | None | 71–81 | 112–112（均 112.0） |
| 28 | tp3 | 595 | Trumpet ([56]) | [5] | None | 69–81 | 112–112（均 112.0） |
| 29 | tp4 | 595 | Trumpet ([56]) | [5] | None | 69–81 | 112–112（均 112.0） |
| 30 | tbn1 | 579 | Trombone ([57]) | [6] | None | 47–62 | 112–112（均 112.0） |
| 31 | tbn2 | 579 | Trombone ([57]) | [6] | None | 47–62 | 112–112（均 112.0） |
| 32 | tbn3 | 579 | Trombone ([57]) | [6] | None | 47–62 | 112–112（均 112.0） |
| 33 | tba | 1034 | program_58 ([58]) | [7] | None | 30–54 | 80–112（均 96.0） |
| 34 | timp | 1020 | program_47 ([47]) | [8] | None | 38–59 | 80–96（均 93.18） |
| 35 | sd | 500 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 80–96（均 91.52） |
| 36 | bd | 500 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 80–96（均 91.52） |
| 37 | cym | 500 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 80–96（均 91.52） |
| 38 | tri | 500 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 80–96（均 91.52） |
| 39 | tam | 500 | AcousticGrandPiano ([0]) | [0] | None | 57–76 | 80–96（均 91.52） |
| 40 | glock | 540 | AcousticGrandPiano ([0]) | [0] | None | 93–107 | 96–96（均 96.0） |
| 41 | xylo | 540 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 96–96（均 96.0） |
| 42 | tb | 540 | Trombone ([57]) | [6] | None | 57–78 | 96–96（均 96.0） |
| 43 | vib | 540 | AcousticGrandPiano ([0]) | [0] | None | 62–83 | 96–96（均 96.0） |
| 44 | mar | 540 | AcousticGrandPiano ([0]) | [0] | None | 62–81 | 96–96（均 96.0） |
| 45 | hp | 540 | OrchestralHarp ([46]) | [10] | None | 54–74 | 40–64（均 52.0） |
| 46 | cel | 540 | AcousticGrandPiano ([0]) | [0] | None | 81–102 | 40–64（均 52.0） |
| 56 | vn1 | 4375 | Violin ([40]) | [11] | None | 71–83 | 40–112（均 63.67） |
| 58 | va | 648 | Viola ([41]) | [12] | None | 57–78 | 40–80（均 63.33） |
| 59 | vc | 648 | Cello ([42]) | [13] | None | 50–71 | 40–80（均 63.33） |
| 60 | cb | 324 | Contrabass ([43]) | [14] | None | 38–59 | 52–80（均 70.67） |

## 来源校验

```json
{
  "midi_sha256_expected": "f12147d79f0bbc1fe64ce0f82c4a397ab7dc0579e772e288022b3c80cdb4dd8f",
  "midi_sha256_actual": "f12147d79f0bbc1fe64ce0f82c4a397ab7dc0579e772e288022b3c80cdb4dd8f",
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

# 模型评分卡 · 电 dist（`electro`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/electro.mid`
- 时长：音频 NOT_MEASURED s / MIDI 1292.142 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：3 / 5（raw 3.473；六维 MIDI 共同核 raw 3.473；百分制 69.5/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.78 | `motif_interval_repeat_4gram`=0.3636 → 4.054 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.3333 → 3.066 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.62 | `harmonic_changes_per_s`=0.8676 → 3.831 (w=0.35)<br>`tonal_clarity`=0.2768 → 3.714 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1805 → 3.163 (w=0.25)<br>`harmonic_segment_cv`=0.5571 → 3.743 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.61 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=26.912 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.71 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 21.776, "poly_p95": 41.0, "poly_max": 65} → 1.6 (w=0.3)<br>`register_span_semitones`=33.0 → 4.513 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.45 | `velocity_arc_p95_p5`=10.43 → 3.65 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.66 | `dissonance_std`=0.0393 → 3.65 (w=0.1)<br>`pitch_range_span`=33.0 → 4.15 (w=0.15)<br>`velocity_arc_p95_p5`=10.43 → 3.65 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 3 | 3.47 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 3.784, "harmonic_direction": 3.622, "rhythmic_groove": 3.609, "orchestration_balance": 2.71, "dynamics_breath": 3.45, "emotion_communication": 3.664} → 3.473 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.891；套路化指数 0.527；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0263,
  "eight_bar_near_loop_ratio": 0.9333,
  "eight_bar_block_count": 76,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 38,
      "block_b_1based": 44,
      "cosine": 1.0
    },
    {
      "block_a_1based": 53,
      "block_b_1based": 59,
      "cosine": 1.0
    },
    {
      "block_a_1based": 42,
      "block_b_1based": 45,
      "cosine": 0.9991
    },
    {
      "block_a_1based": 40,
      "block_b_1based": 48,
      "cosine": 0.9991
    },
    {
      "block_a_1based": 41,
      "block_b_1based": 49,
      "cosine": 0.9991
    },
    {
      "block_a_1based": 47,
      "block_b_1based": 50,
      "cosine": 0.9987
    },
    {
      "block_a_1based": 2,
      "block_b_1based": 4,
      "cosine": 0.9969
    },
    {
      "block_a_1based": 4,
      "block_b_1based": 5,
      "cosine": 0.9969
    }
  ],
  "bass_root_top_share": 0.267,
  "bass_root_adjacent_repeat_rate": 0.1013,
  "rhythm_bar_pattern_repeat_rate": 0.9088,
  "rhythm_bar_4gram_repeat_rate": 0.6633,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5718,
    "bigram_commonness": 0.3883,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 603,
    "top_shared_bigrams": [
      {
        "bigram_pc": "4>6",
        "own_count": 62,
        "other_corpus_count": 486
      },
      {
        "bigram_pc": "2>4",
        "own_count": 58,
        "other_corpus_count": 1046
      },
      {
        "bigram_pc": "11>2",
        "own_count": 45,
        "other_corpus_count": 491
      },
      {
        "bigram_pc": "6>9",
        "own_count": 42,
        "other_corpus_count": 329
      },
      {
        "bigram_pc": "11>4",
        "own_count": 36,
        "other_corpus_count": 293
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
| MIDI 速度图 | 1 个速度事件；112.0–112.0 BPM，中位 112.0，CV 0.0 |
| 音符/声部 | 34774 音符，密度 26.912/s；51 个有声部；复音均值/p95/max = 21.776/41.0/65 |
| 旋律 | 主奏轨 46（70 音）；级进占比 0.3333；音程 4-gram 重复 0.3636；节奏重复 1.0（时值熵 0.0）；分句留白 0 次/0.0s |
| 和声 | 变化 1121 次，0.8676/s；平均段长 1.152s，段长 CV 0.5571；调性清晰度 0.2768（熵 2.5927 bit）；低音四五度进行 0.1805 |
| 力度/张力 | 小节力度弧 p95-p5 10.43；刺耳音程比例均值/波动 0.0275/0.0393；p5–p95 音域 [50.0, 83.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 410 | AcousticGrandPiano ([0]) | [0] | None | 78–102 | 96–96（均 96.0） |
| 2 | fl1 | 1741 | Flute ([73]) | [1] | None | 71–83 | 96–96（均 96.0） |
| 3 | fl2 | 1741 | Flute ([73]) | [1] | None | 71–83 | 96–96（均 96.0） |
| 4 | fl3 | 72 | Flute ([73]) | [1] | None | 64–86 | 96–96（均 96.0） |
| 5 | fl4 | 72 | Flute ([73]) | [1] | None | 64–86 | 96–96（均 96.0） |
| 6 | ob1 | 1741 | Oboe ([68]) | [2] | None | 71–83 | 96–96（均 96.0） |
| 7 | ob2 | 1741 | Oboe ([68]) | [2] | None | 71–83 | 96–96（均 96.0） |
| 8 | ob3 | 72 | Oboe ([68]) | [2] | None | 64–83 | 96–96（均 96.0） |
| 9 | ob4 | 72 | Oboe ([68]) | [2] | None | 64–83 | 96–96（均 96.0） |
| 10 | eh | 72 | AcousticGrandPiano ([0]) | [0] | None | 59–78 | 96–96（均 96.0） |
| 11 | ebcl | 72 | AcousticGrandPiano ([0]) | [0] | None | 64–83 | 96–96（均 96.0） |
| 12 | cl1 | 1741 | Clarinet ([71]) | [3] | None | 71–83 | 96–96（均 96.0） |
| 13 | cl2 | 1741 | Clarinet ([71]) | [3] | None | 71–83 | 96–96（均 96.0） |
| 14 | cl3 | 72 | Clarinet ([71]) | [3] | None | 59–78 | 96–96（均 96.0） |
| 15 | cl4 | 72 | Clarinet ([71]) | [3] | None | 59–78 | 96–96（均 96.0） |
| 16 | bcl | 72 | AcousticGrandPiano ([0]) | [0] | None | 47–66 | 96–96（均 96.0） |
| 17 | fg1 | 410 | AcousticGrandPiano ([0]) | [0] | None | 42–66 | 96–96（均 96.0） |
| 18 | fg2 | 410 | AcousticGrandPiano ([0]) | [0] | None | 42–66 | 96–96（均 96.0） |
| 19 | fg3 | 72 | AcousticGrandPiano ([0]) | [0] | None | 47–66 | 96–96（均 96.0） |
| 20 | fg4 | 72 | AcousticGrandPiano ([0]) | [0] | None | 47–66 | 96–96（均 96.0） |
| 21 | cfg | 72 | AcousticGrandPiano ([0]) | [0] | None | 35–54 | 96–96（均 96.0） |
| 22 | hn1 | 1231 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 23 | hn2 | 1231 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 24 | hn3 | 1231 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 25 | hn4 | 1231 | FrenchHorn ([60]) | [4] | None | 66–76 | 96–96（均 96.0） |
| 26 | tp1 | 551 | Trumpet ([56]) | [5] | None | 71–81 | 96–96（均 96.0） |
| 27 | tp2 | 551 | Trumpet ([56]) | [5] | None | 71–81 | 96–96（均 96.0） |
| 28 | tp3 | 551 | Trumpet ([56]) | [5] | None | 69–81 | 96–96（均 96.0） |
| 29 | tp4 | 551 | Trumpet ([56]) | [5] | None | 69–81 | 96–96（均 96.0） |
| 30 | tbn1 | 535 | Trombone ([57]) | [6] | None | 47–62 | 96–96（均 96.0） |
| 31 | tbn2 | 535 | Trombone ([57]) | [6] | None | 47–62 | 96–96（均 96.0） |
| 32 | tbn3 | 535 | Trombone ([57]) | [6] | None | 47–62 | 96–96（均 96.0） |
| 33 | tba | 544 | program_58 ([58]) | [7] | None | 26–54 | 96–96（均 96.0） |
| 34 | timp | 530 | program_47 ([47]) | [8] | None | 38–59 | 96–96（均 96.0） |
| 35 | sd | 200 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 96–96（均 96.0） |
| 36 | bd | 200 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 96–96（均 96.0） |
| 37 | cym | 200 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 96–96（均 96.0） |
| 38 | tri | 200 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 96–96（均 96.0） |
| 39 | tam | 200 | AcousticGrandPiano ([0]) | [0] | None | 54–76 | 96–96（均 96.0） |
| 45 | hp | 70 | OrchestralHarp ([46]) | [10] | None | 52–74 | 96–96（均 96.0） |
| 46 | cel | 70 | AcousticGrandPiano ([0]) | [0] | None | 83–102 | 96–96（均 96.0） |
| 47 | ep | 3400 | AcousticGrandPiano ([0]) | [0] | None | 59–78 | 80–96（均 82.89） |
| 48 | eg | 1516 | AcousticGrandPiano ([0]) | [0] | None | 71–83 | 96–96（均 96.0） |
| 49 | eb | 1309 | AcousticGrandPiano ([0]) | [0] | None | 38–54 | 80–96（均 83.13） |
| 50 | ro | 778 | AcousticGrandPiano ([0]) | [0] | None | 62–83 | 80–96（均 83.7） |
| 51 | tqp | 500 | AcousticGrandPiano ([0]) | [0] | None | 78–102 | 96–96（均 96.0） |
| 56 | vn1 | 2251 | Violin ([40]) | [11] | None | 71–83 | 96–96（均 96.0） |
| 57 | vn2 | 687 | Violin ([40]) | [11] | None | 71–83 | 96–96（均 96.0） |
| 58 | va | 306 | Viola ([41]) | [12] | None | 57–78 | 96–96（均 96.0） |
| 59 | vc | 306 | Cello ([42]) | [13] | None | 50–71 | 96–96（均 96.0） |
| 60 | cb | 234 | Contrabass ([43]) | [14] | None | 30–59 | 96–96（均 96.0） |

## 来源校验

```json
{
  "midi_sha256_expected": "62b6e9e9ed70760ab73e28e9cd8f649c8e74402aa0b155d9a996ea8f35c897f2",
  "midi_sha256_actual": "62b6e9e9ed70760ab73e28e9cd8f649c8e74402aa0b155d9a996ea8f35c897f2",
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

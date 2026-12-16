# 模型评分卡 · 衍 dist（`yan`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/yan.mid`
- 时长：音频 NOT_MEASURED s / MIDI 1757.855 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.733；六维 MIDI 共同核 raw 3.733；百分制 74.7/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.24 | `motif_interval_repeat_4gram`=0.8522 → 5.0 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.347 → 3.176 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.45 | `harmonic_changes_per_s`=1.02 → 3.45 (w=0.35)<br>`tonal_clarity`=0.2905 → 3.824 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.115 → 2.813 (w=0.25)<br>`harmonic_segment_cv`=0.5199 → 3.867 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.61 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=27.34 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.73 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 23.163, "poly_p95": 56.0, "poly_max": 68} → 1.6 (w=0.3)<br>`register_span_semitones`=34.0 → 4.575 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.20 | `velocity_arc_p95_p5`=74.73 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.17 | `dissonance_std`=0.0876 → 4.351 (w=0.1)<br>`pitch_range_span`=34.0 → 4.2 (w=0.15)<br>`velocity_arc_p95_p5`=74.73 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.73 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.243, "harmonic_direction": 3.447, "rhythmic_groove": 3.609, "orchestration_balance": 2.727, "dynamics_breath": 4.2, "emotion_communication": 4.173} → 3.733 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 2.975；套路化指数 0.506；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0,
  "eight_bar_near_loop_ratio": 0.8947,
  "eight_bar_block_count": 77,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 31,
      "block_b_1based": 67,
      "cosine": 0.9977
    },
    {
      "block_a_1based": 31,
      "block_b_1based": 61,
      "cosine": 0.9975
    },
    {
      "block_a_1based": 36,
      "block_b_1based": 63,
      "cosine": 0.9946
    },
    {
      "block_a_1based": 1,
      "block_b_1based": 16,
      "cosine": 0.9935
    },
    {
      "block_a_1based": 23,
      "block_b_1based": 38,
      "cosine": 0.9932
    },
    {
      "block_a_1based": 28,
      "block_b_1based": 58,
      "cosine": 0.993
    },
    {
      "block_a_1based": 35,
      "block_b_1based": 50,
      "cosine": 0.9927
    },
    {
      "block_a_1based": 60,
      "block_b_1based": 66,
      "cosine": 0.9927
    }
  ],
  "bass_root_top_share": 0.3756,
  "bass_root_adjacent_repeat_rate": 0.1091,
  "rhythm_bar_pattern_repeat_rate": 0.8685,
  "rhythm_bar_4gram_repeat_rate": 0.5237,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5357,
    "bigram_commonness": 0.3501,
    "trigram_coverage": 0.9688,
    "bar_chord_root_count": 615,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>4",
        "own_count": 79,
        "other_corpus_count": 1025
      },
      {
        "bigram_pc": "4>7",
        "own_count": 44,
        "other_corpus_count": 294
      },
      {
        "bigram_pc": "0>2",
        "own_count": 37,
        "other_corpus_count": 311
      },
      {
        "bigram_pc": "9>2",
        "own_count": 34,
        "other_corpus_count": 549
      },
      {
        "bigram_pc": "4>0",
        "own_count": 33,
        "other_corpus_count": 130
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
| 音符/声部 | 48059 音符，密度 27.34/s；51 个有声部；复音均值/p95/max = 23.163/56.0/68 |
| 旋律 | 主奏轨 40（586 音）；级进占比 0.347；音程 4-gram 重复 0.8522；节奏重复 1.0（时值熵 0.0）；分句留白 1 次/167.14s |
| 和声 | 变化 1793 次，1.02/s；平均段长 0.98s，段长 CV 0.5199；调性清晰度 0.2905（熵 2.5436 bit）；低音四五度进行 0.115 |
| 力度/张力 | 小节力度弧 p95-p5 74.73；刺耳音程比例均值/波动 0.0367/0.0876；p5–p95 音域 [50.0, 84.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 538 | AcousticGrandPiano ([0]) | [0] | None | 81–103 | 40–124（均 96.25） |
| 2 | fl1 | 3266 | Flute ([73]) | [1] | None | 72–81 | 40–124（均 82.86） |
| 3 | fl2 | 2276 | Flute ([73]) | [1] | None | 72–81 | 40–124（均 96.28） |
| 4 | fl3 | 156 | Flute ([73]) | [1] | None | 69–86 | 96–124（均 112.62） |
| 5 | fl4 | 156 | Flute ([73]) | [1] | None | 69–86 | 96–124（均 112.62） |
| 6 | ob1 | 3266 | Oboe ([68]) | [2] | None | 72–81 | 40–124（均 82.86） |
| 7 | ob2 | 2276 | Oboe ([68]) | [2] | None | 72–81 | 40–124（均 96.28） |
| 8 | ob3 | 156 | Oboe ([68]) | [2] | None | 69–84 | 96–124（均 112.62） |
| 9 | ob4 | 156 | Oboe ([68]) | [2] | None | 69–84 | 96–124（均 112.62） |
| 10 | eh | 156 | AcousticGrandPiano ([0]) | [0] | None | 60–79 | 96–124（均 112.62） |
| 11 | ebcl | 156 | AcousticGrandPiano ([0]) | [0] | None | 69–84 | 96–124（均 112.62） |
| 12 | cl1 | 3266 | Clarinet ([71]) | [3] | None | 72–81 | 40–124（均 82.86） |
| 13 | cl2 | 2276 | Clarinet ([71]) | [3] | None | 72–81 | 40–124（均 96.28） |
| 14 | cl3 | 156 | Clarinet ([71]) | [3] | None | 60–79 | 96–124（均 112.62） |
| 15 | cl4 | 156 | Clarinet ([71]) | [3] | None | 60–79 | 96–124（均 112.62） |
| 16 | bcl | 156 | AcousticGrandPiano ([0]) | [0] | None | 45–64 | 96–124（均 112.62） |
| 17 | fg1 | 772 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 40–124（均 82.84） |
| 18 | fg2 | 538 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 40–124（均 96.25） |
| 19 | fg3 | 156 | AcousticGrandPiano ([0]) | [0] | None | 45–64 | 96–124（均 112.62） |
| 20 | fg4 | 294 | AcousticGrandPiano ([0]) | [0] | None | 40–49 | 52–124（均 86.61） |
| 21 | cfg | 156 | AcousticGrandPiano ([0]) | [0] | None | 40–49 | 96–124（均 112.62） |
| 22 | hn1 | 1820 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 106.03） |
| 23 | hn2 | 1820 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 106.03） |
| 24 | hn3 | 1820 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 106.03） |
| 25 | hn4 | 1820 | FrenchHorn ([60]) | [4] | None | 64–76 | 80–124（均 106.03） |
| 26 | tp1 | 1160 | Trumpet ([56]) | [5] | None | 69–81 | 112–124（均 116.29） |
| 27 | tp2 | 1160 | Trumpet ([56]) | [5] | None | 69–81 | 112–124（均 116.29） |
| 28 | tp3 | 1126 | Trumpet ([56]) | [5] | None | 67–81 | 112–124（均 116.29） |
| 29 | tp4 | 1126 | Trumpet ([56]) | [5] | None | 67–81 | 112–124（均 116.29） |
| 30 | tbn1 | 1151 | Trombone ([57]) | [6] | None | 48–62 | 112–124（均 116.31） |
| 31 | tbn2 | 1151 | Trombone ([57]) | [6] | None | 48–62 | 112–124（均 116.31） |
| 32 | tbn3 | 1151 | Trombone ([57]) | [6] | None | 48–62 | 112–124（均 116.31） |
| 33 | tba | 430 | program_58 ([58]) | [7] | None | 40–49 | 80–124（均 106.03） |
| 34 | timp | 508 | program_47 ([47]) | [8] | None | 38–57 | 96–96（均 96.0） |
| 35 | sd | 274 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–96（均 96.0） |
| 36 | bd | 274 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–96（均 96.0） |
| 37 | cym | 274 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–96（均 96.0） |
| 38 | tri | 274 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–96（均 96.0） |
| 39 | tam | 274 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–96（均 96.0） |
| 40 | glock | 586 | AcousticGrandPiano ([0]) | [0] | None | 91–108 | 96–96（均 96.0） |
| 41 | xylo | 586 | AcousticGrandPiano ([0]) | [0] | None | 79–100 | 96–96（均 96.0） |
| 42 | tb | 586 | Trombone ([57]) | [6] | None | 55–76 | 96–96（均 96.0） |
| 43 | vib | 586 | AcousticGrandPiano ([0]) | [0] | None | 60–81 | 96–96（均 96.0） |
| 44 | mar | 586 | AcousticGrandPiano ([0]) | [0] | None | 60–81 | 96–96（均 96.0） |
| 45 | hp | 586 | OrchestralHarp ([46]) | [10] | None | 52–74 | 40–124（均 85.26） |
| 46 | cel | 586 | AcousticGrandPiano ([0]) | [0] | None | 79–100 | 40–124（均 85.26） |
| 56 | vn1 | 3470 | Violin ([40]) | [11] | None | 72–81 | 40–124（均 80.34） |
| 57 | vn2 | 1034 | Violin ([40]) | [11] | None | 72–81 | 80–124（均 104.98） |
| 58 | va | 484 | Viola ([41]) | [12] | None | 60–79 | 40–124（均 78.73） |
| 59 | vc | 484 | Cello ([42]) | [13] | None | 40–49 | 40–124（均 78.73） |
| 60 | cb | 388 | Contrabass ([43]) | [14] | None | 40–49 | 40–124（均 86.82） |

## 来源校验

```json
{
  "midi_sha256_expected": "04085b7187a3984335ab43e3bce7845e24cbec9a855d732bc30123917d7117bc",
  "midi_sha256_actual": "04085b7187a3984335ab43e3bce7845e24cbec9a855d732bc30123917d7117bc",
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

# 模型评分卡 · 协奏曲岳 dist（`yue`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/yue.mid`
- 时长：音频 NOT_MEASURED s / MIDI 1957.893 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：3 / 5（raw 3.433；六维 MIDI 共同核 raw 3.433；百分制 68.7/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.36 | `motif_interval_repeat_4gram`=0.1607 → 2.686 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.0} → 4.16 (w=0.25)<br>`melody_stepwise_ratio`=0.4237 → 3.691 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.59 | `harmonic_changes_per_s`=0.975 → 3.562 (w=0.35)<br>`tonal_clarity`=0.3574 → 4.33 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.091 → 2.685 (w=0.25)<br>`harmonic_segment_cv`=0.4929 → 3.957 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.61 | `tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=14.492 → 2.4 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.64 | `part_count`=51 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 15.315, "poly_p95": 40.0, "poly_max": 66} → 1.6 (w=0.3)<br>`register_span_semitones`=29.0 → 4.263 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.81 | `velocity_arc_p95_p5`=16.0 → 4.3 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.59 | `dissonance_std`=0.0 → 2.6 (w=0.1)<br>`pitch_range_span`=29.0 → 3.92 (w=0.15)<br>`velocity_arc_p95_p5`=16.0 → 4.3 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 3 | 3.43 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 3.356, "harmonic_direction": 3.594, "rhythmic_groove": 3.609, "orchestration_balance": 2.643, "dynamics_breath": 3.811, "emotion_communication": 3.587} → 3.433 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.053；套路化指数 0.487；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0,
  "eight_bar_near_loop_ratio": 0.7273,
  "eight_bar_block_count": 78,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 18,
      "block_b_1based": 54,
      "cosine": 0.9999
    },
    {
      "block_a_1based": 38,
      "block_b_1based": 40,
      "cosine": 0.9975
    },
    {
      "block_a_1based": 38,
      "block_b_1based": 41,
      "cosine": 0.9975
    },
    {
      "block_a_1based": 39,
      "block_b_1based": 42,
      "cosine": 0.9963
    },
    {
      "block_a_1based": 16,
      "block_b_1based": 51,
      "cosine": 0.996
    },
    {
      "block_a_1based": 12,
      "block_b_1based": 69,
      "cosine": 0.9955
    },
    {
      "block_a_1based": 51,
      "block_b_1based": 66,
      "cosine": 0.9935
    },
    {
      "block_a_1based": 10,
      "block_b_1based": 65,
      "cosine": 0.9932
    }
  ],
  "bass_root_top_share": 0.2435,
  "bass_root_adjacent_repeat_rate": 0.0679,
  "rhythm_bar_pattern_repeat_rate": 0.9645,
  "rhythm_bar_4gram_repeat_rate": 0.7293,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5213,
    "bigram_commonness": 0.3161,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 620,
    "top_shared_bigrams": [
      {
        "bigram_pc": "0>2",
        "own_count": 66,
        "other_corpus_count": 282
      },
      {
        "bigram_pc": "2>4",
        "own_count": 63,
        "other_corpus_count": 1041
      },
      {
        "bigram_pc": "4>7",
        "own_count": 40,
        "other_corpus_count": 298
      },
      {
        "bigram_pc": "7>0",
        "own_count": 35,
        "other_corpus_count": 158
      },
      {
        "bigram_pc": "9>0",
        "own_count": 35,
        "other_corpus_count": 187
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
| MIDI 速度图 | 1 个速度事件；76.0–76.0 BPM，中位 76.0，CV 0.0 |
| 音符/声部 | 28374 音符，密度 14.492/s；51 个有声部；复音均值/p95/max = 15.315/40.0/66 |
| 旋律 | 主奏轨 40（60 音）；级进占比 0.4237；音程 4-gram 重复 0.1607；节奏重复 1.0（时值熵 0.0）；分句留白 0 次/0.0s |
| 和声 | 变化 1909 次，0.975/s；平均段长 1.025s，段长 CV 0.4929；调性清晰度 0.3574（熵 2.3035 bit）；低音四五度进行 0.091 |
| 力度/张力 | 小节力度弧 p95-p5 16.0；刺耳音程比例均值/波动 0.0/0.0；p5–p95 音域 [52.0, 81.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 526 | AcousticGrandPiano ([0]) | [0] | None | 81–103 | 96–124（均 97.55） |
| 2 | fl1 | 2417 | Flute ([73]) | [1] | None | 72–81 | 96–124（均 98.45） |
| 3 | fl2 | 2417 | Flute ([73]) | [1] | None | 72–81 | 96–124（均 98.45） |
| 4 | fl3 | 234 | Flute ([73]) | [1] | None | 62–86 | 96–124（均 98.05） |
| 5 | fl4 | 234 | Flute ([73]) | [1] | None | 62–86 | 96–124（均 98.05） |
| 6 | ob1 | 2417 | Oboe ([68]) | [2] | None | 72–81 | 96–124（均 98.45） |
| 7 | ob2 | 2417 | Oboe ([68]) | [2] | None | 72–81 | 96–124（均 98.45） |
| 8 | ob3 | 234 | Oboe ([68]) | [2] | None | 60–84 | 96–124（均 98.05） |
| 9 | ob4 | 234 | Oboe ([68]) | [2] | None | 60–84 | 96–124（均 98.05） |
| 10 | eh | 234 | AcousticGrandPiano ([0]) | [0] | None | 57–79 | 96–124（均 98.05） |
| 11 | ebcl | 234 | AcousticGrandPiano ([0]) | [0] | None | 60–84 | 96–124（均 98.05） |
| 12 | cl1 | 2417 | Clarinet ([71]) | [3] | None | 72–81 | 96–124（均 98.45） |
| 13 | cl2 | 2417 | Clarinet ([71]) | [3] | None | 72–81 | 96–124（均 98.45） |
| 14 | cl3 | 234 | Clarinet ([71]) | [3] | None | 57–79 | 96–124（均 98.05） |
| 15 | cl4 | 234 | Clarinet ([71]) | [3] | None | 57–79 | 96–124（均 98.05） |
| 16 | bcl | 234 | AcousticGrandPiano ([0]) | [0] | None | 45–64 | 96–124（均 98.05） |
| 17 | fg1 | 526 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 96–124（均 97.55） |
| 18 | fg2 | 526 | AcousticGrandPiano ([0]) | [0] | None | 43–64 | 96–124（均 97.55） |
| 19 | fg3 | 234 | AcousticGrandPiano ([0]) | [0] | None | 45–64 | 96–124（均 98.05） |
| 20 | fg4 | 234 | AcousticGrandPiano ([0]) | [0] | None | 45–67 | 96–124（均 98.05） |
| 21 | cfg | 223 | AcousticGrandPiano ([0]) | [0] | None | 33–52 | 96–124（均 98.15） |
| 22 | hn1 | 319 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 108.73） |
| 23 | hn2 | 319 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 108.73） |
| 24 | hn3 | 319 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 108.73） |
| 25 | hn4 | 319 | FrenchHorn ([60]) | [4] | None | 64–76 | 96–124（均 108.73） |
| 26 | tp1 | 319 | Trumpet ([56]) | [5] | None | 69–81 | 96–124（均 108.73） |
| 27 | tp2 | 319 | Trumpet ([56]) | [5] | None | 69–81 | 96–124（均 108.73） |
| 28 | tp3 | 316 | Trumpet ([56]) | [5] | None | 67–81 | 96–124（均 108.76） |
| 29 | tp4 | 316 | Trumpet ([56]) | [5] | None | 67–81 | 96–124（均 108.76） |
| 30 | tbn1 | 318 | Trombone ([57]) | [6] | None | 48–62 | 96–124（均 108.77） |
| 31 | tbn2 | 318 | Trombone ([57]) | [6] | None | 48–62 | 96–124（均 108.77） |
| 32 | tbn3 | 318 | Trombone ([57]) | [6] | None | 48–62 | 96–124（均 108.77） |
| 33 | tba | 81 | program_58 ([58]) | [7] | None | 31–55 | 96–124（均 109.14） |
| 34 | timp | 526 | program_47 ([47]) | [8] | None | 38–57 | 96–124（均 97.55） |
| 35 | sd | 44 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–124（均 108.73） |
| 36 | bd | 44 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–124（均 108.73） |
| 37 | cym | 44 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–124（均 108.73） |
| 38 | tri | 44 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–124（均 108.73） |
| 39 | tam | 44 | AcousticGrandPiano ([0]) | [0] | None | 55–76 | 96–124（均 108.73） |
| 40 | glock | 60 | AcousticGrandPiano ([0]) | [0] | None | 91–108 | 96–124（均 109.6） |
| 41 | xylo | 60 | AcousticGrandPiano ([0]) | [0] | None | 79–100 | 96–124（均 109.6） |
| 42 | tb | 60 | Trombone ([57]) | [6] | None | 55–76 | 96–124（均 109.6） |
| 43 | vib | 60 | AcousticGrandPiano ([0]) | [0] | None | 67–81 | 96–124（均 109.6） |
| 44 | mar | 60 | AcousticGrandPiano ([0]) | [0] | None | 67–81 | 96–124（均 109.6） |
| 45 | hp | 60 | OrchestralHarp ([46]) | [10] | None | 55–74 | 96–124（均 109.6） |
| 46 | cel | 60 | AcousticGrandPiano ([0]) | [0] | None | 79–100 | 96–124（均 109.6） |
| 56 | vn1 | 2543 | Violin ([40]) | [11] | None | 72–81 | 96–124（均 98.33） |
| 57 | vn2 | 1349 | Violin ([40]) | [11] | None | 72–81 | 96–124（均 97.81） |
| 58 | va | 292 | Viola ([41]) | [12] | None | 60–79 | 96–124（均 97.15） |
| 59 | vc | 283 | Cello ([42]) | [13] | None | 48–72 | 96–124（均 97.19） |
| 60 | cb | 283 | Contrabass ([43]) | [14] | None | 36–60 | 96–124（均 97.19） |

## 来源校验

```json
{
  "midi_sha256_expected": "1f25b58b7dab3fd807eba2a497a1d4b0d45ec912bc760b348b55ece6ae9cfc67",
  "midi_sha256_actual": "1f25b58b7dab3fd807eba2a497a1d4b0d45ec912bc760b348b55ece6ae9cfc67",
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

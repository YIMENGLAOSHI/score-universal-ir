# 模型评分卡 · 未定域 v3（`weiding-v3`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`origin/v3` @ `8c36ab004521ee177eb3abb0bb6ac617373929d2`
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/weiding_v3.mid`
- 时长：音频 NOT_MEASURED s / MIDI 471.711 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.745；六维 MIDI 共同核 raw 3.745；百分制 74.9/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.92 | `motif_interval_repeat_4gram`=0.4118 → 4.247 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.6857, "duration_class_entropy_norm": 0.5985} → 4.71 (w=0.25)<br>`melody_stepwise_ratio`=0.2973 → 2.778 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.54 | `harmonic_changes_per_s`=0.5342 → 4.532 (w=0.35)<br>`tonal_clarity`=0.2111 → 3.111 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1352 → 2.921 (w=0.25)<br>`harmonic_segment_cv`=0.8077 → 2.977 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.99 | `tempo_stability_cv`=0.1135 → 3.208 (w=0.35)<br>`event_density_per_s`=12.686 → 2.619 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.79 | `part_count`=60 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 15.541, "poly_p95": 50.0, "poly_max": 53} → 1.6 (w=0.3)<br>`register_span_semitones`=48.0 → 4.8 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.69 | `velocity_arc_p95_p5`=60.7 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=26.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.54 | `dissonance_std`=0.0512 → 3.914 (w=0.1)<br>`pitch_range_span`=48.0 → 4.738 (w=0.15)<br>`velocity_arc_p95_p5`=60.7 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=26.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.75 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 3.922, "harmonic_direction": 3.541, "rhythmic_groove": 2.994, "orchestration_balance": 2.787, "dynamics_breath": 4.689, "emotion_communication": 4.54} → 3.745 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.186；套路化指数 0.454；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0556,
  "eight_bar_near_loop_ratio": 0.7059,
  "eight_bar_block_count": 18,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 1,
      "block_b_1based": 2,
      "cosine": 1.0
    },
    {
      "block_a_1based": 3,
      "block_b_1based": 4,
      "cosine": 1.0
    },
    {
      "block_a_1based": 5,
      "block_b_1based": 6,
      "cosine": 0.9998
    },
    {
      "block_a_1based": 8,
      "block_b_1based": 10,
      "cosine": 0.9996
    },
    {
      "block_a_1based": 11,
      "block_b_1based": 12,
      "cosine": 0.9996
    },
    {
      "block_a_1based": 8,
      "block_b_1based": 9,
      "cosine": 0.9989
    },
    {
      "block_a_1based": 5,
      "block_b_1based": 7,
      "cosine": 0.9969
    },
    {
      "block_a_1based": 1,
      "block_b_1based": 3,
      "cosine": 0.9942
    }
  ],
  "bass_root_top_share": 0.2517,
  "bass_root_adjacent_repeat_rate": 0.3901,
  "rhythm_bar_pattern_repeat_rate": 0.6944,
  "rhythm_bar_4gram_repeat_rate": 0.3475,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.5112,
    "bigram_commonness": 0.3017,
    "trigram_coverage": 1.0,
    "bar_chord_root_count": 143,
    "top_shared_bigrams": [
      {
        "bigram_pc": "9>9",
        "own_count": 19,
        "other_corpus_count": 242
      },
      {
        "bigram_pc": "2>2",
        "own_count": 16,
        "other_corpus_count": 427
      },
      {
        "bigram_pc": "4>4",
        "own_count": 15,
        "other_corpus_count": 290
      },
      {
        "bigram_pc": "9>4",
        "own_count": 13,
        "other_corpus_count": 326
      },
      {
        "bigram_pc": "2>7",
        "own_count": 11,
        "other_corpus_count": 230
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
| 声场 | 相关系数 None；M/S 宽度 None；L-R None dB；MIDI 声像跨轨标准差 20.74（CC10） |
| 节拍 | 音频估计 BPM None（全局 None）；周期清晰度 None；分窗 CV None；起音密度 None/s |
| MIDI 速度图 | 16 个速度事件；58.0–84.0 BPM，中位 69.0，CV 0.1135 |
| 音符/声部 | 5984 音符，密度 12.686/s；60 个有声部；复音均值/p95/max = 15.541/50.0/53 |
| 旋律 | 主奏轨 7（38 音）；级进占比 0.2973；音程 4-gram 重复 0.4118；节奏重复 0.6857（时值熵 0.5985）；分句留白 7 次/66.57s |
| 和声 | 变化 252 次，0.5342/s；平均段长 1.864s，段长 CV 0.8077；调性清晰度 0.2111（熵 2.8283 bit）；低音四五度进行 0.1352 |
| 力度/张力 | 小节力度弧 p95-p5 60.7；刺耳音程比例均值/波动 0.025/0.0512；p5–p95 音域 [38.0, 86.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | timp | 6 | program_47 ([47]) | [10] | 64.0 | 45–54 | 92–100（均 95.33） |
| 2 | sd | 175 | AcousticGrandPiano ([0]) | [9] | 70.0 | 38–38 | 36–117（均 94.22） |
| 3 | bd | 94 | AcousticGrandPiano ([0]) | [9] | 74.0 | 36–36 | 37–115（均 92.21） |
| 4 | cym | 4 | AcousticGrandPiano ([0]) | [9] | 78.0 | 49–49 | 25–92（均 55.25） |
| 5 | tri | 94 | AcousticGrandPiano ([0]) | [9] | 82.0 | 81–81 | 12–83（均 62.76） |
| 6 | tam | 2 | AcousticGrandPiano ([0]) | [9] | 86.0 | 52–52 | 62–63（均 62.5） |
| 7 | glock | 38 | program_9 ([9]) | [11] | 90.0 | 91–103 | 29–93（均 81.34） |
| 8 | xylo | 34 | program_13 ([13]) | [12] | 92.0 | 86–100 | 76–96（均 85.82） |
| 9 | tb | 6 | TubularBells ([14]) | [13] | 94.0 | 62–69 | 80–100（均 90.67） |
| 10 | vib | 244 | Vibraphone ([11]) | [14] | 96.0 | 62–77 | 30–93（均 67.43） |
| 11 | mar | 245 | program_12 ([12]) | [15] | 98.0 | 62–79 | 28–94（均 66.23） |
| 12 | hp | 32 | OrchestralHarp ([46]) | [4] | 30.0 | 69–83 | 71–86（均 80.69） |
| 13 | vn1 | 108 | Violin ([40]) | [0] | 38.0 | 69–88 | 32–117（均 85.69） |
| 14 | vn2 | 451 | Violin ([40]) | [0] | 46.0 | 69–88 | 28–111（均 79.22） |
| 15 | va | 114 | Viola ([41]) | [1] | 58.0 | 62–71 | 51–109（均 75.24） |
| 16 | vc | 112 | Cello ([42]) | [2] | 76.0 | 45–55 | 52–110（均 75.53） |
| 17 | cb | 120 | Contrabass ([43]) | [3] | 88.0 | 35–45 | 53–108（均 75.26） |
| 18 | pic1 | 34 | program_72 ([72]) | [0] | 52.0 | 86–100 | 77–96（均 86.09） |
| 19 | fl1 | 32 | Flute ([73]) | [1] | 54.0 | 69–76 | 32–119（均 79.09） |
| 20 | fl2 | 77 | Flute ([73]) | [1] | 56.0 | 69–83 | 29–95（均 74.21） |
| 21 | fl3 | 32 | Flute ([73]) | [1] | 58.0 | 67–86 | 76–93（均 85.94） |
| 22 | fl4 | 42 | Flute ([73]) | [1] | 60.0 | 71–88 | 33–95（均 75.67） |
| 23 | ob1 | 25 | Oboe ([68]) | [2] | 62.0 | 69–76 | 35–109（均 85.28） |
| 24 | ob2 | 82 | Oboe ([68]) | [2] | 64.0 | 64–81 | 29–94（均 71.95） |
| 25 | ob3 | 32 | Oboe ([68]) | [2] | 66.0 | 67–86 | 78–97（均 86.47） |
| 26 | ob4 | 40 | Oboe ([68]) | [2] | 68.0 | 69–88 | 36–93（均 78.53） |
| 27 | eh | 32 | program_69 ([69]) | [3] | 70.0 | 64–79 | 79–91（均 84.16） |
| 28 | ebcl | 32 | Clarinet ([71]) | [4] | 46.0 | 67–86 | 77–97（均 86.56） |
| 29 | cl1 | 49 | Clarinet ([71]) | [4] | 44.0 | 62–83 | 34–102（均 76.14） |
| 30 | cl2 | 451 | Clarinet ([71]) | [4] | 48.0 | 62–83 | 27–106（均 77.1） |
| 31 | cl3 | 457 | Clarinet ([71]) | [4] | 50.0 | 62–83 | 22–106（均 75.31） |
| 32 | cl4 | 72 | Clarinet ([71]) | [4] | 52.0 | 62–76 | 32–96（均 76.53） |
| 33 | bcl | 104 | Clarinet ([71]) | [4] | 40.0 | 47–57 | 53–106（均 77.16） |
| 34 | fg1 | 96 | Bassoon ([70]) | [5] | 72.0 | 47–57 | 52–106（均 77.35） |
| 35 | fg2 | 64 | Bassoon ([70]) | [5] | 74.0 | 47–58 | 68–109（均 85.59） |
| 36 | fg3 | 493 | Bassoon ([70]) | [5] | 76.0 | 45–64 | 25–111（均 76.43） |
| 37 | fg4 | 40 | Bassoon ([70]) | [5] | 78.0 | 42–52 | 81–109（均 93.17） |
| 38 | cfg | 40 | Bassoon ([70]) | [5] | 80.0 | 30–40 | 83–108（均 93.7） |
| 39 | hn1 | 114 | FrenchHorn ([60]) | [0] | 34.0 | 52–62 | 57–108（均 76.91） |
| 40 | hn2 | 82 | FrenchHorn ([60]) | [0] | 36.0 | 52–62 | 56–111（均 83.4） |
| 41 | hn3 | 40 | FrenchHorn ([60]) | [0] | 38.0 | 52–62 | 80–113（均 95.67） |
| 42 | hn4 | 4 | FrenchHorn ([60]) | [0] | 40.0 | 57–64 | 99–108（均 104.5） |
| 43 | tp1 | 76 | Trumpet ([56]) | [1] | 50.0 | 69–76 | 94–125（均 108.95） |
| 44 | tp2 | 40 | Trumpet ([56]) | [1] | 52.0 | 57–76 | 97–121（均 107.3） |
| 45 | tp3 | 42 | Trumpet ([56]) | [1] | 54.0 | 55–76 | 96–121（均 108.12） |
| 46 | tp4 | 42 | Trumpet ([56]) | [1] | 56.0 | 59–76 | 96–120（均 107.98） |
| 47 | tbn1 | 76 | Trombone ([57]) | [2] | 82.0 | 42–64 | 92–123（均 106.51） |
| 48 | tbn2 | 42 | Trombone ([57]) | [2] | 84.0 | 52–64 | 98–123（均 108.86） |
| 49 | tbn3 | 42 | Trombone ([57]) | [2] | 86.0 | 45–64 | 95–123（均 107.1） |
| 50 | tba | 40 | program_58 ([58]) | [3] | 88.0 | 30–40 | 84–110（均 95.28） |
| 51 | cel | 32 | program_8 ([8]) | [0] | 100.0 | 88–103 | 75–87（均 81.25） |
| 52 | ep | 184 | ElectricPiano1 ([4]) | [1] | 102.0 | 57–71 | 20–90（均 63.27） |
| 53 | eg | 500 | program_27 ([27]) | [2] | 104.0 | 66–88 | 18–101（均 72.17） |
| 54 | eb | 65 | ElectricBassFinger ([33]) | [3] | 106.0 | 36–50 | 26–89（均 75.22） |
| 55 | ro | 188 | program_20 ([20]) | [4] | 108.0 | 57–71 | 20–90（均 63.01） |
| 56 | tqp | 32 | program_10 ([10]) | [5] | 110.0 | 84–103 | 76–88（均 81.59） |
| 57 | sop | 18 | program_52 ([52]) | [6] | 60.0 | 69–76 | 32–122（均 86.0） |
| 58 | alt | 40 | program_52 ([52]) | [6] | 62.0 | 59–69 | 79–108（均 94.7） |
| 59 | ten | 40 | program_52 ([52]) | [6] | 66.0 | 54–64 | 83–107（均 94.42） |
| 60 | bs | 40 | program_52 ([52]) | [6] | 68.0 | 45–55 | 83–110（均 95.4） |

## 来源校验

```json
{
  "midi_sha256_expected": "50c3afa06a8f098c3770b21a7c12a9c70c01711867fb68c3c0e7da86164d0ce0",
  "midi_sha256_actual": "50c3afa06a8f098c3770b21a7c12a9c70c01711867fb68c3c0e7da86164d0ce0",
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

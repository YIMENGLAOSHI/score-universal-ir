# 模型评分卡 · 未定域v2 v2（`weiding_v2`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`WORKTREE`（当前工作树/清单登记资产）
- 来源路径：FLAC `NOT_AVAILABLE`；MIDI `dist/bloom-native/weiding_v2.mid`
- 时长：音频 NOT_MEASURED s / MIDI 471.711 s；采样：NOT_MEASURED Hz / NOT_MEASURED ch / NOT_MEASURED
- **可用维总分：4 / 5（raw 3.806；六维 MIDI 共同核 raw 3.806；百分制 76.1/100，仅为口径对照）**
- 测量覆盖：audio=False，midi=True；NOT_MEASURED 维：timbral_comfort

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MIDI_ONLY_PROXY_PARTIAL | 4 | 4.03 | `motif_interval_repeat_4gram`=0.4242 → 4.297 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.7059, "duration_class_entropy_norm": 0.569} → 4.699 (w=0.25)<br>`melody_stepwise_ratio`=0.3333 → 3.066 (w=0.3) |
| 和声方向感 `harmonic_direction` | MIDI_ONLY_PROXY_PARTIAL | 4 | 3.76 | `harmonic_changes_per_s`=0.6148 → 4.37 (w=0.35)<br>`tonal_clarity`=0.2852 → 3.782 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.2194 → 3.37 (w=0.25)<br>`harmonic_segment_cv`=0.8135 → 2.96 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MIDI_ONLY_PROXY_PARTIAL | 3 | 3.06 | `tempo_stability_cv`=0.1135 → 3.208 (w=0.35)<br>`event_density_per_s`=11.662 → 2.79 (w=0.2)<br>`beat_clarity_autocorr` → **NOT_MEASURED**（起音包络自相关周期峰强度） |
| 配器平衡 `orchestration_balance` | MIDI_ONLY_PROXY_PARTIAL | 3 | 2.78 | `part_count`=60 → 2.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 13.682, "poly_p95": 43.0, "poly_max": 47} → 1.6 (w=0.3)<br>`register_span_semitones`=46.0 → 4.783 (w=0.2)<br>`stereo_balance_realized` → **NOT_MEASURED**（音频声场指标缺失；MIDI CC10 只是意图，不替代渲染测量） |
| 音色舒适度 `timbral_comfort` | NOT_MEASURED | None | NOT_MEASURED | `air_band_6000_plus_pct` → **NOT_MEASURED**（>6kHz 能量占比（空气感代理））<br>`high_band_4000_16000_pct` → **NOT_MEASURED**（4–16kHz 能量占比）<br>`mid_band_250_4000_pct` → **NOT_MEASURED**（250–4k 能量占比）<br>`spectral_flatness` → **NOT_MEASURED**（-log10 频谱平坦度（越高越有音高结构））<br>`clipping_safety` → **NOT_MEASURED**（无音频：削波/峰值不可测量，且不使用合成器渲染补分） |
| 动态与呼吸 `dynamics_breath` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.69 | `velocity_arc_p95_p5`=54.83 → 5.0 (w=0.25)<br>`tempo_rubato_range_bpm`=26.0 → 4.3 (w=0.2)<br>`frame_dynamic_range_db` → **NOT_MEASURED**（活跃帧 RMS p95-p10）<br>`integrated_lufs` → **NOT_MEASURED**（LUFS（母带响度健康带，非越大越好））<br>`silence_frame_ratio` → **NOT_MEASURED**（低于 -50dBFS 帧占比（留白代理）） |
| 情绪传达 `emotion_communication` | MIDI_ONLY_PROXY_PARTIAL | 5 | 4.52 | `dissonance_std`=0.0489 → 3.874 (w=0.1)<br>`pitch_range_span`=46.0 → 4.692 (w=0.15)<br>`velocity_arc_p95_p5`=54.83 → 5.0 (w=0.15)<br>`tempo_rubato_range_bpm`=26.0 → 4.3 (w=0.15)<br>`arc_range_db` → **NOT_MEASURED**（8 大段 RMS 弧跨度 dB）<br>`climax_position` → **NOT_MEASURED**（最响段在全曲的相对位置） |
| 整体喜好 `overall_liking` | SYNTHETIC_PARTIAL_MEAN | 4 | 3.81 | `equal_weight_mean_of_6_available_independent_dimension_raw`={"melody_memorability": 4.028, "harmonic_direction": 3.761, "rhythmic_groove": 3.056, "orchestration_balance": 2.782, "dynamics_breath": 4.689, "emotion_communication": 4.52} → 3.806 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.157；套路化指数 0.461；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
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
      "cosine": 0.9999
    },
    {
      "block_a_1based": 8,
      "block_b_1based": 10,
      "cosine": 0.9998
    },
    {
      "block_a_1based": 11,
      "block_b_1based": 12,
      "cosine": 0.9996
    },
    {
      "block_a_1based": 8,
      "block_b_1based": 9,
      "cosine": 0.9987
    },
    {
      "block_a_1based": 6,
      "block_b_1based": 7,
      "cosine": 0.9967
    },
    {
      "block_a_1based": 1,
      "block_b_1based": 3,
      "cosine": 0.9942
    }
  ],
  "bass_root_top_share": 0.2917,
  "bass_root_adjacent_repeat_rate": 0.4336,
  "rhythm_bar_pattern_repeat_rate": 0.7014,
  "rhythm_bar_4gram_repeat_rate": 0.4043,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.4953,
    "bigram_commonness": 0.2994,
    "trigram_coverage": 0.9524,
    "bar_chord_root_count": 144,
    "top_shared_bigrams": [
      {
        "bigram_pc": "9>9",
        "own_count": 28,
        "other_corpus_count": 233
      },
      {
        "bigram_pc": "4>4",
        "own_count": 16,
        "other_corpus_count": 289
      },
      {
        "bigram_pc": "2>2",
        "own_count": 16,
        "other_corpus_count": 427
      },
      {
        "bigram_pc": "9>4",
        "own_count": 15,
        "other_corpus_count": 324
      },
      {
        "bigram_pc": "4>2",
        "own_count": 13,
        "other_corpus_count": 436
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
| 音符/声部 | 5501 音符，密度 11.662/s；60 个有声部；复音均值/p95/max = 13.682/43.0/47 |
| 旋律 | 主奏轨 45（37 音）；级进占比 0.3333；音程 4-gram 重复 0.4242；节奏重复 0.7059（时值熵 0.569）；分句留白 6 次/64.75s |
| 和声 | 变化 290 次，0.6148/s；平均段长 1.621s，段长 CV 0.8135；调性清晰度 0.2852（熵 2.5624 bit）；低音四五度进行 0.2194 |
| 力度/张力 | 小节力度弧 p95-p5 54.83；刺耳音程比例均值/波动 0.0167/0.0489；p5–p95 音域 [38.0, 84.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | pic1 | 34 | program_72 ([72]) | [5] | 52.0 | 86–100 | 77–96（均 86.09） |
| 2 | fl1 | 31 | Flute ([73]) | [6] | 54.0 | 69–76 | 35–119（均 80.52） |
| 3 | fl2 | 67 | Flute ([73]) | [7] | 56.0 | 67–83 | 27–94（均 78.39） |
| 4 | fl3 | 32 | Flute ([73]) | [8] | 58.0 | 67–86 | 80–92（均 86.31） |
| 5 | fl4 | 32 | Flute ([73]) | [10] | 60.0 | 67–86 | 78–93（均 86.53） |
| 6 | ob1 | 23 | Oboe ([68]) | [11] | 62.0 | 69–76 | 36–109（均 88.91） |
| 7 | ob2 | 68 | Oboe ([68]) | [12] | 64.0 | 64–79 | 29–93（均 77.84） |
| 8 | ob3 | 32 | Oboe ([68]) | [13] | 66.0 | 69–86 | 80–95（均 86.53） |
| 9 | ob4 | 32 | Oboe ([68]) | [14] | 68.0 | 69–86 | 78–95（均 86.31） |
| 10 | eh | 32 | program_69 ([69]) | [15] | 70.0 | 64–79 | 79–91（均 84.16） |
| 11 | sd | 99 | AcousticGrandPiano ([0]) | [9] | 70.0 | 38–38 | 127–127（均 127.0） |
| 12 | bd | 95 | AcousticGrandPiano ([0]) | [9] | 74.0 | 36–36 | 127–127（均 127.0） |
| 13 | cym | 5 | AcousticGrandPiano ([0]) | [9] | 78.0 | 49–49 | 127–127（均 127.0） |
| 14 | tri | 96 | AcousticGrandPiano ([0]) | [9] | 82.0 | 81–81 | 1–55（均 28.11） |
| 15 | tam | 2 | AcousticGrandPiano ([0]) | [9] | 86.0 | 52–52 | 127–127（均 127.0） |
| 16 | vn1 | 108 | Violin ([40]) | [0] | 38.0 | 69–88 | 33–117（均 85.74） |
| 17 | vn2 | 451 | Violin ([40]) | [1] | 46.0 | 69–86 | 20–111（均 78.35） |
| 18 | va | 114 | Viola ([41]) | [2] | 58.0 | 62–71 | 51–109（均 74.71） |
| 19 | vc | 112 | Cello ([42]) | [3] | 76.0 | 45–55 | 52–110（均 75.23） |
| 20 | cb | 120 | Contrabass ([43]) | [4] | 88.0 | 35–45 | 53–108（均 75.66） |
| 21 | ebcl | 32 | Clarinet ([71]) | [4] | 46.0 | 67–86 | 79–93（均 86.88） |
| 22 | cl1 | 49 | Clarinet ([71]) | [0] | 44.0 | 62–83 | 41–102（均 76.57） |
| 23 | cl2 | 436 | Clarinet ([71]) | [1] | 48.0 | 60–83 | 56–105（均 78.52） |
| 24 | cl3 | 463 | Clarinet ([71]) | [2] | 50.0 | 60–83 | 17–105（均 73.79） |
| 25 | cl4 | 69 | Clarinet ([71]) | [3] | 52.0 | 62–76 | 25–92（均 75.65） |
| 26 | bcl | 104 | Clarinet ([71]) | [5] | 40.0 | 48–57 | 53–106（均 77.22） |
| 27 | fg1 | 96 | Bassoon ([70]) | [6] | 72.0 | 47–57 | 52–106（均 77.39） |
| 28 | fg2 | 64 | Bassoon ([70]) | [7] | 74.0 | 47–57 | 68–110（均 86.55） |
| 29 | fg3 | 480 | Bassoon ([70]) | [8] | 76.0 | 50–67 | 54–107（均 77.64） |
| 30 | fg4 | 40 | Bassoon ([70]) | [10] | 78.0 | 43–52 | 82–109（均 93.35） |
| 31 | cfg | 40 | Bassoon ([70]) | [11] | 80.0 | 31–40 | 79–108（均 93.88） |
| 32 | hn1 | 114 | FrenchHorn ([60]) | [12] | 34.0 | 52–62 | 57–108（均 77.12） |
| 33 | hn2 | 82 | FrenchHorn ([60]) | [13] | 36.0 | 52–62 | 56–111（均 83.4） |
| 34 | hn3 | 40 | FrenchHorn ([60]) | [14] | 38.0 | 52–62 | 82–113（均 96.35） |
| 35 | hn4 | 4 | FrenchHorn ([60]) | [15] | 40.0 | 57–64 | 99–108（均 104.5） |
| 36 | tp1 | 4 | Trumpet ([56]) | [0] | 50.0 | 69–76 | 96–109（均 105.0） |
| 37 | tp2 | 4 | Trumpet ([56]) | [1] | 52.0 | 69–76 | 100–107（均 103.25） |
| 38 | tp3 | 4 | Trumpet ([56]) | [2] | 54.0 | 69–76 | 115–120（均 117.25） |
| 39 | tp4 | 4 | Trumpet ([56]) | [3] | 56.0 | 69–76 | 114–117（均 115.75） |
| 40 | tbn1 | 4 | Trombone ([57]) | [4] | 82.0 | 57–64 | 97–107（均 104.5） |
| 41 | tbn2 | 4 | Trombone ([57]) | [5] | 84.0 | 57–64 | 112–122（均 116.0） |
| 42 | tbn3 | 4 | Trombone ([57]) | [6] | 86.0 | 57–64 | 113–121（均 115.75） |
| 43 | tba | 40 | program_58 ([58]) | [7] | 88.0 | 31–40 | 82–110（均 95.45） |
| 44 | timp | 6 | program_47 ([47]) | [8] | 64.0 | 45–45 | 74–104（均 88.33） |
| 45 | glock | 37 | program_9 ([9]) | [10] | 90.0 | 91–103 | 32–97（均 85.86） |
| 46 | xylo | 34 | program_13 ([13]) | [11] | 92.0 | 86–100 | 80–100（均 89.82） |
| 47 | tb | 6 | TubularBells ([14]) | [12] | 94.0 | 69–69 | 70–96（均 83.67） |
| 48 | vib | 245 | Vibraphone ([11]) | [13] | 96.0 | 62–76 | 35–97（均 71.33） |
| 49 | mar | 247 | program_12 ([12]) | [14] | 98.0 | 62–79 | 30–98（均 70.05） |
| 50 | hp | 32 | OrchestralHarp ([46]) | [15] | 30.0 | 69–83 | 71–86（均 80.69） |
| 51 | cel | 32 | program_8 ([8]) | [0] | 100.0 | 88–103 | 75–87（均 81.25） |
| 52 | ep | 187 | ElectricPiano1 ([4]) | [1] | 102.0 | 57–71 | 20–90（均 62.22） |
| 53 | eg | 490 | program_27 ([27]) | [2] | 104.0 | 67–88 | 23–100（均 73.24） |
| 54 | eb | 67 | ElectricBassFinger ([33]) | [3] | 106.0 | 36–50 | 30–89（均 74.66） |
| 55 | ro | 184 | program_20 ([20]) | [4] | 108.0 | 57–71 | 20–90（均 63.04） |
| 56 | tqp | 32 | program_10 ([10]) | [5] | 110.0 | 84–103 | 76–88（均 81.59） |
| 57 | sop | 16 | program_52 ([52]) | [6] | 60.0 | 69–76 | 36–122（均 91.19） |
| 58 | alt | 40 | program_52 ([52]) | [7] | 62.0 | 60–69 | 81–108（均 95.05） |
| 59 | ten | 40 | program_52 ([52]) | [8] | 66.0 | 54–64 | 80–107（均 94.72） |
| 60 | bs | 40 | program_52 ([52]) | [10] | 68.0 | 45–55 | 83–110（均 96.0） |

## 来源校验

```json
{
  "midi_sha256_expected": "a28a4a42699b4084a9d219391cd8f9957954e1abdac6897b484dfd02edcff31e",
  "midi_sha256_actual": "a28a4a42699b4084a9d219391cd8f9957954e1abdac6897b484dfd02edcff31e",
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

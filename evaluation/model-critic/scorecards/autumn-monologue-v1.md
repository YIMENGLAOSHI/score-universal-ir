# 模型评分卡 · 秋日独白 v1（`autumn-monologue-v1`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`trae/agent-19431455b2eade0e` @ `421e436eede455f0237149dde84e06465a2f874b`
- 来源路径：FLAC `sketches/autumn_monologue-master.flac`；MIDI `sketches/autumn_monologue.mid`
- 时长：音频 269.305 s / MIDI 265.219 s；采样：44100 Hz / 2 ch / PCM_16
- **可用维总分：4 / 5（raw 3.995；六维 MIDI 共同核 raw 4.061；百分制 79.9/100，仅为口径对照）**
- 测量覆盖：audio=True，midi=True；NOT_MEASURED 维：无

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.17 | `motif_interval_repeat_4gram`=0.4777 → 4.511 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.9658, "duration_class_entropy_norm": 0.3433} → 4.572 (w=0.25)<br>`melody_stepwise_ratio`=0.3707 → 3.338 (w=0.3) |
| 和声方向感 `harmonic_direction` | MEASURED_AUDIO_MIDI_PROXY | 3 | 3.47 | `harmonic_changes_per_s`=0.8257 → 3.936 (w=0.35)<br>`tonal_clarity`=0.236 → 3.36 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1792 → 3.156 (w=0.25)<br>`harmonic_segment_cv`=0.7758 → 3.073 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.89 | `beat_clarity_autocorr`=0.3452 → 3.266 (w=0.45)<br>`tempo_stability_cv`=0.0381 → 4.479 (w=0.35)<br>`event_density_per_s`=3.329 → 4.267 (w=0.2) |
| 配器平衡 `orchestration_balance` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.13 | `part_count`=2 → 3.4 (w=0.25)<br>`polyphony_health`={"poly_mean": 2.73, "poly_p95": 4.0, "poly_max": 8} → 4.277 (w=0.3)<br>`register_span_semitones`=45.9 → 4.782 (w=0.2)<br>`stereo_balance_realized`={"stereo_width_ms": 0.0697, "stereo_correlation": 0.8696, "lr_balance_db": -1.261, "midi_pan_spread_std": 35.0} → 4.148 (w=0.25) |
| 音色舒适度 `timbral_comfort` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.59 | `air_band_6000_plus_pct`=0.311 → 2.049 (w=0.3)<br>`high_band_4000_16000_pct`=1.15 → 2.867 (w=0.15)<br>`mid_band_250_4000_pct`=54.44 → 4.454 (w=0.2)<br>`spectral_flatness`=4.0367 → 4.543 (w=0.2)<br>`clipping_safety`={"clipping_ratio": 0.0, "sample_peak_dbfs": -1.984} → 5.0 (w=0.15) |
| 动态与呼吸 `dynamics_breath` | MEASURED_AUDIO_MIDI_PROXY | 5 | 4.59 | `frame_dynamic_range_db`=14.28 → 4.628 (w=0.3)<br>`integrated_lufs`=-19.567 → 4.358 (w=0.1)<br>`silence_frame_ratio`=0.0253 → 4.435 (w=0.15)<br>`velocity_arc_p95_p5`=21.88 → 4.594 (w=0.25)<br>`tempo_rubato_range_bpm`=12.0 → 4.75 (w=0.2) |
| 情绪传达 `emotion_communication` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.12 | `arc_range_db`=4.15 → 3.04 (w=0.3)<br>`climax_position`=0.857 → 4.201 (w=0.15)<br>`dissonance_std`=0.1993 → 4.736 (w=0.1)<br>`pitch_range_span`=45.9 → 4.69 (w=0.15)<br>`velocity_arc_p95_p5`=21.88 → 4.594 (w=0.15)<br>`tempo_rubato_range_bpm`=12.0 → 4.75 (w=0.15) |
| 整体喜好 `overall_liking` | SYNTHETIC_MEAN_OF_SEVEN | 4 | 4.00 | `equal_weight_mean_of_7_available_independent_dimension_raw`={"melody_memorability": 4.174, "harmonic_direction": 3.468, "rhythmic_groove": 3.891, "orchestration_balance": 4.127, "timbral_comfort": 3.594, "dynamics_breath": 4.588, "emotion_communication": 4.121} → 3.995 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**4 / 5**；raw 3.527；套路化指数 0.368；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0,
  "eight_bar_near_loop_ratio": 0.3,
  "eight_bar_block_count": 11,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 2,
      "block_b_1based": 4,
      "cosine": 0.9517
    },
    {
      "block_a_1based": 1,
      "block_b_1based": 2,
      "cosine": 0.9422
    },
    {
      "block_a_1based": 2,
      "block_b_1based": 3,
      "cosine": 0.9332
    }
  ],
  "bass_root_top_share": 0.3214,
  "bass_root_adjacent_repeat_rate": 0.1205,
  "rhythm_bar_pattern_repeat_rate": 0.8452,
  "rhythm_bar_4gram_repeat_rate": 0.2716,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.423,
    "bigram_commonness": 0.1898,
    "trigram_coverage": 0.9672,
    "bar_chord_root_count": 84,
    "top_shared_bigrams": [
      {
        "bigram_pc": "9>2",
        "own_count": 9,
        "other_corpus_count": 574
      },
      {
        "bigram_pc": "9>9",
        "own_count": 7,
        "other_corpus_count": 254
      },
      {
        "bigram_pc": "5>9",
        "own_count": 6,
        "other_corpus_count": 8
      },
      {
        "bigram_pc": "2>10",
        "own_count": 5,
        "other_corpus_count": 24
      },
      {
        "bigram_pc": "2>2",
        "own_count": 5,
        "other_corpus_count": 438
      }
    ],
    "method": "leave-one-out：当前作品的小节根音二/三 gram 不计入对照语料计数"
  }
}
```

## 关键测量特征

| 组 | 数值 |
| --- | --- |
| 响度/动态 | LUFS -19.567；帧动态范围 14.28 dB；crest 20.85 dB；峰值 -1.984 dBFS；削波样本占比 0.0；响度范围代理 5.62 LU；静音帧 0.0253 |
| 频谱 | 中心 621.3 Hz；带宽 883.6 Hz；rolloff95 2088.7 Hz；平坦度 9.189e-05；低/中/高(250/4k) 44.4/54.44/1.15%；>6kHz 空气带 0.311% |
| 声场 | 相关系数 0.8696；M/S 宽度 0.0697；L-R -1.261 dB；MIDI 声像跨轨标准差 35.0（CC10） |
| 节拍 | 音频估计 BPM 78.3（全局 78.3）；周期清晰度 0.3452；分窗 CV 0.3258；起音密度 2.388/s |
| MIDI 速度图 | 42 个速度事件；70.0–82.0 BPM，中位 76.0，CV 0.0381 |
| 音符/声部 | 883 音符，密度 3.329/s；2 个有声部；复音均值/p95/max = 2.73/4.0/8 |
| 旋律 | 主奏轨 1（295 音）；级进占比 0.3707；音程 4-gram 重复 0.4777；节奏重复 0.9658（时值熵 0.3433）；分句留白 16 次/22.08s |
| 和声 | 变化 219 次，0.8257/s；平均段长 1.206s，段长 CV 0.7758；调性清晰度 0.236（熵 2.7389 bit）；低音四五度进行 0.1792 |
| 力度/张力 | 小节力度弧 p95-p5 21.88；刺耳音程比例均值/波动 0.0829/0.1993；p5–p95 音域 [40.1, 86.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | hp | 304 | AcousticGrandPiano ([0]) | [15] | 30.0 | 50–110 | 29–116（均 78.54） |
| 2 | cel | 579 | AcousticGrandPiano ([0]) | [0] | 100.0 | 36–70 | 64–89（均 76.52） |

## 来源校验

```json
{
  "flac_sha256_expected": "a10a47b49e14a7a326ac3dd585ecf0fd927603e9d8e504c871b1852396d3db62",
  "flac_sha256_actual": "a10a47b49e14a7a326ac3dd585ecf0fd927603e9d8e504c871b1852396d3db62",
  "flac_match": true,
  "midi_sha256_expected": "07ac214e258349bb9865a5caa9e5002afd5ec399337f347fb09a9949b9b972cd",
  "midi_sha256_actual": "07ac214e258349bb9865a5caa9e5002afd5ec399337f347fb09a9949b9b972cd",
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

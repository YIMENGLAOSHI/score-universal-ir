# 模型评分卡 · 样带 C（轻管弦版） C（`tape-c-lightorch`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`trae/agent-19431455b2eade0e` @ `421e436eede455f0237149dde84e06465a2f874b`
- 来源路径：FLAC `sketches/C-lightorch-master.flac`；MIDI `sketches/C-lightorch.mid`
- 时长：音频 63.458 s / MIDI 60.0 s；采样：44100 Hz / 2 ch / PCM_16
- **可用维总分：4 / 5（raw 3.695；六维 MIDI 共同核 raw 3.754；百分制 73.9/100，仅为口径对照）**
- 测量覆盖：audio=True，midi=True；NOT_MEASURED 维：无

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MEASURED_AUDIO_MIDI_PROXY | 3 | 3.12 | `motif_interval_repeat_4gram`=0.0645 → 1.952 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.2668} → 4.48 (w=0.25)<br>`melody_stepwise_ratio`=0.4308 → 3.739 (w=0.3) |
| 和声方向感 `harmonic_direction` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.90 | `harmonic_changes_per_s`=0.7167 → 4.167 (w=0.35)<br>`tonal_clarity`=0.3658 → 4.363 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.2588 → 3.58 (w=0.25)<br>`harmonic_segment_cv`=0.7841 → 3.048 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.07 | `beat_clarity_autocorr`=0.5025 → 4.01 (w=0.45)<br>`tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=5.983 → 3.803 (w=0.2) |
| 配器平衡 `orchestration_balance` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.17 | `part_count`=7 → 4.45 (w=0.25)<br>`polyphony_health`={"poly_mean": 6.382, "poly_p95": 8.0, "poly_max": 12} → 4.433 (w=0.3)<br>`register_span_semitones`=53.2 → 4.627 (w=0.2)<br>`stereo_balance_realized`={"stereo_width_ms": 0.0144, "stereo_correlation": 0.9713, "lr_balance_db": -0.091, "midi_pan_spread_std": 15.58} → 3.195 (w=0.25) |
| 音色舒适度 `timbral_comfort` | MEASURED_AUDIO_MIDI_PROXY | 3 | 3.34 | `air_band_6000_plus_pct`=0.595 → 2.314 (w=0.3)<br>`high_band_4000_16000_pct`=1.05 → 2.822 (w=0.15)<br>`mid_band_250_4000_pct`=39.38 → 3.87 (w=0.2)<br>`spectral_flatness`=2.1812 → 3.481 (w=0.2)<br>`clipping_safety`={"clipping_ratio": 0.0, "sample_peak_dbfs": -1.826} → 5.0 (w=0.15) |
| 动态与呼吸 `dynamics_breath` | MEASURED_AUDIO_MIDI_PROXY | 3 | 3.47 | `frame_dynamic_range_db`=8.19 → 3.357 (w=0.3)<br>`integrated_lufs`=-13.939 → 4.376 (w=0.1)<br>`silence_frame_ratio`=0.0938 → 4.074 (w=0.15)<br>`velocity_arc_p95_p5`=6.76 → 3.082 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2) |
| 情绪传达 `emotion_communication` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.80 | `arc_range_db`=5.77 → 3.472 (w=0.3)<br>`climax_position`=0.857 → 4.201 (w=0.15)<br>`dissonance_std`=0.1233 → 4.587 (w=0.1)<br>`pitch_range_span`=53.2 → 4.858 (w=0.15)<br>`velocity_arc_p95_p5`=6.76 → 3.082 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15) |
| 整体喜好 `overall_liking` | SYNTHETIC_MEAN_OF_SEVEN | 4 | 3.69 | `equal_weight_mean_of_7_available_independent_dimension_raw`={"melody_memorability": 3.12, "harmonic_direction": 3.901, "rhythmic_groove": 4.07, "orchestration_balance": 4.167, "timbral_comfort": 3.338, "dynamics_breath": 3.466, "emotion_communication": 3.801} → 3.695 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**3 / 5**；raw 3.448；套路化指数 0.388；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
- 解释：分数越高表示重复模板/语料高频进行的痕迹越少；它只描述结构偏离程度，不代表好坏、创意或人耳喜好。

```json
{
  "eight_bar_exact_loop_ratio": 0.0,
  "eight_bar_near_loop_ratio": 0.5,
  "eight_bar_block_count": 3,
  "top_repeated_block_pairs": [
    {
      "block_a_1based": 1,
      "block_b_1based": 2,
      "cosine": 0.9419
    }
  ],
  "bass_root_top_share": 0.5263,
  "bass_root_adjacent_repeat_rate": 0.2222,
  "rhythm_bar_pattern_repeat_rate": 0.6316,
  "rhythm_bar_4gram_repeat_rate": 0.0,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.4462,
    "bigram_commonness": 0.2868,
    "trigram_coverage": 0.8182,
    "bar_chord_root_count": 19,
    "top_shared_bigrams": [
      {
        "bigram_pc": "9>2",
        "own_count": 5,
        "other_corpus_count": 578
      },
      {
        "bigram_pc": "2>2",
        "own_count": 3,
        "other_corpus_count": 440
      },
      {
        "bigram_pc": "2>5",
        "own_count": 2,
        "other_corpus_count": 31
      },
      {
        "bigram_pc": "5>9",
        "own_count": 2,
        "other_corpus_count": 12
      },
      {
        "bigram_pc": "9>9",
        "own_count": 2,
        "other_corpus_count": 259
      }
    ],
    "method": "leave-one-out：当前作品的小节根音二/三 gram 不计入对照语料计数"
  }
}
```

## 关键测量特征

| 组 | 数值 |
| --- | --- |
| 响度/动态 | LUFS -13.939；帧动态范围 8.19 dB；crest 14.85 dB；峰值 -1.826 dBFS；削波样本占比 0.0；响度范围代理 4.26 LU；静音帧 0.0938 |
| 频谱 | 中心 555.0 Hz；带宽 1219.0 Hz；rolloff95 1405.0 Hz；平坦度 0.00658809；低/中/高(250/4k) 59.41/39.38/1.05%；>6kHz 空气带 0.595% |
| 声场 | 相关系数 0.9713；M/S 宽度 0.0144；L-R -0.091 dB；MIDI 声像跨轨标准差 15.58（CC10） |
| 节拍 | 音频估计 BPM 76.0（全局 76.0）；周期清晰度 0.5025；分窗 CV 0.0968；起音密度 2.506/s |
| MIDI 速度图 | 1 个速度事件；76.0–76.0 BPM，中位 76.0，CV 0.0 |
| 音符/声部 | 359 音符，密度 5.983/s；7 个有声部；复音均值/p95/max = 6.382/8.0/12 |
| 旋律 | 主奏轨 1（66 音）；级进占比 0.4308；音程 4-gram 重复 0.0645；节奏重复 1.0（时值熵 0.2668）；分句留白 1 次/0.79s |
| 和声 | 变化 43 次，0.7167/s；平均段长 1.364s，段长 CV 0.7841；调性清晰度 0.3658（熵 2.2734 bit）；低音四五度进行 0.2588 |
| 力度/张力 | 小节力度弧 p95-p5 6.76；刺耳音程比例均值/波动 0.0959/0.1233；p5–p95 音域 [38.0, 91.2] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | fl1 | 66 | Flute ([73]) | [6] | 54.0 | 74–98 | 71–93（均 82.06） |
| 2 | ob1 | 24 | Oboe ([68]) | [11] | 62.0 | 65–89 | 76–88（均 82.79） |
| 3 | vn1 | 50 | Violin ([40]) | [0] | 38.0 | 62–86 | 73–94（均 81.38） |
| 4 | va | 66 | Viola ([41]) | [2] | 58.0 | 50–74 | 72–94（均 81.64） |
| 5 | vc | 35 | Cello ([42]) | [3] | 76.0 | 38–53 | 74–94（均 83.71） |
| 6 | fg1 | 30 | Bassoon ([70]) | [6] | 72.0 | 38–53 | 79–93（均 84.93） |
| 7 | hp | 88 | OrchestralHarp ([46]) | [15] | 30.0 | 62–100 | 65–85（均 75.9） |

## 来源校验

```json
{
  "flac_sha256_expected": "a43a95bcaad5a79a693524546f6ab5bbe6317ef4868338618b18fd0428aa4d38",
  "flac_sha256_actual": "a43a95bcaad5a79a693524546f6ab5bbe6317ef4868338618b18fd0428aa4d38",
  "flac_match": true,
  "midi_sha256_expected": "9dd09b78e0782578a8e09f4d99cd3e8fda0776aed34806ebcbf9139ba6f7f098",
  "midi_sha256_actual": "9dd09b78e0782578a8e09f4d99cd3e8fda0776aed34806ebcbf9139ba6f7f098",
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

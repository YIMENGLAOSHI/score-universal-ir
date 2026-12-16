# 模型评分卡 · 样带 B（弦乐版） B（`tape-b-strings`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源：`trae/agent-19431455b2eade0e` @ `421e436eede455f0237149dde84e06465a2f874b`
- 来源路径：FLAC `sketches/B-strings-master.flac`；MIDI `sketches/B-strings.mid`
- 时长：音频 60.3 s / MIDI 56.842 s；采样：44100 Hz / 2 ch / PCM_16
- **可用维总分：4 / 5（raw 3.724；六维 MIDI 共同核 raw 3.759；百分制 74.5/100，仅为口径对照）**
- 测量覆盖：audio=True，midi=True；NOT_MEASURED 维：无

## 八维评分与指标依据

| 维度 | 状态 | 整数分 | raw | 指标 → 子分（权重） |
| --- | --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | MEASURED_AUDIO_MIDI_PROXY | 3 | 3.12 | `motif_interval_repeat_4gram`=0.0645 → 1.952 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.2668} → 4.48 (w=0.25)<br>`melody_stepwise_ratio`=0.4308 → 3.739 (w=0.3) |
| 和声方向感 `harmonic_direction` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.92 | `harmonic_changes_per_s`=0.8796 → 3.801 (w=0.35)<br>`tonal_clarity`=0.3586 → 4.334 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.3273 → 3.909 (w=0.25)<br>`harmonic_segment_cv`=0.6335 → 3.5 (w=0.15) |
| 节奏律动 `rhythmic_groove` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.19 | `beat_clarity_autocorr`=0.5195 → 4.078 (w=0.45)<br>`tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=3.431 → 4.257 (w=0.2) |
| 配器平衡 `orchestration_balance` | MEASURED_AUDIO_MIDI_PROXY | 4 | 4.34 | `part_count`=4 → 4.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 4.306, "poly_p95": 5.0, "poly_max": 6} → 4.667 (w=0.3)<br>`register_span_semitones`=39.0 → 4.725 (w=0.2)<br>`stereo_balance_realized`={"stereo_width_ms": 0.0201, "stereo_correlation": 0.961, "lr_balance_db": 0.415, "midi_pan_spread_std": 14.31} → 3.376 (w=0.25) |
| 音色舒适度 `timbral_comfort` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.51 | `air_band_6000_plus_pct`=1.01 → 2.804 (w=0.3)<br>`high_band_4000_16000_pct`=1.62 → 3.079 (w=0.15)<br>`mid_band_250_4000_pct`=40.69 → 3.95 (w=0.2)<br>`spectral_flatness`=2.0325 → 3.332 (w=0.2)<br>`clipping_safety`={"clipping_ratio": 0.0, "sample_peak_dbfs": -3.574} → 5.0 (w=0.15) |
| 动态与呼吸 `dynamics_breath` | MEASURED_AUDIO_MIDI_PROXY | 4 | 3.58 | `frame_dynamic_range_db`=7.91 → 3.268 (w=0.3)<br>`integrated_lufs`=-14.0 → 4.4 (w=0.1)<br>`silence_frame_ratio`=0.0564 → 4.523 (w=0.15)<br>`velocity_arc_p95_p5`=8.49 → 3.358 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2) |
| 情绪传达 `emotion_communication` | MEASURED_AUDIO_MIDI_PROXY | 3 | 3.41 | `arc_range_db`=3.09 → 2.636 (w=0.3)<br>`climax_position`=0.286 → 3.337 (w=0.15)<br>`dissonance_std`=0.1511 → 4.692 (w=0.1)<br>`pitch_range_span`=39.0 → 4.45 (w=0.15)<br>`velocity_arc_p95_p5`=8.49 → 3.358 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15) |
| 整体喜好 `overall_liking` | SYNTHETIC_MEAN_OF_SEVEN | 4 | 3.72 | `equal_weight_mean_of_7_available_independent_dimension_raw`={"melody_memorability": 3.12, "harmonic_direction": 3.916, "rhythmic_groove": 4.191, "orchestration_balance": 4.339, "timbral_comfort": 3.509, "dynamics_breath": 3.578, "emotion_communication": 3.412} → 3.724 (w=1.0) |

## 个性/非套路独立指标（不计入总分）

- 分数：**4 / 5**；raw 3.549；套路化指数 0.363；状态 `MEASURED_MIDI_DESCRIPTIVE_ONLY`。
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
      "cosine": 0.9481
    }
  ],
  "bass_root_top_share": 0.3889,
  "bass_root_adjacent_repeat_rate": 0.0588,
  "rhythm_bar_pattern_repeat_rate": 0.8333,
  "rhythm_bar_4gram_repeat_rate": 0.0,
  "harmonic_corpus": {
    "harmonic_familiarity": 0.3778,
    "bigram_commonness": 0.203,
    "trigram_coverage": 0.7857,
    "bar_chord_root_count": 18,
    "top_shared_bigrams": [
      {
        "bigram_pc": "2>9",
        "own_count": 3,
        "other_corpus_count": 428
      },
      {
        "bigram_pc": "2>5",
        "own_count": 2,
        "other_corpus_count": 31
      },
      {
        "bigram_pc": "5>2",
        "own_count": 2,
        "other_corpus_count": 14
      },
      {
        "bigram_pc": "9>2",
        "own_count": 2,
        "other_corpus_count": 581
      },
      {
        "bigram_pc": "10>2",
        "own_count": 2,
        "other_corpus_count": 29
      }
    ],
    "method": "leave-one-out：当前作品的小节根音二/三 gram 不计入对照语料计数"
  }
}
```

## 关键测量特征

| 组 | 数值 |
| --- | --- |
| 响度/动态 | LUFS -14.0；帧动态范围 7.91 dB；crest 12.84 dB；峰值 -3.574 dBFS；削波样本占比 0.0；响度范围代理 3.16 LU；静音帧 0.0564 |
| 频谱 | 中心 513.3 Hz；带宽 1480.7 Hz；rolloff95 1173.6 Hz；平坦度 0.00927989；低/中/高(250/4k) 57.42/40.69/1.62%；>6kHz 空气带 1.01% |
| 声场 | 相关系数 0.961；M/S 宽度 0.0201；L-R 0.415 dB；MIDI 声像跨轨标准差 14.31（CC10） |
| 节拍 | 音频估计 BPM 76.0（全局 76.0）；周期清晰度 0.5195；分窗 CV 0.0968；起音密度 2.488/s |
| MIDI 速度图 | 1 个速度事件；76.0–76.0 BPM，中位 76.0，CV 0.0 |
| 音符/声部 | 195 音符，密度 3.431/s；4 个有声部；复音均值/p95/max = 4.306/5.0/6 |
| 旋律 | 主奏轨 1（66 音）；级进占比 0.4308；音程 4-gram 重复 0.0645；节奏重复 1.0（时值熵 0.2668）；分句留白 1 次/0.79s |
| 和声 | 变化 50 次，0.8796/s；平均段长 1.115s，段长 CV 0.6335；调性清晰度 0.3586（熵 2.2993 bit）；低音四五度进行 0.3273 |
| 力度/张力 | 小节力度弧 p95-p5 8.49；刺耳音程比例均值/波动 0.1082/0.1511；p5–p95 音域 [38.0, 77.0] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | vn1 | 66 | Violin ([40]) | [0] | 38.0 | 62–86 | 73–94（均 81.74） |
| 2 | vn2 | 28 | Violin ([40]) | [1] | 46.0 | 58–77 | 76–94（均 83.61） |
| 3 | va | 66 | Viola ([41]) | [2] | 58.0 | 50–74 | 72–94（均 81.64） |
| 4 | vc | 35 | Cello ([42]) | [3] | 76.0 | 38–53 | 74–94（均 83.71） |

## 来源校验

```json
{
  "flac_sha256_expected": "66927259fd152b5a7ba1d0303115db7d56ffbaed2ec0d50e0d5c3089b6d419a9",
  "flac_sha256_actual": "66927259fd152b5a7ba1d0303115db7d56ffbaed2ec0d50e0d5c3089b6d419a9",
  "flac_match": true,
  "midi_sha256_expected": "50ca98ee5049cfbfbed525cd0504f6f4b3e82ffb26e33bb869c7e5057925d282",
  "midi_sha256_actual": "50ca98ee5049cfbfbed525cd0504f6f4b3e82ffb26e33bb869c7e5057925d282",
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

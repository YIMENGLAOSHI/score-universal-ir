# 模型评分卡 · 样带 B（弦乐版） B（`tape-b-strings`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源分支：`trae/agent-19431455b2eade0e` @ `421e436eede455f0237149dde84e06465a2f874b`
- 分支内路径：`sketches/B-strings-master.flac`；`sketches/B-strings.mid`
- 时长：60.3 s；采样：44100 Hz / 2 ch / PCM_16
- **总分：4 / 5（raw 3.728；百分制线性折算 74.5/100，仅为口径对照）**

## 八维评分与指标依据

| 维度 | 整数分 | raw | 指标 → 子分（权重） |
| --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | 3 | 3.12 | `motif_interval_repeat_4gram`=0.0645 → 1.952 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 1.0, "duration_class_entropy_norm": 0.2668} → 4.48 (w=0.25)<br>`melody_stepwise_ratio`=0.4308 → 3.739 (w=0.3) |
| 和声方向感 `harmonic_direction` | 4 | 3.95 | `harmonic_changes_per_s`=0.8444 → 3.889 (w=0.35)<br>`tonal_clarity`=0.3586 → 4.334 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.3273 → 3.909 (w=0.25)<br>`harmonic_segment_cv`=0.6199 → 3.54 (w=0.15) |
| 节奏律动 `rhythmic_groove` | 4 | 4.19 | `beat_clarity_autocorr`=0.5195 → 4.078 (w=0.45)<br>`tempo_stability_cv`=0.0 → 4.3 (w=0.35)<br>`event_density_per_s`=3.431 → 4.257 (w=0.2) |
| 配器平衡 `orchestration_balance` | 4 | 4.34 | `part_count`=4 → 4.6 (w=0.25)<br>`polyphony_health`={"poly_mean": 4.472, "poly_p95": 6.0, "poly_max": 11} → 4.669 (w=0.3)<br>`register_span_semitones`=39.0 → 4.725 (w=0.2)<br>`stereo_balance_realized`={"stereo_width_ms": 0.0201, "stereo_correlation": 0.961, "lr_balance_db": 0.415, "midi_pan_spread_std": 14.31} → 3.376 (w=0.25) |
| 音色舒适度 `timbral_comfort` | 4 | 3.51 | `air_band_6000_plus_pct`=1.01 → 2.804 (w=0.3)<br>`high_band_4000_16000_pct`=1.62 → 3.079 (w=0.15)<br>`mid_band_250_4000_pct`=40.69 → 3.95 (w=0.2)<br>`spectral_flatness`=2.0325 → 3.332 (w=0.2)<br>`clipping_safety`={"clipping_ratio": 0.0, "sample_peak_dbfs": -3.574} → 5.0 (w=0.15) |
| 动态与呼吸 `dynamics_breath` | 4 | 3.58 | `frame_dynamic_range_db`=7.91 → 3.268 (w=0.3)<br>`integrated_lufs`=-14.0 → 4.4 (w=0.1)<br>`silence_frame_ratio`=0.0564 → 4.523 (w=0.15)<br>`velocity_arc_p95_p5`=8.49 → 3.358 (w=0.25)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.2) |
| 情绪传达 `emotion_communication` | 3 | 3.40 | `arc_range_db`=3.09 → 2.636 (w=0.3)<br>`climax_position`=0.286 → 3.337 (w=0.15)<br>`dissonance_std`=0.1244 → 4.591 (w=0.1)<br>`pitch_range_span`=39.0 → 4.45 (w=0.15)<br>`velocity_arc_p95_p5`=8.49 → 3.358 (w=0.15)<br>`tempo_rubato_range_bpm`=0.0 → 3.2 (w=0.15) |
| 整体喜好 `overall_liking` | 4 | 3.73 | `equal_weight_mean_of_seven_dimension_raw`={"melody_memorability": 3.12, "harmonic_direction": 3.953, "rhythmic_groove": 4.191, "orchestration_balance": 4.34, "timbral_comfort": 3.509, "dynamics_breath": 3.578, "emotion_communication": 3.402} → 3.728 (w=1.0) |

## 关键测量特征

| 组 | 数值 |
| --- | --- |
| 响度/动态 | LUFS -14.0；帧动态范围 7.91 dB；crest 12.84 dB；峰值 -3.574 dBFS；削波样本占比 0.0；响度范围代理 3.16 LU；静音帧 0.0564 |
| 频谱 | 中心 513.3 Hz；带宽 1480.7 Hz；rolloff95 1173.6 Hz；平坦度 0.00927989；低/中/高(250/4k) 57.42/40.69/1.62%；>6kHz 空气带 1.01% |
| 声场 | 相关系数 0.961；M/S 宽度 0.0201；L-R 0.415 dB；MIDI 声像跨轨标准差 14.31（CC10） |
| 节拍 | 音频估计 BPM 76.0（全局 76.0）；周期清晰度 0.5195；分窗 CV 0.0968；起音密度 2.488/s |
| MIDI 速度图 | 1 个速度事件；76.0–76.0 BPM，中位 76.0，CV 0.0 |
| 音符/声部 | 195 音符，密度 3.431/s；4 个有声部；复音均值/p95/max = 4.472/6.0/11 |
| 旋律 | 主奏轨 1（66 音）；级进占比 0.4308；音程 4-gram 重复 0.0645；节奏重复 1.0（时值熵 0.2668）；分句留白 1 次/0.79s |
| 和声 | 变化 48 次，0.8444/s；平均段长 1.16s，段长 CV 0.6199；调性清晰度 0.3586（熵 2.2993 bit）；低音四五度进行 0.3273 |
| 力度/张力 | 小节力度弧 p95-p5 8.49；刺耳音程比例均值/波动 0.0728/0.1244；p5–p95 音域 [38.0, 77.0] |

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
- **整体喜好 `overall_liking`**：low：合成指标继承前七维全部效度缺陷，且不含任何独立喜好证据。

---
本评分卡由 `python -m evaluation.model_critic run` 生成，数值可由来源 FLAC/MIDI 与规则版本复算；
它是模型代理评审记录，**不是人类听觉评分**。

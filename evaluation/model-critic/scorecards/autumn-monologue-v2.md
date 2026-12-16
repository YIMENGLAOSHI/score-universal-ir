# 模型评分卡 · 秋日独白 v2（`autumn-monologue-v2`）

> **评审类型：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 规则阈值未经人耳校准，不能替代 R1，未写入也不允许写入 `evaluation/pilot-pack/` 人类评分表；
> 分数仅用于排序、定位问题与复算，不用于对外宣称或发布。

- 规则版本：`model-critic-rules-v0.1`；模型版本：`model-critic-v0.1.0`
- 来源分支：`autumn-monologue-v2` @ `4b8fb3ff6f1600e1cb4a5fc6419373dbd3680c82`
- 分支内路径：`sketches/autumn_monologue-v2-master.flac`；`sketches/autumn_monologue-v2.mid`
- 时长：269.605 s；采样：44100 Hz / 2 ch / PCM_16
- **总分：4 / 5（raw 3.904；百分制线性折算 78.1/100，仅为口径对照）**

## 八维评分与指标依据

| 维度 | 整数分 | raw | 指标 → 子分（权重） |
| --- | ---: | ---: | --- |
| 旋律记忆性 `melody_memorability` | 4 | 4.10 | `motif_interval_repeat_4gram`=0.4564 → 4.426 (w=0.45)<br>`rhythm_pattern_repeat_gated_by_duration_variety`={"motif_duration_repeat_4gram": 0.9766, "duration_class_entropy_norm": 0.3597} → 4.592 (w=0.25)<br>`melody_stepwise_ratio`=0.3522 → 3.215 (w=0.3) |
| 和声方向感 `harmonic_direction` | 3 | 3.42 | `harmonic_changes_per_s`=0.8823 → 3.794 (w=0.35)<br>`tonal_clarity`=0.2419 → 3.419 (w=0.25)<br>`bass_fourth_fifth_ratio`=0.1814 → 3.167 (w=0.25)<br>`harmonic_segment_cv`=0.7991 → 3.003 (w=0.15) |
| 节奏律动 `rhythmic_groove` | 4 | 3.73 | `beat_clarity_autocorr`=0.2953 → 2.917 (w=0.45)<br>`tempo_stability_cv`=0.0381 → 4.479 (w=0.35)<br>`event_density_per_s`=3.265 → 4.274 (w=0.2) |
| 配器平衡 `orchestration_balance` | 4 | 3.75 | `part_count`=2 → 3.4 (w=0.25)<br>`polyphony_health`={"poly_mean": 2.896, "poly_p95": 5.0, "poly_max": 10} → 4.332 (w=0.3)<br>`register_span_semitones`=49.8 → 4.74 (w=0.2)<br>`stereo_balance_realized`={"stereo_width_ms": 0.0003, "stereo_correlation": 0.9995, "lr_balance_db": 0.002, "midi_pan_spread_std": 35.0} → 2.615 (w=0.25) |
| 音色舒适度 `timbral_comfort` | 3 | 3.40 | `air_band_6000_plus_pct`=0.033 → 1.826 (w=0.3)<br>`high_band_4000_16000_pct`=0.46 → 2.368 (w=0.15)<br>`mid_band_250_4000_pct`=40.41 → 3.933 (w=0.2)<br>`spectral_flatness`=5.1512 → 4.808 (w=0.2)<br>`clipping_safety`={"clipping_ratio": 0.0, "sample_peak_dbfs": -1.679} → 5.0 (w=0.15) |
| 动态与呼吸 `dynamics_breath` | 5 | 4.70 | `frame_dynamic_range_db`=15.98 → 4.798 (w=0.3)<br>`integrated_lufs`=-17.0 → 4.7 (w=0.1)<br>`silence_frame_ratio`=0.0286 → 4.457 (w=0.15)<br>`velocity_arc_p95_p5`=24.18 → 4.704 (w=0.25)<br>`tempo_rubato_range_bpm`=12.0 → 4.75 (w=0.2) |
| 情绪传达 `emotion_communication` | 4 | 4.21 | `arc_range_db`=4.86 → 3.229 (w=0.3)<br>`climax_position`=0.857 → 4.201 (w=0.15)<br>`dissonance_std`=0.1975 → 4.742 (w=0.1)<br>`pitch_range_span`=49.8 → 4.78 (w=0.15)<br>`velocity_arc_p95_p5`=24.18 → 4.704 (w=0.15)<br>`tempo_rubato_range_bpm`=12.0 → 4.75 (w=0.15) |
| 整体喜好 `overall_liking` | 4 | 3.90 | `equal_weight_mean_of_seven_dimension_raw`={"melody_memorability": 4.104, "harmonic_direction": 3.425, "rhythmic_groove": 3.735, "orchestration_balance": 3.751, "timbral_comfort": 3.401, "dynamics_breath": 4.704, "emotion_communication": 4.208} → 3.904 (w=1.0) |

## 关键测量特征

| 组 | 数值 |
| --- | --- |
| 响度/动态 | LUFS -17.0；帧动态范围 15.98 dB；crest 18.09 dB；峰值 -1.679 dBFS；削波样本占比 0.0；响度范围代理 6.25 LU；静音帧 0.0286 |
| 频谱 | 中心 472.9 Hz；带宽 663.7 Hz；rolloff95 1830.3 Hz；平坦度 7.06e-06；低/中/高(250/4k) 59.13/40.41/0.46%；>6kHz 空气带 0.033% |
| 声场 | 相关系数 0.9995；M/S 宽度 0.0003；L-R 0.002 dB；MIDI 声像跨轨标准差 35.0（CC10） |
| 节拍 | 音频估计 BPM 80.13（全局 78.3）；周期清晰度 0.2953；分窗 CV 0.3665；起音密度 2.333/s |
| MIDI 速度图 | 42 个速度事件；70.0–82.0 BPM，中位 76.0，CV 0.0381 |
| 音符/声部 | 866 音符，密度 3.265/s；2 个有声部；复音均值/p95/max = 2.896/5.0/10 |
| 旋律 | 主奏轨 1（302 音）；级进占比 0.3522；音程 4-gram 重复 0.4564；节奏重复 0.9766（时值熵 0.3597）；分句留白 15 次/20.5s |
| 和声 | 变化 234 次，0.8823/s；平均段长 1.129s，段长 CV 0.7991；调性清晰度 0.2419（熵 2.7179 bit）；低音四五度进行 0.1814 |
| 力度/张力 | 小节力度弧 p95-p5 24.18；刺耳音程比例均值/波动 0.0532/0.1975；p5–p95 音域 [38.0, 87.8] |

### MIDI 轨道

| 轨 | 名称 | 音符 | 程序 | 声道 | 声像均值 | 音域 | 力度 |
| ---: | --- | ---: | --- | --- | ---: | --- | --- |
| 1 | hp | 313 | AcousticGrandPiano ([0]) | [15] | 30.0 | 50–110 | 29–116（均 79.52） |
| 2 | cel | 553 | AcousticGrandPiano ([0]) | [0] | 100.0 | 36–70 | 65–89（均 76.76） |

## 来源校验

```json
{
  "flac_sha256_expected": "cacce228313c944f94c461b489ade3be77669f3703ad2dccb41121c5fa0d52d3",
  "flac_sha256_actual": "cacce228313c944f94c461b489ade3be77669f3703ad2dccb41121c5fa0d52d3",
  "flac_match": true,
  "midi_sha256_expected": "0ef2a544d49f5f42a79af36e1aa2034091de419bb5924c73459f2b8124225271",
  "midi_sha256_actual": "0ef2a544d49f5f42a79af36e1aa2034091de419bb5924c73459f2b8124225271",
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

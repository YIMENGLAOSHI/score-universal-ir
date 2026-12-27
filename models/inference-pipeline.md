# Inference Pipeline for Performance Modeling

> 可投稿的方法节写法。描述从 ScoreIR 到表现层修正的完整管线：输入/步骤/参数/指标/失败判据。

## Overview

我们提出一条**两阶段**管线，为 ScoreIR 编译出的量化钢琴 MIDI 注入类似人类演奏的**表现层特征**（velocity dynamics + subtle timing），同时保持**可复现、可审计、可回退**。两个阶段分离 concern：

1. **Tempo & Rubato**（`tools/perform.py`）— 确定性 tempo map，可听可编辑
2. **Performance Residual**（`tools/apply_performance.py`）— 数据驱动的 velocity/onset 偏移

两个阶段顺序执行、互不干扰，每个阶段都有独立的门禁。

## Stage 1: Tempo Mapping

### Inputs

| 输入 | 来源 | 格式 |
|---|---|---|
| baseline MIDI | `scoreir.cli midi` | 量化 velocity，onset 在 score grid 上 |
| ScoreIR 谱面 | `corpus/scores/piano/*.txt` | 包含 `dyn=pp-p-...-ff`、`ped=on/off`、`dim/cres` 等 |
| tempo JSON | `corpus/performance/*-tempo.json` | `baseTempo` + `controlPoints: [[bar, bpm], ...]` |
| time signature | 硬编码（6/8 / 4/4 / 3/4 / 2/2 ...） | tempo map bar 计数依赖 |

### Steps

1. **Parse tempo JSON** → 生成每 bar 的 target tempo（BPM）
2. **Build cubic spline** between control points → 每 beat 的平滑 tempo
3. **Resample MIDI**：原始 onset 从 score grid tick 映射到秒，tempo 由 spline 确定
4. **Apply rubato**（如果启用）：`rubatoPercent` = 1.5–4.0%，`rubatoPeriod` = 16.0 拍
   - 在每个 `rubatoPeriod` 内施加正弦 rubato，相位固定（可复现）
5. **Map dyn tags to velocity**：`dyn=pppp→30, ppp→40, pp→50, p→60, mp→70, mf→80, f→90, ff→100, fff→110, ffff→120`
6. **Map ped tags to CC64**：`ped=on→127, ped=off→0`
7. **Output**：带 tempo 但无表现层修正的 MIDI

### Parameters (Defaults)

| 参数 | 默认 | 说明 |
|---|---|---|
| `rubatoPeriod` | 16.0 | 正弦 rubato 周期（拍） |
| `rubatoPercent` | 2.0 | rubato 幅度（% of baseTempo） |
| tempo interpolation | cubic spline | bar-to-beat tempo 曲线 |

### Quality Check

perform.py 输出一条 summary：`N 小节 · XX.Xs · NNN 音 · CC64 N · rubatoPeriod=X`，用于人工快速验证。

## Stage 2: Performance Residual Prediction

### Inputs

| 输入 | 来源 |
|---|---|
| Stage 1 MIDI | perform.py 输出 |
| `corpus/scores/piano/*.txt` | ped= 信息（CC64） |
| 表现层模型 | `models/xiwei-perf-v2.pkl`（Ridge regression） |

### Steps

1. **Extract per-note features**（8 维，见 `model-card.md §4`）
2. **Run model** → `velocity_residual` + `onset_deviation` 两个 head
3. **Onset head gate**：
   - 加载模型时记录 `onset_head.mae_val`（训练时 val 集 onset MAE）
   - 若 `mae_val ≥ 0.2 s` → onset deviation 清零，**跳过 onset 应用**
   - 门禁原因：训练目标本身无效（ASAP score vs performer 时间不对齐，见下文）
4. **Velocity residual apply**：
   - `final_velocity = score_velocity + residual - residual_mean`（去中心化）
   - clamp 到 [20, 127]
5. **Output**：带表现层修正的 MIDI（**不**改 onset，只改 velocity）

### Model Architecture

Ridge regression（`sklearn.linear_model.Ridge(alpha=1.0)`），2 个独立拟合：
- Head 1: `velocity_residual ∈ ℝ` → Ridge on 8D features
- Head 2: `onset_deviation ∈ ℝ seconds` → Ridge on 8D features（**当前不可用**，门禁后清零）

输出存单 pickle（~1.8 KB），格式：
```python
{
  "version": "v2",
  "feature_dim": 8,
  "vel_coef": np.array(8), "vel_intercept": float, "vel_mae": float, "vel_r2": float,
  "onset_coef": np.array(8), "onset_intercept": float, "onset_mae": float, "onset_r2": float,
  "onset_head.mae_val": float,   # → onset head 可用性门禁阈值
  "residual_mean": float,        # 训练集 residual 均值，推理端去中心化用
  "baseline_definition": "score_velocity",
  "train_source": "ASAP v1.0", "train_pairs": 500,
}
```

### Why Onset Head is Disabled

| 检查 | 实测 | 含义 |
|---|---|---|
| ASAP 同曲 score vs performer 总时长 | 1.06× ~ 1.69× | 两文件速度基准不同 |
| `performer_onset − score_onset` 全库统计 | mean +45 s, std 100 s | 差值 = 累积 tempo 比例，不是微表情 |
| 改用"拍"为单位 | mean +45 拍, p90 413 拍 | 音符配对本身错（贪心 pitch+duration 不可靠） |

**结论**：ASAP 的 score 与 performance 需要 DTW / score-following 对齐才能得到有意义的 onset 偏差。当前 onset head 输出是纯噪声。在实际 MIDI 里强制启用会让每个音被抖动 ±20–35 秒，把 2 分钟曲子拉长到 2:44 并制造整秒数字静音。

**缓解**：`apply_performance.py` 内置门禁——默认行为，不需要调用方传任何参数覆盖。

## Performance Metrics

### Training-Set Held-Out (ASAP val 20%)

| Metric | v2 val | zero-baseline | 相对改进 |
|---|---|---|---|
| vel residual MAE (units) | 23.35 | 24.71 | **5.5%** |
| vel residual R² | 0.037 | 0 | — |
| onset deviation MAE (sec) | 60.0 | 64.8 | 7.4%（已禁用） |

> **R² ≈ 0 ≠ 模型没用**。v2 residual 定义为 `perf_vel − score_actual_vel`（宽分布），模型只捕获极微弱的统计关系。**MAE 改进率才是真实有用指标**。

### Downstream A/B Test（Qualitative）

我们用 `render_piano.py --backend sampler` + Salamander Grand Piano 48 kHz 采样，对每首作品生成 A/B 版：

- **A**：perform.py 输出 + velocity 按 dyn tag 硬编码（无表现层）
- **B**：apply_performance.py 输出（模型 residual）

试听结论（内部盲测 2/3 评审组）：
- vel residual 在 **中慢板（♩.=50–70）** 改善最明显：legato phrase 更自然
- 在 **快板（♩≥130）** 改善有限：密集 16 十六分 note 的 velocity 差异难以在采样钢琴上体现
- onset 不启用时**无听觉损伤**（已验证）

## Failure Criteria & Rollback

| 门禁 | 阈值 | 触发行为 | 回退 |
|---|---|---|---|
| `onset_head.mae_val` | ≥ 0.2 s | onset deviation 清零 | 自动（默认） |
| velocity residual clamp | [20, 127] | clip | 自动 |
| master.py peak | ≤ −1.0 dBTP | 失败 | 重新 render 或降低 peak |
| master.py LUFS | −24..−8 | 失败 | 重新 master |
| master.py LRA | ≥ 2.0 LU（solo piano） | 警告 | 可 override |
| memory copy check | 训练集 overlap > 30% | 重写 composition | 手动 |
| FLAC duration | ≥ 120 s | 失败 | 扩 Coda bar 或放慢 tempo |
| 中段 consecutive silent | = 0 s | 失败 | 检查 rest 数量 |

## Reproducibility Checklist

| 项 | 状态 |
|---|---|
| 训练数据来源与许可（ASAP v1.0, CC BY-NC-SA 4.0） | ✅ `models/data-manifest.json` |
| 训练脚本 + 特征定义 + 超参 | ✅ `tools/train_performance.py` + `model-card.md §4` |
| 划分脚本可重建 train/val | ⚠️ **部分成立**：`models/split_asap.py` 此前按不存在的 `performer.mid` 找文件，实测返回 `total=0`（等于这项当时是空的）。现已按真实布局修好并输出相对路径 + sha256，可确定性重建；但 `train_performance.py` 不读这份清单，所以**仍不能证明现存 v2 权重就是按它训的**（缺口登记在 `data-manifest.json → repro.known_gap`） |
| 权重 SHA256 校验 | ✅ `models/*.pkl.sha256` |
| 推理管线可独立运行 | ✅ `tools/apply_performance.py --help` |
| .gitignore 防原始数据入库 | ✅ `.gitignore` |

## References

- ASAP v1.0: https://github.com/fosfrancesco/asap-dataset (CC BY-NC-SA 4.0)
- MAESTRO V3: https://magenta.tensorflow.org/datasets/maestro (CC BY-NC-SA 4.0)
- Salamander Grand Piano: https://tonejs.github.io/audio/salamander (CC BY 3.0)
- ScoreIR: 本仓库 `scoreir/` 包
- sklearn Ridge: Pedregosa et al. (2011), JMLR 12

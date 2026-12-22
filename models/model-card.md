# Model Card: xiwei-perf-v2

> 依据 [Mitchell et al. (2019)](https://arxiv.org/abs/1810.03993) 的模型卡模板，针对表现层预测任务裁剪。

## 1. Model Details

| 项 | 内容 |
|---|---|
| **名称** | `xiwei-perf-v2.pkl` |
| **架构** | Ridge 回归（2 个独立 head：velocity residual / onset deviation） |
| **特征维度** | 8 维 per-note（见 §4） |
| **训练数据** | ASAP v1.0，500 perf pairs，1.22M samples |
| **损失函数** | MSE |
| **优化器** | `sklearn.linear_model.Ridge`，α=1.0 |
| **训练代码** | `tools/train_performance.py` |
| **推理代码** | `tools/apply_performance.py` |
| **存储** | 单 pickle 文件（1.8 KB，numpy coef/intercept + 元数据字典） |
| **SHA256** | `e20602d3968832b8597bf0822cd21ac893efce2ac763ab06c578d38e30a5ef39` |
| **License** | **CC BY-NC-SA 4.0**（继承 ASAP 训练数据许可，非商用 + 同许可分发） |

### v1 vs v2 差异

| | v1 | v2 |
|---|---|---|
| pairs | 100 | **500** |
| samples | ~244K | **1.22M** |
| baseline 定义 | hard-coded 80 | **score 实际 velocity** |
| val R² (vel) | 0.119 | 0.037 |
| val MAE (vel) | 9.56 / zero 14.37 | **23.35 / zero 24.71** |
| zero MAE 改进率 | 33.4% | **5.5%** |

> R² 下降 ≠ 模型变差：v2 baseline 从"常量 80"改成"score 实际 velocity"，residual 分布变宽。**MAE 改进率才是真实性能指标**。

## 2. Intended Use

**预期用途**：为 ScoreIR 编译出的量化 MIDI 生成**表现层修正**（velocity + onset），让程序化钢琴作品听起来更像人类演奏。

**推理输入**：
- ScoreIR → MIDI（velocity 由 score.dyn 字段决定，通常 60–100 范围）
- onset 在 score grid 上（拍对齐）

**推理输出**：
- velocity residual（相对 score 实际 velocity 的偏移）
- onset deviation（秒）

**与 perform.py 的分工**：
- `perform.py` 负责 **tempo map**（rubato，确定性、可回听、可编辑）
- `apply_performance.py` 负责 **表现层**（velocity residual + onset）
- 两者顺序：perform → apply_performance

## 3. Out of Scope

| 场景 | 为什么不行 |
|---|---|
| **onset head 实际启用** | 训练目标无效（见 §8），`apply_performance.py` 内置门禁自动清零 |
| 非钢琴乐器 | 模型特征来自钢琴 Disklavier（ASAP），迁移到吉他/弦乐器无保障 |
| 管弦乐配器 | 只处理单钢琴 score 的 velocity/onset |
| 商用产品 | CC BY-NC-SA 4.0 禁止商用 |

## 4. Feature Definition

每个 note 样本 8 维，全部从 ScoreIR MIDI 提取：

| # | 特征 | 类型 | 说明 |
|---|---|---|---|
| 1 | `pitch_midi` | int [0, 127] | MIDI note number |
| 2 | `beat_in_bar` | float [0, 1) | 拍位置（0 = 小节起） |
| 3 | `duration_sec` | float | 音符时值（秒） |
| 4 | `gap_before_sec` | float | 前一个同 track 音符 onset 间隔 |
| 5 | `gap_after_sec` | float | 下一个同 track 音符 onset 间隔 |
| 6 | `chord_size` | int [1, 8] | 该 onset 同时触发的音符数 |
| 7 | `pedal_down` | float [0, 1] | CC64 pedal 值（如果 score 有） |
| 8 | `score_velocity` | int | ScoreIR 编译出的 velocity baseline |

## 5. Training Data

| 项 | 内容 |
|---|---|
| 数据集 | **ASAP v1.0**（tag `v1.0` @ commit `28483cb`；此前本卡写 `v1.0.0`，上游无此 tag） |
| 格式 | 每 piece 目录：`midi_score.mid`（量化谱面 baseline）+ 若干**以演奏者 ID 命名**的 Disklavier 实录（如 `Ali01.mid`）。**没有 `performer.mid` 这个文件名** |
| 许可 | CC BY-NC-SA 4.0 |
| 获取 | `git clone --depth 1 --branch v1.0 https://github.com/fosfrancesco/asap-dataset.git` |
| 规模（实测 2026-12-21） | 235 个含 `midi_score.mid` 的目录 / 229 个含至少一份实录 / **997 对** (score, performer) / 15 位作曲家 |
| 划分 | 按 composer 分层 80/20，seed=42（`models/split_asap.py`，清单为相对路径、可核哈希） |
| 数据清单 | `models/data-manifest.json` |

> **划分单位必须写明**：`--max-perf 500` 在 pieces 口径下是 229 个目录（train 165 / val 64，跨 15 位作曲家），
> 在 pairs 口径下是 500 对（train 331 / val 169，**只覆盖 4 位作曲家**，因为按字母序路径截断）。
> 训练端 `tools/train_performance.py` 用的是 **pairs** 口径。
> §5 之前记的 train 400 / val 100 两种口径都不成立，属未落实的规划值。

> MAESTRO V3 已适配（`--mode maestro`），但当前模型只用 ASAP 训练。

## 6. Evaluation

| 指标 | v1 val | v2 val | zero-baseline |
|---|---|---|---|
| vel residual MAE (units) | 9.56 | 23.35 | 14.37 (v1) / 24.71 (v2) |
| vel residual R² | 0.119 | 0.037 | 0 |
| onset deviation MAE (sec) | 23.7 | 60.0 | 27.6 (v1) / 64.8 (v2) |
| onset deviation R² | 0.055 | 0.032 | 0 |

**评估方法**：20% composer-stratified held-out split，5-fold cross-validation 取平均。

**zero-baseline**：直接输出 score velocity 作为预测（即 residual=0）。

## 7. Ethical Considerations

- **许可继承**：权重文件继承 CC BY-NC-SA 4.0，**禁止商用**、**禁止闭源分发**
- **训练数据偏见**：ASAP 主要是 Baroque/Classical piano 作品，在当代流行/电子钢琴音乐上可能表现下降
- **模型输出安全**：onset head 若强制启用会制造 ±20–35 秒抖动，把 2 分钟曲子拉到 2:44（见 §8）

## 8. Known Failure Modes

| 模式 | 触发条件 | 表现 | 根因 | 缓解 |
|---|---|---|---|---|
| **onset head 无效** | `onset_head.mae_val < 0.2s` 时才启用 | 每个音 ±20–35s 抖动，整秒数字静音 | ASAP score vs performer 总时长 1.06×~1.69× 比例不对齐 | `apply_performance.py` 内置门禁，默认清零 onset |
| **velocity residual 在 wide-chord texture 上不准** | LH 同时触发 3+ 个 pitch 的 8va 或 arpeggio | residual 方向随机 | 训练集里 LH 密集 chord 样本少 | 降低 LH weight 或用 score 原始 velocity |
| **极慢/极快 tempo 外推失败** | 训练集 tempo 范围 ~♩=60–120 | resisual 幅度过大 | Ridge 外推线性但无边界 | `apply_performance.py` clamp 到 ±30 vel |

## 9. Reproducibility

```bash
# 1. 下载数据（上游 tag 是 v1.0，不是 v1.0.0）
git clone --depth 1 --branch v1.0 https://github.com/fosfrancesco/asap-dataset.git /tmp/asap

# 2. 生成可复现划分（pairs 口径 = 训练端计数口径；输出相对路径，打印 sha256 台账）
python3 models/split_asap.py /tmp/asap --list-mode pairs --max-perf 500 --seed 42 \
    --out models/splits/v2-train.json models/splits/v2-val.json

# 3. 训练
python3 tools/train_performance.py /tmp/asap --mode asap --max-perf 500 \
    --out models/xiwei-perf-v2.pkl --alpha 1.0

# 4. 验证 SHA256（本仓库的 v2 应该匹配）
sha256sum models/xiwei-perf-v2.pkl
# 预期: e20602d3968832b8597bf0822cd21ac893efce2ac763ab06c578d38e30a5ef39

# 5. 推理
python3 tools/apply_performance.py --model models/xiwei-perf-v2.pkl \
    --midi score.mid --out score-perf.mid
```

> **本节的复现边界（2026-12-21 核对）**：步骤 2 生成的划分清单目前**只是登记产物**——
> 步骤 3 的 `train_performance.py` 只接受 `--dataset-root` + `--max-perf`，不读这份清单，
> 所以按本卡跑一遍能得到**确定性的**结果（扫描顺序已改为排序），但**不能证明**
> 仓库里现存的 `xiwei-perf-v2.pkl` 就是按步骤 2 那 500 对训出来的。
> 闭环需给 `scan_asap` 增加 `--split-manifest` 入参（已登记在 `models/data-manifest.json → repro.known_gap`）。

## 10. References

- ASAP v1.0: https://github.com/fosfrancesco/asap-dataset
- Model Cards paper: Mitchell et al. (2019), arXiv:1810.03993
- CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/
- 数据治理: `docs/data_governance.md`

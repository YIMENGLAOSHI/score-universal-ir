# Performance Model — README

本目录存放从**人类演奏数据**训练的表现层模型（velocity + onset 偏移）。

> 结构化文档见 [model-card.md](./model-card.md)（含完整模型卡 + 可复现清单）与 [inference-pipeline.md](./inference-pipeline.md)（方法节）。
> 训练数据不在本仓库入库——见 [data-manifest.json](./data-manifest.json) 记录来源、许可与可复现划分脚本。

## What It Does

**输入**：ScoreIR 编译出的 MIDI（量化 velocity=80，onset 在拍上）
**输出**：逐音的 **velocity residual** 和 **onset deviation**（秒），加上 baseline 得到更像人类的演奏

两个 head：
- **velocity residual**：预测 performer velocity 相对 80 baseline 的偏移
- **onset deviation**：预测 performer onset 相对 score grid 的秒级偏移

## Models

| File | Data | Size | SHA256 | License | Notes |
|---|---|---|---|---|---|
| `xiwei-perf-v1.pkl` | ASAP v1.0 (100 perf pairs) | 1.8 KB | `8dfdbab7…7a1e` | **CC BY-NC-SA 4.0** | Ridge 回归（numpy），2 个 head，8 维特征，留 20% val。**baseline=80 硬编码**，简单模型易拟合 |
| `xiwei-perf-v2.pkl` | ASAP v1.0 (**500 perf pairs**, 1.22M samples) | 1.8 KB | `e20602d…a5ef` | **CC BY-NC-SA 4.0** | **baseline=score 实际 velocity**（不再硬编码），更通用的 residual 定义。推理端需配合 `apply_performance.py` 的 residual 去中心化 + clamp |

**指标（vs zero-baseline = 全量化预测，20% val split）**：
| Model | Head | Val R² | Val MAE | Zero MAE | 相对改进 |
|---|---|---|---|---|---|
| v1 (100 pairs) | velocity residual | 0.119 | 9.56 vel units | 14.37 | **33.4%** |
| v1 (100 pairs) | onset deviation ⚠️ | 0.055 | 23.7 s | 27.6 s | 14.4%（目标无效，见下） |
| **v2 (500 pairs)** | velocity residual | 0.037 | 23.35 vel units | 24.71 | **5.5%** |
| **v2 (500 pairs)** | onset deviation ⚠️ | 0.032 | 60.0 s | 64.8 s | 7.4%（目标无效，已停用） |

> ⚠️ **R² 下降 ≠ 模型变差**。v2 R² 从 v1 的 0.119 降到 0.037，
> 直接原因是 baseline 定义从"硬编码 80"改成了"score 实际 velocity"：
> v1 residual = perf_vel − 80（窄分布，容易拟合），
> v2 residual = perf_vel − score_actual_vel（宽分布，因 score quantized vel 在不同 piece 间不统一）。
> **两个模型的 MAE 改进率（相对 zero-baseline）才是真实性能指标**：v2 vel 5.5%、onset 7.4%，
> 与 v1 的 33.4%、14.4% 比例合理（v1 只拟合窄 residual，自然改进率高）。
> 推理端通过 residual 去中心化（减均值）消除 baseline 水平偏移后，v2 效果与 v1 相当。

### ⚠️ onset head 不可用（已默认停用）

`onset_head.mae_val ≈ 60 s`（注意：是秒，不是毫秒）。根因不是模型容量，而是训练目标本身无效：

| 检查 | 实测 | 含义 |
|---|---|---|
| ASAP 同曲 score vs performer 总时长 | 1.06× ~ 1.69× | 两文件速度基准不同 |
| `performer_onset − score_onset` 全库统计 | mean +45 s, std 100 s | 差值 = 累积 tempo 比例，不是微表情 |
| 改用"拍"为单位 | mean +45 拍, p90 413 拍 | 音符配对本身错（贪心 pitch+duration 不可靠） |

结论：ASAP 的 score 与 performance 需要 **DTW / score-following 对齐**才能得到有意义的
onset 偏差；在当前配对方式下它是纯噪声。`tools/apply_performance.py` 因此内置了 onset 可用性门禁——
**这是默认行为，不需要调用方传任何参数覆盖**：`onset_head.mae_val` 单位为秒，
当 `mae_val ≥ 0.2 s` 时自动把 onset_offset 清零（报告 `onset_head=DISABLED`），
时间轴完全交给 `tools/perform.py` 的确定性 tempo map；velocity head 保留（velocity 与时间基准无关，仍然有效）。

若强行启用旧的 onset head，会让每个音被抖动 ±20~35 秒，把 2 分钟曲子拉长到 2:44 并制造整秒数字静音
（2026-12-20 三首《清露》《松风》《流云》"几乎没声音"事故即由此而来）。

## How to Use (推理)

```bash
# 1) 从 ScoreIR 编译 MIDI
python3 -m scoreir.cli midi -o score.mid corpus/ir/piano__xiwei.json

# 2) 数据驱动表现层修正
python3 tools/apply_performance.py \
    --model models/xiwei-perf-v1.pkl \
    --midi score.mid \
    --out score-perf.mid

# 3) 对比：正弦 rubato 版用现在的 tools/perform.py 或 perform_express.py
python3 tools/perform.py --midi score.mid --tempo corpus/performance/xiwei-tempo.json --out score-sine.mid

# 4) 两个 MIDI 都喂同一 render_piano.py，出 A/B 版 FLAC
```

**输出 MIDI 对比报告**：`tools/compare_performances.py`（附）

## How to Retrain

```bash
python3 tools/train_performance.py /path/to/asap-dataset \
    --mode asap \
    --max-perf 500 \
    --out models/xiwei-perf-v2.pkl \
    --alpha 1.0
```

训练数据准备：
```bash
# 必须钉 tag：不写 --branch 会拿 master（=v1.2 的 commit afc815c），
# 与本目录权重声明的 v1.0（28483cb）不是同一份数据。
git clone --depth 1 --branch v1.0 https://github.com/fosfrancesco/asap-dataset.git
# 或 MAESTRO V3 MIDI-only zip (56 MB)：
# curl -L https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/maestro-v3.0.0-midi.zip -o maestro.zip
# ⚠️ 该 zip 里 MIDI 的后缀是 .midi（1276 个）而不是 .mid，按 *.mid 过滤会得 0 个。
```

## License Boundary — 非商用

**本目录所有 `.pkl` 权重文件继承训练数据许可，不得商用**。

| 数据源 | 许可 | 对本项目的影响 |
|---|---|---|
| ASAP v1.0 | **CC BY-NC-SA 4.0** | 权重 = 派生物，**非商用 + 同许可分发** |
| MAESTRO V3 | **CC BY-NC-SA 4.0** | 同上 |
| MuseScore MS Basic SF3 | MIT | 允许商用，但**音质不达标**（44.1 kHz < 48 kHz），见 docs/rendering_sources.md |
| Salamander Grand Piano | CC BY 3.0 | **允许商用**，首选采样库 |

**关键区分**：
- `models/*.pkl` — 权重数组，继承 NC-SA 限制
- `tools/train_performance.py` / `tools/apply_performance.py` — 代码本身，MIT，允许商用
- `corpus/performance/*.json` — 纯参数（tempo map 等），不携带 NC 限制
- 用本模型**推理出的表现层参数 JSON**（不是权重）——可以商用分发（是纯算法输出）

详见 [docs/data_governance.md](../docs/data_governance.md) 和 [docs/rendering_sources.md](../docs/rendering_sources.md)。

## Memory Copy Guardrail

生成后必须跑复制检查（`tools/memory_copy_check.py` 附）：若输出与训练集任何 piece 重叠 > 30% 的音高-时值序列，重写。

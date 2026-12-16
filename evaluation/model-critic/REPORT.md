# 模型代理评分报告：《秋日独白》v1/v2 与样带 A/B/C

> **评审性质：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
>
> 本报告由 [model_critic.py](../model_critic.py) 从 FLAC/WAV 与可选 MIDI 的可计算特征生成，
> 规则阈值是版本化的音频工程启发式，**尚未经过任何人耳评分校准**。它不能替代 R1 或其他人类评分者，
> 不写入 [evaluation/pilot-pack/ratings_R1.csv](../pilot-pack/ratings_R1.csv)，也不得用于对外宣称、
> 发行宣传或证明作品质量。当前允许用途仅限：内部排序、定位可复测的技术问题、为后续人耳盲评提供核查清单。

## 1. 交付物导航

| 文件 | 内容 |
| --- | --- |
| [comparison.md](comparison.md) | 五首作品的八维整数分、raw 分、百分制对照与关键测量特征 |
| [scores.csv](scores.csv) | 五首作品的全量特征、八维分、总分、规则版本 |
| [external_reviews.json](external_reviews.json) | 用户提供的两份外部评审数值、折算口径与维度映射 |
| [external_comparison.md](external_comparison.md) | 外部评审折算到 1–5 后的对照表与 Top 3 分歧 |
| [external_comparison.csv](external_comparison.csv) / [.json](external_comparison.json) | 外部对照的机器可读版本 |
| [scorecards/](scorecards/) | 每首作品的 JSON 全量评分卡与 Markdown 评分卡，含每个指标的数值、子分与权重 |
| [works.json](works.json) | 五首作品的来源分支、分支 head、分支内路径、sha256 与许可状态 |

## 2. 结论摘要

五个作品的整数总分均为 **4/5**；整数分经过四舍五入，不能区分次序。内部排序只能看未取整的 `total_raw`：

| 排名 | work_id | 作品/版本 | 整数总分 | total_raw | 线性百分制 |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | `autumn-monologue-v1` | 秋日独白 v1 | 4 | **3.986** | 79.71 |
| 2 | `autumn-monologue-v2` | 秋日独白 v2 | 4 | **3.904** | 78.08 |
| 3 | `tape-a-piano` | 样带 A（钢琴版） | 4 | **3.751** | 75.01 |
| 4 | `tape-b-strings` | 样带 B（弦乐版） | 4 | **3.728** | 74.55 |
| 5 | `tape-c-lightorch` | 样带 C（轻管弦版） | 4 | **3.653** | 73.06 |

**这个排名是规则代理分的排序，不是人耳偏好排名，也不是艺术质量判决。** 相邻作品的 raw 差小于 0.1，
而规则尚未做人耳校准，因此不能把 v1 > v2 或 A > B > C 解释成稳定的统计差异。

从可测特征看：

- **v1 对 v2 的主要优势在声场与频带**：v1 的立体声相关系数为 0.8696、M/S 宽度 0.0697、`>6kHz` 能量 0.311%；
  v2 为 0.9995、0.0003、0.033%，渲染结果接近双单声道且高频更暗。MIDI 中仍记录跨轨声像意图
  （CC10 对应 `pan_spread_std=35.0`），但最终 FLAC 没有实现出相应宽度。
- **v2 的可测动态指标更强**：LUFS 从 -19.567 提升到 -17.0，帧动态范围 14.28 → 15.98 dB，
  MIDI 力度弧 21.88 → 24.18；因此动态与情绪维 raw 略升，但不足以抵消配器/音色代理分的下降。
- **A 的节奏周期清晰度最高**（`beat_clarity=0.6534`），但动机 4-gram 重复低，旋律记忆性代理分仅 3.12。
- **B 的声部层次与复音健康度较好**（4 个有声部、复音均值 4.472，配器 raw 4.34），但音频动态范围只有 7.91 dB。
- **C 的声部和音符密度最高**（7 个有声部、5.983 notes/s、复音 p95/max = 12/19），规则检测到拥挤风险，
  动态与音色舒适度代理分较低。

## 3. 方法、特征与复现

### 3.1 评分口径

- 八维 ID 与 1/3/5 锚点来自 [evaluation/dimensions.json](../dimensions.json)。
- 每个维度由若干可复算指标组成；每个指标在评分卡中记录：
  - 原始值与单位；
  - 分段线性映射后的 `sub_score`；
  - 指标权重；
  - 缺失值处理与维度内归一化权重。
- 七个独立指标维等权平均得到 `total_raw`：旋律、和声、节奏、配器、音色、动态、情绪。
- `overall_liking` 是前七维 raw 的等权合成，**不再次计入总分**，避免双重计数；它没有独立喜好证据。
- 整数分按四舍五入并截断到 1–5。百分制为 `total_raw / 5 × 100`，只用于和外部 100 分制做数值对照，
  不代表该百分制已经具备考试分数意义上的效度。

### 3.2 已覆盖的音频/MIDI 特征

| 用户要求的特征组 | 具体字段示例 |
| --- | --- |
| 频谱重心与频带分布 | `spectral_centroid_hz`、`spectral_bandwidth_hz`、`spectral_rolloff95_hz`、低/中/高频带占比、`air_6000_plus_pct`、`spectral_flatness` |
| 动态范围与 LUFS | `integrated_lufs`、`frame_dynamic_range_db`、`crest_factor_db`、`sample_peak_dbfs`、`clipping_ratio`、`silence_frame_ratio`、`loudness_range_proxy_lu`、MIDI `velocity_arc_p95_p5` |
| 节拍与速度变化 | 音频起音包络自相关 `beat_clarity_autocorr`、音频分窗 BPM/CV；MIDI 速度事件 min/median/max、`tempo_bpm_cv`、rubato 范围 |
| 音符密度与同时发声数 | `note_density_per_s`、`audio_onset_density_per_s`、`poly_mean`、`poly_p50/p95/max` |
| 和声变化频率 | `harmonic_changes_per_s`、`harmonic_mean_segment_s`、`harmonic_segment_cv`、`tonal_clarity`/音级熵、`bass_fourth_fifth_ratio` |
| 声部数量 | MIDI `parts`、`n_tracks_total`、每轨音符数、program/GN 名称、声道与音域 |
| 混音声像 | `stereo_correlation`、`stereo_width_ms`、`lr_balance_db`；MIDI CC10 `pan_mean` 与 `pan_spread_std`，用于区分声像意图和渲染实现 |

另外还提取旋律音程/节奏 4-gram 重复、级进比例、音域跨度、不协和音程波动、八大段力度弧和高潮位置等结构代理。

### 3.3 来源、版本与校验

五首作品的 FLAC/MIDI 均从远端作品分支匿名读取，未使用 token；本地临时文件不进入 git。
[works.json](works.json) 记录完整来源与 sha256，五首评分卡中的 `sha256_checks` 均为 `*_match: true`。

| work_id | 来源分支 @ head | FLAC sha256 前缀 | MIDI sha256 前缀 | 校验 |
| --- | --- | --- | --- | --- |
| `autumn-monologue-v1` | `trae/agent-19431455b2eade0e` @ `421e436e` | `a10a47b4` | `07ac214e` | FLAC/MIDI 均匹配 |
| `autumn-monologue-v2` | `autumn-monologue-v2` @ `4b8fb3ff` | `cacce228` | `0ef2a544` | FLAC/MIDI 均匹配 |
| `tape-a-piano` | `trae/agent-19431455b2eade0e` @ `421e436e` | `fe3a5da6` | `c8d8f177` | FLAC/MIDI 均匹配 |
| `tape-b-strings` | `trae/agent-19431455b2eade0e` @ `421e436e` | `66927259` | `50ca98ee` | FLAC/MIDI 均匹配 |
| `tape-c-lightorch` | `trae/agent-19431455b2eade0e` @ `421e436e` | `a43a95bc` | `9dd09b78` | FLAC/MIDI 均匹配 |

许可状态：仓库根 [LICENSE](../../LICENSE) 为 MIT；但 `sketches/` 下未发现单独的音频/MIDI 素材许可文件，
因此**资产级许可标记为 `UNVERIFIED`**，不能把代码仓库 MIT 自动解释为音频著作权或商业使用授权。
外部评审数值的原文、作者、链接和许可也不在仓内，同样标记为 `UNVERIFIED`。

### 3.4 复现命令

```bash
# 1) 从 works.json 登记的远端分支重新提取素材到临时目录（音频不进 git）
.venv/bin/python - <<'PY'
import json
import subprocess
from pathlib import Path

out = Path('/tmp/scoreir-model-critic-src')
out.mkdir(parents=True, exist_ok=True)
doc = json.loads(Path('evaluation/model-critic/works.json').read_text(encoding='utf-8'))
for work in doc['works']:
    for field, ext in [('flac_path', 'flac'), ('midi_path', 'mid')]:
        data = subprocess.check_output(['git', 'show', f"{work['source_branch']}:{work[field]}"])
        (out / f"{work['work_id']}.{ext}").write_bytes(data)
PY

# 2) 生成评分卡、CSV、Markdown 与外部对照
.venv/bin/python -m evaluation.model_critic run

# 3) 运行单元测试与人类评分管线回归
.venv/bin/python -m pytest tests/test_model_critic.py \
  tests/test_evaluation_pipeline.py tests/test_reviews_pipeline.py -q
```

本次新增的 [tests/test_model_critic.py](../../tests/test_model_critic.py) 覆盖：
分段映射与取整、最小合法 SMF 解析、合成 WAV 音频特征、八维评分与合成维公式、外部评分折算/Top 3 排序、
CLI 写卡且声明不写人类评分表。验证结果：

- 定向回归：`tests/test_model_critic.py tests/test_evaluation_pipeline.py tests/test_reviews_pipeline.py`
  → **40 passed**。
- 扩大回归：`pytest tests -q --deselect tests/test_mutation.py::test_selftest_all_pass --deselect tests/test_mutation.py::test_every_mutation_changes_text_and_parses --deselect tests/test_playability.py::test_real_published_scores_no_regression`
  → **1141 passed, 11 skipped, 3 deselected, 758 subtests passed**。

## 4. 为什么不能直接使用 baseline TF-IDF 文本模型

本地 `artifacts/review-corpus/models/baseline_tfidf_logreg.joblib`（Git 忽略，不随仓提交）是：

- 一个 `dict{'en','zh'}`，每个语言键对应一个 sklearn `Pipeline`；
- 特征是文本 `FeatureUnion`：英文 word/char TF-IDF，中文 jieba word TF-IDF；
- 分类器是 `OneVsRestClassifier(LogisticRegression)`，输出 `melody/harmony/rhythm/orchestration/mixing/timbre/emotion/vocals`
  八个 **aspect 多标签 0/1**；
- 训练标签来自弱规则 aspect 标注，**不是人类 1–5 质量评分**；
- 输入面是字符串。把音频采样数组或音频统计量直接传入文本向量化器会在特征抽取阶段失败；
  该模型也没有“音频特征 → 质量分”的学习型权重。

因此 [model_critic.py](../model_critic.py) **没有加载或调用该 joblib**，只复用以下可追溯口径：

1. [reviews/manifest/summary.json](../../reviews/manifest/summary.json)：3000 条乐评的 aspect 分类、分布、
   语料 sha256 与 `CC-BY-SA-4.0` 许可计数；
2. [reviews/manifest/baseline_metrics.json](../../reviews/manifest/baseline_metrics.json)：文本 baseline 的
   per-aspect F1 与“标签为弱规则、非人类金标”的可靠性背景；
3. [reviews/rubric.json](../../reviews/rubric.json)：aspect → 生成器参数/只读测量代理的映射、证据等级与
   “代理量不是听感本身”的使用协议；
4. [evaluation/dimensions.json](../dimensions.json)：本体系八维语义与 1/3/5 锚点。

需要明确：manifest/rubric **没有提供可直接用于音频评分的数值回归权重**。评分卡中的指标权重是
`model-critic-rules-v0.1` 的显式工程启发式（例如频谱、动态、复音、MIDI 结构指标的权重），
它们可审计、可复算、可在未来人耳校准后调整，但不能被描述成“乐评语料训练出来的音频权重”。

## 5. 五首作品对照表

完整数值见 [comparison.md](comparison.md) 与 [scores.csv](scores.csv)。下表单元格为 `整数分 (raw)`。

| 作品 | 旋律 | 和声 | 节奏 | 配器 | 音色 | 动态 | 情绪 | 整体 | 总分 raw |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 | 4 (4.174) | 3 (3.390) | 4 (3.891) | 4 (4.143) | 4 (3.594) | 5 (4.588) | 4 (4.120) | 4 (3.986) | **3.986** |
| v2 | 4 (4.100) | 3 (3.420) | 4 (3.730) | 4 (3.750) | 3 (3.400) | 5 (4.700) | 4 (4.210) | 4 (3.900) | **3.904** |
| A | 3 (3.120) | 4 (3.640) | 4 (4.410) | 4 (3.930) | 3 (3.430) | 4 (3.950) | 4 (3.770) | 4 (3.750) | **3.751** |
| B | 3 (3.120) | 4 (3.950) | 4 (4.190) | 4 (4.340) | 4 (3.510) | 4 (3.580) | 3 (3.400) | 4 (3.730) | **3.728** |
| C | 3 (3.120) | 4 (3.860) | 4 (4.070) | 4 (3.920) | 3 (3.340) | 3 (3.470) | 4 (3.790) | 4 (3.650) | **3.653** |

## 6. 外部评审折算与最大三维分歧

外部数值来自用户在任务中提供的信息，仓内没有原文；折算为线性映射：

- 74/100 → `74 / 100 × 5 = 3.70`；
- 8.1/10 → `8.1 / 10 × 5 = 4.05`；
- 八维分同样按 `/10 × 5` 折算。

总分上，v1 的模型 raw 3.986 对 74 分评审高 **+0.286**，对 8.1 分评审低 **-0.064**。
这只说明总量级接近，不说明模型已校准。

| 排名 | 外部维度 → 本体系 | 外部 1–5 | 模型 raw | 差（模型-外部） | 映射强度 |
| ---: | --- | ---: | ---: | ---: | --- |
| 1 | 和声 → `harmonic_direction` | 4.00 | 3.390 | **-0.610** | direct |
| 2 | 曲式 → `dynamics_breath` | 4.00 | 4.588 | **+0.588** | weak-proxy |
| 3 | 混音 → `timbral_comfort` | 4.15 | 3.594 | **-0.556** | proxy |

### 6.1 和声：主要是模型看不出来，且代理口径窄

模型依据是和声变化 `0.9011/s`、调性清晰度 `0.236`、低音四五度进行比例 `0.1792`、和声段长 CV `0.8009`。
这些量只能描述变化密度、音级集中度、低音进行和节奏规则性，**无法识别和弦色彩、挂留/副属、转调说服力、
声部连接、终止审美或演奏表达**。此外，转调会提高十二音级熵，使“调性清晰度”代理偏低。

因此，-0.61 的差距不能证明外部评审过宽，也不能证明模型更正确；它首先暴露的是规则模型缺少和声审美理解。

### 6.2 曲式：弱映射造成的口径错位，不应直接比较

本体系没有独立“曲式”维度。当前把外部曲式分暂时映射到 `dynamics_breath`，模型依据是帧动态 14.28 dB、
力度弧 21.88、速度范围 12 BPM 和留白比例。这些指标只覆盖分句、起伏和呼吸的一部分，
**完全不能识别段落结构、主题材料发展、再现、对比和整体建筑感**。

所以 +0.588 应解读为“动态/呼吸代理读数较高”，不是模型认为自己的曲式判断优于人类评审。
后续若要做正式对照，应在人类评分表中增加曲式维度，或把该外部维度标为不可比并排除出 Top 分歧。

### 6.3 混音 → 音色舒适度：可测技术局限与主观/整体判断的混合

模型依据包括 `>6kHz` 仅 0.311%、4–16 kHz 仅 1.15%、频谱中心 621.3 Hz、立体声宽度 0.0697、
相关系数 0.8696。它们能支持“该 GM 合成渲染频带偏窄、声场不宽”的技术核查。

但外部混音 8.3 可能综合了频段平衡、清晰度、混响品味、动态处理、播放设备和艺术取舍；
规则模型不能评价专业混音的审美选择，也没有完整的 ITU-R BS.1770 LRA、真峰值、相位/掩蔽或主观音质评估。
因此该分歧是**可复测技术特征 + 维度口径差异 + 主观偏好/经验判断**的混合，不能简单归因于任一方。

外部“个性 7.9”在本体系八维中没有对应项，已标为 `unmapped`，没有塞入 `overall_liking` 或其他维度。

## 7. 已知偏差与后续校准

1. **没有人耳效度**：当前阈值来自工程先验，未计算与 R1/R2 人类评分的 Spearman/Kendall、MAE/RMSE、
   ICC 或置信区间；不能替代 R1。
2. **GM 合成渲染偏差**：五首素材带有明显 General MIDI 渲染特征，频带、混响、乐器质感和真实演奏细节受限；
   模型可能把渲染器局限误记为作曲/配器问题。
3. **音频速度估计噪声**：长曲分窗自相关会出现倍频/半频和窗口不稳定；本报告优先采用 MIDI 速度图，
   音频 BPM/CV 只作交叉核查。
4. **和声代理受转调影响**：音级熵和低音进行不能替代功能和声分析。
5. **声像意图不等于渲染结果**：MIDI CC10 只记录意图；最终声场以 FLAC 测量为准，v2 即出现二者背离。
6. **小差异不显著**：五首作品的 raw 分差未经置信区间或重复测量验证，不应据此对外宣称 v1“胜过”v2。
7. **外部评审出处缺失**：只有用户提供的数值，不能补造评审者、链接、评语或许可。

若未来进行校准，建议先让 R1 及至少一名额外评分者在不知道模型分和作品版本的情况下完成同批盲评，
再把本报告的固定规则分与人类共识做排序相关性、绝对误差和分层偏差分析；阈值调整必须使用独立留出集，
不能先在这五首上反复调规则再声称有效。

## 8. 合规与交付边界

- 本报告与全部模型产物均位于 `evaluation/model-critic/`，代码位于 `evaluation/model_critic.py`，
  测试位于 `tests/test_model_critic.py`。
- 未修改 `evaluation/pilot-pack/ratings_R1.csv` 或任何人类评分表；模型分均带 `human_rating=false`、
  `written_to_human_sheet=false` 标记。
- 工作在本地分支 `trae/model-critic-proxy-scores` 进行；**不推送到 main、不发布、不开对外 PR、
  不使用或输出任何访问令牌**。
- 本报告不是人类听评结论，也不构成对外质量认证；它是可复算的模型代理评分和问题定位清单。

# ScoreIR 项目状态报告 — 2026-12-21

> 覆盖范围：音乐线曲目资产、表现层模型与数据治理、渲染/母带门禁、已合 PR 清单、已知问题与后续方向。
>
> 所有数据均可回溯到仓库内可执行脚本与静态文件（`examples/rendered_scores/audio-qc.json`、`models/model-card.md`、`models/data-manifest.json`、`tools/master.py`、`tools/apply_performance.py`）。本文不声明任何超出源码/脚本可证范围的结论。

---

## 1. 音乐线现状

### 1.1 八首可用曲目清单

| 曲目 | 调性 / 调式 | 拍号 | base tempo | 左手织体 | 渲染时长 | modulation | 母带 |
|---|---|---|---|---|---|---|---|
| hanchan 《寒蝉》 | B♭ Maj | 4/4 | ♩=88 | `arp16`（16 分密集分解织锦） | 136.94 s | — | PASS |
| yeyu 《夜雨》 | F natural min | 9/8 | ♩.=63 | `weave9`（9 个八分 3×3/8 非对称摇曳） | 141.94 s | — | PASS |
| shanlan 《山岚》 | E Mixolydian | 5/8 | ♩=48 | `stagger5`（5 个八分 2+3 非对称点刺） | 131.47 s | — | PASS |
| guzhou 《孤舟》 | G Maj | 2/4 | ♩=60 | `drone4`（低音 drone 持续 + 偶发八度点缀） | 135.35 s | G→E min (color) | PASS |
| duanxian 《断弦》 | C nat min → A♭ maj | 6/8 | ♩.=50 | `pulse6`（6 八分重音脉冲织体） | 178.01 s | 第 25 小节 同主音大小调 | PASS |
| benlei 《奔雷》 | D Maj → B min | 4/4 | ♩=140 | `chord8`（4 组 × 2 八分三和弦刺） | 132.55 s | 第 32 小节 关系小调 | PASS |
| yuanyan 《远烟》 | A# min → C# maj | 3/4 | ♩=58 | `ripple3`（3 四分波涟漪 完整三和弦→缺根→低音） | 135.24 s | 第 18 小节 等音转换 | PASS |
| jijian 《急涧》 | G Mix → D Dor | 2/2 | ♩=84 | `burst4`（16 十六分组短促冲） | 140.56 s | 第 28 小节 调式交替 | PASS |

> 数据来源：`examples/rendered_scores/audio-qc.json`（`pieces.*.master` + `per_second_rms` + `gate`）。

### 1.2 入仓覆盖度

每首作品的四类源文件均已入库：

| 层 | 路径 | 覆盖曲目 |
|---|---|---|
| 曲目源谱（ScoreIR 文本） | `corpus/scores/piano/{hanchan,yeyu,shanlan,guzhou,duanxian,benlei,yuanyan,jijian}.txt` | 8/8 |
| 编译后 IR（JSON） | `corpus/ir/piano__{hanchan,...,jijian}.json` | 8/8 |
| tempo map | `corpus/performance/{hanchan,...,jijian}-tempo.json` | 8/8 |
| 创作脚本 | `compositions/{hanchan,...,jijian}.py` | 8/8 |
| 最终交付 FLAC | `examples/rendered_scores/{hanchan,...,jijian}/{stem}-dd-master.flac` | 8/8 |
| 母带审计指标 | `examples/rendered_scores/{hanchan,...,jijian}/{stem}-dd-master-metrics.json` | 8/8 |

### 1.3 织体与调性谱系（新增曲目贡献）

- 拍号覆盖：4/4, 2/4, 6/8, 9/8, 5/8, 3/4, 2/2
- base tempo 覆盖：♩.=50（Largo）~ ♩=140（Presto）
- 调性/调式覆盖：Maj, nat min, Mixolydian, modulation（同主音大小调 / 关系小调 / 等音 / 调式交替）
- 织体名称：`arp16`, `weave9`, `stagger5`, `drone4`, `pulse6`, `chord8`, `ripple3`, `burst4`（每首独特，无重复）

---

## 2. 表现模型与数据治理

### 2.1 v1 vs v2 指标

| 指标 | v1 (100 pairs, ~244K samples) | v2 (500 pairs, 1.22M samples) | zero-baseline | 备注 |
|---|---|---|---|---|
| vel residual MAE (units) | 9.56 | **23.35** | 14.37 (v1) / 24.71 (v2) | |
| vel residual R² | 0.119 | 0.037 | 0 | |
| vel MAE 改进率 | **33.4%** | **5.5%** | — | |
| onset deviation MAE (sec) | 23.7 | **60.0** | 27.6 (v1) / 64.8 (v2) | 当前禁用 |
| onset R² | 0.055 | 0.032 | 0 | |

> 数据来源：`models/model-card.md §6`、`models/inference-pipeline.md §Performance Metrics`。
>
> **R² 下降 ≠ 模型变差** — v2 baseline 从硬编码常量 80 改成 score 实际 velocity，residual 分布变宽（非零均值）。**MAE 改进率才是真实有用指标**。

### 2.2 模型卡（xiwei-perf-v2.pkl）

| 项 | 内容 |
|---|---|
| 架构 | Ridge 回归（sklearn α=1.0），2 独立 head（velocity residual / onset deviation） |
| 特征 | 8 维 per-note（pitch_norm, beat_in_bar, duration, gap_before/after, chord_size, pedal_down, sustain_prev） |
| 训练数据 | ASAP v1.0.0 — 500 perf pairs — composer-stratified 80/20 split seed=42 |
| 权重格式 | 单 pickle ~1.8 KB（numpy coef/intercept + 元数据字典） |
| SHA256 | `e20602d3968832b8597bf0822cd21ac893efce2ac763ab06c578d38e30a5ef39`（v2），`8e9d51862229a22301326fa3ceadd095272ba880c647844b4c4a61219efb0150`（v1） |
| 存储 | `models/xiwei-perf-v1.pkl`, `models/xiwei-perf-v2.pkl`, `models/*.pkl.sha256` |

### 2.3 onset head 默认停用原因（源码可证）

| 检查 | 实测数据 | 含义 | 根因 |
|---|---|---|---|
| ASAP 同曲 score vs performer 总时长 | 1.06× ~ 1.69× | 两文件速度基准不同 | 无 DTW 对齐，performer 自由 rubato |
| `performer_onset − score_onset` 全库统计 | mean +45 s, std 100 s | 差值是累积 tempo 比例，不是微表情 | onset head 的训练目标本身不可用 |
| 改用"拍"为单位 | mean +45 拍, p90 413 拍 | 贪心 pitch+duration 配对不可靠 | 音符配对方法粗糙 |
| 当前 v2 模型 `mae_val` | **60.0 s** | 远大于门禁阈值 0.20 s | 门禁触发，onset deviation 清零 |

**门禁实现**（`tools/apply_performance.py` 第 41–45 行 + 第 238–258 行）：

```python
ONSET_USABLE_MAX_S = 0.20  # 硬阈值，CLI 参数不可覆盖
onset_usable = isinstance(onset_mae, (int, float)) and 0.0 < float(onset_mae) < ONSET_USABLE_MAX_S
if onset_usable:
    # 应用 onset 偏移（clamp 到 ±0.10s）
else:
    onset_offset = np.zeros_like(onset_offset)  # 强制清零
```

强制启用的后果：`±20–35 s` 抖动，把 2 分钟曲子拉长到 2:44 并制造整秒数字静音（见 `model-card.md §8` 实测）。

### 2.4 数据清单与许可边界

**训练数据不在仓库入库**（体积 + 许可限制）。原始 ASAP/MAESTRO 通过外部脚本获取，训练/评估在 `/tmp` 完成。

| 数据集 | 许可 | 获取方式 | 本仓库入什么 |
|---|---|---|---|
| ASAP v1.0.0 | **CC BY-NC-SA 4.0**（非商用 + 同许可分发） | `git clone --branch v1.0.0 https://github.com/fosfrancesco/asap-dataset.git` | manifest.json + split 脚本 + 权重（继承 NC 限制） |
| MAESTRO V3 | **CC BY-NC-SA 4.0** | `curl -L https://storage.googleapis.com/magentadata/datasets/maestro/v3.0.0/maestro-v3.0.0-midi.zip` | 仅适配，未训练 |

**许可边界**（`models/data-manifest.json §data_governance`）：
- 原始音频 → **绝不入库**（体积 + NC 限制）
- 派生权重（`models/*.pkl`） → 允许入库但**继承 CC BY-NC-SA 4.0 非商用限制**
- 派生参数（tempo map / 表现层参数 JSON） → 纯算法输出，**不携带 NC 限制**，可商用分发

**防入库**：`.gitignore` 已排除 `*.wav`（渲染中间产物）、`.env`/密钥文件、`artifacts/`/`build/` 临时目录。

**可复现划分**：`models/split_asap.py` 按 composer 分层 80/20，seed=42。

---

## 3. 渲染与母带门禁

### 3.1 48 kHz 原生采样要求

| 项 | 值 |
|---|---|
| 采样后端 | `render_piano.py sampler` + Slender Salamander Grand Piano V3 |
| 采样锚点 | 15 anchors @ 48 kHz（midi 21,24,...,108） |
| 最终交付格式 | FLAC / 48 kHz / stereo / 24-bit（s32） |
| 导出命令 | `ffmpeg -c:a flac -sample_fmt s32`（在 `scoreir.mastering` 内部执行） |

> Salamander 镜像从 tonejs mirror（`https://tonejs.github.io/audio/salamander/wav/anchor-<note>.mp3`）下载，再用 ffmpeg 转 48 kHz stereo WAV。

### 3.2 母带门禁（master.py）

`tools/master.py` 第 17–23 行定义四条门禁，返回非零退出码供 CI 卡关。实际判定（第 112–121 行）：

```python
ok = (ck["peak_ok"] and ck["no_new_clipping"]
      and ck["loudness_in_range"]
      and dyn_preserved is not False       # 三态：true/false/"not_evaluated"
      and (a.allow_gap or not long_gap))   # >10s 静音需 --allow-gap
```

| 门禁 | 阈值 | 判定口径 | 备注 |
|---|---|---|---|
| **真峰值** | true_peak ≤ −1.0 dBTP | ITU-R BS.1770-4 true peak（4× 过采样） | 8 首均在 −1.64 ~ −1.99 dBTP |
| **削波** | 无新增削波 | 母带前后 clipping_ratio 不增 | 8 首全部 0 |
| **响度范围** | −24 ≤ LUFS ≤ −8 | ITU-R BS.1770-4 integrated loudness | 8 首均 target = −18 LUFS |
| **动态保留** | LRA ≥ `--lra-threshold`（默认 6.0 LU） | ITU-R BS.1770-4 Loudness Range | 独奏钢琴需手动 `--lra-threshold 2.0` |
| **意外静音** | 中段（首末 2s 外）无 >10s 静音 | per-second RMS 扫描 | 8 首 mid_section_max_consecutive_silent = 0 |

### 3.3 LRA 的 pyloudnorm → ffmpeg ebur128 回退链路

`tools/master.py` 第 38–65 行实现 `_ffmpeg_ebur128_lra()`：

1. 用 `ffmpeg -filter_complex ebur128=peak=true` 实测 LRA
2. 关键修复：**`re.finditer` 取最后一个 match**（ffmpeg 在初始静音帧输出 placeholder LRA=0.0，真实值在 integrated loudness 终段）
3. pyloudnorm 不可用时自动走此链路，metrics JSON 里标注 `lra_source: "ffmpeg_ebur128"`

**LRA 三态布尔**（第 105–108 行）：
- `true` / `false` — 有真实值
- `"not_evaluated"` — pyloudnorm + ffmpeg 全不可用（工具侧问题，不是动态被压平）
- 门禁逻辑：`dyn_preserved is not False`（即 `false` 才失败，`not_evaluated` 不卡）

**独奏钢琴阈值**：8 首作品渲染 LRA 实测 2.6 ~ 6.7 LU（jijian 6.7、benlei 2.6），`--lra-threshold 2.0` 可覆盖。默认 6.0 LU 为交响作品设计。

### 3.4 八首母带实测

| 曲目 | LUFS (target −18) | LRA | 真峰值 | 门禁 overall |
|---|---|---|---|---|
| hanchan | −18.11 | 2.8 LU | −1.64 dBTP | PASS |
| yeyu | −18.0 | 3.7 LU | −1.80 dBTP | PASS |
| shanlan | −18.0 | 4.4 LU | −1.68 dBTP | PASS |
| guzhou | −18.0 | 3.9 LU | −1.81 dBTP | PASS |
| duanxian | −18.01 | 5.4 LU | −1.69 dBTP | PASS |
| benlei | −18.0 | 2.6 LU | −1.99 dBTP | PASS |
| yuanyan | −18.0 | 4.0 LU | −1.64 dBTP | PASS |
| jijian | −18.0 | 6.7 LU | −1.85 dBTP | PASS |

---

## 4. 已合 PR 与 merge commit 清单

| PR | merge commit | branch | 合入内容 | 合入日期（commit） |
|---|---|---|---|---|
| **#33** | `a70cbe8` | `docs/model-data-governance` | `models/model-card.md`、`models/data-manifest.json`、`models/split_asap.py`、`models/inference-pipeline.md`、SHA256 修复 | 2026-12-21 |
| **#32** | `95e2419` | `feat/four-new-pieces-batch2` | `duanxian`/`benlei`/`yuanyan`/`jijian` 四首第二批 + modulation + 四套新织体 | 2026-12-20 |
| **#31** | `d755a20` | `feat/four-new-piano-pieces` | `hanchan`/`yeyu`/`shanlan`/`guzhou` 四首第一批 + solo-piano LRA threshold | 2026-12-20 |
| **#30** | `88485f4` | `fix/audio-silence-onset-head` | onset head 默认门禁（mae_val ≥ 0.20s 清零）、LRA ffmpeg ebur128 回退正则修复 | 2026-12-20 |
| **#29** | `7d965ab` | `docs/music-dataset-sharing` | 数据共享边界、许可兼容性与外部数据治理文档 | 2026-12-20 |
| **#28** | `55c1905` | `feat/xiwei-composition` | 《熹微》composition + A/B 表现层渲染 | 2026-12-19 |
| **#27** | facec61 | `feat/three-pieces-v2` | 《清露》《松风》《流云》三首 v2 | 2026-12-19 |

**当前 main HEAD**：`a70cbe8`（PR #33）。本地保留的分支均可从 `remotes/origin/feat/four-new-piano-pieces` / `feat/four-new-pieces-batch2` / `docs/model-data-governance` 恢复。

---

## 5. 已知问题

以下问题**均已定位根因并记录在源码/文档中**，而非主观假设：

### 5.1 旋律重合判定口径收窄（已修）

| 项 | 值 |
|---|---|
| **假阳性来源** | 独立作品 LH 三和弦平铺 onset sort 后 pitch 序列完全相同（如 benlei 和 jijian 都用 G1+B1+D2） |
| **原始错误判法** | track-wise 全音平铺 → overlap=8 假阳性 |
| **正确判法** | 取 RH 最高音（soprano-only pairwise 8-consecutive pitch overlap） |
| **当前状态** | cross_piece 8 首 pairwise overlap 全 0；`audio-qc.json` 已标注 `memory_copy_check_method: "Soprano-only pairwise"` |

### 5.2 LRA 阈值适配（硬编码问题）

| 项 | 值 |
|---|---|
| master.py 默认 `--lra-threshold` | **6.0 LU**（交响设计） |
| 独奏钢琴需要 | **2.0 LU**（benlei 实测 2.6 LU，低于 6.0 会误判 FAIL） |
| 修复位置 | 调用方需显式传 `--lra-threshold 2.0`；master.py 本身未改默认 |
| **风险** | 若忘记传参，benlei (2.6 LU) / hanchan (2.8 LU) / yuanyan (4.0 LU) 等会被误判 FAIL |

### 5.3 记忆性复制的判据（尚未引入训练集）

| 项 | 值 |
|---|---|
| **当前覆盖** | 仅做 "新作品 vs 现有 repo 曲目" pairwise soprano overlap |
| **缺失** | 训练集（ASAP）与新作品的 pairwise soprano overlap 检查 |
| **风险** | 若新作品旋律与 ASAP 训练集某曲在 soprano 上 8+ 连续 pitch 重合，velocity residual head 可能学到"抄来的模式" |
| **修复路径** | `memory_copy_check.py` 增加 `--train-split` 参数读 `models/splits/v2-train.json`，对训练集 piece 跑同样检查 |

### 5.4 其他已定位根因的技术坑

| 坑 | 根因 | 缓解 |
|---|---|---|
| ffmpeg ebur128 LRA 初始 0.0 占位 | ffmpeg 对文件起点静音帧输出 LRA=0.0（非真实值） | `re.finditer` 取**最后一个** match（真实 integrated loudness 终段） |
| onset head 强制启用的秒级抖动 | ASAP score vs perf 速度基准 1.06~1.69× 无 DTW 对齐 | `apply_performance.py` 硬门禁 `mae_val ≥ 0.20s` 清零 onset |
| v2 训练 residual 整体偏移 | 推理时 baseline velocity 分布（perform.py 分层）比训练时（ASAP quantized score 固定附近）宽 | 推理端 residual 先去中心化（减 mean）再 clamp |

---

## 6. 下一步与不能主张的结论

### 6.1 下一步（可执行、可验收）

1. **DTW 对齐 ASAP score/perf** — 让 onset head 训练目标有效，`mae_val` 降到 0.20 s 以下解除门禁
2. **训练集 memory copy check** — `memory_copy_check.py --train-split models/splits/v2-train.json` 引入 ASAP 训练集 pairwise 检查
3. **master.py 默认 solo-piano 友好的 LRA 阈值** — 或用配置文件声明作品类型（solo piano / orchestral），自动选阈值
4. **MAESTRO V3 训练适配** — 已实现 `tools/train_performance.py --mode maestro`，但未跑训练/评估
5. **八首 A/B 试听矩阵** — 对 velocity residual 开启/关闭做正式盲测，补 Qualitative 评估

### 6.2 不能主张的结论（本文刻意不写）

以下结论**在当前源码/脚本证据下无法支撑**，因此刻意不在项目对外文档里出现：

| 不能写 | 为什么 |
|---|---|
| "onset head 修了能用" | 当前无 DTW 对齐，`mae_val=60s` 远高于 0.20s 门禁阈值。未完成 DTW 前**不能**声称 onset 可用 |
| "v2 比 v1 更好" | v2 baseline 从硬编码 80 改成 score 实际 velocity，残差分布变宽，**MAE 改进率 5.5% 才是真实指标，R² 下降≠模型变差**。v1/v2 baseline 定义不同，不能横比 |
| "训练数据已入库" | 原始 ASAP/MAESTRO **绝不入库本仓库**（`.gitignore` 防、数据体积大、NC 许可）。仓库只存 manifest.json + split 脚本 + 派生权重（继承 NC） |
| "商用没问题" | `models/*.pkl` 继承 ASAP **CC BY-NC-SA 4.0 非商用**，权重文件不可用于闭源商业产品。仅 tempo map / 表现层参数 JSON 可商用 |
| "音频质检全自动化" | 静音检测 / LUFS / peak 已自动化；**LRA 在 pyloudnorm 缺失时需手动调用 ffmpeg**，不影响门禁但 metrics JSON 标注 `not_evaluated` 属手动触发 |
| "所有八首均为 100% 原创" | 已做 soprano-only pairwise overlap 检查全 0，但**未覆盖训练集（ASAP）与新作品的 pairwise 检查**——需引入 `models/splits/v2-train.json` 才能声称"训练集无重合" |

---

**撰写日期**：2026-12-21
**对应 main HEAD**：`a70cbe8`（PR #33 `docs/model-data-governance` merge）
**本文可定位路径**：[docs/PROJECT_STATUS_2026-12-21.md](./PROJECT_STATUS_2026-12-21.md)

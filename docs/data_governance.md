# 外部训练数据治理：硬约束与可执行准入规则

> 适用范围：ScoreIR / 音乐线的一切外部训练数据，包括谱面、MIDI、音频、IR、演奏参数、模型输出、评测集与“公开可下载”的数据集。
>
> 性质：**硬约束（hard constraint），默认拒绝（default deny）。** 不是“建议”，不是“最佳实践”，不通过门禁就不能进入训练/创作/发布链路。
>
> 关联文档：[`docs/music_dataset_sharing.md`](music_dataset_sharing.md)（数据共享边界、许可兼容性、dataset card）。本文只回答“外部数据怎么进来、进来后怎么用、怎么证明没有破坏原创性与自然生长”。

---

## 0. 一句话规则

**外部数据只能“看”和“考”，不能“替我们长”；能进来的每一条都要有来源、许可、用途、采纳结论；进来后不能主导风格，不能整段搬运，不能改写已发布作品。**

---

## 1. 三条车道：reference / eval / creation

所有外部数据必须被显式归入以下三条车道之一；没有车道标签的数据视为**未准入**。

| 车道 | 用途 | 是否进入训练 | 是否进入创作 | 默认许可要求 | 记录 |
|---|---|---|---|---|---|
| **R — Reference** | 参照、对比、风格分析、文献/乐理研究 | 否 | 否 | 可含 NC/研究用途，但不得再分发 | 来源、许可、用途、是否采纳 |
| **E — Evaluation** | 评测、基准、回归、消融、污染检查 | 否（永不训练） | 否 | 优先 CC0/PD/CC BY；NC 仅限非商业内部评测 | 评测集版本、污染检查、leaderboard 记录 |
| **C — Creation** | 进入训练/微调/创作语料 | 是 | 是 | 仅 CC0/PD/CC BY 4.0/CC BY 3.0（附署名）；**不含 NC/SA/ND/未知** | 逐条来源、许可、用途、采纳、配比、记忆性检查 |

**默认状态：** 新外部数据一律先进入 **R**；要进 **E** 需登记评测用途；要进 **C** 必须走“例外审批”（见 §7），且通过 §3 全部门禁。

**关键区别：**

- R/E 车道的数据**不得**出现在训练 JSONL、微调集、生成 prompt 的检索上下文里。
- E 车道的数据**永不**进入训练；每次训练前要做污染检查（§6）。
- C 车道的数据**必须**能回答“它具体贡献了哪个 token/哪个 motif”，不能只写“参考了某数据集”。

---

## 2. 数据流与门禁总览

```text
外部数据
  │
  ├─ G0 来源/许可门禁 ──► 拒收（记录）或进入 R
  │
  ├─ G1 去重 ──────────► 拒收（记录）
  ├─ G2 质量下限 ──────► 拒收（记录）
  ├─ G2.5 加工/规范化 ─► 无法编译/规范化则拒收（记录）
  ├─ G3 风格偏离 ──────► 拒收或降级为 R/E（记录）
  │
  ├─ 申请进入 C（例外审批）
  │     ├─ G4 配比上限 ──► 超限则重配/拒收
  │     ├─ G5 记忆性复制 ─► 拦截/重写
  │     └─ G6 自然生长 ──► 不通过则不发布
  │
  └─ 发布/训练（带 ledger、manifest、report）
```

每一道门禁都必须输出**机器可读报告**；拒收也要记录，禁止静默丢弃。

---

## 3. 可执行准入规则

### G0 来源与许可门禁

**目的：** 证明不了合法，就不进来。

| 检查 | 规则 | 不通过 |
|---|---|---|
| 来源可追溯 | 必须有 `source_url` / `source_id` / `retrieved_at` / `sha256` | 拒收 |
| 许可明确 | 必须有 SPDX 或明确许可名称 + 许可链接 | 拒收 |
| 权利主张 | `<rights>` / metadata / 页面出现 ©、Copyright、All Rights Reserved、保留权利 | 拒收（即使作品本身可能 PD） |
| 作曲者 PD 判定 | 作曲者可识别，且逝世年份 + 70 ≤ 当前年（取欧盟/中国较严标准；美国发表后 95 年另核） | 拒收或标 `pd_unverified`，不得进 C |
| 编曲/记谱 | `arr. by` / 编者/出版社可识别；不能证明 PD 的编曲层 | 拒收 |
| 数据集标签 | 数据集自称 CC0/PD 不够；必须逐份 rights 检查 | 拒收或降级 R |
| 许可兼容 | C 车道仅允许 CC0/PD/CC BY 4.0/CC BY 3.0；NC/SA/ND/研究用途/未知不进 C | 拒收或只进 R/E |
| 第三方素材 | 采样、IR、SoundFont、图片、字体等逐项登记 | 缺一项即拒收 |

**实现起点：** 复用 [`tools/corpus/license_gate.py`](../tools/corpus/license_gate.py) 的规则；新增 `governance_gate.py` 时不得放宽“© 即拒、查不到即拒”。

**记录字段：** `source_url`, `source_id`, `license`, `license_url`, `rights_text`, `pd_basis`, `retrieved_at`, `sha256`, `decision`, `reason`。

### G1 去重

**目的：** 不重复计数，不把同一作品换个文件名塞进来。

| 层级 | 方法 | 阈值 | 动作 |
|---|---|---|---|
| 文件级 | SHA-256 | 完全相同 | 拒收 |
| 文本级 | MinHash / SimHash / Jaccard | ≥ 0.90 | 拒收或合并 |
| 旋律级 | 音高+时值 n-gram（8 音） | 完全匹配 | 拒收 |
| 结构级 | 最长公共子序列（LCS） | ≥ 4 小节 | 人工复核；≥ 8 小节拒收 |
| 音频级 | Chroma/embedding 相似度 | ≥ 0.95 | 拒收或标记为同源 |

**要求：** 去重不只看“文件”，还要看“作品”；同一曲目的不同编曲/调性/速度，算近重复，必须标记 `variant_of`。

### G2 质量下限

**目的：** 低质量数据不进训练；宁可少，不可脏。

| 类型 | 检查 | 下限 |
|---|---|---|
| 谱面 | 可解析、可往返、乐理硬错误 | 解析成功；roundtrip 通过；hard error = 0 |
| 结构 | 小节时值、拍号、声部 | 每小节时值精确等于拍号；声部归属明确 |
| 规模 | 长度/音符数 | 8 小节–12 分钟；≥16 个音符（练习片段可例外，但标 `short`） |
| IR | schema 校验、sha256 | schema 通过；sha256 可复算 |
| MIDI | 音高/时值/轨道 | 无 pitchless note；无超界；tempo map 可解析 |
| 音频 | 削波、静音、SNR、时长 | clipping = 0；非静音；SNR ≥ 30 dB（如可测）；时长与 MIDI 匹配 |
| 元数据 | 必填字段 | 100% 完整；缺一项即拒收 |

**“质量”不是“风格偏好”。** 不能因为“不喜欢这种风格”而判低质；风格问题走 G3 与 G4。

### G2.5 加工/规范化（必须经过我们的规则）

**目的：** 外部数据不能原样进入训练/创作；必须先被我们的规则“加工”成可校验、可追溯的形态。这是“不能直接用”的技术含义。

| 步骤 | 要求 | 不通过 |
|---|---|---|
| 解析 | 用我们的 parser/compiler 读入；不能读入即拒 | 拒收 |
| 编译 | 转成 ScoreIR（surface + analysis + anchor + sources/sha256） | 拒收 |
| 往返 | `compile → decompile` 必须通过；字面层无损 | 拒收 |
| 乐理校验 | 硬错误 = 0；软错误逐条记录 | 拒收或标 `advisory` |
| 规范化 | 统一音名/八度/时值/拍号/声部；不得保留原始文件的隐藏字段/宏 | 无法规范化则拒收 |
| 抽象 | 只保留训练需要的 token/结构；不得把原始文件字节直接塞进语料 | 拒收 |
| 变换记录 | 记录 `raw_sha256 → ir_sha256`、编译命令、规则版本、变换人/时间 | 缺记录则拒收 |
| 来源回链 | 每个 IR 节点保留 `source_ref`，能回到原始来源与许可 | 缺回链则拒收 |

**硬规则：**

- 外部数据不得以原始文件形态进入 `corpus/train`；必须先编译成 IR，再 tokenize。
- 不得直接复制外部谱面的 surface 文本作为训练输出；输出必须是我们的规则重新编码的结果。
- 加工不是“洗稿”：编译/规范化不改变作品归属，也不消除原许可；`source_ref` 与 `license` 必须随 IR 保留。
- 加工后的 IR 仍受原许可约束；CC BY-NC 数据即使被编译成 IR，也不会变成 CC0。

### G3 风格偏离

**目的：** 外部数据不能把我们的风格带偏；可以“参考”，不能“主导”。

| 检查 | 方法 | 默认阈值 | 动作 |
|---|---|---|---|
| 风格嵌入 | 训练/使用风格分类器或 embedding | 与我们的 rolling centroid cosine < 0.70 | 降级 R/E，不进 C |
| 风格置信度 | 分类器对“外部风格”的置信度 | > 0.80 | 降级 R/E |
| 节奏/织体 | 节奏密度、和弦复杂度、音域 | 超出我们 P5–P95 区间 | 人工复核 |
| 时代/体裁 | 标签分布 | 偏离基线 > 2σ | 降级 R/E |
| 文化语境 | 工尺/减字谱/古琴等 | 规则不兼容 | 只进 R，不进 C |

**注意：** 风格偏离不是“坏数据”；它是“不适合进 C 的数据”。R/E 仍然有价值。

### G4 配比上限（防止同质化）

**目的：** 外部语料不得主导风格分布。

| 指标 | 默认上限 | 计算口径 | 超限动作 |
|---|---|---|---|
| 外部 token 占训练 token | **≤ 20%** | 外部 C 车道 token / 总 token | 重配或拒收 |
| 单一来源占比 | **≤ 10%** | 该来源 token / 总 token | 重配 |
| 单一作曲家/时代占比 | **≤ 5%** | 该组 token / 总 token | 重配 |
| 原创占比 | **≥ 80%** | 原创 token / 总 token | 不足则补原创或降外部 |
| 风格分布 KL | **≤ 0.10** | 训练集风格分布 vs 原创基线 | 重配 |
| 每批次外部样本 | **≤ 20%** | batch 内计数 | 采样器强制 |

**执行方式：**

- 训练前生成 `admission_report.json`，列出每个来源的 token/时长/曲目数/占比；
- 采样器按上限硬约束，不能靠“训练时随机”碰运气；
- 超过上限直接 fail，不允许“先训练再看”。

### G5 记忆性复制检查（防止整段搬运）

**目的：** 生成阶段禁止直接取用外部数据片段，防止把别人的乐句整段搬进来。

| 检查 | 匹配方式 | 拦截阈值 | 动作 |
|---|---|---|---|
| 音高 exact n-gram | 8 音（音高+时值） | 完全匹配 | 拦截/重写 |
| 音程序列 | 12 音区间序列 | 完全匹配 | 拦截/重写 |
| 最长公共子序列 | 音符级 LCS | ≥ 2 小节 | 拦截/重写 |
| 文本/歌词 | 8 词/8 字 n-gram | 完全匹配 | 拦截/重写 |
| 音频 | 音频 fingerprint / embedding | cosine ≥ 0.95 | 拦截/重写 |
| 灰色区 | 上述相似度 0.90–0.95 | — | 人工复核，记录理由 |

**生成阶段硬规则：**

1. **禁止检索式复制**：不得把外部 MIDI/音频片段直接拼进生成结果；不得把外部数据作为“继续生成”的 seed/prefix 直接输出。
2. **禁止 prompt 泄漏**：不得在 prompt 中粘贴整段外部旋律/歌词让模型“改写”；只能给风格/结构描述。
3. **生成后必检**：每个发布候选都要跑 G5；未通过不得发布。
4. **人工复核**：灰色区由维护者复核；复核记录进入 ledger。
5. **可解释**：每个发布作品要能说明“哪些 motif 是原创、哪些受外部启发、启发到什么程度”。

### G6 自然生长门禁

**目的：** 原创曲目的演化路径可追溯；外部数据不得改写已有作品。

| 指标 | 定义 | 目标/阈值 | 不通过 |
|---|---|---|---|
| Lineage 完整率 | 有父作品/版本/决策/外部影响边的作品占比 | **100%** | 不发布 |
| 外部影响占比 | 外部派生 motif 事件 / 总 motif 事件 | **≤ 5%** | 重写或降级 |
| Novelty | 1 − max cosine(新作, 自有旧作/外部库) | 0.20–0.80 | <0.20 重写；>0.80 人工复核 |
| 风格漂移 | 新作与自有 rolling centroid 的 cosine distance | 单次 ≤ 0.15；累计 ≤ 0.30 | 超限需审批 |
| 记忆率 | 命中外部 n-gram / 总 n-gram | **0** | 不发布 |
| 版本完整性 | 已发布作品是否被原地改写 | **0 次原地改写** | 回滚，改为新版本 |
| 人类决策覆盖 | 有明确作曲决策记录的作品占比 | **100%** | 补记录 |

**“自然生长”的操作定义：**

- 每首作品是一个 DAG 节点：`work_id`, `parent_ids`, `version`, `decisions`, `external_influences`, `diff`, `release_sha256`。
- 已发布作品**不可变**；修订必须新建版本，`supersedes` 指向旧版本。
- 外部数据只能作为**新作品**的影响边，不能作为**旧作品**的修改来源。
- 每次发布生成 `growth_report.json`：lineage 完整率、外部影响占比、novelty、风格漂移、记忆率。

---

## 4. 记录格式（可直接落地）

### 4.1 外部数据台账 `corpus/governance/external_ledger.jsonl`

每行一条外部数据；缺字段视为未准入。

```json
{
  "entry_id": "ext-2026-0001",
  "lane": "R",
  "source_name": "PDMX",
  "source_url": "https://zenodo.org/records/15571083",
  "source_id": "pdmx:123456",
  "retrieved_at": "2026-12-20T12:00:00Z",
  "license": "CC-BY-4.0",
  "license_url": "https://creativecommons.org/licenses/by/4.0/",
  "rights_text": "© 2019 Example Arranger",
  "pd_basis": null,
  "sha256": "…",
  "purpose": "style-reference",
  "adopted": false,
  "decision": "reject",
  "reason": "rights_text contains ©; dataset label not sufficient",
  "reviewer": "maintainer",
  "reviewed_at": "2026-12-20T12:05:00Z"
}
```

**必填：** `entry_id`, `lane`, `source_name`, `source_url`, `retrieved_at`, `license`, `license_url`, `sha256`, `purpose`, `adopted`, `decision`, `reason`, `reviewer`, `reviewed_at`。

### 4.2 拒收台账 `corpus/governance/rejections.jsonl`

```json
{
  "entry_id": "ext-2026-0002",
  "gate": "G3",
  "reason": "style embedding cosine 0.41 < 0.70; not eligible for creation",
  "action": "downgrade_to_R",
  "evidence": "admission_report.json#/style/0",
  "timestamp": "2026-12-20T12:10:00Z"
}
```

### 4.3 准入报告 `corpus/governance/admission_report.json`

```json
{
  "dataset": "scoreir-creation-v1",
  "generated_at": "2026-12-20T12:30:00Z",
  "gates": {
    "G0_license": {"passed": true, "rejected": 12},
    "G1_dedup": {"passed": true, "rejected": 3},
    "G2_quality": {"passed": true, "rejected": 5},
    "G3_style": {"passed": true, "downgraded": 8},
    "G4_ratio": {"passed": true, "external_token_share": 0.18},
    "G5_memorization": {"passed": true, "blocked": 0},
    "G6_growth": {"passed": true, "lineage_coverage": 1.0}
  },
  "sources": [
    {"name": "PDMX", "token_share": 0.07, "license": "CC-BY-4.0"},
    {"name": "GiantMIDI-Piano", "token_share": 0.09, "license": "CC-BY-4.0"}
  ]
}
```

### 4.4 作品血缘 `corpus/governance/lineage.jsonl`

```json
{
  "work_id": "scoreir:piano:anyong:v1",
  "parent_ids": [],
  "version": 1,
  "released_at": "2026-12-20",
  "release_sha256": "…",
  "decisions": ["D minor", "12/8", "canon with invertible counterpoint"],
  "external_influences": [
    {"entry_id": "ext-2026-0001", "scope": "style-reference", "adopted": false}
  ],
  "human_review": "maintainer",
  "ai_assisted": false,
  "supersedes": null
}
```

---

## 5. 生成阶段的硬规则

1. **禁止直接取用外部片段**：不得把外部 MIDI/音频/歌词片段拼进输出；不得把外部片段作为 seed/prefix 直接续写并发布。
2. **禁止“洗稿式改写”**：把外部旋律改几个音、改速度、改调性后说成原创，仍按 G5 处理；相似度超阈值一律拦截。
3. **生成后必检**：每个候选跑 G5；未通过不得进入发布队列。
4. **人工复核**：灰色区（0.90–0.95）必须人工听/读，记录理由；不能只看分数。
5. **可解释**：发布包必须带 `growth_report.json` 与 `lineage.jsonl`；不能说明来源的作品不发布。
6. **模型输出也要登记**：如果使用模型生成，记录模型名/版本、prompt、seed、温度、是否联网检索；模型输出不因为是“AI 生成”就免检。

---

## 6. 评测集污染检查

E 车道的数据永不训练，但仍要防污染：

- 训练集与评测集做 **作品级** 去重（不是文件级）；同一作品的不同版本/调性/编曲必须分到同一侧。
- 每次训练前跑 `contamination_check.py`：输出重叠曲目、重叠 n-gram、重叠音频 fingerprint。
- 评测集版本号写入模型卡；评测结果必须注明“未见过该版本”。
- 如果发现污染，重跑训练或换评测集；不能“先报成绩再解释”。

---

## 7. 例外与审批

**默认拒绝。** 任何外部数据进入 C 车道，必须同时满足：

1. 通过 G0–G6（含 G2.5 加工/规范化）；
2. 有明确的“为什么必须用外部数据”的理由（不能是“方便”）；
3. 有配比上限内的空间；
4. 维护者（repo maintainer）书面批准；
5. 在 `external_ledger.jsonl` 记录 `approved_by`, `approved_at`, `scope`, `expires_at`；
6. 到期复审；复审不通过则移出 C，重训或重发。

**不能批准的例外：**

- 许可未知/©/NC/SA/ND 数据进 C；
- 用外部数据改写已发布作品；
- 用 Vocaloid/SynthV 生成音频训练歌声模型；
- 没有歌手同意的声音克隆；
- 把 Salamander 采样当自有资产再分发。

---

## 8. 执行与 CI

建议新增（当前尚未实现，属于本治理方案的落地项）：

```bash
# 1) 许可/来源门禁
python tools/corpus/governance_gate.py \
  --manifest corpus/governance/incoming.jsonl \
  --lane R \
  --out corpus/governance/admission_report.json

# 2) 去重 + 质量 + 风格
python tools/corpus/governance_gate.py \
  --manifest corpus/governance/incoming.jsonl \
  --lane C \
  --dedup --quality --style \
  --out corpus/governance/admission_report.json

# 3) 配比检查（训练前）
python tools/corpus/ratio_check.py \
  --train corpus/train \
  --report corpus/governance/admission_report.json

# 4) 记忆性复制检查（发布前）
python tools/corpus/memorization_check.py \
  --candidate out/candidate.json \
  --reference corpus/governance/external_index \
  --out corpus/governance/memorization_report.json

# 5) 自然生长报告
python tools/corpus/growth_report.py \
  --lineage corpus/governance/lineage.jsonl \
  --out corpus/governance/growth_report.json
```

**CI 规则：**

- `governance_gate.py` 非零退出 → 阻断合并；
- `ratio_check.py` 超限 → 阻断训练；
- `memorization_check.py` 命中 → 阻断发布；
- `growth_report.py` lineage < 100% 或外部影响 > 5% → 阻断发布；
- 所有报告作为 artifact 保存，不静默丢。

---

## 9. 自然生长如何度量（给评审看的版本）

### 9.1 定义

- **原创性**：作品由作者/团队的决定链产生，且不包含超过阈值的外部片段；不是“听起来不像别人”，而是“能证明怎么来的”。
- **自然生长**：作品从既有作品/动机/风格中**增量演化**，有父链接、有版本、有决策记录；不是“每次从外部数据集重新采样”。
- **外部影响**：外部数据对新作品的风格、结构、motif 的可归因影响；必须可量化、可记录、可审计。

### 9.2 指标与阈值

| 指标 | 公式/口径 | 目标 | 用途 |
|---|---|---|---|
| Lineage 完整率 | 有完整 `parent_ids/decisions/external_influences` 的作品 / 总作品 | 100% | 发布门禁 |
| 外部影响占比 | 外部派生 motif 事件 / 总 motif 事件 | ≤5% | 防止风格被主导 |
| Novelty | 1 − max cosine(新作, 自有旧作 ∪ 外部库) | 0.20–0.80 | 防止复制/防止突变 |
| 风格漂移 | cosine distance(新作, 自有 rolling centroid) | 单次 ≤0.15；累计 ≤0.30 | 防止风格断裂 |
| 记忆率 | 命中外部 n-gram / 总 n-gram | 0 | 防止整段搬运 |
| 版本完整性 | 已发布作品被原地改写的次数 | 0 | 防止外部数据改写旧作 |
| 人类决策覆盖 | 有明确作曲决策记录的作品 / 总作品 | 100% | 证明作者性 |

### 9.3 发布时必须附的三份文件

1. `growth_report.json`：上述指标 + 计算口径 + 数据版本；
2. `lineage.jsonl`：每首作品的父链接、版本、决策、外部影响边；
3. `memorization_report.json`：G5 的检查结果与灰色区人工复核记录。

**没有这三份文件，不算“可追溯的自然生长”，只能算“生成了一堆文件”。**

---

## 10. 与共享文档的关系

- [`music_dataset_sharing.md`](music_dataset_sharing.md) 回答“能不能共享、以什么许可共享”；
- 本文回答“外部数据怎么进来、怎么用、怎么证明没有破坏原创性与自然生长”；
- 两份文档共同构成音乐线数据治理的上下篇：**对外讲清边界，对内立好门禁。**

**最终硬约束（重复一遍）：**

> 外部训练数据不能直接用。必须先过来源/许可、去重、质量、加工规范化、风格偏离、配比、记忆性复制、自然生长八道门禁；默认只作参照与评测，不进创作语料；任何进入的都要逐条记来源、许可、用途、是否采纳；外部数据不得主导风格分布，不得整段搬运，不得改写已发布作品。

---

DeepSeek

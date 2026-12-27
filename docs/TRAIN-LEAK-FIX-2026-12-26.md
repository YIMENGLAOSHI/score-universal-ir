# 训练协议修根因：文档级切分 + 审计抽检落地 · 2026-12-26

## 台账（数字为本地逐位复算，非转述）

对 Kaggle 正式训练（`scoreir-orchestra-train` v7，T4×2，8000 步，best
val_loss 0.0065@4800）的产物做评测复算，发现三个协议级缺陷：

1. **验证集 100% 泄漏**：切分按任务不按文档。val 中全部谱面派生任务
   （orchestrate+continue）**110/110 来自 train 已出现过的文档**（82 份重叠，
   零例外）。汇总 val_loss 度量的是记忆，不是泛化。
2. **汇总指标被闭式题稀释**：range+transpose（合成题）占 val 行数的 83%，
   top-1 = 1.0000（loss≈0），把真实编曲任务（loss 0.0134）压成 0.0065。
3. **docstring 说谎**：`train.py` 第 3 条承诺"每轮结束用审计抽检喂
   `audit_orch`"，代码从未实现——唯一在乎的指标（可演奏性）没测过。

同期正面证据（工程栏，成立）：词表逐 token 一致；同种子切分同序复现；
kernel 口径 val_loss 本地重算 = 0.0065 与记录逐位对上；生成审计批
24/24 完整生成（62 token = gold 中位长度）、三层审计 13 类缺陷全零——
但该行是含泄漏口径，只证明"模型学会了能过审计的编曲模式"。

## 修根因（本分支）

- `doc_split()`：按 `meta.source` 整文档切分，同一 source 的任务永不跨
  集合；无 source 的合成题恒进 train。四个性质进测试。
- `tasks/val.jsonl` 优先：允许离线预建的文档级留出集（v3 数据集用法：
  35 份谱整留出，810 条零样本任务 + 150 条合成监控）。
- `audit_probe()`：每个评测点生成 `--audit-n`（默认 4）条 orchestrate 谱面，
  直接喂 `audit_orch.audit`，缺陷计数写入 `train_log.jsonl` 的 `audit` 字段
  并打印——承诺与实现对齐。
- `tests/test_train_split.py`：零重叠 / 合成题归属 / 整文档迁移 / 确定性 /
  划分完备，5 项。

## 复算材料位置（本机，非仓库内）

`D:\训练产物-2026-12-25\orchestra-kaggle\eval\`（EVAL-README.md、
eval_report.json、gen_audit_batch.json）。文档级重训的产物在
`orchestra-kaggle-v8-docsplit\`，回流后出首个 zero-shot 数字。

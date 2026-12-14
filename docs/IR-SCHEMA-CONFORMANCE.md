# ScoreIR 标准兼容规范（Conformance Specification）

> 版本：1.0 · 对应 IR `2.0.0` · 状态：开放标准，任何人可实现

## 为什么需要这份文档

一个格式要成为标准，光有 schema 不够。它需要三件事：

1. **机器可读的契约** —— `schema/*.json`（已有，4 份：IR bundle / notation rule / render extension / visual output）
2. **不依赖特定库的验证器** —— `scoreir/schema_conformance.py`（零依赖，纯标准库）
3. **公开的黄金向量** —— `schema/conformance/vectors.json`（19 个，带期望与违反约束声明）

本文件定义"什么叫兼容 ScoreIR"。**兼容 = 通过一致性向量，而不是通过某人的主观审阅。**
这是把 ScoreIR 从"一个参考实现"变成"别人能写兼容引擎的标准"的最后一块。

## 一、四个契约

| 契约 | 文件 | 约束对象 |
|---|---|---|
| IR bundle | `schema/ir.schema.json` | 编译产物：`irVersion/profile/rule/sources/nodes/realizations/metadata` |
| Notation rule | `schema/rule.schema.json` | 记谱法规则：`rules/<id>.json` |
| Render extension | `schema/rule_render_extension.schema.json` | 规则里的 `render` 段（零代码渲染新谱式） |
| Visual output | `schema/visual_output.schema.json` | 给大模型的图像输出载荷 |

所有 schema 均为 **JSON Schema draft 2020-12**，`$id` 使用 `urn:scoreir:*` 命名空间。

## 二、兼容性判据（必过清单）

一个第三方实现声称"兼容 ScoreIR v2.0.0"，当且仅当：

1. ** schema 兼容**：能读取上述 4 份 schema，理解其约束。
2. **向量全过**：对 `schema/conformance/vectors.json` 的 19 个向量，逐条给出与
   `expect` 一致的判定：
   - `expect: valid` → 必须接受（零拒绝）
   - `expect: invalid` → 必须拒绝，且拒绝理由命中 `violates` 声明的约束
3. **真语料全过**：对 `corpus/ir/*.json`（57 个真 bundle）与 `rules/*.json`（12 份规则）
   全部判为 valid。
4. **不假阳性**： `'invalid'` 向量不得因为"别的错误"碰巧被拒——`violates` 字段就是
   防这个的：拒绝理由必须命中声明的那条约束。

跑法（无需安装任何包）：

```bash
python -m scoreir.cli schema-conformance          # 摘要
python -m scoreir.cli schema-conformance --verbose # 逐条
```

参考实现当前结果：**19/19 通过，57 个真 bundle + 12 份规则全部合规。**

## 三、验证器覆盖的关键字（子集边界）

参考验证器实现 draft 2020-12 的以下子集：

| 关键字 | 语义 |
|---|---|
| `type` | 单类型或类型数组；`bool` 严格不等于 `integer`/`number` |
| `required` | 必填字段 |
| `properties` | 逐字段递归校验 |
| `items` | 数组元素统一 schema |
| `const` / `enum` | 常量 / 枚举 |
| `pattern` / `minLength` | 正则匹配 / 最小长度 |
| `minimum` | 数值下界 |
| `oneOf` | 恰好一个分支通过 |
| `additionalProperties` | `false` 禁额外字段；对象则逐字段校验 |

**刻意不覆盖**：`$ref`、`allOf`/`anyOf`/`not`、`unevaluatedProperties`、
`format` 的实际校验、`dependentSchemas`。理由：

- 本项目四个 schema 都没用到这些关键字（可 grep 复核）；
- 子集越小，第三方独立实现的成本越低，"兼容"越容易证明；
- **通过一致性向量即视为兼容**，不要求实现整个 draft 2020-12。

如果你的实现用了全功能 `jsonschema` 库，当然也能通过——只是不必。

## 四、零依赖 API

```python
from scoreir.schema_conformance import (
    validate, validate_file, load_schema, load_vectors, run_conformance,
)

validate(bundle_dict, "ir")        # -> 违规列表，空 = 合规
validate_file("corpus/ir/x.json", "ir")
load_schema("rule")                # -> schema dict
run_conformance()                  # -> {ok, passed, failed, total, cases}
```

CLI：

```bash
python -m scoreir.cli schema-check some_bundle.json --kind ir
python -m scoreir.cli schema-check rules/cmn.json --kind rule
```

退出码 `0` = 合规，`1` = 有违规（可直接进 CI）。

## 五、一致性向量的结构

每个向量是可自解释的 JSON：

```json
{
  "id": "ir/invalid/version-const",
  "kind": "ir",
  "expect": "invalid",
  "violates": ["irVersion"],
  "data": { "...": "完整的 schema 实例，拿来即跑" }
}
```

- `id`：稳定标识，按 `域/valid|invalid/约束名` 命名。
- `kind`：用哪个 schema 校验（ir/rule/render/visual）。
- `expect`：期望判定。
- `violates`：拒绝时必须命中的约束关键字——这是防"碰巧拒绝"的锚。
- `data`：**完整实例**（真 bundle 或从其派生的反例），第三方无需构造上下文。

当前 19 个向量覆盖：缺必填字段（`irVersion/profile/nodes/decoder`）、
`const` 违反（版本）、类型错误（`nodes/sources/analysis`）、`analysis.params`
值类型、`form` 的 `oneOf`、rule `id` 的 `pattern`、`decoder.strategy` 的 `enum`，
以及 5 个合法向量（最小 bundle / 真语料 / 宏指令节点 / 多类型 analysis / 两个真规则）。

## 六、标准化过程中发现的真 bug（固化成回归）

标准件第一次跑起来就抓到一个真实漂移：`rules/orchestra.json` 用
`rendererKind: "orchestra"`，但 `schema/rule.schema.json` 的 enum 只列到
`"grand"`——schema 落后于实现 12 个规则中的 1 个。

处理：把 `"orchestra"` 补进 enum，并新增向量 `rule/valid/orchestra-kind`
锁定这个事实。**这就是标准化的价值**：它把"文档说的"和"代码做的"之间
的裂缝变成可判定的、会回归报警的判据，而不是靠人记得。

## 七、边界与诚实声明

- 本规范保证的是**结构兼容**（字段、类型、约束），不保证语义正确。
  一个 bundle 可以通过 schema 却在乐理上荒谬——那是 `theory` / `validate --theory`
  的职责，与本规范正交。
- 一致性向量是**开放的**：发现新漂移就加向量，向量数只增不减（id 唯一）。
  欢迎提交新向量，尤其是能证明现有实现漏洞的反例。
- 通过 19 个向量不等于"实现完整"——它等于"在这 19 条上兼容"。覆盖率随向量增长。
- 参考验证器是标准的实现之一，不是标准本身。标准 = schema + 向量 + 本文件。
  你有更好的实现，只要跑过向量就是兼容的。

## 八、版本与演进

- v1.0（本版）：四契约 + 19 向量 + 零依赖验证器 + CLI。
- 破坏性变更（改 `const`、删必填字段、改 enum 语义）必须升 `irVersion` 并加新向量。
- 新增可选字段、新增 enum 取值属兼容性扩展，加向量即可，不升主版本。

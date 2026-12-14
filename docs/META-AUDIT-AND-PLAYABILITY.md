# 度量 v4 判据元审计 + 演奏可行性判据

两条内部演进方向，同一内核：**把只能靠人判断的东西，变成可证伪的判据**。
一条把判据自己当审对象（审计审计者），一条把谱面的物理可行性当审对象
（谱面能不能真演奏）。它们都没有引入"好不好听"这类无法客观判定的代理指标。

---

## 一、度量 v4：判据元审计（`scoreir/meta_audit.py`）

### 为什么需要

ScoreIR 的每条判据都源自一次真实返工（见 quality.py / structure.py 的开头）。
但判据写进代码后会获得虚假权威——它永远报零，久了被当成真理。三个真实风险：

1. **哑判据**：无论谱面多离谱都报零，等于没有判据。audit_sem 开头就警告过
   「没有样本的判据等于没有判据」。
2. **过拟合**：阈值围着某一两部反复调过的作品（校准作品）定出来，换作品就失效。
3. **口径漂移**：同一判据在不同体裁上系统性给出不同数——一把尺子量所有乐谱，
   正是 structure.py 开篇警告的错误（赋格的最高音次数 ≠ 练习曲）。

### 三个元判据（互不替代，不做合成总分）

| 元判据 | 统计量 | 抓什么 |
|---|---|---|
| 区分度 discrimination | 唯一值占比 / 极差 + **故障对照** | 哑判据 |
| 校准 calibration | 触发孤点 × 校准作品重合 | 过拟合 |
| 口径漂移 drift | η² = 组间方差 / 总方差 ∈[0,1] | 跨体裁口径漂移 |

**最关键的设计决策**：门禁判据在已发布作品上全零是**期望行为**，不是哑判据。
所以区分度判定引入 `kind="control"`（故障注入对照样本）：

- 有 control 且能触发 → `healthy`（判据活着）；
- 有 control 但仍全零 → `suspect`（真哑判据）；
- 无 control 且 shipped 全同 → `watch`（证据不足，提示补对照样本，**不冤枉**）。

同理，校准和漂移只看 shipped 样本——control 本来就该是触发孤点，
把它算进去会把"门禁正常工作"误判成"过拟合"。

### API

```python
from scoreir.meta_audit import Measurement, audit_criterion, audit_all

ms = [Measurement("v5", 0, False),
      Measurement("ctl-bad", 3, True, kind="control")]
f = audit_criterion("quality.phrase_continuation", ms,
                    calibration_works={"v5"})
print(f.status, f.reasons, f.evidence)   # healthy / ...
```

CLI：`python -m scoreir.cli meta-audit [--selftest] [matrix.json]`
退出码：全 healthy/watch 为 0，有 suspect 为 1（可进 CI）。

### 可证伪自检 8/8

`python -m scoreir.meta_audit --selftest`：哑判据被抓、健康判据不误报、
门禁场景不冤枉、缺对照只提示、过拟合被抓、无证据不指控、漂移被抓、
同口径不误报。每条都能被证伪。

### 真实数据演示（`tools/meta_audit_real.py`）

对 27 部真实作品跑 structure_orch + playability，收集 35 条判据的观测矩阵，
注入 5 条 play.* 故障对照，输出 `artifacts/meta_audit_report.json`。
真实结果：6 healthy / 27 watch / 2 suspect。

- 6 条 healthy：5 条 play.*（故障对照能触发）+ timbre_stagnation。
- 27 条 watch：structure/quality 判据在已发布作品上零缺陷且没有故障对照——
  **诚实的"证据不足"**，不是"判据有问题"。
- 2 条 suspect（真实发现，需人工复核）：
  - `quality.phrase_continuation`：只有 zhan_v6/v7 触发，与校准作品 zhan_v7 重合。
    这条判据本就为 v5 气口返工设计，属于"为特定作品生"的合理怀疑，值得复核。
  - `quality.parallel_fifths_octaves`：η²=0.63，"folk-orch"组均值 6、"other"
    （preview 草稿）组 0——草稿组是否是合法"体裁"需要人工判断。

这正是元审计的价值：**它不自动判决，而是把值得复核的判据连同证据摆出来**。

---

## 二、演奏可行性判据（`scoreir/playability.py`）

### 为什么需要

三层现有审计都管不到"手和嘴的物理极限"：audit_orch 判单音越出音域（写不出来，
≠ 吹不动）；theory_rules.maxLeap 判唱名级数（旋律语法，≠ 把位几何）；
audit_sem.slur_across_phrase 判语义矛盾（≠ 一口气能撑多久）。

本层补的是**生理/机械可行性**，全是物理量，**不涉及"好不好听"**——正因如此
才敢判。五条判据：

| code | 判什么 | 物理依据 |
|---|---|---|
| `play.range_edge` | 舒适区外音符占比 | 极限音区音色失控、疲劳 |
| `play.position_leap` | 连奏跨度内相邻音半音距离 | 一气呵成来不及换把 |
| `play.breath_length` | 连奏跨度秒数 vs 一口气 | 生理极限 12 秒 |
| `play.bowing_density` | 连奏弓每秒运弓次数 | 右手上限 8 次/秒 |
| `play.tempo_density` | 单声部每秒音符数 | 生理上限 12 音/秒 |

### 最重要的设计决策：锚定显式连奏标记

第一版我用"相邻发声事件"推算连续时长与跳跃，在 27 部真实作品上报出**数千条**
告警——全是被我误判的：交响乐谱面**不标换气点**是常规写法，管乐手在长音
中间自行换气；跨小节音区转换有充足时间换把。"相邻音之间是否同一口气/同一
把位动作"在谱面上**没有客观答案**——拿它当判据等于拿审美当判据。

唯一客观证据是谱面显式写的 `slurStart=true` / `slurEnd=true`：它明确要求这一串
音**不许断**。只有在这种连奏约束下生理极限才可客观判定。于是三条判据都改为
读 slur 跨度；没有 slur 标记就不判（不猜、不误报）。**把无法判定的问题诚实排除，
而不是硬凑代理指标。**

修正后：8/8 自检通过，**27 部真实作品默认阈值零误报**。放宽阈值后 zhan_v7
触发 150 条呼吸 + 80 条运弓告警——证明判据有区分度、不是哑判据。

### API / CLI

```python
from scoreir.playability import audit
r = audit(open("score.txt", encoding="utf-8").read())
print(r["ok"], r["byCode"], r["defects"])
```

`python -m scoreir.cli playability score.txt [--format json]`
`python -m scoreir.playability --selftest`

退出码：0 = 无缺陷，1 = 有需复核项。全 WARN 级，默认阈值宽松，不碰既有 hard==0 门禁。

### 诚实边界

- 判的是**物理可行性**，不是演奏表现力。一个把位跳跃可能完全合理（换把是基本
  技巧），本层只在显式连奏约束下超过人类可及上限时报警。
- 阈值是保守工程取值，注释给出依据；改阈值要有理由。
- 没有 slur 标记的谱面，本层的三条连奏判据静默——这是诚实，不是漏判。
- 与 audit_orch 的音域判据正交：那里判单音越界（写不出来），这里判持续在
  极限音区的占比（写得出来但难演奏）。

---

## 共同的元原则

两条方向延续 ScoreIR 一贯的方法论：

1. **生成与判定分离**；判据只读、不改谱面。
2. **可证伪**：每条判据都有能触发它的故障样本，自检必须全过。
3. **多维诚实**：三个元判据不做合成总分；status 是 suspect 不是"判据错误"。
4. **不硬凑代理指标**：无法客观判定的问题（相邻音是否同一口气）直接排除，
   宁可少判，不可误判——这与 aesthetics.py 拒绝"好听评分"是同一条纪律。

---

# 附录：变异对照与适用性审计（v2）

v1 的真实数据结论是「27 healthy / 27 watch / 2 suspect」。v2 把 watch 追下去，
发现**大半 watch 不是判据的问题，是采集口径的问题**——三种混淆把一个判据的
「没跑」「没权判」「不可能判」全都记成了「零缺陷」。

## 三个适用性陷阱

| 陷阱 | 现象 | 为什么不能当证据 |
|---|---|---|
| **未接线** | 18 条结构判据里 14 条在 27 部作品上从未被 `enabled` | 判据存在但没有任何档位引用它，零缺陷是空集 |
| **仅推断档位** | `density` / `semantic` 只在没写 `# form-spec` 的作品上启用 | `run_checks` 规定：非显式档位下缺陷一律降级为 advisory，`defects` 恒为空——它没有判决权 |
| **空转（断言参数全关）** | `movement_balance` 有 `finale_is_longest=False` 的档位 | 判据会运行，但断言关闭，任何输入都不可能失败 |

处置：采集只认**显式档位作品**（22/27）；接线报告分三态列出；`meta_audit`
新增 `idle` 状态，把「跑而不判」与「判而不动」分开。

## 变异对照：不用人工编故障谱

`scoreir/mutation.py` 提供 13 个确定性文本算子，直接在真实作品上做结构破坏：

| 算子 | 破坏什么 | 主要靶子 |
|---|---|---|
| `drop_parts` | 只留 4 个声部 | `blueprint` `orchestral_forces` `chorus_forces` |
| `no_dynamics` | 剥除 `dyn=` / `hairpin` / `artic` | `quality.dynamics_variety` `timbre_stagnation` |
| `mono_pitch` | 音高统一 C4 | `tonal_arc` `motif_coverage` `cadence` |
| `octave_up` | 整体 +2 八度 | `scale_in_range` `register_range` `play.range_edge` |
| `no_rests` / `all_rests` | 删休止 / 全换休止 | `quality.silence_streak` `density` |
| `drop_barlines` | 删小节线 | `harmonic_grid` `variation_bass` |
| `uniform_dur` / `split_notes` | 时值统一 / 密度翻倍 | `figure_persistence` `play.tempo_density` |
| `shuffle_events` | 声部内确定性重排 | `cadence` `phrase_continuation` |
| `flatten_movements` / `skew_movements` | 单乐章 / 最长乐章挪到开头 | `movement_balance` |
| `same_key_movements` / `inject_movement_keys` | 各乐章同调 / 注入同调头 | `movement_tonal_arc` |

两条硬约束：**变异必须真的改动谱面**、**改完必须仍能解析**。解析失败等于样本
无效，不能算「判据没反应」——这是 v1 自检里踩过的坑（拿首个声部是否为空判断
「可解析」，把空表头声部误判成解析失败）。

## 顺带修掉的真 bug

`structure._density` 主分支用 `ctx.events`（含休止行），豁免分支却数非休止事件。
后果：**整曲全休止的谱面密度仍然达标**。变异 `all_rests` 一跑就露馅。已统一为
「只数发声事件」，并加回归测试 `test_density_counts_only_sounding_events`。

## v2 结论（22 部显式作品 × 18 条可审计判据 × 490 个对照样本）

- **15 healthy**：对照样本能触发，判据活着。
- **3 suspect，且是真实口径问题**（不是代码错）：

| 判据 | 证据 | 判断 |
|---|---|---|
| `quality.phrase_continuation` | 仅 `zhan_v6/v7` 触发（2/22），与校准作品 `zhan_v7` 重合 | 阈值围着战无不胜系调出，换作品即失效 |
| `quality.register_utilization` | 战无不胜系均值 12.83 / 民乐系 0.19，η²=0.58 | 同一判据跨体裁不是一把尺子 |
| `quality.timbre_stagnation` | 战无不胜系均值 6.0 / 民乐系 2.56，η²=0.51 | 同上 |

**这三条的实际后果**：quality 层的 `score` 不能用来横向比较不同体裁的作品——
7 条 quality 判据在战无不胜系上合计触发约 6–13 次，在民乐系约 0.2–2.6 次。
要横向比较，先做分体裁标定（或按体裁分别定阈值），否则比较的是「像不像战无不胜」。

> v3 已审这条处方：**现有语料上 0/18 条判据满足标定前提，且 2 条标定后会洗白
> 真实缺陷**。见文末「附录：标定前提审计（v3）」——「先标定」是当时凭直觉写下的
> 建议，审完才知道不成立。

## 边界

- 变异对照证明的是**判据会响应结构破坏**，不证明阈值定得对。阈值对不对要靠语料
  标定（`calibrate_density` 是范例），元审计只能证伪「判据从不响应」。
- 算子覆盖不到的问题（例如「和声是否合乎风格」）不会因为跑了 13 个变异就变成
  已验证；报告中「healthy」只意味着「不是哑判据」。
- `movement_tonal_arc` 的设计是「没写 `# movement-keys:` 就不判」，因此只能靠
  注入该头的对照样本验证——这也意味着真实作品目前都没有这条判据的证据。

---

# 附录：标定前提审计（v3）

前两版留下了一条待办：「quality 层 score 跨体裁不可比，需先分体裁标定」。
`scoreir/calibration.py` 不执行标定，只审**它能不能被执行**——因为标定有前提，
前提不成立时标定不是修正误差，而是制造误差。

## 四个前提，任一不成立就拒绝

| 前提 | 不成立时 | 处方状态 | 后果 |
|---|---|---|---|
| 组内可估（n≥5 且组内有变异） | 绝大多数作品取同一值 | `no_variance` | 估出来的「基线」就是那个常数 |
| 组内单峰 | 双峰，中位数落在无人区 | `multimodal` | 两簇都被判「偏离」，真实缺陷洗成「体裁常态」 |
| 组间是平移而非尺度差 | 两组 robust σ 相差数倍 | `scale_mismatch` | 平移量修不好灵敏度差 |
| 标定不洗白既有判决 | 原触发作品多数不再报警 | `launder_risk` | 门禁失效，且看起来更「科学」 |

另有 `keep_global`（η² 低，无需标定）、`insufficient`（样本不够）、
`calibratable`（前提齐备）。**洗白率必须相对「判定」定义**，所以调用方要显式传
`triggered`；纯分数型判据传 `None`，模块不会凭空给出洗白率（自检第 9 项）。

## 真实结果：0/18 可标定，15 条被拒

22 部显式档位作品（民乐 16 / 战无不胜系 6）× 18 条可审计判据：

```
处方分布：no_variance=14  insufficient=2  keep_global=1  multimodal=1
可标定：[]        拒绝标定：15 条
```

三条 v2 suspect 的**病历更新**——它们是三种不同的病，都不是「体裁漂移」：

| 判据 | 真实观测 | v3 诊断 | 洗白率 |
|---|---|---|---|
| `quality.register_utilization` | 战无不胜系 `[20,19,19,19,0,0]`；民乐 15 部 0 + 1 部 3 | **组内双峰**：4 部 19–20（块状同度时代）、`v6/v7` 为 0（已修复）。双峰本身就是修复证据，按体裁平移会把修复前后的差距抹平 | 80% |
| `quality.timbre_stagnation` | 战无不胜系 6 部**全部恰好 6**；民乐 0–6 | **组内常数**：没有分布可估，基线 = 6 | 85% |
| `quality.phrase_continuation` | 民乐 16 部全 0，战无不胜系只有 `v6/v7` = 1 | 两组都几乎没有可估分布；与 v2「阈值围着校准作品调出」独立吻合 | 100% |

最刺眼的一条：`register_utilization` 里 19–20 处缺陷是 v5 及以前被评审退回的
真实问题，`v6/v7` 修好后才归零。**按体裁给基线，恰好会把「修好」和「没修」都
判成「正常」**——标定让最重要的门禁信号消失，而且是无声地消失。

## 展示层会重犯同一个错

被拒之后，合法替代是「组内位置」只作上下文（`context_percentile`，不改原始观测、
不改判定）。但第一版直接在双峰组上算中位秩百分位，结果 zhan 组的 19 处缺陷
显示为 `p=0.58 typical`——**多数簇必然落在中位附近，位置信息与基线犯的是同一个
错误**。已改为：组内多峰时返回 `flag=ambiguous`，拒绝给「典型」结论。
这与 meta_audit 的纪律同源：一个口径不能用，就不能在展示层偷偷用回来。

## 结论

1. **不做分体裁标定。** 现有语料不满足前提，做了会洗白真实缺陷。
2. **跨体裁比较改为分组报告**：组内报告分布与组内位置，不合成跨体裁总分
   （与 growth v3「多维不合成」同纪律）。
3. **先分层再谈标定**：`register_utilization` 的双峰说明「版本/编制」才是解释变量，
   按体裁分组把两个变量混在了一起。
4. 唯一能翻案的路径是补样本到每组数十部且**构念等价**，再跑同一审计——
   不是换算法，是换证据。

## 边界

- 结论是「现有 22 部样本不支持标定」，不是「标定永远错」。每组 n=6 时，即便审计
  通过，基线也只是粗估。
- 洗白率依赖「触发 = 缺陷数 > 0」的口径；判定口径变了必须重算，不能沿用。
- 本模块判的是「能不能标定」，不判「该不该用分体裁阈值」——后者需要构念等价性
  证据（同一判据在两体裁上量的是同一属性），目前没有，因此不下结论。
- `insufficient=2`（`movement_balance`、`chorus_forces`）是样本问题不是判据问题：
  补作品后自动进入审计，无需改代码。

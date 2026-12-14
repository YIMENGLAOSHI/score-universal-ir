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

# 全量模型代理评分报告：dist 16 首 + 未定域 v3 + 秋日独白 + A/B/C

> **评审性质：模型规则评审（MODEL_CRITIC_RULE_BASED），不是人耳评分。**
> 本报告覆盖全部 22 个去重作品；17 首只有 MIDI，其音频维度标 `NOT_MEASURED`，没有用合成器渲染补分。
> 规则分未经人耳校准，不能替代 R1，不写入 `evaluation/pilot-pack/` 人类评分表，也不得用于对外宣称或发布。

## 1. 覆盖范围与完整清单

- 去重作品：**22**；有音频：5；有 MIDI：22；MIDI-only：**17**；缺 MIDI：0。
- 口径说明：用户口径中的 dist 16 首已包含《未定域》v1/v2；另加 weiding v3、秋日独白 v1/v2、样带 A/B/C，去重后共 22 个可评分作品。请求组总条目 24 中有 2 个为 dist 内重叠。
- 机器可读完整清单：[`full_inventory.csv`](full_inventory.csv) / [`full_inventory.json`](full_inventory.json)；全量评分：[`full_scores.csv`](full_scores.csv)。

| work_id | 标题/版本 | 请求组 | FLAC/音频 | MIDI | 来源 | MIDI sha256 前缀 | 缺失 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `autumn-monologue-v1` | 秋日独白 v1 | autumn-or-tapes | ✅ FLAC/音频 | ✅ | `trae/agent-19431455b2eade0e`:`sketches/autumn_monologue.mid` | `07ac214e` | 无 |
| `autumn-monologue-v2` | 秋日独白 v2 | autumn-or-tapes | ✅ FLAC/音频 | ✅ | `autumn-monologue-v2`:`sketches/autumn_monologue-v2.mid` | `0ef2a544` | 无 |
| `tape-a-piano` | 样带 A（钢琴版） A | autumn-or-tapes | ✅ FLAC/音频 | ✅ | `trae/agent-19431455b2eade0e`:`sketches/A-piano.mid` | `c8d8f177` | 无 |
| `tape-b-strings` | 样带 B（弦乐版） B | autumn-or-tapes | ✅ FLAC/音频 | ✅ | `trae/agent-19431455b2eade0e`:`sketches/B-strings.mid` | `50ca98ee` | 无 |
| `tape-c-lightorch` | 样带 C（轻管弦版） C | autumn-or-tapes | ✅ FLAC/音频 | ✅ | `trae/agent-19431455b2eade0e`:`sketches/C-lightorch.mid` | `9dd09b78` | 无 |
| `cheng` | 承 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/cheng.mid` | `52288a02` | FLAC |
| `heng` | 衡 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/heng.mid` | `72a773e5` | FLAC |
| `hui` | 回 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/hui.mid` | `9993ad8f` | FLAC |
| `liu` | 流 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/liu.mid` | `317c98ca` | FLAC |
| `dian` | 点 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/dian.mid` | `04ee8858` | FLAC |
| `yan` | 衍 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/yan.mid` | `04085b71` | FLAC |
| `bian` | 辩 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/bian.mid` | `45720a14` | FLAC |
| `shanhe` | 山河四季 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/shanhe.mid` | `0fe98c2a` | FLAC |
| `silkroad` | 丝路行 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/silkroad.mid` | `33767d41` | FLAC |
| `yue` | 协奏曲岳 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/yue.mid` | `1f25b58b` | FLAC |
| `jieqi` | 节气八阕 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/jieqi.mid` | `f12147d7` | FLAC |
| `electro` | 电 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/electro.mid` | `62b6e9e9` | FLAC |
| `zhongming` | 编钟·华夏 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/zhongming.mid` | `7e9389e1` | FLAC |
| `river` | 大河 dist | dist | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/river.mid` | `b62b47c4` | FLAC |
| `weiding` | 未定域 v1 | dist;weiding | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/weiding.mid` | `e19eb576` | FLAC |
| `weiding_v2` | 未定域v2 v2 | dist;weiding | ❌ 无 FLAC | ✅ | `WORKTREE`:`dist/bloom-native/weiding_v2.mid` | `a28a4a42` | FLAC |
| `weiding-v3` | 未定域 v3 | weiding;v3 | ❌ 无 FLAC | ✅ | `origin/v3`:`dist/bloom-native/weiding_v3.mid` | `50c3afa0` | FLAC |

## 2. 按 raw 排序（跨模态统一使用六维 MIDI 共同核 `core_midi_raw`）

`core_midi_raw` = 旋律、和声、节奏、配器、动态、情绪六个在 MIDI-only 与音频作品上都可计算的独立维度等权平均；音色舒适度是音频专属维，不计入该跨模态核。`total_raw` 对音频作品为七维平均，对 MIDI-only 为六维平均，因此**跨模态排序以 `core_midi_raw` 为准**。个性/非套路分为独立列，不计入总分。

| 排名 | work_id | 作品 | 聚类 | 音频 | 可用维 total_raw | 六维 core_raw | 个性/非套路 | 套路化指数 | 主要证据 |
| ---: | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | `autumn-monologue-v1` | 秋日独白 v1 | C1 | 有 | 3.995 | **4.061** | 4 (3.527) | 0.368 | 8小节近重复 0.3；低音首根音占比 0.3214；小节节奏型重复 0.8452；和声常见度 0.423 |
| 2 | `autumn-monologue-v2` | 秋日独白 v2 | C1 | 有 | 3.908 | **3.993** | 4 (3.567) | 0.358 | 8小节近重复 0.3；低音首根音占比 0.3333；小节节奏型重复 0.8333；和声常见度 0.396 |
| 3 | `weiding` | 未定域 v1 | C2 | 无 | 3.896 | **3.896** | 3 (3.119) | 0.470 | 8小节近重复 0.7857；低音首根音占比 0.3167；小节节奏型重复 0.6333；和声常见度 0.4936 |
| 4 | `weiding_v2` | 未定域v2 v2 | C2 | 无 | 3.806 | **3.806** | 3 (3.157) | 0.461 | 8小节近重复 0.7059；低音首根音占比 0.2917；小节节奏型重复 0.7014；和声常见度 0.4953 |
| 5 | `tape-a-piano` | 样带 A（钢琴版） A | C1 | 有 | 3.743 | **3.795** | 3 (3.238) | 0.441 | 8小节近重复 0.5；低音首根音占比 0.4737；小节节奏型重复 0.7895；和声常见度 0.4565 |
| 6 | `liu` | 流 dist | C4 | 无 | 3.780 | **3.780** | 3 (2.803) | 0.549 | 8小节近重复 0.9286；低音首根音占比 0.2827；小节节奏型重复 0.9567；和声常见度 0.5477 |
| 7 | `tape-b-strings` | 样带 B（弦乐版） B | C1 | 有 | 3.724 | **3.759** | 4 (3.549) | 0.363 | 8小节近重复 0.5；低音首根音占比 0.3889；小节节奏型重复 0.8333；和声常见度 0.3778 |
| 8 | `tape-c-lightorch` | 样带 C（轻管弦版） C | C1 | 有 | 3.695 | **3.754** | 3 (3.448) | 0.388 | 8小节近重复 0.5；低音首根音占比 0.5263；小节节奏型重复 0.6316；和声常见度 0.4462 |
| 9 | `weiding-v3` | 未定域 v3 | C2 | 无 | 3.745 | **3.745** | 3 (3.186) | 0.454 | 8小节近重复 0.7059；低音首根音占比 0.2517；小节节奏型重复 0.6944；和声常见度 0.5112 |
| 10 | `heng` | 衡 dist | C4 | 无 | 3.741 | **3.741** | 3 (3.344) | 0.414 | 8小节近重复 0.9722；低音首根音占比 0.2655；小节节奏型重复 0.9948；和声常见度 0.1218 |
| 11 | `yan` | 衍 dist | C3 | 无 | 3.733 | **3.733** | 3 (2.975) | 0.506 | 8小节近重复 0.8947；低音首根音占比 0.3756；小节节奏型重复 0.8685；和声常见度 0.5357 |
| 12 | `river` | 大河 dist | C4 | 无 | 3.689 | **3.689** | 3 (2.858) | 0.535 | 8小节近重复 0.961；低音首根音占比 0.2742；小节节奏型重复 0.9968；和声常见度 0.5239 |
| 13 | `zhongming` | 编钟·华夏 dist | C4 | 无 | 3.683 | **3.683** | 3 (2.716) | 0.571 | 8小节近重复 0.931；低音首根音占比 0.3086；小节节奏型重复 0.9571；和声常见度 0.5956 |
| 14 | `bian` | 辩 dist | C4 | 无 | 3.667 | **3.667** | 3 (3.012) | 0.497 | 8小节近重复 0.8025；低音首根音占比 0.2385；小节节奏型重复 0.9831；和声常见度 0.5143 |
| 15 | `jieqi` | 节气八阕 dist | C4 | 无 | 3.625 | **3.625** | 3 (2.822) | 0.545 | 8小节近重复 0.8726；低音首根音占比 0.2774；小节节奏型重复 0.9738；和声常见度 0.5909 |
| 16 | `cheng` | 承 dist | C4 | 无 | 3.624 | **3.624** | 3 (2.838) | 0.540 | 8小节近重复 0.9573；低音首根音占比 0.2206；小节节奏型重复 0.9851；和声常见度 0.5604 |
| 17 | `dian` | 点 dist | C4 | 无 | 3.605 | **3.605** | 3 (2.817) | 0.546 | 8小节近重复 0.8197；低音首根音占比 0.2707；小节节奏型重复 0.9796；和声常见度 0.5733 |
| 18 | `shanhe` | 山河四季 dist | C3 | 无 | 3.478 | **3.478** | 3 (3.173) | 0.457 | 8小节近重复 0.8802；低音首根音占比 0.2343；小节节奏型重复 0.8507；和声常见度 0.4701 |
| 19 | `electro` | 电 dist | C3 | 无 | 3.473 | **3.473** | 3 (2.891) | 0.527 | 8小节近重复 0.9333；低音首根音占比 0.267；小节节奏型重复 0.9088；和声常见度 0.5718 |
| 20 | `yue` | 协奏曲岳 dist | C4 | 无 | 3.433 | **3.433** | 3 (3.053) | 0.487 | 8小节近重复 0.7273；低音首根音占比 0.2435；小节节奏型重复 0.9645；和声常见度 0.5213 |
| 21 | `silkroad` | 丝路行 dist | C3 | 无 | 3.426 | **3.426** | 3 (3.176) | 0.456 | 8小节近重复 0.7311；低音首根音占比 0.1898；小节节奏型重复 0.9506；和声常见度 0.4096 |
| 22 | `hui` | 回 dist | C4 | 无 | 3.280 | **3.280** | 3 (2.922) | 0.520 | 8小节近重复 0.957；低音首根音占比 0.2347；小节节奏型重复 0.972；和声常见度 0.5263 |

## 3. 结构/风格近似聚类（基于可测特征，不是音乐流派判定）

### C1 · 音域宽、声部少、织体较稀疏

成员（5）：`autumn-monologue-v1`、`autumn-monologue-v2`、`tape-a-piano`、`tape-b-strings`、`tape-c-lightorch`

| 中位时长s | BPM | 密度/s | 声部 | 复音均值/p95 | 动机重复 | 和声变化/s | 调性清晰 | 套路化指数 |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 4.1(log) | 76.0 | 3.329 | 2.0 | 1.32(log)/4.0 | 0.065 | 0.837 | 0.359 | 0.368 |

### C2 · 音域宽、峰值复音拥挤、声部多、和声变化疏、速度较慢

成员（3）：`weiding`、`weiding_v2`、`weiding-v3`

| 中位时长s | BPM | 密度/s | 声部 | 复音均值/p95 | 动机重复 | 和声变化/s | 调性清晰 | 套路化指数 |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 6.2(log) | 69.0 | 12.686 | 60.0 | 2.81(log)/50.0 | 0.424 | 0.542 | 0.285 | 0.461 |

### C3 · 音符密度高、速度较快、平均复音高、音级材料分散、音域集中

成员（4）：`yan`、`shanhe`、`silkroad`、`electro`

| 中位时长s | BPM | 密度/s | 声部 | 复音均值/p95 | 动机重复 | 和声变化/s | 调性清晰 | 套路化指数 |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 7.8(log) | 91.0 | 27.126 | 51.0 | 3.13(log)/42.0 | 0.711 | 0.881 | 0.228 | 0.481 |

### C4 · 模板/重复指标高、长篇、调性集中、音域集中

成员（10）：`cheng`、`heng`、`hui`、`liu`、`dian`、`bian`、`yue`、`jieqi`、`zhongming`、`river`

| 中位时长s | BPM | 密度/s | 声部 | 复音均值/p95 | 动机重复 | 和声变化/s | 调性清晰 | 套路化指数 |
| ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 7.6(log) | 72.0 | 12.886 | 50.5 | 2.80(log)/39.0 | 0.635 | 0.833 | 0.356 | 0.538 |

## 4. 套路化指标较高的曲目与具体证据

`formulaicity_index` 越高，表示八小节循环、低音根音重复、节奏型重复和语料内常见和声进行的综合痕迹越明显。这是**中性描述**，不是缺点判定；重复也可能是有意的极简、固定伴奏型或体裁约束。

### `zhongming` 编钟·华夏 dist（index=0.571，非套路分 3/5）

- 八小节：精确循环 0.0341；近重复 0.931（88 块）；证据：第48↔54块 cos=1.0；第63↔69块 cos=1.0；第73↔79块 cos=1.0。
- 低音：最高频根音占比 0.3086；相邻小节同根音 0.3734。
- 节奏：小节节奏型重复率 0.9571；4 小节型 4-gram 重复 0.6844。
- 和声：语料留一常见度 0.5956（二 gram 常见度 0.4223，三 gram 覆盖 1.0）；高频共享进行：2>4×86/语料1018；4>6×76/语料472；11>2×60/语料476；6>9×57/语料314。

### `liu` 流 dist（index=0.549，非套路分 3/5）

- 八小节：精确循环 0.0531；近重复 0.9286（113 块）；证据：第6↔18块 cos=1.0；第26↔29块 cos=1.0；第23↔32块 cos=1.0。
- 低音：最高频根音占比 0.2827；相邻小节同根音 0.1513。
- 节奏：小节节奏型重复率 0.9567；4 小节型 4-gram 重复 0.9164。
- 和声：语料留一常见度 0.5477（二 gram 常见度 0.3539，三 gram 覆盖 1.0）；高频共享进行：4>6×73/语料475；9>4×69/语料270；4>9×68/语料395；2>4×64/语料1040。

### `dian` 点 dist（index=0.546，非套路分 3/5）

- 八小节：精确循环 0.0161；近重复 0.8197（62 块）；证据：第3↔9块 cos=1.0；第5↔11块 cos=1.0；第25↔43块 cos=0.9988。
- 低音：最高频根音占比 0.2707；相邻小节同根音 0.273。
- 节奏：小节节奏型重复率 0.9796；4 小节型 4-gram 重复 0.8193。
- 和声：语料留一常见度 0.5733（二 gram 常见度 0.3905，三 gram 覆盖 1.0）；高频共享进行：2>2×50/语料393；2>4×43/语料1061；6>2×39/语料273；2>6×30/语料232。

### `jieqi` 节气八阕 dist（index=0.545，非套路分 3/5）

- 八小节：精确循环 0.0063；近重复 0.8726（158 块）；证据：第73↔82块 cos=1.0；第2↔7块 cos=0.9999；第3↔8块 cos=0.9999。
- 低音：最高频根音占比 0.2774；相邻小节同根音 0.1292。
- 节奏：小节节奏型重复率 0.9738；4 小节型 4-gram 重复 0.7995。
- 和声：语料留一常见度 0.5909（二 gram 常见度 0.4155，三 gram 覆盖 1.0）；高频共享进行：2>4×148/语料956；11>2×104/语料432；4>6×76/语料472；2>2×76/语料367。

### `cheng` 承 dist（index=0.540，非套路分 3/5）

- 八小节：精确循环 0.0085；近重复 0.9573（235 块）；证据：第3↔9块 cos=1.0；第53↔59块 cos=1.0；第212↔232块 cos=0.9999。
- 低音：最高频根音占比 0.2206；相邻小节同根音 0.1617。
- 节奏：小节节奏型重复率 0.9851；4 小节型 4-gram 重复 0.7709。
- 和声：语料留一常见度 0.5604（二 gram 常见度 0.3763，三 gram 覆盖 0.99）；高频共享进行：2>4×190/语料914；4>6×98/语料450；9>2×95/语料488；0>2×88/语料260。

### `river` 大河 dist（index=0.535，非套路分 3/5）

- 八小节：精确循环 0.0；近重复 0.961（78 块）；证据：第9↔15块 cos=0.9998；第31↔47块 cos=0.9952；第36↔46块 cos=0.9932。
- 低音：最高频根音占比 0.2742；相邻小节同根音 0.0533。
- 节奏：小节节奏型重复率 0.9968；4 小节型 4-gram 重复 0.9206。
- 和声：语料留一常见度 0.5239（二 gram 常见度 0.3229，三 gram 覆盖 0.993）；高频共享进行：9>11×62/语料364；7>9×53/语料292；11>2×48/语料488；2>4×37/语料1067。

## 5. 只有 MIDI 的作品与缺失维度

以下 **17** 首没有可评分 FLAC/WAV：`cheng`、`heng`、`hui`、`liu`、`dian`、`yan`、`bian`、`shanhe`、`silkroad`、`yue`、`jieqi`、`electro`、`zhongming`、`river`、`weiding`、`weiding_v2`、`weiding-v3`

- 它们仍使用 MIDI 侧音高/节奏熵、和声变化、声部数、力度分布、速度变化、动机重复率等特征评分。
- `timbral_comfort`（音色舒适度）整体标 `NOT_MEASURED`；下列音频专属指标在对应维度的 `missing_indicators` 中逐项标 `NOT_MEASURED`。
  - `rhythmic_groove`（节奏律动，状态 `MIDI_ONLY_PROXY_PARTIAL`）缺失：`beat_clarity_autocorr`
  - `orchestration_balance`（配器平衡，状态 `MIDI_ONLY_PROXY_PARTIAL`）缺失：`stereo_balance_realized`
  - `timbral_comfort`（音色舒适度，状态 `NOT_MEASURED`）缺失：`air_band_6000_plus_pct`、`clipping_safety`、`high_band_4000_16000_pct`、`mid_band_250_4000_pct`、`spectral_flatness`
  - `dynamics_breath`（动态与呼吸，状态 `MIDI_ONLY_PROXY_PARTIAL`）缺失：`frame_dynamic_range_db`、`integrated_lufs`、`silence_frame_ratio`
  - `emotion_communication`（情绪传达，状态 `MIDI_ONLY_PROXY_PARTIAL`）缺失：`arc_range_db`、`climax_position`
- 不调用合成器渲染补音频，因此不会把 GM 渲染器或外部音色的偏好伪装成作品证据。

## 6. 方法边界与复现

- 八维规则、特征口径和已知偏差沿用 [`REPORT.md`](REPORT.md)；本报告新增 MIDI-only 降级、六维共同核与独立个性指标。
- 个性/非套路指标只描述结构重复和语料内常见模板接近度，**不计入总分**，不判断好坏；不拿商业口味或现成自动作曲软件偏好作为目标。若参考开源作曲软件的常见偏好，也只能作为外部对照，不进入权重。
- 和声“语料高频进行”来自本批 MIDI 小节根音代理的留一法统计，不是外部商业热歌榜，也不是功能和声的完整识别。
- 聚类使用全部作品共有的 11 个结构特征做标准化层次聚类；样本仅 22 个，簇边界和标签只用于辅助审阅。

```bash
# 按 full_corpus_sources.json 从工作树/远端分支准备 /tmp/scoreir-full-corpus 后：
.venv/bin/python -m evaluation.model_critic run-full \
  --spec evaluation/model-critic/full_corpus_sources.json \
  --inputs /tmp/scoreir-full-corpus \
  --out evaluation/model-critic
```

---
本文件是模型代理评审与数据清单，不是人类评分；`evaluation/pilot-pack/ratings_R1.csv` 未写入任何模型分。

# 《未定域》v2：改动说明、动机变形矩阵、和声骨架、配器分工

v1（`compositions/weiding.py` / `dist/bloom-native/weiding.mid`）**一字未改**，仍是可对照的基线。
本文件描述 v2 改了什么、为什么改、改完的实测数字，以及没法在本环境验证的部分。

> 前提：这一轮**没有收到**《ScoreIR项目说明与经验总结.md》（`/workspace/.uploads/` 为空）。
> 改动依据的是仓库既有事实源（`scoreir/instruments.py`、`scoreir/work_plan.py`、`rules/orchestra.json`）
> 与评价里可核对的断言（见 `docs/WEIDING-REVIEW-RESPONSE.md`）。

## 交付物

| 文件 | 说明 | sha256 |
|---|---|---|
| `compositions/weiding_v2.py` | v2 作曲脚本（固定种子 `20261216`） | — |
| `artifacts/weiding_v2/score.txt` | 生成的谱面（144 小节，60 声部） | `0b8d3d2d6138d91d82754d27b656bfd4e37d077ae1e4a5829b973ade9adfe4e5` |
| `artifacts/weiding_v2/weiding_v2.json` | 编译后的 IR bundle（不入库，`artifacts/` 被忽略） | — |
| `dist/bloom-native/weiding_v2.mid` | 多端口主文件（61 轨 / 5501 音 / 471.711 s） | `a28a4a42699b4084a9d219391cd8f9957954e1abdac6897b484dfd02edcff31e` |
| `dist/bloom-native/weiding_v2.stems/port1–4.mid` | 分端口 stem（给不支持多端口的播放器） | 见 `manifest.json` |
| `tools/orch_map.py` | 端口 / 通道 / GM program / 鼓映射 / 实用音域 / CC 档案（唯一事实源） | — |
| `tools/midi_orchestra.py` | 多端口导出器（零依赖） | — |
| `tools/midi_orch_qa.py` | 自动体检（失败即 exit 1） | — |
| `tools/weiding_evidence.py` | 评语验真脚本（v1 / v2 同一套统计） | — |
| `tests/test_composition_weiding_v2.py` | 23 项交付契约测试 | — |

## 复现

```bash
python compositions/weiding_v2.py                      # → artifacts/weiding_v2/score.txt + report.json
python tools/score_lint.py artifacts/weiding_v2/score.txt
python tools/bloom_midi_audit.py --only 未定域v2 \
    --native 未定域v2=compositions/weiding_v2.py \
    --exporter tools.midi_orchestra --stems \
    --dist dist/bloom-native --merge-dist \
    --out artifacts/weiding_v2/bloom-midi-audit.json   # 生成 + 编译 + 导出 + 并入 manifest
python tools/midi_orch_qa.py dist/bloom-native/weiding_v2.mid --expect-ports 4
python tools/midi_orchestra.py --help                  # 导出器也可以单独用
```

`score_fix_bars` / `score_split_bars` 照常跑，**没有任何改动**（v2 谱面没有跨线音符）。

## 第二步：MIDI 工程（不改听感逻辑，先让文件能正确发声）

v1 的导出器 `scoreir/midi.py` 是既有 14 套成品的来源，不动它。v2 另起一条导出器，
判据与产物读同一张表 `tools/orch_map.py`。

### 60 轨 → 4 端口 × 16 通道

每个**有音高**声部独占一个 (端口, 通道)；5 件无音高打击乐共用端口 1 的 Channel 10。

| 端口 | 声部 | 轨数 | 通道 |
|---|---|---|---|
| 1 弦乐 + 木管 I | `vn1 vn2 va vc cb` + `pic1 fl1–4 ob1–4 eh` | 15 | 1–9, 11–16 |
| 1 打击乐 | `sd bd cym tri tam` | 5 | 10（GM 鼓） |
| 2 木管 II + 圆号 | `cl1–4 ebcl bcl fg1–4 cfg` + `hn1–4` | 15 | 1–9, 11–16 |
| 3 铜管 II + 有音高打击乐与竖琴 | `tp1–4 tbn1–3 tba` + `timp glock xylo tb vib mar hp` | 15 | 1–9, 11–16 |
| 4 键盘 / 电子 + 人声 | `cel ep eg eb ro tqp` + `sop alt ten bs` | 10 | 1–9, 11–16 |

`python tools/orch_map.py` 打印完整的「声部 → 通道 → program → 实用音域」表。

### 音色与打击乐

* program 按**乐器**查表（`orch_map.GM_PROGRAM`），不再按声部名前缀猜：`tb` = 管钟 14（v1 是长号 57），
  短笛 72、长笛 73、双簧管 68、英国管 69、单簧管族 71、大管族 70、圆号 60、小号 56、长号 57、大号 58、
  定音鼓 47、钟琴 9、木琴 13、管钟 14、颤音琴 11、马林巴 12、竖琴 46、钢片琴 8、电钢 4、电吉他 27、
  电贝斯 33、簧风琴 20、玩具钢琴 10、人声 52、弦乐 40–43。
* 无音高打击乐走 Channel 10 + GM 鼓映射：`bd` 36、`sd` 38、`cym` 49、`tri` 81、`tam` 52（大锣用 GM 的
  Chinese Cymbal）。谱面里它们的记谱位置（C4 / F3 等）只用于排版，导出时不再当音高。

### 表情与力度

* **CC7 / CC10**：每条声部轨 tick 0 写音量与声像初值（按家族与常见交响座位）。
* **CC11**：按乐句（连续有音的小节）画拱形，每拍一个点，家族不同基准与拱幅不同。
* **CC1**：≥2 拍的长音给「渐入—保持—收」的颤音曲线；没有长音的声部也写一个 0 初值。
* **力度**：`dyn` 基准 + 拍位重音 + 乐句拱 + 音高轮廓 + 家族平衡 + crc32 确定性抖动 → 108 个不同值
  （v1 只有 7 个）。

### 速度

谱面新增全局头 `# tempo_map: 小节:BPM;…`，导出器据此写速度元事件（16 个点）：
V4 末两小节渐慢（84 → 80 → 76）进 R，R 回到 66，C 回原速 72，最后 8 小节渐慢到 ♩=58。

### 音域与换气

* 实用音域默认取 `scoreir/instruments.py` 的舒适区，只收紧两处（按真实乐器）：
  短笛实音下限 D6（表里 74 是**记谱**下限）、钟琴实音上限 C8（表里 127 高于标准钟琴）。
* 作曲时按实用音域落音（`orch_map.practical_range`），v2 超域 0 个音。
* 木管 / 铜管 / 人声每 4 小节留 1 拍换气；节奏层（对位 / 脉冲 / 高区）同样留，
  免得再出现 v1 那种「一个声部连续 48 小节八分音符」。v2 最长连续发声 **15 拍**（v1：320 拍）。

### 自动 QA

`tools/midi_orch_qa.py`：轨名 / program 与乐器一致 / 端口元事件 / (端口, 通道) 独占 / Channel 10 只放无音高
打击乐且音高等于鼓映射 / 实用音域 / 同 (端口, 通道, 音高) 重叠为 0 / 悬音与游离 note-off / 力度范围与
分层数 / 速度点 / CC 覆盖（含长音内至少一个 CC11）/ 换气上限。**任一条不过即 exit 1。**
对 v1 的 `weiding.mid` 跑一次会报 748 条 error —— 这就是「先验真」的机器证据。

## 第三步：作曲 v2

### 结构（4/4，144 小节，471.7 s ≈ 7 分 52 秒）

```
Z0  16  ♩=72   零模型：基线（2 低音 + 4 铺底）
V1  16  ♩=72   + 主题层（原形 / 声部交接）
V2  24  ♩=76   + 对位层（倒影 / 逆行 / 模仿）+ 轻节奏衬底
V3  24  ♩=80   + 打击乐 + 铜管回应（扩大）+ 偏音和声
V4  16  ♩=84   + 高区碎屑（缩小 / 拆分 / 加花），全曲最复杂；末两小节渐慢
R   24  ♩=66   抽走基线：残差与碎片
C   24  ♩=72   回到基线，三轮递减；末 8 小节渐慢到 ♩=58，不解决
```

立意没变：零模型（固定低音基线）负责收敛，变奏层负责发散，中段只剩残差，结尾回到基线却不解决。

### 动机变形矩阵（9 种，36 处，全部可定位）

问句 `Q = A4 E5 D5 E5`（停在羽，开放），答句 `A = E5 D5 B4 A4`（落回商，收束）。
每个细胞 4 个半音符 = 2 小节。**声部交接**指同一个细胞由不同声部接力完成，
**模仿**指应答声部比主声部晚 2 小节、低五度重复。完整表由 `report.json` 的
`motif_transformations` 给出，测试逐条核对谱面。

| # | 变形 | 段 | 小节（1 起） | 声部 | 细胞 | 移位 |
|---|---|---|---|---|---|---|
| 1 | 原形 | V1 | 17–24 | vn1 | Q+Q+A+A | 0 |
| 2 | 声部交接 | V1 | 25–26 | ob1 | Q | 0 |
| 3 | 声部交接 | V1 | 27–28 | cl1 | Q | 0 |
| 4 | 声部交接 | V1 | 29–30 | fl1 | A | 0 |
| 5 | 声部交接 | V1 | 31–32 | vn1 | A | 0 |
| 6 | 原形 | V2 | 33–40 | vn1 | Q+Q+A+A | 0 |
| 7 | 倒影 | V2 | 33–40 | cl2 | Q+Q+A+A | 0 |
| 8 | 原形 | V2 | 41–48 | fl1 | Q+Q+A+A | 0 |
| 9 | 逆行 | V2 | 41–48 | vn2 | Q+Q+A+A | 0 |
| 10 | 模仿（主） | V2 | 49–50 | vn1 | Q | 0 |
| 11 | 模仿（答） | V2 | 51–52 | cl1 | Q | −7 |
| 12 | 模仿（主） | V2 | 53–54 | vn1 | A | 0 |
| 13 | 模仿（答） | V2 | 55–56 | cl1 | A | −7 |
| 14 | 原形 | V3 | 57–64 | ob1 | Q+Q+A+A | 0 |
| 15 | 扩大 | V3 | 61–64 | hn4 | Q | 0 |
| 16 | 扩大 | V3 | 61–64 | tp1 | Q | 0 |
| 17 | 声部交接 | V3 | 65–68 | vn1 | Q+Q | 0 |
| 18 | 声部交接 | V3 | 69–72 | sop | A+A | 0 |
| 19 | 倒影 | V3 | 65–72 | cl3 | Q+Q+A+A | 0 |
| 20 | 原形 | V3 | 73–80 | cl1 | Q+Q+A+A | 0 |
| 21 | 扩大 | V3 | 77–80 | tbn1 | A | 0 |
| 22 | 扩大 | V3 | 77–80 | tp2 | A | 0 |
| 23 | 加花 | V4 | 81–88 | vn1 | Q+Q+A+A | 0 |
| 24 | 缩小 | V4 | 81 | pic1 | Q | 0 |
| 25 | 缩小 | V4 | 83 | glock | Q | 0 |
| 26 | 逆行 | V4 | 87–88 | tp3 | A | 0 |
| 27 | 逆行 | V4 | 87–88 | tbn2 | A | 0 |
| 28 | 拆分 | V4 | 89–90 | fl1 | Q | 0 |
| 29 | 拆分 | V4 | 91–92 | sop | Q | 0 |
| 30 | 缩小 | V4 | 93 | xylo | A | 0 |
| 31 | 拆分 | V4 | 95–96 | tp4 | Q | 0 |
| 32 | 拆分 | V4 | 95–96 | tbn3 | Q | 0 |
| 33 | 原形 | C | 121–128 | vn1 | Q+Q+A+A | 0 |
| 34 | 倒影 | C | 129–136 | cl1 | Q+Q+A+A | 0 |
| 35 | 扩大 | C | 137–140 | vn1 | Q | 0 |
| 36 | 扩大 | C | 141–144 | fl1 | Q | 0 |

为什么要倒影：答句的倒影 `E5 F♯5 A5 B5` 会带出**变宫 F♯**，这是 v2 偏音的来源之一，不是为了炫技。

### 和声骨架

基线的**根音进行**（商 商 羽 羽 徵 徵 宫 商 = A A E E D D G A）每一轮都不变 —— 零模型不动；
变的是根音上方的和声色彩。格式：`低音根音(和弦音)`。

| 段 | 轮 | 8 小节 |
|---|---|---|
| Z0 / V1 / V2 | 全部 | `A(A-D-G) A(A-D-G) E(E-A-D) E(E-A-D) D(D-G-B) D(D-G-B) G(G-B-E) A(A-D-G)` |
| V3 | 1–3 | `A(A-D-G) A(A-D-G) E(C-E-G) E(E-A-D) D(D-G-B) D(D-G-B) G(F♯-A-C-E) A(A-D-G)` |
| V4 | 1–2 | `A(A-D-G) A(C-E-G) E(E-A-D) E(F♯-A-C-E) D(D-G-B) D(D-F♯-A) G(G-B-E) A(E-B-D)` |
| R | — | 抽走基线：只剩**非和弦音**的残差（181 个音，537 个候选碎片里抽出来的） |
| C | 1–2 | 同基线 |
| C | 3 | `D(D-G-B) D(D-G-B) G(G-B-E) G(G-B-E) B(B-E-A) B(B-E-A) G(G-B-E) E(E-A-B-D)` |

* `C-E-G`（清角为宫，♭III）与 `F♯-A-C-E`（G 的 vii°7）只在 V3 / V4 出现；
* `D-F♯-A`（徵大三和弦，G 的属方向）与 `E-B-D`（羽开放和音，A 上方的五度）把 V4 推向**属方向**。
  基线根音在 V4 仍然逐小节不动（零模型不动），所以 V4 末小节是低音 A 上的四度叠置 A-E-B-D ——
  属方向的悬置，不落定；真正把根音换掉的是结尾那一轮（见下）。
* 最后一轮把基线本该有的收束「宫→商」换成「宫→羽」，末小节停在 `E-A-B-D` 四度叠置上。

### 配器分工

| 层 | 声部 | 何时响 | 职责 |
|---|---|---|---|
| 低音 | `cb vc`（每轮）+ `tba cfg fg4`（仅 V3 / V4） | 除 R 外全程 | 根音（零模型）；高潮才加厚 |
| 铺底 | `hn1 hn2 hn3 va bcl fg1 fg2` | Z0 4 个 → V3 / V4 全 7 个 | 各守一个和弦音 |
| 合唱铺底 | `alt ten bs` | 仅 V3 / V4 | 各守一个和弦音 |
| 旋律 | `fl1 ob1 cl1 vn1 sop` | 36 处陈述 | 同一时刻只有 1–2 个声部在唱 |
| 对位 | `cl2 cl3 fg3 vn2 eg` | V2–V4 | 八分音符；其中 3 处承担倒影 / 逆行 |
| 节奏衬底 | `fl2 ob2 cl4 ep ro eb mar vib` | V2 2 个 → V4 8 个 | 四分音符脉冲 |
| 铜管回应 | `hn4 tp1–4 tbn1–3` | 只在句末（每 8 小节最多 4 小节） | 回应（扩大 / 逆行 / 拆分），**不做全程琶音** |
| 打击乐 | `timp sd bd cym tri tam tb` | V3 / V4 + 段落点 | 脉冲与段落标记；定音鼓只在每轮末小节 |
| 高区 | `pic1 fl3 fl4 ob3 ob4 eh ebcl glock xylo cel tqp hp` | 仅 V4 | 每小节 2 个音 + 缩小 / 拆分陈述 |

### 结尾的选择

**保留开放，但给出结构支撑。** 理由：v1 的立意就是「结构收回了，功能却没有再交出答案」；
把结尾改成有说服力的完全终止会改掉作品本身。所以 v2 不解决，而是把「不解决」写得有依据：

1. 低音声部三轮递减：`cb+vc` → `cb+vc` → 只剩 `cb`；
2. 最后一轮把基线的「宫→商」收束换成「宫→羽」（属方向），末两小节圆号与中提琴叠出 `A / B / D`
   挂在低音 `E` 上（挂留四度）；
3. 主题以**问句扩大**（全音符）再现两次，不再给答句；
4. 最后 8 小节渐慢到 ♩=58。

## 前后统计对比

| 指标 | v1 | v2 |
|---|---|---|
| 时长 | 400.0 s（6:40） | 471.711 s（7:52） |
| 小节 | 120 | 144 |
| 轨数 | 61（60 声部 + conductor） | 61 + 4 个 stem |
| 音符数 | 8840 | 5501 |
| 音高集合 | {A,B,D,E,G} + 打击乐记谱 C/F | {A,B,D,E,G} + **C 287 / F♯ 178** + 打击乐记谱 F 95 |
| 端口 | 无（单端口） | 4（SMF 端口元事件；20 / 15 / 15 / 10 轨） |
| 通道分布 | 60 声部挤在 15 个通道，Channel 1 上 28 轨 | 每个 (端口, 通道) 最多 1 个有音高声部；Channel 10 只放 5 件打击乐 |
| program 与乐器一致 | 24 条不符（含管钟 → 长号） | 0 |
| CC 事件 | 0 | CC1 6587 / CC11 8302 / CC7 60 / CC10 60 |
| 力度档 | 7 | 108 |
| 速度点 | 1 | 16 |
| 同 (端口, 通道, 音高) 重叠 | 2225 | 0 |
| 实用音域违规 | 75（短笛 33 / 钟琴 42） | 0 |
| 换气违规（>16 拍） | 37 个声部（最长 320 拍） | 0（最长 15 拍） |
| 最长连续八分音符 | 48 小节 | 3 小节 |
| 第 1 小节齐奏 | 14 声部 / 9 个音在根音 / 6 个音低于 C3 | 6 声部 / 4 / 2 |
| 主题变形种类 | 0（只有原形与结尾的问句替换） | 9 种 / 36 处 |
| 残差段 | 434 音 / 1140 候选碎片 | 181 音 / 537 候选碎片 |

v2 的音符数比 v1 少 38%，却多了 9 种动机变形、偏音和声、速度结构与表情 —— 改进是「可定位的」，
不是「更响更多音符」。

## 播放器兼容性

* **主文件** `weiding_v2.mid` 是 SMF Type-1，用端口元事件（`0xFF 0x21`）把 60 个声部分到 4 个端口。
  支持端口元事件的 DAW / 播放器会按端口路由，每个声部都有独立通道与 program。
* **不支持端口元事件的播放器会忽略它**，把 4 个端口叠进同一组 16 通道 —— 这时会出现跨端口的通道冲突
  （program 互相覆盖、同音高重叠）。这种播放器请用 **stem**：
  `dist/bloom-native/weiding_v2.stems/port1.mid … port4.mid`，每个 stem 自带完整的速度轨，
  可以分别加载到 4 个 MIDI 端口或 4 条轨道。
* Channel 10 用的是 GM 标准鼓组（program 0）；`tam-tam` 借用 GM 的 Chinese Cymbal（52）。
* **未验证**：本环境没有 GUI 播放器 / DAW，多端口文件在真实播放器里的路由表现没有实测（NOT_VERIFIED）。
  文件本身通过了 `tools/midi_orch_qa.py` 的全部结构判据。

## 验证结果

| 项 | 结果 |
|---|---|
| `tools/score_lint.py` | 60 声部 × 144 小节，欠拍 0 / 超拍 0 / 不可解析 0 |
| `tools/score_split_bars.py` | 无改动（`changed=false`，`split_notes=0`） |
| `tools/midi_orch_qa.py`（主文件，`--expect-ports 4`） | 0 error |
| `tools/midi_orch_qa.py`（4 个 stem） | 0 error |
| `tools/midi_qa.py`（既有体检） | 0 error / 0 warning |
| 生成确定性 | 两次生成 sha256 相同；导出的 MIDI 与 `dist` 成品 sha256 相同 |
| `tests/test_composition_weiding_v2.py` + `tests/test_composition_weiding.py` | 36 项全过 |
| 全量 pytest | 1102 passed / 11 skipped / **2 failed**（`tests/test_mutation.py`，在未改动的 HEAD 上同样失败，见下） |
| piano-demo 双跑 | `compare: identical (10 file(s))`，不回归 |
| v1 成品 | `dist/bloom-native/weiding.mid` sha256 未变，manifest 第 15 条原样保留 |

`tests/test_mutation.py` 的 2 项失败与本次改动无关：用 `git worktree add /tmp/pristine HEAD`
在未改动的 HEAD 上单独跑同样失败（变异算子 `drop_parts` / `no_rests` / `uniform_dur` 在本环境的
Python 3.13 下产出空操作样本）。本轮没有修它 —— 超出任务范围。

## 已知边界

* 导出器**不支持连线（tieStart / tieEnd）与线后起音（late / at）**，遇到直接报错。v2 谱面没有跨线音符，
  测试锁死这一点。
* 实用音域表是 v2 管线自己的事实源（`tools/orch_map.py`），只在两处按真实乐器收紧；
  `scoreir/instruments.py` 没有改动，既有 14 套的判据与成品不受影响。
* 残差段按**基线**和弦过滤，所以偏音（F♯ / C）只出现在 V3 / V4 / C 的和声与倒影里，R 段仍是五声内的非和弦音。
* `artifacts/` 被 `.gitignore` 忽略，score / bundle 不入库；需要时用上面的命令重建（逐字节可复现）。

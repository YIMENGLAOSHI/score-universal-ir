# 《未定域》（Undetermined Domain）

> 结构负责收敛，功能负责发散。
> 一条固定不变的基线（零模型）负责收敛；它上方逐层叠加的变奏负责发散；
> 中段把基线抽走，只剩变奏减去基线之后的残差；结尾基线原样回来，却不再解决。

| 项 | 值 |
| :--- | :--- |
| 编制 | `--system orchestra` 的 60 个声部 + conductor（MIDI 61 轨） |
| 拍号 / 速度 | 4/4，♩=72（1 个速度点） |
| 小节 / 时长 | 120 小节 / **400.0 秒（6 分 40 秒）** |
| 音数 | **8840**（pitchless note = 0） |
| 调式 | A 商（G 宫五声 G A B D E，主音 A） |
| 随机种子 | `SEED = 20261215`（只用于残差段的碎片抽取） |

## 交付物

| 路径 | 内容 | sha256 |
| :--- | :--- | :--- |
| `compositions/weiding.py` | 作曲脚本（确定性，零第三方依赖） | — |
| `artifacts/weiding/score.txt` | 谱面文本（唯一事实源，129 159 字节） | `a291108f3399cdce1f8ca703975bda8f6e9daaa64ddfaf88d9c44f415434324f` |
| `artifacts/weiding/weiding.json` | 编译后的 IR bundle（20 737 节点） | `48b9d2d64b6442afc8b184229812bdcbea7d3010be1ad2bc68ea966cd93ded08` |
| `dist/bloom-native/weiding.mid` | 原生 MIDI（79 626 字节） | `e19eb576fe1cfe6bcaa85696253f417471865899f2f1ad47ece3a5eb0c48f5d9` |
| `dist/bloom-native/manifest.json` | 第 15 条套件条目（14 套既有条目逐字未动） | — |

`artifacts/` 被 `.gitignore` 忽略（与 14 套既有套件同一约定），score 与 bundle 是可再生产物，
按下面的命令可逐字节重现；入库的是脚本、文档、测试与 `dist/bloom-native/weiding.mid`。

## 结构图

```
小节   1        17       33       49       65       81             105      120
       |--------|--------|--------|--------|--------|--------------|--------|
段     Z0       V1       V2       V3       V4       R              C
       零模型   +主题    +对位    +脉冲    +高区    抽走基线        回到基线
       只有基线 (半音符) (八分)   (四分)   (十六分) 残差与碎片      但不解决
力度   p        p/mp     mp/mf    mf/f     f/ff     pp → ppp       p
发声   14       18       28       51       60       42（逐小节衰减）  18
声部数
音数   224      328      1112     2192     4198     434            352

基线（零模型）8 小节循环，全曲出现 12 次，中段 3 次缺席：
       | A  A  | E  E  | D  D  | G  A |
         商 商   羽 羽   徵 徵   宫 商  ← 第 8 小节落回商（A）是唯一的解决
```

| 段 | 小节 | 发声声部数 | 音数 | 在做什么 |
| :--- | :--- | ---: | ---: | :--- |
| Z0 | 1–16 | 14 | 224 | 只有基线：低音 6 + 和声 8，每小节一个全音符 |
| V1 | 17–32 | 18 | 328 | 加主题层（长笛/双簧管/单簧管/小提琴依次进入） |
| V2 | 33–48 | 28 | 1112 | 加对位层（八分音符），人声加入主题 |
| V3 | 49–64 | 51 | 2192 | 加脉冲层（四分音符）与打击乐 |
| V4 | 65–80 | 60 | 4198 | 加高区碎屑层（十六分音符）：全曲最复杂 |
| R | 81–104 | 42 | 434 | 基线整段抽走，只留残差与碎片 |
| C | 105–120 | 18 | 352 | 基线原样回来，主题只回来四件乐器；最后一小节不解决 |

## 动机与变奏逻辑

### 零模型：基线

- **低音**（`cb vc cfg tba timp fg4`）每小节奏一个全音符的根音；**和声**（`hn1–4 va bcl fg1 fg2`）
  各守一个和弦音，同样是全音符。14 个声部在每一轮循环里音高与时值逐音相同（只在 8 小节块首标一次力度）。
- 和弦按五声音级叠置（根音 + 隔一级 + 再隔一级），全部在调内：
  `A-D-G | A-D-G | E-A-D | E-A-D | D-G-B | D-G-B | G-B-E | A-D-G`。
- 这条基线没有节奏、没有旋律，只有和声与低音 —— 它就是"零模型"。

### 动机：问句与答句

两个 4 音细胞，各占 2 小节（半音符）：

| 细胞 | 音 | 落点 |
| :--- | :--- | :--- |
| 问句 Q | A4 E5 D5 E5 | 停在羽（E）—— 开放 |
| 答句 A | E5 D5 B4 A4 | 落回商（A）—— 收束 |

主题 8 小节 = `问 问 答 答`。变奏段里它由 8 个声部（`fl1 ob1 cl1 vn1 sop alt ten bs`）
按各自音域整体移八度齐奏 —— 整条移八度而不是逐音就近取八度，下行轮廓才不会在低音区被折成上行。

### 四层变奏（逐层进入）

| 层 | 声部 | 写法 | 进入 |
| :--- | :--- | :--- | :--- |
| 主题 | `fl1 ob1 cl1 vn1 sop alt ten bs` | 半音符，动机原样 | V1 / V2 |
| 对位 | `cl2 cl3 fg3 vn2 tp1 eg` | 八分音符，沿五声阶梯的固定图案（6 种） | V2 |
| 脉冲 | `fl2 fl3 ob2–4 cl4 tp2–4 tbn1–3 ep ro eb mar vib` | 四分音符，根音/三音/经过音的固定图案（4 种） | V3 |
| 打击乐 | `sd bd cym tri tam tb` | 大鼓 1/3 拍、小军鼓 2/4 拍、三角铁反拍、钹与管钟标循环首、锣标循环末 | V3 |
| 高区碎屑 | `pic1 fl4 eh ebcl glock xylo cel tqp hp` | 十六分音符，沿五声阶梯的波浪（4 种） | V4 |

每层内部的声部按 2~8 小节错开进入，不是齐进。同一层里同一个音级落在不同八度，
所以叠起来是八度齐奏而不是同度堆叠。

### 残差：变奏减去基线

中段 R（81–104 小节）不是"随便写"，而是一条可计算的规则：

1. 取每个声部在 V4（全开状态）同一小节位置会写的音；
2. **减掉基线**：与该小节基线和弦重合的音（和弦音）全部消失，只剩非和弦音；
3. 相邻（间隔 ≤ 1 拍）的残差音归成一片，每片按密度抽留，最多留 3 个音 —— 留下的是碎片，不是句子；
4. 密度逐小节衰减：`0.50 × (1 − 小节/24)^1.5 + 0.04`，从 0.54 降到 0.044。

实测：1140 个候选碎片里留下 434 个音；每小节音数从 38 衰减到 2。
只用和弦音写成的声部（`cl2` `fg3` `tb`）在这一段一个字都不剩 —— 抽走基线之后，它们没有东西可剩。

### 不解决

- 结尾 C 的第一轮（105–112）基线与主题原样回来，第 8 小节照常落回商（A）；
- 第二轮（113–120）主题的"答句"被换回"问句"（`问 问 问 问`），停在羽（E）；
- 最后一小节基线本该落回商（A），这里停在羽（E）上，圆号三把再叠一个角（B）：
  低音 E，和声 E-A-B-D —— 四度叠置，没有三度，没有答案。

## 复现命令

```bash
# ① 生成谱面（约 0.2 秒；零 LLM、零第三方依赖）
python compositions/weiding.py                  # → artifacts/weiding/score.txt + report.json

# ② 与 14 套件同一套五段流水：补欠拍休止 → 拆超拍 → compile → midi → 复制进 dist 并并入 manifest
SOURCE_DATE_EPOCH=1797342630 python tools/bloom_midi_audit.py \
    --only 未定域 --native 未定域=compositions/weiding.py \
    --dist dist/bloom-native --merge-dist \
    --out artifacts/weiding/bloom-midi-audit.json

# ② 的逐步形式（产物与上面逐字节相同）
python tools/score_fix_bars.py artifacts/weiding/score.txt
python tools/score_split_bars.py artifacts/weiding/score.fixed.txt -o artifacts/weiding/score.split.txt
SOURCE_DATE_EPOCH=1797342630 python -m scoreir.cli compile artifacts/weiding/score.split.txt \
    --system orchestra --out artifacts/weiding/weiding.json
python -m scoreir.cli midi artifacts/weiding/weiding.json -o artifacts/weiding/weiding.mid

# ③ 小节时值检查（欠拍 0 / 超拍 0）
python tools/score_lint.py artifacts/weiding/score.split.txt --baseline tools/score_lint_baseline.json

# ④ MIDI 体检（轨名 / GM program / 力度 / tempo / 悬音 / manifest 对照）
python tools/midi_qa.py dist/bloom-native

# ⑤ 测试（确定性 / lint / MIDI QA / manifest / 结构）
python -m pytest tests/test_composition_weiding.py -q
```

`SOURCE_DATE_EPOCH` 只影响 bundle 里的 `createdAt`（与 `tools/pipeline.py` 同一约定）：
固定它，bundle 才逐字节可复现；MIDI 与它无关，任何时候重跑都是同一个 sha256。

## 校验结果

| 检查 | 结果 |
| :--- | :--- |
| `tools/score_lint.py`（`score.split.txt`） | 60 声部 / 120 小节，**欠拍 0、超拍 0**，连线续段 0 |
| `tools/score_split_bars.py` | 跨线音符 0、late 0 —— 本曲每小节恰好填满拍号，没有跨线音符要拆，`score.split.txt` 与 `score.txt` 逐字节相同 |
| `tools/midi_qa.py dist/bloom-native` | 15 个文件 0 error；`weiding.mid` 61/61 命名轨、1 个 tempo、0 条 warning |
| 导出长度 | 230 400 ticks = 谱面全长（120 小节 × 1920） |
| `scoreir.audit_orch` | 硬缺陷 0；warn 2（`eb` 电贝司与 `tqp` 玩具钢琴的 `clef_mismatch`，见下） |
| 确定性 | 同一份代码两次生成 `score.txt` 的 sha256 相同 |

### 已知边界

- `eb`（电贝司）与 `tqp`（玩具钢琴）在乐器表里的默认谱号是高音谱表，而本曲给它们的音落在
  高音谱表下方/上方的加线区，`audit_orch` 报 `clef_mismatch`（warn）。谱号是
  `scoreir/instruments.py` 的唯一事实源，本曲没有改它，也没有改音高去消这两条；
  另有三件乐器（`cfg` `tba` `glock`）把落点调回各自谱表可读的音区（脚本里的 `_CENTER_OVERRIDE`）。
- 导出器按实音写移调乐器，调号元事件只认大小调：`# key: A shang` 写出的是 0 个升降号
  （与 14 套既有套件同一口径）。
- 残差段的碎片是固定种子抽出来的结果：换种子会换一批碎片，但"和弦音全部消失、
  只用和弦音的声部全静"这两条与种子无关。

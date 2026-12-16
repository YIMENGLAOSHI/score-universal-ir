# score-universal-ir 全曲目「阴间感」审计报告

> 审计日期：2026-12-16 | 只读分析，不改作品 | 审计范围：dist/bloom-native/*.mid（16 首）、examples/rendered_scores/zhan-v7/*.mid（2 首）
>
> 用户反馈：所有成品都让人感到"阴间、生理不适"，怀疑是生成器默认值造成的共性问题。

---

## 一、审计方法

1. 零依赖 SMF struct 解析：逐文件逐轨道扫描 note-on、program change、CC、tempo map、key signature、track name、instrument meta (0x04)、port meta (0x21)
2. 代码路径回溯：bloom_midi_audit.py 流水 → scoreir.cli midi → scoreir.midi.py（老导出器）/ tools.midi_orchestra（新多端口导出器）
3. 默认值盘点：scoreir/work_plan.py FORCES、orch_map.py GM_PROGRAM、scoreir/gen_orch.py 默认值、scoreir/midi.py GM_PROGRAMS、tools/orch_map.py 音色映射

---

## 二、核心发现：4 个根因叠加

### 根因 1（P0·最致命）：15/16 首 dist MIDI 全部声部塌缩成一架钢琴

**数据**：

| 套件 | 导出器 | distinct_programs | CC 事件 | velocity 范围 |
|------|--------|-------------------|---------|---------------|
| cheng（承） | scoreir.midi（老） | `{0}` | 0 | 40→124 |
| bian（辩） | scoreir.midi（老） | `{0}` | 0 | 96→124 |
| dian（点） | scoreir.midi（老） | `{0}` | 0 | 80→96 |
| zhongming（编钟） | scoreir.midi（老） | `{0}` | 0 | 52→124 |
| shanhe（山河） | scoreir.midi（老） | `{0}` | 0 | 52→124 |
| silkroad（丝路） | scoreir.midi（老） | `{0}` | 0 | 64→124 |
| weiding_v2（未定域 v2） | **tools.midi_orchestra（新）** | **`{40, 71, 8, 56}`** | **3,807,116** | **33→117** |

track-level 证据（cheng.mid）：

```
track  1: name=pic1   prog={0}  note_on=1296    ← pic1→program 0 piano
track 10: name=eh     prog={0}  note_on=243     ← English Horn→0
track 17: name=fg1    prog={0}  note_on=1532    ← bassoon→0
track 21: name=cfg    prog={0}  note_on=240     ← contrabassoon→0
track 35: name=sd     prog={0}  note_on=669     ← snare→0（不是 Channel 10）
track 36: name=bd     prog={0}  note_on=669     ← bass-drum→0
track 40: name=glock  prog={0}  note_on=861     ← glockenspiel→0
track 46: name=cel    prog={0}  note_on=861     ← celesta→0
track 56-60 (vn1/vn2/va/vc/cb): prog=NONE  note_on=0  ← 连 program change 都没写！
```

**根因定位**：

- `bloom_midi_audit.py` L482 默认 `--exporter="scoreir.cli midi"`
- `scoreir/cli.py` L263 `from .midi import write_midi` → 老导出器 `scoreir/midi.py`
- 老导出器的 `GM_PROGRAMS` 表（L47-62）**只认 vn/va/vc/cb/fl/ob/cl/bn/hn/tp/tb/tba/timp/hp 这些全称**，对 60 声部编制里的缩写名（pic1、fl1-4、eh、ebcl、bcl、fg1-4、cfg、hn1-4、tp1-4、tbn1-3、sd/bd/cym/tri/tam、glock/xylo/tb/vib/mar/cel、ep/eg/eb/ro/tqp、sop/alt/ten/bs、所有无音高打击乐）一律退回 program 0 = **Acoustic Grand Piano**
- 老导出器**不写任何 CC 事件**（没有 CC7 音量、CC10 声像、CC11 表情、CC1 颤音）——所有动态靠 velocity 硬编码 dyn 基准值
- 无音高打击乐没有走 Channel 10 GM drum mapping，全塞 piano 通道里

**听感效果**：一架钢琴同时弹所有声部的音符，没有音色层次、没有表情、没有空间感、没有打击乐——糊成一团，自然是"阴间感"。

---

### 根因 2（P0·音色锁死）：编制里永久挂着 5 种恐怖音色 + 4 部合唱

**orch_map.GM_PROGRAM 映射**：

| 乐器 | GM Program | 听感 | 是否"恐怖联想音色" |
|------|-----------|------|-------------------|
| celesta | 8 | 钢片琴，圣诞童话感 | ⚠️ 高 |
| toy-piano | 10 | 玩具钢琴，电子感 | ⚠️ 中 |
| reed-organ | 20 | 簧风琴，教堂/丧葬 | ⚠️ 高 |
| tubular-bells | 14 | 管钟，葬礼/圣诞 | ⚠️ 中 |
| soprano/alto/tenor/bass-voice | **52** | **Choir Aahs**（GM 唯一的合唱音色，像僵尸呻吟） | ⚠️ 极高 |

**work_plan.FORCES（L51-118）** 把 cel、ro、tqp、sop、alt、ten、bs 放进了**永久编制**——任何调用 `work_plan.build_plan()` 的作品，这 7 个声部都会存在。其中 Choir Aahs（program 52）是 GM 里最接近"阴间"的音色，被分配给 4 部合唱声部。

**数据**：weiding_v2.mid（唯一正确导出的）track-level program：

```
track 16: vn1     prog={40}   note_on=108  ← Violin（正常）
track 22: cl1     prog={71}   note_on=49   ← Clarinet（正常）
track 36: tp1     prog={56}   note_on=4    ← Trumpet（正常）
track 51: cel     prog={8}    note_on=32   ← Celesta（恐怖，16.6% of notes）
```

weiding_v2 里 celesta 占了 16.6% 的有音高音符。如果是一部完整交响曲（60 声部全开），celesta + tubuar-bells + reed-organ + toy-piano + 4 部 Choir Aahs 的恐怖音色占比可能超过 30%。

**注**：老导出器把所有 program 写成 0（piano），所以恐怖音色在 dist 15 首里**根本没被激活**——但一旦切到正确的 `tools.midi_orchestra` 导出器，这些 program 就全部"复活"。

---

### 根因 3（P1·动态扁平）：速度几乎静态，力度基准偏低

**速度点统计**：

| 套件 | tempo 点数 | BPM range | ΔBPM |
|------|-----------|-----------|------|
| weiding_v2 | **16** | 58→84 | 26 |
| zhongming | 2 | 54→84 | 30 |
| jieqi | 8 | 48→152 | 104 |
| cheng | 5 | 46→88 | 42 |
| shanhe | 4 | 58→160 | 102 |
| silkroad | 5 | 48→198 | 150 |
| 其余 10 首 | **1** | **静态** | **0** |

15/16 首 dist MIDI 只有 1 个 BPM 点 = **全程一个速度**。weiding_v2 正确拿到 16 个 tempo 点（对应它自己的 TEMPO_MAP 常量）。

**力度基准对比**：

| 力度记号 | 老导出器 scoreir.midi.py | 新导出器 orch_map.DYN_BASE |
|---------|-------------------------|--------------------------|
| ppp | 24 | 26 |
| pp | 40 | 38 |
| p | 52 | 50 |
| mp | 64 | 62 |
| mf | **80** | **76** |
| f | 96 | 90 |
| ff | 112 | 104 |
| fff | 124 | 116 |

两套基准接近，但都比 GM "标准"基准（mf=90, f=110, ff=125）低约 10-15。老导出器 velocity = dyn 基准直接写死，没有任何拍位重音、乐句拱、音高轮廓调整——全是"一条直线"的力度。新导出器有这些校正（orch_map L158-175），但老导出器完全没实现。

**key signature 元事件**：所有 dist MIDI 里 `0#/b minor=0` = **C 大调**。谱面里写的是 "D gong"、"G yu"、"A shang" 这种中文调式，老导出器的 `KEY_SIGNATURE` 表（scoreir/midi.py L64-67）只认 c/g/d/a/e/b/... 这些字母。

---

### 根因 4（P2·生成器默认值）：density=normal + pedal_drafter + active=roster 全开

**scoreir/gen_orch.py**：

| 默认值 | 位置 | 影响 |
|--------|------|------|
| `density="normal"` | L156 grid_for() | 所有块用四分音符网格，慢板该 sparse 的也用 normal |
| `drafter="pedal"` | L703 main() | 默认起草器是 pedal_drafter：每小节只写一个音+延音，没有律动 |
| `grid_for(density)` 的 density 字段 | Block.texture | work_plan.build_plan 里从 Movement.texture 取，但 movement 默认 texture="normal" |

**weiding_v2.py L757**：

```python
plan.blocks.append(G.Block(..., active=list(roster), ...))
```

把 60 声部的全 roster 塞进每个 block 的 active——即使后面 `bar_events()` 里通过 LAYER_OF + section 判断某声部"这一段不响"，block.active 里它还是在。

---

## 三、逐首曲目明细表

### dist/bloom-native（16 首）

| # | 套件 | 轨道 | 正确导出器? | distinct programs | CCs | tempo pts | velo range | horror ratio |
|---|------|------|------------|-------------------|-----|----------|-----------|-------------|
| 1 | bian（辩） | 61 | ❌ | {0} Piano | 0 | 1 | 96-124 | — |
| 2 | cheng（承） | 61 | ❌ | {0} Piano | 0 | 5 | 40-124 | — |
| 3 | dian（点） | 61 | ❌ | {0} Piano | 0 | 1 | 80-96 | — |
| 4 | electro（电） | 61 | ❌ | {0} Piano | 0 | 1 | 80-96 | — |
| 5 | heng（衡） | 61 | ❌ | {0} Piano | 0 | 1 | 40-124 | — |
| 6 | hui（回） | 61 | ❌ | {0} Piano | 0 | 1 | 96 | — |
| 7 | jieqi（节气） | 61 | ❌ | {0} Piano | 0 | 8 | 40-96 | — |
| 8 | liu（流） | 61 | ❌ | {0} Piano | 0 | 1 | 64-96 | — |
| 9 | river（大河） | 61 | ❌ | {0} Piano | 0 | 1 | 40-96 | — |
| 10 | shanhe（山河） | 61 | ❌ | {0} Piano | 0 | 4 | 52-124 | — |
| 11 | silkroad（丝路） | 61 | ❌ | {0} Piano | 0 | 5 | 64-124 | — |
| 12 | weiding（未定域） | 61 | ❌ | {0} Piano | 0 | 1 | 24-112 | — |
| 13 | weiding_v2 | 61 | ✅ tools.midi_orchestra | {40,71,8,56} | 3.8M | **16** | 33-117 | **16.6%** (celesta) |
| 14 | yan（衍） | 61 | ❌ | {0} Piano | 0 | 1 | 40-124 | — |
| 15 | yue（岳） | 61 | ❌ | {0} Piano | 0 | 1 | 96-124 | — |
| 16 | zhongming（编钟） | 61 | ❌ | {0} Piano | 0 | 2 | 52-124 | — |

> **注**：老导出器下恐怖音色没有被激活（所有 program=0），但那是"正确音色映射"缺失导致的副作用，不是有意的音色选择。一旦切换到正确导出器，celesta/choir aahs 等 program 会全部"复活"。

### examples/rendered_scores（额外）

| # | 套件 | 备注 |
|---|------|------|
| 17 | zhan-v7 | 有 notes，key signature=2#（D 调），已用 orchestration 模块，但未做逐 program 检查 |

---

## 四、改造路线

### P0：把 dist MIDI 导出器从 scoreir.cli midi 换成 tools.midi_orchestra（最高优先级）

**为什么**：15/16 首作品在 dist 里全部塌缩成一架钢琴。这个问题不修，所有其他改动都白做。

**改哪里**：
- `tools/bloom_midi_audit.py` L482 默认值：
  ```python
  # 改前
  ap.add_argument("--exporter", default="scoreir.cli midi", ...)
  # 改后
  ap.add_argument("--exporter", default="tools.midi_orchestra", ...)
  ```
- 重新跑一次 `python tools/bloom_midi_audit.py --dist dist/bloom-native --merge-dist --exporter tools.midi_orchestra --stems`

**影响**：所有 16 首 dist MIDI 重新导出，每个声部拿到正确 GM program、正确 port/channel 分配、完整 CC 事件（CC7/CC10/CC11/CC1）、正确打击乐 Channel 10 映射。

**如何验证**：
- 重新跑本次审计脚本，确认每首 MIDI 的 `distinct_programs >= 20`（完整 60 声部）
- 用 DAW 打开 cheng.mid，确认 pic1 轨是 piccolo (GM 72)、sd 轨在 Channel 10、有 CC11 表情曲线

**风险 / 回滚**：tools/midi_orchestra 是零依赖，不改谱面内容，只改导出方式。如果某个作品的 score.txt 里有 export_musicxml 不支持的 tieStart/tieEnd/late/at 标注（midi_orchestra 会报 NotImplementedError），先用 `tools/score_split_bars.py` 处理——bloom_midi_audit 的流水里本来就有这一段。回滚只需要把旧 exporter 名字写回 bloom_midi_audit.py 的默认值。

---

### P0：work_plan.FORCES 把恐怖音色和合唱从"永久编制"降到"按需加入"

**为什么**：tools.midi_orchestra 正确导出后，celesta/reed-organ/toy-piano/tubular-bells/4 部 Choir Aahs 会在每首作品里同时响——Choir Aahs (GM 52) 是最接近"僵尸呻吟"的 GM 音色。

**改哪里**：
- `scoreir/work_plan.py` FORCES 保留这些声部，但给它们一个默认 `tacet_ranges`（全曲休止），只有 `orch_map.PORT_PLAN` 需要它们时才被 orchestration.active_ids() 激活
- 或者在 `orch_map.GM_PROGRAM` 里给 Choir Aahs (program 52) 一个**替代音色**——比如 GM 53 (Voice Oohs) 或 GM 54 (Synth Voice)，听感比 Aahs 柔和，且保留"人声合唱"的织体功能
- **celesta (8)**、**reed-organ (20)**、**toy-piano (10)**、**tubular-bells (14)** 可以保持 program 不变，但在 `orchestration.py` 的 `_TIERS` 和 `_RAMP` 里**不让它们进默认声部组**——只有明确写了 "celesta solo"、"reed-organ pad" 意图的作品才激活

**具体替换方案**：

| 原 program | 乐器 | 建议替换 | 原因 |
|-----------|------|---------|------|
| 52 | soprano/alto/tenor/bass-voice | **53 (Voice Oohs)** 或 **54 (Synth Voice)** | Aahs 像呻吟；Oohs 更柔和；Synth Voice 中性 |
| 20 | reed-organ | **17 (Drawbar Organ)** 或 **18 (Percussive Organ)** | Drawbar Organ 更像教堂管风琴，不是簧风琴 |
| 8 | celesta | **9 (Glockenspiel)** | Glockenspiel 金属感更亮，不像玩具钢琴 |
| 10 | toy-piano | **保留** 或 **0 (Piano)** | 按需求选择 |
| 14 | tubular-bells | **保留** | 管钟本身没问题，只是不该常开 |

**如何验证**：修改后重新导出 weiding_v2，track 16-20 里 Choir Aahs 的 program 变成 53。

**影响曲目**：所有 16 首作品（一旦切到 tools.midi_orchestra）。

---

### P1：老导出器 scoreir.midi.py 补全 GM_PROGRAMS 表

**为什么**：bloom_midi_audit 虽然准备切到 tools.midi_orchestra，但 scoreir.midi.py 可能仍被其他脚本或用户直接调用——它的 GM_PROGRAMS 表必须覆盖完整 60 声部。

**改哪里**：`scoreir/midi.py` L47-62 的 GM_PROGRAMS 表补充：

```python
GM_PROGRAMS.update({
    # piccolo variants
    "pic1": 72, "pic2": 72,
    # flute variants
    "fl1": 73, "fl2": 73, "fl3": 73, "fl4": 73,
    # oboe variants
    "ob1": 68, "ob2": 68, "ob3": 68, "ob4": 68, "eh": 69,
    # clarinet variants
    "cl1": 71, "cl2": 71, "cl3": 71, "cl4": 71,
    "ebcl": 71, "bcl": 71,
    # bassoon variants
    "fg1": 70, "fg2": 70, "fg3": 70, "fg4": 70, "cfg": 70,
    # horn/trumpet/trombone/tuba variants
    "hn1": 60, "hn2": 60, "hn3": 60, "hn4": 60,
    "tp1": 56, "tp2": 56, "tp3": 56, "tp4": 56,
    "tbn1": 57, "tbn2": 57, "tbn3": 57, "tba": 58,
    # pitched percussion
    "timp": 47, "glock": 9, "xylo": 13, "tb": 14,
    "vib": 11, "mar": 12, "hp": 46, "cel": 8,
    # electric group
    "ep": 4, "eg": 27, "eb": 33, "ro": 20, "tqp": 10,
    # voices
    "sop": 52, "alt": 52, "ten": 52, "bs": 52,
    # unpitched (will go to Channel 10 via separate path, but need fallback)
    "sd": 0, "bd": 0, "cym": 0, "tri": 0, "tam": 0,
})
```

同时需要：
1. 给老导出器加上 **Channel 10 GM drum mapping**（无音高声部不走常规通道）
2. 给老导出器加上 **CC 事件**（CC7/CC10 至少要）
3. 给老导出器加上 **port meta 0xFF 0x21**（多端口分配）
4. 给老导出器加上 **instrument meta 0xFF 0x04**（轨道对应哪个乐器）
5. 给老导出器加上 **key signature 的中文调式映射**（"D gong" → D 宫五声 → key sig 应该是 D major）

---

### P1：scoreir.midi.py 的 velocity 基准调高 15-20

**为什么**：老导出器 mf=80、f=96、ff=112、fff=124，比业界标准 mf=90、f=110、ff=125 低 10-15。在 GM 标准 synth 上听就是"闷"。

**改哪里**：`scoreir/midi.py` L41-44 DYN_VELOCITY：

```python
# 改前
DYN_VELOCITY = {"ppp": 24, "pp": 40, "p": 52, "mp": 64, "mf": 80,
                "f": 96, "ff": 112, "fff": 124, "sfz": 112}
# 改后（向 orch_map.DYN_BASE 靠拢，整体抬 5-10 点）
DYN_VELOCITY = {"ppp": 26, "pp": 44, "p": 58, "mp": 70, "mf": 86,
                "f": 104, "ff": 118, "fff": 127, "sfz": 118}
```

新导出器 `orch_map.DYN_BASE` 也建议整体 +5 点：

```python
# 改前 orch_map.DYN_BASE
DYN_BASE = {"ppp": 26, "pp": 38, "p": 50, "mp": 62, "mf": 76,
            "f": 90, "ff": 104, "fff": 116, "sfz": 108}
# 改后
DYN_BASE = {"ppp": 30, "pp": 44, "p": 58, "mp": 70, "mf": 85,
            "f": 102, "ff": 118, "fff": 127, "sfz": 120}
```

---

### P2：work_plan.build_plan 给每个 block 生成默认 tempo_map（如果 composer 没写）

**为什么**：10/16 首作品 tempo_changes=1（静态 BPM）。交响乐的张弛变化需要速度变化点。

**改哪里**：`scoreir/work_plan.py` build_plan() 末尾，如果谱面没有 `# tempo_map:` 头，自动按乐章生成：
- 快板乐章：起点 BPM 不变，每 100 小节 ±5 点，中段 cresc 到 +15 再 dim 回
- 慢板乐章：起点 BPM 不变，每 8 小节 ±2 点微颤，末段 dim 到 -5

这个逻辑可以放在 `tools/midi_orchestra._tempo_points()` 的 fallback 路径里，也可以直接写进 work_plan。

---

### P2：orchestration._TIERS 默认声部组里**移掉恐怖音色**

**改哪里**：`scoreir/orchestration.py` L31-33 的 MALLET 定义里：

```python
# 改前
MALLET = ("glock", "xylo", "tb", "vib", "mar")   # 含 tubular-bells
KEYS = ("hp", "cel")                               # 含 celesta

# 改后：把恐怖音色移到 COLOR_HORROR，默认 _TIERS 里不包含这个组
COLOR_HORROR = ("tb", "cel")                       # 显式需要时才加入
MALLET = ("glock", "xylo", "vib", "mar")
KEYS = ("hp",)
```

同时在 `_TIERS` 里给需要"恐怖/葬礼"氛围的作品单独加 `COLOR_HORROR`，比如 `_TIERS["Fugue"]` 可以加，但 `_TIERS["Intro"]` 不加。

---

### P2：gen_orch 默认 density 根据 Movement.texture 自动推断

**改哪里**：`scoreir/gen_orch.py` L156 `grid_for()` 默认值 `"normal"` 改成从传入的 block 里取，或者 work_plan.Movement.texture 作为每个乐章的默认值。现在 work_plan 里 Movement 已经有 texture 字段了，build_plan L482 里也写进了 Block.texture，但 gen_orch.main() 的默认值还在手动选。

---

## 五、执行顺序

```
阶段 1（今天可做）：
  ├── bloom_midi_audit.py 默认 exporter → tools.midi_orchestra   [P0]
  ├── orchestration._TIERS 移掉恐怖音色默认激活                    [P0+P2]
  └── 重跑 dist 16 首，生成新 MIDI + 新 manifest                    ↓

阶段 2（阶段 1 验证通过后）：
  ├── orch_map.GM_PROGRAM 替换 Choir Aahs → Voice Oohs             [P0]
  ├── orch_map.DYN_BASE / scoreir.midi.DYN_VELOCITY 整体调高        [P1]
  └── work_plan.FORCES 给恐怖音色声部加默认 tacet_ranges           [P0]

阶段 3（收尾）：
  ├── scoreir.midi.py GM_PROGRAMS 补全 + CC 事件 + port/inst meta   [P1]
  ├── work_plan.build_plan 默认 tempo_map 生成逻辑                 [P2]
  └── 重新跑本次审计脚本，出"改造前后对比报告"                      [验收]
```

---

## 六、回滚策略

| 改动 | 回滚点 | 回滚方式 |
|------|--------|---------|
| bloom_midi_audit 默认 exporter | 单行 default 字符串 | git checkout 该行 |
| orch_map.GM_PROGRAM 替换 | 单个 dict 条目 | git checkout 该行 |
| DYN_BASE / DYN_VELOCITY 调高 | 两个 dict 条目 | git checkout 该行 |
| FORCES 加默认 tacet_ranges | work_plan.py FORCES tuple | git checkout 该文件 |
| orchestration._TIERS 改 MALLET/KEYS | 两行 tuple | git checkout 该文件 |

所有改动都**不触碰谱面文本、不触碰 compositions/*.py、不触碰 corpus/、不触碰 rules/**——只改导出器映射和音色分配层。

---

## 七、未验证项（标注 NOT_VERIFIED）

| 项目 | 状态 | 说明 |
|------|------|------|
| 真实 DAW 听感验证 | NOT_VERIFIED | 远程 sandbox 无法播放音频，需用户本地用 MuseScore/Sibelius/Audacity 打开验证 |
| 恐怖音色 program 替换后的听感 | NOT_VERIFIED | Voice Oohs (53) vs Choir Aahs (52) 的差异需要人耳判断 |
|老导出器补 GM_PROGRAMS 后的完整播放 | NOT_VERIFIED | 可能还有其他边界 case（如 unpitched percussion 的 Channel 10 正确写入） |
| weiding_v2 的 16.6% celesta 占比是否在正确导出后仍保持 | NOT_VERIFIED | tools.midi_orchestra 正确导出后，celesta 只在 weiding_v2.py L103 HIGH 层激活，比例由 LAYER_OF 逻辑决定 |
| cheng.mid 的 42 个空轨在正确导出后是否全部激活 | NOT_VERIFIED | cheng.py 的 active_ids 由 orchestration._TIERS 决定，老导出器没有"空轨休止"的显式处理 |

---

## 八、一句话结论

**dist 里 15/16 首 MIDI 全部是老导出器 scoreir.midi.py 用 program 0 (Acoustic Grand Piano) 塌缩出来的"全声部一架钢琴"——这是阴间感的直接根因。** 修法是把 bloom_midi_audit.py 的默认 exporter 换成 tools.midi_orchestra，然后把永久编制里的 Choir Aahs/Reed Organ/Celesta 等恐怖音色从"永久激活"降到"按需加入"，同时替换 Choir Aahs 成 Voice Oohs。整个修复不改一首作品的音乐内容，只改导出方式和音色映射。

# 音乐数据共享边界：商业声库、可训练歌声合成、器乐数据集与我们的资产

> 检索日期：2026-12-20。本文是技术与许可分析，不是法律意见；涉及具体签约、商用发行或跨境训练时，应由权利人或律师逐条确认。
>
> 本文回答一个问题：**我们音乐线的数据，能不能和「AI 合成音 / 初音未来」那一类系统共享训练数据。**
>
> 结论必须先说清：**“能共享”与“能拿去训练歌声合成”是两件事。** 我们的主体资产是器乐钢琴与符号谱面，不是歌唱录音；它能服务伴奏、编曲、演奏渲染、符号生成与评测，但不能单独训练一个歌声声库。真正需要逐条判定的是许可，而不是文件格式。

---

## 0. 结论先行

| 资产 | 能否共享 | 推荐许可 | 关键边界 |
|---|---|---|---|
| ScoreIR 语料（谱面文本、IR JSON、MIDI） | **可以，范围最大** | CC0 1.0（原创练习/自有记谱）；PD 曲目保留 PD 说明 | 只覆盖我们自己的记谱/编排贡献；底层作品是否 PD 要逐份证明 |
| 原创曲目（谱面、MIDI） | **可以，但需补数据许可** | CC BY 4.0（推荐）或 CC0（若放弃署名） | 目前仓库只有代码 MIT，没有给曲目本身一个明确的数据许可 |
| 演奏层参数（express、tempo map） | **可以** | CC0 或 CC BY 4.0 | 参数是我们写的，但其中若引用第三方录音特征，需说明来源 |
| 渲染 FLAC（Salamander） | **可以，但要署名** | 音频成品 CC BY 4.0；底层采样保留 CC BY 3.0 署名 | 不能把 Salamander 采样当自有资产再分发；不能把渲染音频标成 MIT |
| Salamander 原始采样 | **不可以当自有资产再分发** | 原样 CC BY 3.0，附署名与变更说明 | 仓库当前没有把采样入库；只存了渲染成品，这是对的 |
| 任何“歌声合成训练数据” | **不能** | — | 没有歌唱录音、没有音素对齐、没有歌手授权；歌词文本不等于歌声语料 |

**一句话边界：** 能共享的是“我们拥有权利的符号谱面/IR/MIDI、演奏参数、原创曲目的谱面与 MIDI，以及按 CC BY 3.0 署名的 Salamander 渲染音频”；不能共享的是“把它包装成可训练歌声声库的数据、把第三方采样或 NC/SA 数据当自有资产再分发、以及在没有逐条授权时商用我们的音频”。代码继续 MIT；数据必须单独许可；外部数据默认只作参照与评测，不进创作语料。

---

## 1. 概念分层：三种“AI 音乐”不是一件事

把 Vocaloid、DiffSinger、MusicGen 放在同一个“AI 音乐”筐里，会直接导致许可判断错误。它们处在三个不同的层面：**产品/声库**、**可训练模型/工具链**、**器乐生成/转录数据集**。

### 1.1 商业声库产品：Vocaloid / CeVIO / Synthesizer V

这三类是**商业声库 + 渲染器**的产品形态。终端用户买到的是“使用某个声库去创作并发行作品”的许可，不是“拿声库录音去训练一个新模型”的许可。声库的录音授权发生在厂商与声优/权利人之间；用户处在许可链的下游。

| 产品 | 形态 | 终端用户能否训练基础模型 | 关键许可事实 | 出处 |
|---|---|---|---|---|
| VOCALOID | 商业歌声合成器 + 各公司声库 | **不能**；EULA 明确禁止把产品/合成音用于生成式 AI 训练数据，也禁止以 AI/机器学习方式逆向解析 | 初音未来 V6 EULA 第 4 条禁止事项含“将本产品全部或部分、以及合成音声，用作生成 AI 等技术开发的学习数据” | [VOCALOID 官方条款](https://www.vocaloid.com/en/terms/)；[初音未来 V6 EULA（日文/英文）](https://sonicwire.com/download/pdf/eula_vsv6pre.pdf) |
| CeVIO AI | 商业歌声/语音合成 + 声库 | **不能**；用户获得的是生成音频的使用许可，商用通常需购买商用许可 | AHS 的 CeVIO AI 商用许可页面明确：自建合成音声可商用/非商用，但某些形态需事前申报并可能另签许可 | [AHS CeVIO AI 商用许可](https://www.ah-soft.com/store/cevioai_license.html)；[CeVIO 官网](https://cevio.jp/) |
| Synthesizer V | 商业 AI 歌声合成 + 声库 | **不能**；官方条款直接禁止“用本声库生成的音频训练机器学习系统” | 可商用发行作品；不可做 sample pack；不可用生成音频训练 ML；合作方声库另有条款 | [Dreamtonics Terms](https://dreamtonics.com/terms/)；[声库 EULA](https://dreamtonics.com/wp-content/uploads/2025/02/SynthesizerV_VDB_EULA_ALL.txt) |

**初音未来的特殊性：Piapro 角色许可与训练数据是两回事。** Crypton 的 Piapro 页面说得很清楚：CC BY-NC 3.0 只适用于**角色原始插画**；与 Crypton 角色相关的音乐、视频、插画、3DCG **不在**该 CC 许可范围内，除非另有说明；使用初音未来等角色的声音，要看各软件 EULA 和角色使用指南。也就是说：

- “初音未来”角色图可以在 CC BY-NC 3.0 下非商业使用；
- 不等于“初音未来的声音/歌曲”可以拿去训练；
- 更不等于“用初音未来声库生成的音频”可以拿来训练另一个歌声模型——Synthesizer V 与 VOCALOID 的条款都明确禁止这类训练。

出处：[Piapro For Creators（英文）](https://piapro.net/intl/en_for_creators.html)。

### 1.2 可训练歌声合成：DiffSinger / NNSVS / OpenUtau / ACE Studio

这一类才是“能训练”的层面，但每个系统的定位不同：有的是研究代码，有的是编辑器中转站，有的是商业云服务。

| 系统 | 定位 | 训练需要什么语料 | 代码/权重许可 | 备注 |
|---|---|---|---|---|
| **DiffSinger** | 开源歌声合成研究代码 | 音素级对齐的歌词、音符音高、音符时值、F0、波形；论文用 PopCS（中文流行歌，约 5.89 小时，女声，录音室）；示例用 Opencpop | 代码 **MIT**；社区声码器/预训练声库常见 **CC BY-NC-SA 4.0** | 代码许可不等于数据许可；PopCS/Opencpop 需按其各自条款使用 |
| **NNSVS** | 开源 SVS 工具链 | 歌唱数据库；MusicXML/UST → HTS full-context 标签；WORLD 提取 F0、谱包络、BAP；需要音素、时值、音高 | 代码 **MIT** | 典型 recipe 以 NIT Song DB 等数据库为单位；数据库许可逐库确认 |
| **OpenUtau** | 开源 UTAU 兼容编辑器 | 本身不训练；使用 UTAU 音源（wav + oto.ini）或 ENUNU/NNSVS、DiffSinger 音源 | 代码 **MIT** | 它是“用音源”的编辑器，不授予音源训练权；音源许可逐个看 |
| **ACE Studio** | 商业 AI 歌声平台 | 平台预置声库；自定义声音用用户上传的歌唱/说话录音训练 | 输出归用户；预置声库多为 royalty-free，少数需第三方许可 | 自定义声音要求用户对输入材料有合法权利；不得未经授权克隆第三方声音 |

出处：

- DiffSinger 代码许可：[LICENSE](https://raw.githubusercontent.com/MoonInTheRiver/DiffSinger/master/LICENSE)；论文：[DiffSinger (arXiv:2105.02446)](https://arxiv.org/abs/2105.02446)；数据准备：[Opencpop cascade README](https://raw.githubusercontent.com/MoonInTheRiver/DiffSinger/master/docs/README-SVS-opencpop-cascade.md)。
- DiffSinger 社区声码器许可与数据来源：[OpenVPI Vocoders](https://openvpi.github.io/vocoders/)。
- NNSVS 代码许可：[LICENSE](https://raw.githubusercontent.com/r9y9/nnsvs/master/LICENSE)；数据准备：[NNSVS recipes](https://nnsvs.github.io/recipes.html)；论文：[NNSVS (arXiv:2210.15987)](https://arxiv.org/abs/2210.15987)。
- OpenUtau 代码许可：[LICENSE.txt](https://raw.githubusercontent.com/stakira/OpenUtau/master/LICENSE.txt)；项目说明：[GitHub](https://github.com/stakira/OpenUtau)。
- ACE Studio 许可与输出归属：[License & Copyright](https://docs.acestudio.ai/appendix/license-and-copyright.md)；自定义声音：[AI 声音克隆](https://acestudio.cn/custom-voice)。

**共同点：** 这些系统要的是**“音频—音素—音高—时值—歌词”对齐的歌唱数据**。没有歌声录音，就没有声学模型要学的东西；只有谱面/歌词文本，最多能做符号层的前端、时长/音高预测或评测，不等于能训练声库。

### 1.3 器乐生成/转录：MusicGen / MAESTRO / ASAP / GiantMIDI-Piano / PDMX

这一类是“器乐音频或符号谱面”的模型与数据集，和歌声合成不是同一个数据形态。

| 对象 | 形态 | 许可 | 能训练什么 | 备注 |
|---|---|---|---|---|
| **MusicGen** | 文本/音频条件音乐生成模型 | 代码 **MIT**；权重 **CC BY-NC 4.0** | 器乐/音乐生成；不是数据集 | 权重非商用；训练数据不随仓库分发；“权重许可”不等于“训练数据许可” |
| **MAESTRO** | 约 200 小时钢琴音频 + 对齐 MIDI | **CC BY-NC-SA 4.0** | 钢琴转录、音频-MIDI 对齐、演奏生成、钢琴音乐建模 | 古典曲目为主；Google LLC 发布；v3 移除了 6 条误收的弦乐四重奏录音 |
| **ASAP** | 236 份乐谱 + 1067 个演奏（MIDI/音频/标注） | **CC BY-NC-SA 4.0** | 乐谱-演奏对齐、转录、节拍/调性/拍号估计、演奏生成 | 音频不随仓库分发，需从 MAESTRO 取得；因此继承 MAESTRO 的 NC/SA |
| **GiantMIDI-Piano** | 10,855 个古典钢琴 MIDI | **CC BY 4.0** | 符号音乐生成、转录结果研究、钢琴 MIDI 建模 | 由 YouTube 现场录音转谱；数据集对 MIDI 标注 CC BY 4.0，但源录音/演奏的逐条权属未在数据集中体现 |
| **PDMX** | 25 万+ MusicXML 谱面 | 体面称 “public domain”；Zenodo 记录为 **CC BY 4.0** | 符号音乐生成/理解、乐谱处理 | 作者自己披露 **12.29%（31,221 份）** 存在网站标签与文件内部版权信息冲突；建议只用 `no_license_conflict` 子集 |

出处：

- MusicGen：[AudioCraft README](https://github.com/facebookresearch/audiocraft)（代码 MIT、权重 CC BY-NC 4.0）；论文：[Simple and Controllable Music Generation (arXiv:2306.05284)](https://arxiv.org/abs/2306.05284)。
- MAESTRO：[官方数据集页](https://magenta.tensorflow.org/datasets/maestro)（明确 CC BY-NC-SA 4.0）；论文：[arXiv:1810.12247](https://arxiv.org/abs/1810.12247)。
- ASAP：[官方仓库](https://github.com/fosfrancesco/asap-dataset)（README License 段明确 CC BY-NC-SA 4.0）；论文：[ASAP (ISMIR 2020)](https://cnam.hal.science/hal-02929324/document)。
- GiantMIDI-Piano：[官方仓库](https://github.com/bytedance/GiantMIDI-Piano)（README License: CC BY 4.0）；论文：[arXiv:2010.07061](https://arxiv.org/abs/2010.07061)。
- PDMX：[官方仓库](https://github.com/pnlong/PDMX)；[Zenodo 记录](https://zenodo.org/records/15571083)（license 字段 `cc-by-4.0`）；论文：[arXiv:2409.10831](https://arxiv.org/abs/2409.10831)。

### 1.4 四条权利轴：不要只看“数据集 license 标签”

判断能不能共享，至少要看四条轴：

1. **底层作品版权**：作曲者/作词者是否还在保护期；PD 只在具体法域成立。
2. **录音/表演者权（邻接权）**：音频的演奏者、录音制作者可能另有权利；MIDI 不含录音，但转谱来自录音时仍可能涉及。
3. **合同/EULA**：声库、采样库、商业平台的使用条款可能比版权更严；Synthesizer V 的“禁止训练”就是合同限制。
4. **人格权/声音权/角色许可**：声音克隆、角色形象、署名与代言边界；Piapro 角色许可只覆盖插画，不覆盖声音训练。

**“数据集标称 CC0/PD”不是授权本身。** PDMX 的 12.29% 冲突、以及本仓库 [`corpus/sources.json`](../corpus/sources.json) 记录的 PDMX/Klangwelt 实测污染，都是反例：上传者随手标的标签，不能替代逐份 rights 核查。

---

## 2. 我们的资产盘点（以仓库实际内容为准）

### 2.1 先纠正一个前提：仓库许可是 MIT，不是 Apache-2.0

仓库根 [`LICENSE`](../LICENSE) 的原文是 **MIT License**，Copyright (c) 2026 yimeng2026。不是 Apache-2.0。

这件事必须先纠正，因为：

- MIT 与 Apache-2.0 的兼容性、专利条款、NOTICE 义务不同；
- 更关键的是，MIT 的授权对象写的是 **“Software”**，不是数据、音频、乐谱或表演；
- 仓库目前**没有**单独的 `LICENSE-DATA`、`NOTICE`、`THIRD_PARTY_LICENSES`，也没有逐文件的 SPDX 标注。

因此，不能从“代码是 MIT”推导出“曲目、音频、MIDI 可以商用再分发”。这是当前最大的许可缺口。

### 2.2 资产清单

| 资产 | 位置/规模 | 形态 | 权利基础 | 当前许可状态 |
|---|---|---|---|---|
| ScoreIR 谱面文本 | `corpus/scores/**/*.txt`，80 份 | 文本谱面（CMN、简谱、工尺、减字谱、古琴、图形谱等） | 原创练习 + PD/传统民歌 | [`corpus/sources.json`](../corpus/sources.json) 登记 77 条：52 条 CC0、25 条 PD 变体、0 条 CC BY；3 份新曲未登记（见下） |
| ScoreIR IR JSON | `corpus/ir/*.json`，77 份 | 结构化 IR（surface + analysis + anchor + sources/sha256） | 由上述谱面编译 | 跟随源谱面；IR 文件本身未见独立许可头 |
| 训练语料 JSONL | `corpus/train/*.jsonl`，6 个文件 | compile/decompile/continue/rule_induction/anchor_match/translate | 由上述谱面生成 | 跟随源谱面；`translate.jsonl` 为空 |
| 原创曲目脚本 | `compositions/*.py`，56 个 | Python 作曲脚本（确定性生成） | 作者原创 | 代码在 MIT 下；生成的曲目本身没有单独数据许可 |
| 曲目 MIDI | 全仓 63 个 `.mid`；`dist/bloom-native/` 有清单与 SHA-256 | 符号 MIDI | 原创曲目/编曲 | 未见逐文件许可；`dist/bloom-native/manifest.json` 有 sha256、时长、音符数 |
| 渲染音频 | `examples/rendered_scores/**`，15 个 FLAC（合计约 55.5 分钟）+ MP3 派生 | 48 kHz FLAC / MP3 | 原创曲目 + Salamander 采样渲染 | 音频文件本身未见 license 字段；`report.md` 有 Salamander 署名，`report.json` 多数没有 |
| 演奏层参数 | `corpus/performance/*-tempo.json`（22 份）、`express-*.json`（2 份） | 控制点/曲线/力度/踏板参数 | 作者原创 | 未见独立许可头 |
| Salamander 采样 | 不在仓库；`tools/render_piano.py` 默认 `/tmp/salamander/wav` | 第三方钢琴采样 | Alexander Holm，CC BY 3.0 | 正确：没有把采样入库；但渲染成品必须保留署名与许可链接 |

### 2.3 三个具体缺口（可复核）

1. **3 份谱面未登记来源/许可。** `corpus/sources.json` 有 77 条，`corpus/scores` 实际有 80 份 `.txt`；未登记的是：
   - `piano/moon-shadow.txt`
   - `piano/rain-under-eaves.txt`
   - `piano/wind-through-pine.txt`

   这不是“默认没问题”，而是“无法证明”。在共享数据集前必须补登记，否则应排除。

2. **音频/曲目没有数据许可。** 仓库 `LICENSE` 只写 Software；`examples/rendered_scores/**/report.md` 有 Salamander 署名，但没有说“这份音频以什么许可发布”。外部使用者无法从仓库判断能否商用、能否再分发、能否训练。

3. **“原创”缺少逐件生成记录。** 曲目由 `compositions/*.py` 确定性生成，脚本可复现；但“是否使用过模型提案、用了哪个模型/prompt/seed、谁做了最终选择”没有逐件记录。dataset card 需要这一栏，否则“AI 辅助”与“纯人工”无法区分。

---

## 3. 逐项判定：能不能共享、以什么许可共享

### 3.1 ScoreIR 语料（谱面文本、IR JSON、MIDI）

**判定：可以共享，且是法律风险最低的一块；建议 CC0 1.0，保留 PD 说明。**

理由：

- `corpus/sources.json` 的 77 条中，52 条标 CC0、25 条标 PD 变体；没有 CC BY-NC/SA 条目。也就是说，现有主体是“我们原创的练习/示例”与“公有领域旋律”。
- CC0 是公共领域奉献，不要求署名；PD 曲目本身也已进入公有领域。把这两类放进一个 CC0 数据集，许可上最干净。
- IR JSON 是谱面的结构化编译产物，包含 `sources[].sha256` 与 `inlineText`；它不引入新的第三方权利，但会放大“源谱面是否 PD”的问题。**IR 的许可必须跟随源谱面，不能单独声明一个更宽松的许可。**

不能共享/不能声称的部分：

- 不能把“PD 旋律”说成“我们拥有作曲版权”；我们拥有的是记谱、编排、IR 结构、校验与渲染的贡献。
- 不能把 `corpus/sources.json` 的“PD”标签当成跨法域的绝对结论。美国、欧盟、中国的保护期规则不同；传统民歌还可能有整理者/编曲者权利。共享时应保留“PD 依据”字段（作曲者逝世年份、来源版本、法域）。
- 3 份未登记谱面必须先补来源/许可，否则从共享包中排除。

**推荐许可：**

- 原创练习/示例/IR 结构：**CC0 1.0**。
- PD 曲目：**PD Mark**（不是 CC 许可；PD 作品不应再套 CC 许可）。
- 若希望保留署名：**CC BY 4.0**，但会失去“零门槛”的优势。

### 3.2 原创曲目（谱面、MIDI、渲染 FLAC）

**判定：可以共享，但必须先给“曲目本身”一个数据许可；推荐 CC BY 4.0。**

需要区分三层：

| 层 | 例子 | 权利/许可 |
|---|---|---|
| 作曲/编曲 | `compositions/anyong.py` 生成的音符与结构 | 作者拥有；可 CC BY 4.0 或 CC0 |
| 符号输出 | `corpus/scores/piano/anyong.txt`、`corpus/ir/piano__anyong.json`、`anyong.mid` | 跟随作曲许可；CC BY 4.0 最简单 |
| 音频成品 | `examples/rendered_scores/anyong/anyong.flac` | 作曲许可 + Salamander CC BY 3.0 署名；建议音频成品 CC BY 4.0，附完整署名 |

**为什么推荐 CC BY 4.0 而不是 MIT：**

- CC BY 4.0 是为内容设计的，明确覆盖复制、发行、改编、商业使用，只要署名、给许可链接、说明变更。
- MIT 是软件许可证，不处理表演者权、录音制作者权、数据库权利；把音频标 MIT 会让下游误以为“只要保留版权声明就能随便用”，但实际还欠 Salamander 署名，也可能欠表演/录音权利。
- 如果目标是“最大化共享”，可以用 CC0；但 CC0 放弃署名，和“作者身份可追溯”的目标冲突。CC BY 4.0 是更平衡的默认。

**不能共享/不能声称的部分：**

- 不能把 Salamander 渲染的 FLAC 说成“完全自有录音”。它是“我们的作曲/演奏参数 + 第三方采样的渲染结果”，必须保留 Alexander Holm 的署名与 CC BY 3.0 链接。
- 不能把“AI 生成”当作“无版权”或“当然可商用”。AI 辅助不自动产生版权，也不自动清除第三方权利；需要逐件记录生成方式。
- 不能把包含第三方编曲/采样/IR 的曲目整体 relicense 为 CC BY 4.0，除非该第三方素材本身允许。

### 3.3 演奏层参数（express 配置、tempo map）

**判定：可以共享；建议 CC0 或 CC BY 4.0。**

- `corpus/performance/express-default.json`、`express-changming.json`、`*-tempo.json` 是作者写的控制点、力度曲线、踏板、微时差参数；这些是数据/配置，不是第三方录音。
- 它们是“演奏渲染”的高价值标注：tempo map、rubato、旋律先行、左手滞后、和弦滚奏、踏板深度。对器乐演奏生成、钢琴渲染、表达性表演研究有用。
- 但如果参数是从某次第三方录音“反推”的，需说明来源；目前仓库文档称其源自作者自己的《长明》重做版，未见第三方录音反推的证据。

**推荐许可：** CC0（如果只是想让别人用）或 CC BY 4.0（如果希望被引用）。不要用 MIT；MIT 对数据字段的覆盖不清晰。

### 3.4 Salamander 采样与渲染音频

**判定：采样不能当自有资产再分发；渲染音频可以共享，但必须保留 CC BY 3.0 署名。**

Salamander Grand Piano 的官方页面/镜像与仓库文档都标 **CC BY 3.0**，作者 Alexander Holm。CC BY 3.0 允许：

- 复制、再分发、改编，甚至商用；
- 但必须给适当署名、提供许可链接、说明是否修改；
- 不能暗示作者背书；
- 不能施加额外法律/技术限制。

因此：

| 对象 | 能否共享 | 许可/操作 |
|---|---|---|
| Salamander 原始 WAV/MP3 采样 | 可以，但**不是我们的资产** | 原样 CC BY 3.0；保留作者、来源、许可链接；不要改标 MIT/CC BY 4.0 |
| 我们渲染的 FLAC | 可以 | 音频成品建议 CC BY 4.0；同时保留 Salamander CC BY 3.0 署名与“已渲染/重采样/母带”变更说明 |
| 把采样打包进“我们的数据集” | **不建议** | 体积大、许可链复杂；让使用者自行下载采样，数据集只放渲染成品与渲染脚本 |
| 把渲染音频说成“无第三方权利” | **不可以** | 底层采样仍有 CC BY 3.0 署名义务；作曲另有版权 |

**推荐署名文本（可直接用）：**

```text
Salamander Grand Piano by Alexander Holm, licensed under CC BY 3.0.
Source: https://archive.org/details/SalamanderGrandPianoV3
License: https://creativecommons.org/licenses/by/3.0/
Changes: rendered from MIDI with tools/render_piano.py, resampled between
anchor notes, pedal-modeled, mixed, equalized, and mastered. See report.md.
```

> 说明：本次抓取 `archive.org` 页面时连接被关闭，未能在线复核页面原文；但仓库 [`docs/TAIHEN-AUDIO.md`](TAIHEN-AUDIO.md) 与 [`docs/LIUGUANG.md`](LIUGUANG.md) 均明确标注 CC BY 3.0，且 CC BY 3.0 契约允许商用/改编/再分发。正式发布前应再次打开 archive.org 页面截图存档。

---

## 4. 关键问题

### A. 我们的数据是器乐钢琴，没有歌唱录音，对歌声合成训练能提供什么、不能提供什么

**先修正一个细节：** 仓库主体是器乐钢琴；另有带 SATB 歌词的合唱谱面（例如 `compositions/zhan_v6.py` 的终曲、`tools/compose.py` 的 `lyric_ledger`），但**没有真实人声录音**。有歌词文本/谱面，不等于有歌声语料。

#### 能提供

| 能力 | 具体数据 | 对歌声合成的作用 |
|---|---|---|
| 符号旋律 | 音高、时值、节拍、调性、曲式 | 可作为旋律先验、编曲/伴奏生成、歌词配曲的输入 |
| 音符级时间结构 | onset、duration、tempo map、rubato、乐句边界 | 可迁移到“歌声的时值/换气/乐句”前端研究，但不是音频级对齐 |
| 力度与踏板 | velocity、CC64、和弦滚奏、声部平衡 | 可用于伴奏渲染、钢琴表现力建模；对歌声表现层只有类比价值 |
| 钢琴音频 | 15 个 FLAC，约 55.5 分钟 | 可训练钢琴转录、钢琴合成、伴奏/混音、音色/录音链研究；不是人声 |
| 评测基准 | IR/ScoreIR、对齐、渲染报告、缺陷审计 | 可做 score-following、符号-音频对齐、生成结果可判性评测 |

#### 不能提供

| 缺口 | 为什么不能 |
|---|---|
| 歌手音色/身份 | 没有歌唱录音；无法学习 singer identity、timbre、共振峰 |
| 音素级歌词对齐 | 没有“音频—音素—音符”对齐；歌词文本不能替代强制对齐结果 |
| 歌唱 F0 轮廓 | 钢琴有基频，但不是人声的颤音、滑音、呼吸、换声、咬字 |
| 发音/语言覆盖 | 没有汉语/日语/英语等的歌唱发音数据；歌词文本不是发音语料 |
| 演唱技法/情感 | 没有真实歌手的 breathiness、vibrato、动态、语气 |
| 歌手同意/人格权 | 没有歌手授权链；不能凭空生成“某人声音”的训练集 |
| 声库级数据规模 | 15 个钢琴 FLAC、几十首曲目，不足以训练一个可用的歌声声库；DiffSinger/NNSVS 通常需要数小时到数十小时的**歌唱**数据 |

#### 结论

- 对 **Vocaloid/CeVIO/Synthesizer V**：我们的数据**不能**用于训练它们的声库；它们也不需要我们这种器乐数据。能谈的是“用我们的曲子做伴奏/编曲/评测”，不是“共享声库训练数据”。
- 对 **DiffSinger/NNSVS**：我们的符号谱面可以做**前端/时长/音高/评测**的辅助数据，但不能做**声学模型**训练；如果没有歌唱录音，训练不出歌声。
- 对 **ACE Studio**：如果要用我们的曲目做“自定义声音”的伴奏/编曲，可以；但自定义声音的训练数据必须是用户自己有权使用的**人声录音**，不是我们的钢琴。
- 对 **MusicGen/MAESTRO/ASAP 类器乐模型**：我们的数据是对口的，尤其是 ScoreIR 符号谱面、演奏参数、钢琴渲染音频。

### B. 已经公开的钢琴数据集各自许可是什么（能否商用、能否再分发、能否用于训练）

> 说明：下表把“许可”与“实际可做什么”分开。**NC = 非商业；SA = 相同方式共享；BY = 署名。** “训练”一栏是版权/许可层面的判断，不涉及模型/数据的具体技术适配。

| 数据集 | 内容/规模 | 许可 | 商用 | 再分发 | 用于训练 | 出处与关键备注 |
|---|---|---|---|---|---|---|
| **MAESTRO** | 约 200 小时钢琴音频 + 对齐 MIDI；1276 个演奏 | **CC BY-NC-SA 4.0** | **不可以**（NC） | 可以，需署名 + 相同方式共享 | 仅非商业训练；商用训练需单独授权 | [官方页](https://magenta.tensorflow.org/datasets/maestro)；[论文](https://arxiv.org/abs/1810.12247)。v3 移除 6 条误收的弦乐四重奏录音 |
| **ASAP** | 236 份乐谱 + 1067 个演奏（MIDI/音频/标注） | **CC BY-NC-SA 4.0** | **不可以**（NC） | 可以，需署名 + SA | 仅非商业训练；商用需单独授权 | [官方仓库](https://github.com/fosfrancesco/asap-dataset)（README License 段）。音频不随仓库分发，需从 MAESTRO 取得，因此继承 MAESTRO 的 NC/SA |
| **GiantMIDI-Piano** | 10,855 个古典钢琴 MIDI；1,787 位作曲家（精选子集 7,236） | **CC BY 4.0** | **可以** | 可以，需署名 | **可以**（许可层面） | [官方仓库](https://github.com/bytedance/GiantMIDI-Piano)；[论文](https://arxiv.org/abs/2010.07061)。MIDI 由 YouTube 现场录音转谱；源录音/演奏的逐条权属未在数据集中体现，商用前应额外核查 |
| **PDMX** | 250K+ MusicXML 谱面 | 体面称 “public domain”；[Zenodo 记录](https://zenodo.org/records/15571083) license 字段为 **CC BY 4.0** | 若按 CC BY 4.0：**可以**；但需逐份核 rights | 可以，需署名；建议只用 `no_license_conflict` | 可以（许可层面），但必须先过逐份门禁 | [官方仓库](https://github.com/pnlong/PDMX)；[论文](https://arxiv.org/abs/2409.10831)。作者披露 **31,221 份（12.29%）** 存在网站标签与文件内部版权信息冲突；`no_license_conflict` 仍有 222,856 份 |
| **MusicNet** | 330 份古典录音 + 100 万+ 音符标注 | **CC BY 4.0** | **可以** | 可以，需署名 | **可以** | [Zenodo](https://zenodo.org/records/5120004)；录音来自 CC/PD 演奏，逐条 provenance 在 metadata |
| **MAPS** | 钢琴录音 + 对齐 MIDI | **未核实**（论文称可自由下载，未见明确 SPDX 许可） | **未核实** | **未核实** | **未核实** | 不纳入推荐清单；如要用，先向发布方确认书面许可 |
| **Salamander Grand Piano** | 钢琴采样库（非数据集） | **CC BY 3.0** | **可以** | 可以，需署名 + 说明变更 | 许可层面可以，但它是采样库，不是训练集 | [archive.org](https://archive.org/details/SalamanderGrandPianoV3)；[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)；仓库内 [TAIHEN-AUDIO](TAIHEN-AUDIO.md) 也有署名 |
| **MusicGen 权重** | 音乐生成模型（不是数据集） | 代码 **MIT**；权重 **CC BY-NC 4.0** | 权重**不可商用** | 可以，需遵守权重许可 | “训练数据”不随权重分发；不能把权重许可当数据许可 | [AudioCraft](https://github.com/facebookresearch/audiocraft) |

**三个必须记住的差别：**

1. **NC 不是“不能研究”，而是“不能商业使用”。** 公司内部做商业产品训练、或用 NC 数据训练后商用，风险很高；是否构成商业使用要看主体、目的、后续产品，必要时找律师。
2. **SA 是否“传染”模型权重，没有统一判例。** 保守做法：把 NC/SA 数据排除在商业训练之外；如果必须用，假设模型/衍生数据要按 SA 处理。
3. **“数据集标 CC0/PD”不等于“每一条都干净”。** PDMX 的 12.29% 冲突、本仓库许可门禁实测的 © 污染，都说明必须逐份核 rights；[`tools/corpus/license_gate.py`](../tools/corpus/license_gate.py) 的规则可以作为起点。

### C. 我们仓库现在的许可证是什么，和这些数据集兼容不兼容；Apache-2.0 用在代码、音频、乐谱上合不合适

#### C.1 实际许可

- 仓库根 [`LICENSE`](../LICENSE)：**MIT License**，Copyright (c) 2026 yimeng2026。
- 授权对象是 **Software**；没有数据许可、没有音频许可、没有 NOTICE/THIRD_PARTY_LICENSES。
- `corpus/sources.json` 是“来源登记”，不是对外许可声明；它只能证明“我们打算按 CC0/PD 收”，不能替代数据集的 `LICENSE-DATA`。
- `examples/rendered_scores/**/report.md` 有 Salamander 署名，但音频文件本身没有 license 字段。

#### C.2 与公开数据集的兼容性

| 素材许可 | 商用 | 再分发 | 用于训练 | 与 MIT 代码同仓 | 结论 |
|---|---|---|---|---|---|
| CC0 / PD | 可以 | 可以 | 可以 | **可以** | 最干净；PD 需逐法域证明 |
| CC BY 4.0 | 可以 | 可以，需署名/链接/变更说明 | 可以 | **可以**（作为独立数据层） | 不能把 CC BY 数据“relicense 成 MIT”；保留 notices |
| CC BY 3.0 | 可以 | 可以，需署名/链接/变更说明 | 可以 | **可以**（作为独立数据层） | 同 CC BY 4.0；不要改标 4.0 而不说明 |
| CC BY-NC-SA 4.0 | **不可以** | 仅非商业，需署名 + SA | 仅非商业；商用需单独授权 | **不兼容**（NC 与 MIT 的商业自由冲突） | 不能放进“MIT 商业包”；只能做独立 NC 子集 |
| MIT | 代码可以 | 可以，保留声明 | 未规定（不是数据许可） | 可以 | 不要用它覆盖音频/乐谱 |
| Apache-2.0 | 代码可以 | 可以，保留 NOTICE | 未规定（不是数据许可） | 可以（代码层） | 不适合作为音频/乐谱许可 |

**“兼容”要分清两种：**

- **聚合（aggregation）**：MIT 代码 + CC BY 数据放在同一个仓库，各自保留许可，下游分别遵守。这是可以的。
- **再许可（relicensing）**：把 CC BY-NC-SA 数据改成 MIT，或把 CC BY 数据说成“MIT 项目的一部分，所以随便用”。这不可以。

#### C.3 Apache-2.0 用在音频/乐谱上合不合适

**不合适作为首选。**

- Apache-2.0 是软件许可证，核心概念是 Source/Object form、专利授权、NOTICE、变更说明；它不是为音乐、录音、数据库设计的。
- 音频还涉及表演者权、录音制作者权、邻接权；Apache-2.0 文本不处理这些权利。
- Creative Commons 的官方立场是：CC 许可可以用于音乐、数据库等，但**不建议用于软件**；反过来，Apache-2.0 也不是内容许可的替代品。
- 如果代码已经用 Apache-2.0，没有问题；但**数据/音频/乐谱应另用 CC BY 4.0、CC0 或 PD Mark**，并在 `NOTICE`/`THIRD_PARTY_LICENSES` 中保留第三方素材的许可。

出处：[Creative Commons FAQ](https://creativecommons.org/faq/)（CC 可用于音乐、数据库等，不推荐用于软件）；[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)。

#### C.4 推荐的双层许可结构

```text
LICENSE                     # MIT（代码）
LICENSE-DATA                # CC BY 4.0（原创曲目/演奏参数/渲染音频）
LICENSES/
  CC0-1.0.txt               # ScoreIR 原创练习/示例
  CC-BY-4.0.txt             # 原创曲目/音频
  CC-BY-3.0.txt             # Salamander 采样（第三方）
NOTICE                      # 第三方素材、署名、变更说明
THIRD_PARTY_LICENSES.md     # 逐项来源/许可/链接
corpus/sources.json         # 逐份谱面来源与 PD/CC0 依据
manifest.jsonl              # 逐曲目元数据与 sha256
dataset_card.md             # Hugging Face 风格数据集卡
```

> 如果不想引入太多文件，至少要有 `LICENSE-DATA` + `NOTICE` + `manifest.jsonl`。一个 MIT `LICENSE` 覆盖不了音频和乐谱。

### D. 如果要把我们的曲目做成可共享数据集，需要补哪些元数据与授权声明（作者、演奏者、采样来源、生成方式），怎样写 dataset card

#### D.1 先定“子集”，不要用一个许可盖全部

推荐把数据集拆成三个 subset，每个 subset 一个许可：

| Subset | 内容 | 许可 | 说明 |
|---|---|---|---|
| `scoreir-corpus` | 80 份谱面文本 + 77 份 IR JSON + 训练 JSONL | **CC0 1.0** | 仅原创练习/示例 + PD 曲目；3 份未登记先补或排除 |
| `original-piano` | 原创曲目的谱面、IR、MIDI、演奏参数 | **CC BY 4.0** | 作者署名；MIDI 不含采样权 |
| `salamander-renders` | 15 个 FLAC + MP3 派生 + 渲染脚本/报告 | **CC BY 4.0** + Salamander **CC BY 3.0** 署名 | 音频是“作曲 + 采样渲染”的复合作品；不能标 MIT |

#### D.2 每条曲目必须有的字段

下面这份 `manifest.jsonl` 字段表是“可执行”的最小集；缺一项就应拒绝进入共享包。

| 字段 | 必填 | 说明 |
|---|---|---|
| `track_id` | 是 | 稳定 ID，建议 `scoreir:piano:anyong:v1` |
| `title` | 是 | 曲名（中文/英文/拼音） |
| `composer` | 是 | 作曲者；PD 曲目写作曲者 + 逝世年份 |
| `arranger` | 否 | 编曲/记谱者；没有写 `null` |
| `performer` | 是 | **有真人演奏写姓名；合成渲染写 `synthesized`** |
| `rights_holder` | 是 | 版权持有人；本项目写 `yimeng2026` |
| `year` | 是 | 创作/录制年份 |
| `source_type` | 是 | `original` / `public-domain` / `traditional` / `licensed-third-party` |
| `source_edition` | 否 | PD 曲目的版本/编者/URL；原创写 `null` |
| `pd_basis` | 否 | PD 依据：作者逝世年份、法域、来源 |
| `score_path` | 是 | 谱面文本路径 + sha256 |
| `ir_path` | 是 | IR JSON 路径 + sha256 |
| `midi_path` | 是 | MIDI 路径 + sha256 |
| `audio_path` | 否 | FLAC/MP3 路径 + sha256；没有音频写 `null` |
| `duration_sec` | 是 | 时长 |
| `sample_source` | 音频必填 | `Salamander Grand Piano` / `none` |
| `sample_license` | 音频必填 | `CC BY 3.0` + 链接 |
| `render_chain` | 音频必填 | 渲染/母带命令或脚本路径 |
| `performance_config` | 否 | express/tempo map 路径 |
| `generation_method` | 是 | `deterministic-python` / `human` / `ai-assisted` / `hybrid` |
| `ai_model` | 否 | 若 AI 辅助，写模型名/版本 |
| `ai_prompt` | 否 | 若 AI 辅助，写 prompt 摘要 |
| `ai_seed` | 否 | 若可复现，写 seed |
| `human_review` | 是 | 谁做了最终选择/审校 |
| `license` | 是 | `CC0-1.0` / `CC-BY-4.0` / `PD`（Public Domain Mark；不冒充 SPDX） |
| `license_url` | 是 | 许可链接 |
| `attribution_text` | 是 | 可直接复制到作品页的署名 |
| `commercial_use` | 是 | `yes` / `no` / `unknown` |
| `training_use` | 是 | `yes` / `noncommercial-only` / `no` / `unknown` |
| `redistribution` | 是 | `yes` / `with-attribution` / `no` |
| `consent` | 人声必填 | 歌手/演奏者书面同意；纯器乐写 `n/a` |
| `notes` | 否 | 例外、限制、变更 |

#### D.3 dataset card 模板（可直接改成 `dataset_card.md`）

```markdown
---
pretty_name: Score Universal IR — Piano & Score Corpus
license: other
license_name: mixed-cc0-cc-by-4.0-cc-by-3.0
license_link: ./LICENSE-DATA
language:
  - zxx
tags:
  - music
  - symbolic-music
  - midi
  - score-ir
  - piano
  - instrumental
task_categories:
  - text-to-audio
---

# Dataset Summary

Score Universal IR 是一个“符号谱面 + 结构化 IR + 演奏参数 + 钢琴渲染音频”的
器乐数据集。它不包含歌唱录音，不能用于训练歌声合成声学模型。

# Subsets

| Subset | 内容 | License |
|---|---|---|
| scoreir-corpus | 80 份谱面文本、77 份 IR JSON、训练 JSONL | CC0 1.0 |
| original-piano | 原创曲目谱面、IR、MIDI、演奏参数 | CC BY 4.0 |
| salamander-renders | 15 个 FLAC/MP3 渲染音频 | CC BY 4.0 + Salamander CC BY 3.0 |

# Provenance

- 作曲/编曲：yimeng2026；部分曲目由 `compositions/*.py` 确定性生成。
- 演奏：**合成渲染，不是真人钢琴演奏**；tempo map / express 参数见 `corpus/performance/`。
- 采样：Salamander Grand Piano（Alexander Holm，CC BY 3.0）。
- 渲染：`tools/render_piano.py` + `tools/master.py`；逐曲目命令见 `report.md`。
- PD 曲目：逐份 `pd_basis` 见 `manifest.jsonl`；未登记的 3 份谱面不进入发布包。

# Rights & Licensing

- 代码：MIT（见 `LICENSE`）。
- 数据：CC0 1.0（scoreir-corpus）/ CC BY 4.0（original-piano、salamander-renders）。
- 第三方采样：CC BY 3.0，必须保留署名与变更说明；不得把采样本身重新许可为 MIT/CC BY 4.0。
- 无歌唱录音、无歌手声音、无个人数据；`consent: n/a`。

# Intended Use

- 符号音乐生成、乐谱处理、IR 编译/反编译、钢琴转录、演奏渲染、伴奏生成、评测。

# Out-of-Scope Use

- **不得**用于训练歌声合成/声库/声音克隆模型；数据中没有歌声录音。
- **不得**把 Salamander 采样或渲染音频说成“无第三方权利”。
- **不得**绕过 `commercial_use` / `training_use` 字段做商用训练。

# Bias & Limitations

- 曲目以钢琴/器乐为主，风格偏轻音乐/国风/古典练习；不代表所有音乐类型。
- 合成渲染缺少真人演奏的微观噪声与厅堂差异；不能替代真实录音数据集。
- 部分曲目是确定性脚本生成，创作多样性有限。

# Maintenance

- 版本：v1；变更记录见 `CHANGELOG.md`。
- 联系：yimeng2026（GitHub）。
- 撤回：如发现第三方权利问题，立即从发布包移除并在 `CHANGELOG.md` 说明。
```

> Hugging Face 的 dataset card 规范要求 README 顶部 YAML metadata（license、language、tags 等），正文说明内容、用途、偏差与限制。参考：[Dataset Cards](https://huggingface.co/docs/hub/datasets-cards)；更完整的字段可参考 [Datasheets for Datasets](https://arxiv.org/abs/1803.09010)。

#### D.4 署名文本模板

**原创曲目（CC BY 4.0）：**

```text
"<title>" by yimeng2026, licensed under CC BY 4.0.
Source: <repo URL>/<path>
Changes: <none / edited / rendered / re-mastered>.
```

**合成渲染音频（CC BY 4.0 + Salamander CC BY 3.0）：**

```text
"<title>" by yimeng2026, licensed under CC BY 4.0.
Performance: synthesized from ScoreIR/MIDI; no human pianist recorded.
Piano samples: Salamander Grand Piano by Alexander Holm, CC BY 3.0,
https://archive.org/details/SalamanderGrandPianoV3.
Changes: rendered, resampled, pedal-modeled, mixed, equalized, mastered.
```

**PD 曲目：**

```text
Composer: <name> (d. <year>). Public domain in <jurisdiction>.
This edition/transcription: yimeng2026, CC0 1.0.
Source edition: <URL / bibliographic ID>.
```

### E. 有没有因为训练数据许可发生过实际纠纷或撤回的先例，举两三例

有。下面四个例子分别代表“诉讼/和解”“安全撤回”“版权撤回”“数据集标签失真”。

#### E.1 RIAA 诉 Suno / Udio（2024–2025）：训练数据版权 + 后续授权

- 2024 年 6 月 24 日，RIAA 代表唱片公司对 Suno 和 Udio 提起两起版权侵权诉讼，核心指控是“未经许可复制并利用受版权保护的录音训练生成式 AI 模型”。
- Suno 在答辩中承认“音频数据来自 YouTube，用 YT-DLP 获取作为训练数据”（对法律结论仍抗辩）。
- 2025 年，Universal 与 Udio、Warner 与 Udio 和 Suno 分别达成和解并转向授权安排；法庭文件与报道均提到和解包含“许可录音用于训练模型并生成输出”。（Sony 的完整状态本文未核实。）
- **教训**：训练数据不是“技术细节”，而是诉讼标的；和解/授权成本远高于事前做 clean-data 与逐条许可。

出处：[RIAA 新闻稿](https://www.riaa.com/news/record-companies-bring-landmark-cases-for-responsible-ai-againstsuno-and-udio-in-boston-and-new-york-federal-courts-respectively/)；[Suno 答辩（CourtListener）](https://storage.courtlistener.com/recap/gov.uscourts.mad.272063/gov.uscourts.mad.272063.281.0.pdf)；[Rolling Stone：Suno/WMG 和解](https://www.rollingstone.com/music/music-features/suno-warner-music-group-ai-music-settlement-lawsuit-1235472868/)；[Variety：UMG/Udio 和解](https://variety.com/2025/music/news/universal-music-settles-udio-lawsuit-partners-with-stability-ai-1236565616/)。

#### E.2 LAION-5B 撤回（2023）：数据集可以“下架重发”

- 2023 年 12 月 19 日，Stanford Internet Observatory 在 LAION-5B 中发现指向潜在 CSAM 的链接；LAION 随即“暂时下架”数据集，后发布 Re-LAION-5B。
- **教训**：数据集不是发出去就完了；一旦发现违法/侵权内容，撤回、过滤、重发是常态。训练数据要有 provenance、过滤与撤回机制。

出处：[LAION 安全审查说明](https://laion.ai/notes/laion-maintenance/)；[Re-LAION-5B 说明](https://laion.ai/blog/relaion-5b/)。

#### E.3 Books3 下架（2023）： “公开可下载”不等于“授权训练”

- 2023 年 8 月，丹麦反盗版组织 Rights Alliance 代表出版商向 The Eye 发出 DMCA 通知，导致 Books3（约 37GB、近 20 万本书）下架；该数据集曾被用于训练 LLaMA 等模型。
- **教训**：内容在互联网上公开可得，不等于可以复制进训练集；来源、许可、用途要逐条记录。

出处：[TorrentFreak 报道](https://torrentfreak.com/anti-piracy-group-takes-prominent-ai-training-dataset-books3-offline-230816/)。

#### E.4 PDMX 许可冲突（2025）：数据集自己的标签也会错

- PDMX 作者在后续使用中发现：MuseScore 网站公开版权标签与 MusicXML 文件内部版权信息不一致，影响 **31,221 份（12.29%）**；于是增加 `license_conflict` 列，建议使用 `no_license_conflict` 子集（仍有 222,856 份）。
- 本仓库 [`corpus/sources.json`](../corpus/sources.json) 还记录了更严重的情况：PDMX 全量 132 份管弦乐中 45 份 `<rights>` 直接写 ©；Klangwelt 474 份也混入受版权保护作品。这说明“数据集标称 PD/CC0”不能当授权。
- **教训**：任何外部数据集入库前，必须逐份核 rights；[`tools/corpus/license_gate.py`](../tools/corpus/license_gate.py) 的“有 © 即拒、查不到即拒”是正确方向。

出处：[PDMX 官方 README](https://github.com/pnlong/PDMX)；[Zenodo 记录](https://zenodo.org/records/15571083)；本仓库 [`corpus/sources.json`](../corpus/sources.json) 与 [`tools/corpus/license_gate.py`](../tools/corpus/license_gate.py)。

---

## 5. 硬约束：外部训练数据不得直接使用（单列）

> 这一节是硬约束，不是建议。详细可执行规则见 [`docs/data_governance.md`](data_governance.md)。

**外部训练数据默认只作参照、校验与评测，不进入创作语料；任何进入的都必须逐条记来源、许可、用途、是否采纳。**

具体五条：

1. **只作参照/校验/评测，不进创作语料。** 外部数据默认放在 `reference` / `eval` 车道；`creation` 车道默认空。任何进入 `creation` 的，必须逐条记录来源、许可、用途、采纳/拒绝理由。
2. **入库前过筛选：去重、许可合规、质量下限、风格偏离。** 不满足的直接拒收并留记录；不静默丢。外部数据不得以原始文件形态入语料，必须先经 ScoreIR 编译/往返/乐理校验/规范化，保留 `raw_sha256 → ir_sha256` 与来源回链。
3. **设配比上限。** 外部语料不得主导风格分布：默认外部 ≤20% 训练 token、单一来源 ≤10%、单一作曲家/时代 ≤5%，原创 ≥80%；风格分布相对原创基线 KL ≤0.10。超限就重配或拒收。
4. **生成阶段禁止直接取用外部片段。** 加记忆性复制检查：8 音 exact n-gram、12 音音程序列、2 小节 LCS、embedding cosine ≥0.95 一律拦截；0.90–0.95 人工复核。
5. **“自然生长”要可度量。** 每首曲子有 lineage DAG（父作品/版本/决策/外部影响边）；已发布作品不可原地改写，只能新版本 + 父链接；外部影响占 motif 比例 ≤5%；风格漂移、novelty、lineage 完整率纳入发布门禁。

**一句话：** 外部数据可以“看”，不可以“抄”；可以“评测”，不可以“替我们长”；可以“被记录”，不可以“改已发布的作品”。

---

## 6. 共享边界与推荐许可方案

### 6.1 三层发布

| 层 | 内容 | 许可 | 面向谁 |
|---|---|---|---|
| **Public Core** | ScoreIR 谱面、IR JSON、MIDI、原创曲目、演奏参数 | CC0 1.0 / CC BY 4.0 | 研究者、教育、开源模型 |
| **Attribution Audio** | Salamander 渲染 FLAC/MP3 | CC BY 4.0 + Salamander CC BY 3.0 | 需要音频的研究/创作 |
| **Eval / Internal** | 未登记/权利不清/NC-SA 外部数据 | 不发布或仅内部评测 | 内部评测；不进入训练/再分发 |

### 6.2 不要做的事

- 不要用一个 MIT `LICENSE` 覆盖音频和乐谱；
- 不要把 Salamander 采样或渲染音频标成“完全自有”；
- 不要把 CC BY-NC-SA 数据放进“MIT 商业包”；
- 不要把“数据集标 CC0/PD”当授权；
- 不要用 Vocaloid/SynthV 生成的音频去训练歌声模型（它们的 EULA 明确禁止）；
- 不要把“歌词文本”当“歌声语料”；
- 不要在没有歌手书面同意的情况下做声音克隆/声库训练。

### 6.3 可以做的合作方式

| 合作方 | 可以共享 | 不可以共享 | 建议许可 |
|---|---|---|---|
| 学术歌声合成组（DiffSinger/NNSVS） | 符号谱面、演奏参数、评测基准；用于前端/时长/音高/评测 | 声学模型训练数据（没有歌声） | CC0/CC BY 4.0；另签评测协议 |
| 商业声库厂商（Vocaloid/CeVIO/SynthV） | 伴奏/编曲/评测；按需授权曲目 | 声库训练数据；声库音频再训练 | 商业授权 + 逐条署名 |
| 器乐生成/转录（MusicGen/MAESTRO 类） | 钢琴音频、MIDI、IR、演奏参数 | Salamander 采样本身；NC 数据商用 | CC BY 4.0 / CC0；音频附 Salamander 署名 |
| ACE Studio 用户 | 曲目作为伴奏/编曲输入 | 用我们的钢琴数据训练“人声” | 按其输出条款；人声输入需用户自有权 |

---

## 7. 直接回答

**能共享的部分：** 我们拥有权利的符号谱面/IR/MIDI（ScoreIR 语料）、原创曲目的谱面与 MIDI、演奏层参数（express/tempo map）、以及按 CC BY 3.0 署名的 Salamander 渲染音频；许可以 CC0 1.0（语料）、CC BY 4.0（原创曲目/音频）为主，代码继续 MIT。

**不能共享的部分：** 任何声称“可训练歌声合成/声库”的用途（我们没有歌唱录音、没有音素对齐、没有歌手授权）；把 Salamander 采样或第三方 NC/SA 数据当自有资产再分发；在没有逐条授权的情况下商用我们的音频；把歌词文本当歌声语料。

**边界：** 代码 MIT、数据分层许可、第三方素材保留原许可与署名；外部数据默认只作参照/评测，不进创作语料；任何进入创作语料的外部数据必须过来源/许可、去重、质量、加工规范化、风格偏离、配比、记忆性复制、自然生长八道门禁，并留下逐条记录。**共享的是“我们有权许可的符号与渲染成果”，不是“别人的声音或别人的权利”。**

---

## 8. 未核实清单

以下点本文未能完全核实，发布/签约前应逐条确认：

1. **Salamander 官方页面原文**：本次抓取 archive.org 连接被关闭；CC BY 3.0 依据来自仓库文档与多个镜像，正式发布前应截图存档官方页面。
2. **CeVIO 各声库的训练禁令**：AHS 商用许可页面明确了商用许可，但“是否所有 CeVIO 声库都禁止训练”未逐声库核实；应按具体声库 EULA 判断。
3. **Synthesizer V 合作方声库条款**：Dreamtonics 官方页明确“合作方声库另有条款”；本文只核实了 Dreamtonics 自有声库条款。
4. **GiantMIDI-Piano 源录音/演奏权属**：数据集对 MIDI 标 CC BY 4.0，但 YouTube 源音频的演奏者/录音权属未在数据集中逐条体现；商用训练前应额外核查。
5. **PDMX 全量许可一致性**：Zenodo 记录为 CC BY 4.0，但数据集自称 public domain，且有 12.29% 内部冲突；本文建议只用 `no_license_conflict` 并逐份核 rights。
6. **SA/NC 是否延及模型权重**：没有统一判例；本文采取保守解释（商用训练排除 NC/SA），不构成法律结论。
7. **我们原创曲目的 AI 使用记录**：仓库没有逐件记录模型/prompt/seed；dataset card 需要补，本文无法判断哪些曲目是纯人工、哪些有 AI 辅助。
8. **音频文件内嵌许可元数据**：本文检查了 `report.md`/`report.json` 与文件清单，未发现 FLAC/MP3 内嵌 license 字段；发布前应加 `LICENSE-DATA` 与 manifest。
9. **3 份未登记谱面**：`piano/moon-shadow.txt`、`piano/rain-under-eaves.txt`、`piano/wind-through-pine.txt` 未在 `corpus/sources.json` 登记；本文按“未证明”处理，建议补登记或排除。
10. **商用/训练的法律定性**：本文的“可以/不可以”是许可层面的技术判断，不是法律意见；具体项目应找律师。

---

## 9. 来源

### 9.1 仓库内证据

- [`LICENSE`](../LICENSE)（MIT，Copyright 2026 yimeng2026）
- [`README.md`](../README.md)（仓库定位、语料/渲染分层）
- [`corpus/sources.json`](../corpus/sources.json)（77 条来源/许可登记；PDMX/Klangwelt 污染记录；外部语料 gate 规则）
- [`tools/corpus/license_gate.py`](../tools/corpus/license_gate.py)（逐份 rights 门禁；有 © 即拒、查不到即拒）
- [`docs/TAIHEN-AUDIO.md`](TAIHEN-AUDIO.md)（Salamander CC BY 3.0 署名与渲染链）
- [`docs/LIUGUANG.md`](LIUGUANG.md)（Salamander CC BY 3.0、渲染/母带）
- [`corpus/performance/express-default.json`](../corpus/performance/express-default.json)（演奏层参数）
- [`corpus/performance/anyong-tempo.json`](../corpus/performance/anyong-tempo.json)（tempo map 示例）
- [`examples/rendered_scores/anyong/report.md`](../examples/rendered_scores/anyong/report.md)（渲染链、文件清单、Salamander 说明）
- [`dist/bloom-native/manifest.json`](../dist/bloom-native/manifest.json)（MIDI 清单、sha256、时长、音符数）

### 9.2 外部来源

**商业声库/角色许可**

- [VOCALOID Terms of Use](https://www.vocaloid.com/en/terms/)
- [初音未来 V6 EULA（含禁止 AI/ML 训练条款）](https://sonicwire.com/download/pdf/eula_vsv6pre.pdf)
- [CeVIO AI 商用许可（AHS）](https://www.ah-soft.com/store/cevioai_license.html)
- [CeVIO 官网](https://cevio.jp/)
- [Synthesizer V Terms](https://dreamtonics.com/terms/)
- [Synthesizer V Voice Database EULA](https://dreamtonics.com/wp-content/uploads/2025/02/SynthesizerV_VDB_EULA_ALL.txt)
- [Piapro For Creators](https://piapro.net/intl/en_for_creators.html)

**可训练歌声合成**

- [DiffSinger code/LICENSE](https://raw.githubusercontent.com/MoonInTheRiver/DiffSinger/master/LICENSE)
- [DiffSinger paper (arXiv:2105.02446)](https://arxiv.org/abs/2105.02446)
- [DiffSinger Opencpop cascade README](https://raw.githubusercontent.com/MoonInTheRiver/DiffSinger/master/docs/README-SVS-opencpop-cascade.md)
- [OpenVPI Vocoders（CC BY-NC-SA 4.0）](https://openvpi.github.io/vocoders/)
- [NNSVS code/LICENSE](https://raw.githubusercontent.com/r9y9/nnsvs/master/LICENSE)
- [NNSVS recipes](https://nnsvs.github.io/recipes.html)
- [NNSVS paper (arXiv:2210.15987)](https://arxiv.org/abs/2210.15987)
- [OpenUtau GitHub](https://github.com/stakira/OpenUtau)
- [OpenUtau LICENSE](https://raw.githubusercontent.com/stakira/OpenUtau/master/LICENSE.txt)
- [ACE Studio License & Copyright](https://docs.acestudio.ai/appendix/license-and-copyright.md)
- [ACE Studio 自定义声音](https://acestudio.cn/custom-voice)

**器乐数据集/模型**

- [MAESTRO 官方页](https://magenta.tensorflow.org/datasets/maestro)
- [MAESTRO paper (arXiv:1810.12247)](https://arxiv.org/abs/1810.12247)
- [ASAP 官方仓库](https://github.com/fosfrancesco/asap-dataset)
- [ASAP paper (HAL)](https://cnam.hal.science/hal-02929324/document)
- [GiantMIDI-Piano 官方仓库](https://github.com/bytedance/GiantMIDI-Piano)
- [GiantMIDI-Piano paper (arXiv:2010.07061)](https://arxiv.org/abs/2010.07061)
- [PDMX 官方仓库](https://github.com/pnlong/PDMX)
- [PDMX Zenodo 记录](https://zenodo.org/records/15571083)
- [PDMX paper (arXiv:2409.10831)](https://arxiv.org/abs/2409.10831)
- [MusicNet Zenodo（CC BY 4.0）](https://zenodo.org/records/5120004)
- [AudioCraft / MusicGen（代码 MIT、权重 CC BY-NC 4.0）](https://github.com/facebookresearch/audiocraft)
- [MusicGen paper (arXiv:2306.05284)](https://arxiv.org/abs/2306.05284)
- [Salamander Grand Piano V3（archive.org）](https://archive.org/details/SalamanderGrandPianoV3)
- [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)

**许可与数据集卡**

- [Creative Commons FAQ](https://creativecommons.org/faq/)
- [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)
- [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)
- [Hugging Face Dataset Cards](https://huggingface.co/docs/hub/datasets-cards)
- [Datasheets for Datasets (arXiv:1803.09010)](https://arxiv.org/abs/1803.09010)

**纠纷/撤回先例**

- [RIAA 诉 Suno/Udio 新闻稿](https://www.riaa.com/news/record-companies-bring-landmark-cases-for-responsible-ai-againstsuno-and-udio-in-boston-and-new-york-federal-courts-respectively/)
- [Suno 答辩（承认 YouTube 训练数据）](https://storage.courtlistener.com/recap/gov.uscourts.mad.272063/gov.uscourts.mad.272063.281.0.pdf)
- [Rolling Stone：Suno/WMG 和解](https://www.rollingstone.com/music/music-features/suno-warner-music-group-ai-music-settlement-lawsuit-1235472868/)
- [Variety：UMG/Udio 和解](https://variety.com/2025/music/news/universal-music-settles-udio-lawsuit-partners-with-stability-ai-1236565616/)
- [LAION 安全审查](https://laion.ai/notes/laion-maintenance/)
- [Re-LAION-5B](https://laion.ai/blog/relaion-5b/)
- [Books3 下架报道](https://torrentfreak.com/anti-piracy-group-takes-prominent-ai-training-dataset-books3-offline-230816/)

---

DeepSeek

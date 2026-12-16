# evaluation/ — 人类听觉评分体系（协议 + 工具 + 试点包）

> **这是一套协议与可运行工具，不是已有人耳结论的报告。**
> 仓库当前没有任何真实人类评分：试点包内所有 `score/choice` 单元格均为空，
> 分析器在空数据上返回 `status=awaiting_data`。禁止伪造或预填人类评分。

## 1. 八个评分维度（1–5 分）

完整锚点（每维含 1 / 3 / 5 分行为定义与评分问题）见
[`dimensions.json`](dimensions.json) 与生成的
[`pilot-pack/校准锚点.md`](pilot-pack/校准锚点.md)：

| id | 维度 | 1 分锚点（摘要） | 5 分锚点（摘要） |
| --- | --- | --- | --- |
| `melody_memorability` | 旋律记忆性 | 轮廓模糊、无重复动机、无法哼唱 | 一遍可哼唱，动机鲜明且自然发展 |
| `harmonic_direction` | 和声方向感 | 散乱/停滞，无中心与终止感 | 调性清晰，张力爬升与解决有说服力 |
| `rhythmic_groove` | 节奏律动 | 拍感含糊或僵硬，无法跟随 | 稳定有弹性，重音/切分/呼吸一体 |
| `orchestration_balance` | 配器平衡 | 声部拥挤、主旋律被淹没 | 主次分明、层次可追踪、厚薄有结构 |
| `timbral_comfort` | 音色舒适度 | 刺耳/浑浊/失真，快速疲劳 | 温暖通透、质感统一、耐听 |
| `dynamics_breath` | 动态与呼吸 | 平面压缩或突兀跳变，无分句 | 张弛有据，乐句呼吸与留白有表现力 |
| `emotion_communication` | 情绪传达 | 情绪不明或与意图矛盾、机械 | 明确连贯有层次，产生共鸣 |
| `overall_liking` | 整体喜好 | 完全不想再听 | 愿意重听、加入歌单并推荐 |

2、4 分由评分者在相邻锚点间做相对判断；必须为整数。

## 2. 听测方法（协议要点）

- **盲听**：音频以 `P1..Pn` 随机编号重命名；评分者只接触盲编号与播放顺序，
  真实作品映射、来源路径和 sha256 保存在 `pilot-pack/sealed_clip_key.json` 与
  `pilot-pack/sealed_audio_manifest.json`，全部评分提交前不得打开。`clips.json`
  是不含作品身份字段的盲听安全清单。
- **随机顺序**：每位评分者由种子 `seed:rater_id` 生成独立播放顺序（`playlist.csv`），
  抵消顺序/疲劳效应；不同评分者顺序不同。
- **统一响度**：所有片段截取代表段（**每段 ≥ 30 秒**，默认 45 秒）后归一到
  **−16 LUFS 积分响度、真峰值 ≤ −1 dBTP**（`prepare_pilot_pack.py` 用 ffmpeg 或
  pyloudnorm+soundfile 处理，并把处理前后响度/时长写入公共 `clips.json`，把来源与 sha256
  写入密封的 `sealed_audio_manifest.json`）。
- **细微差异**：直接打分犹豫时使用成对比较（`pairwise_<rater>.csv`，全部 6 对、
  随机侧别）或 ABX 试验（`abx_template.csv`）；成对数据供 Bradley-Terry 排名。
- **评分者数量**：每首作品/每个片段**至少 3 位独立评分者**；评分者之间不得讨论改分。
- **环境**：建议封闭式耳机，关闭一切音效/均衡/响度增强；记录可选时间戳用于异常检测。

### 信度判定与扩样本

- 每维度计算 **ICC(2,k)**（两因素随机、绝对一致、平均测量）与
  **Krippendorff α（ordinal 距离，支持缺失/不等评分人数）**。
- 参考阈值：ICC 0.5/0.75/0.9 为中等/良好/优秀；α 探索性研究建议 ≥0.667、
  结论性声称建议 ≥0.80。样本仅 3 人时置信区间很宽，**点估计不能当作定论**。
- 信度不足时：① 用校准锚点做 15 分钟统一校准试听；② 扩到 5–8 名评分者；
  ③ 检查片段长度/响度/顺序与设备；④ 增加 ABX/成对比较；
  ⑤ 异常标记先与评分者核对再决定是否剔除，剔除必须留痕。

## 3. 目录结构

```
evaluation/
├── README.md                     # 本文件（协议总览）
├── dimensions.json               # 8 维度 + 1/3/5 锚点（单一事实源）
├── analyze.py                    # CLI：validate / analyze
├── prepare_pilot_pack.py         # 生成试点包；可选音频导入+LUFS 归一+盲编号
├── evalkit/
│   ├── icc.py                    # ICC(2,k)（附 ICC(2,1)/ICC(C,k)）
│   ├── krippendorff.py           # Krippendorff α ordinal
│   ├── bradley_terry.py          # Bradley-Terry（MM 迭代，平局=0.5 胜）
│   ├── anomalies.py              # 直线/离群/低共识/过快检测
│   └── loaders.py                # CSV 加载与校验
├── schemas/                      # rating / pair-comparison / blind-clip / sealed-clip JSON Schema
├── templates/                    # 空白 CSV 表头模板
└── pilot-pack/                   # 可直接填写的试点包（提交进 git，无任何评分）
    ├── README_评分说明.md
    ├── 校准锚点.md
    ├── clips.json                # 盲听安全：仅 P 编号与音频处理信息
    ├── sealed_clip_key.json      # ⚠ 评分完成前勿开：P 编号↔真实作品
    ├── sealed_audio_manifest.json # ⚠ 评分完成前勿开：来源路径/sha256/处理链
    ├── playlist.csv
    ├── ratings_R1.csv            # 32 行结构预填，score 全空
    ├── pairwise_R1.csv           # 6 对，choice 全空
    ├── abx_template.csv
    ├── audio/README_音频放置说明.md
    └── analysis/                 # analyze 输出目录
```

## 4. 使用命令

```bash
# 生成/重建试点包（不含音频时也可生成全部表单与文档；不会覆盖已填表单）
python -m evaluation.prepare_pilot_pack --rater R1

# 导入四份音频并生成盲听归一文件（二选一）
python -m evaluation.prepare_pilot_pack \
  --audio-map autumn-monologue=/path/秋日独白.wav \
  --audio-map tape-a=/path/A.wav --audio-map tape-b=/path/B.wav --audio-map tape-c=/path/C.wav
# 或用 audio/inbox/clips_inbox.json（支持 start_s/end_s 选段）：
python -m evaluation.prepare_pilot_pack \
  --audio-map-json evaluation/pilot-pack/audio/inbox/clips_inbox.json

# 校验回收的 CSV
python -m evaluation.analyze validate \
  --ratings evaluation/pilot-pack/ratings_R1.csv \
  --pairs evaluation/pilot-pack/pairwise_R1.csv

# 分析（空包也可运行，返回 awaiting_data）
python -m evaluation.analyze analyze \
  --ratings evaluation/pilot-pack/ratings_R1.csv \
  --pairs evaluation/pilot-pack/pairwise_R1.csv \
  --out evaluation/pilot-pack/analysis
# 产物：reliability.json / reliability.md / anomalies.csv
```

后续评分者：`python -m evaluation.prepare_pilot_pack --rater R2` 生成其专属随机顺序表单，
回收后把多人长表合并为一个 CSV（相同列）再运行 analyze。

## 5. 试点音频的当前状态（诚实声明）

任务指定的《秋日独白》与「A/B/C 三个样带」在本运行环境中**不存在**：
已搜索 workspace 全部文件名与文件内容（含 Unicode 转义）、git 全部分支与历史、
GitHub Releases（`v1.0.0-seven-works`、`weiding-v2-audio`，后者 154 MB 压缩包
已下载核对，内容仅为《未定域》v2 母带与 4 个 stem，随后删除该临时下载）。
因此试点包目前**表单/协议/锚点/密封映射齐备且可直接填写，但 `audio/blind/` 为空**；
按 `pilot-pack/audio/README_音频放置说明.md` 投入四份音频并重跑导入命令即可补齐。
我们没有用仓库中其他作品（如《未定域》或 seven-works 里的 A/B/C 编号作品）
冒充指定样带——名称与素材的对应关系必须由任务方确认。

## 6. 与 scoreir 生成器的关系

人耳评分回收后，可与 [`../reviews/RUBRIC.md`](../reviews/RUBRIC.md) 的客观代理读数
（surprisal / tension / dynamicRange / crowding 等）对照，但：

- 人耳评分是主观证据，机器分位是结构代理，二者口径不同；
- 在 ≥3 名评分者且信度达标前，不得声称某参数调整「提升了好听度」；
- 任何对外结论需同时报告评分者数、ICC/α、异常处理与音频处理链（LUFS/选段/编码）。

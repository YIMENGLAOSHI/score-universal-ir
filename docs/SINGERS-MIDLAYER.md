# ScoreIR 歌声合成中间层（singers）

一套 ScoreIR 谱面驱动多个歌声声库：谱面里的语义（力度、连音、颤音、气声、音高曲线……）由中间层翻译成各声库的控制参数，**声库本体不改**，换声库只换一个 backend 和一份 `voices.json`。

```
artifacts/yumen/score.txt  ──parse──▶  SungTrack（声库无关的可唱事件）
                                          │  infer_semantics：补颤音/气声/渐强渐弱包络
                                          ▼
                          backend.emit(track, voice) → 声库输入文本（warble 谱 / ustx / json）
                                          ▼
                          backend.render(...) → wav
```

代码位置：`scoreir/singers/`

| 文件 | 作用 |
|---|---|
| `model.py` | `SungNote` / `SungTrack` 数据结构；`parse_score_file(score, part)` 读一个声部；`infer_semantics(track)` 补推断语义 |
| `backend.py` | `VoiceSpec` 声库描述、`SEMANTIC_MAP` 语义映射表、backend 注册表 `@register("name")`、`load_voices()` |
| `diffsinger_warble.py` | DiffSinger 社区声库后端（经 warble 渲染引擎），当前唯一内置 backend |
| `__main__.py` | 命令行：`list` / `map` / `emit` / `render` |

## 命令行

```bash
python -m scoreir.singers list                       # 可用 backend
python -m scoreir.singers map                        # 打印语义映射表
python -m scoreir.singers emit artifacts/yumen/score.txt --part sop \
    --voices experiments/diffsinger-choir/voices.json --voice qixuan-v2.7 --out sop.txt
python -m scoreir.singers render artifacts/yumen/score.txt --part sop \
    --voices experiments/diffsinger-choir/voices.json --voice qixuan-v2.7 \
    --out sop.wav --steps 32 --seed 1 --gender-shift 0 --transpose 0 --workdir wd_sop
```

`render` 依赖 `warble`（`pip install git+https://github.com/erz0r/warble.git`）以及环境变量
`WARBLE_BANKS`（声库根目录）、`WARBLE_VOCODERS`（声码器目录）。

## 谱面语义 → 声库参数

ScoreIR 声部行格式：`<音名> d=<时值> [lyric=字] [dyn=pp..ff] [cresc=true|dim=true] [hairpinEnd=true] [slurStart=true|slurEnd=true] [artic=accent|staccato] [phrase=true] [breath=0..1] [gender=-1..1] [voice=音色]`；`R d=<时值>` 为休止。

| 谱面语义 | SungNote 字段 | warble（DiffSinger）映射 | 说明 |
|---|---|---|---|
| 音高 | `midi` | 音名 `C4` / `F#3` | `--transpose` 整体移调 |
| 时值 | `beats` | 拍数（`1`/`0.5`/`1.5`） | `d=1/8` 这类分数按全音符换算成拍 |
| 歌词 | `lyric` / `text` | 歌词字 | 空歌词用 `+` 延续 |
| 力度 `dyn` | `dyn_db` | `dyn=<dB>` 曲线 | pp..ff 映射为相对 mf 的 dB 偏移（`DYN_DB`） |
| 渐强/渐弱 `cresc`/`dim` … `hairpinEnd` | `_hairpin` | 区间内 `dyn` 线性斜坡 | `infer_semantics` 生成包络，±4 dB |
| 连音 `slurStart` | `slur_start` | `cons=0.75` | 辅音缩短，相邻音衔接更连贯 |
| 重音 `artic=accent` | `accent` | `vel=140` + `expr=0.85` | |
| 断奏 `artic=staccato` | `staccato` | 时值 ×0.5 | |
| 颤音 | `vibrato` 0..1 | `vib=subtle|ballad|opera` | 长音（≥1 拍）自动给 0.45 |
| 气声 `breath` | `breath` 0..1 | `brec=<0..100>` | 乐句末音自动给 0.2 |
| 音色 `voice` | `timbre` | `voice=<模式>` | 声库支持时生效 |
| 性别/共振峰 `gender` | `gender` -1..1 | `gender=<±100>` | 叠加 `--gender-shift`；±100 ≈ ∓12 半音 |
| 音高曲线 | `pitch_curve` | `pts=x:y:shape` | |
| 乐句边界 `phrase` | `phrase_end` | 音符后留 0.25 拍气口 | |

完整对照见 `python -m scoreir.singers map`（`backend.SEMANTIC_MAP`）。

## 接入一个新声库

1. **写 backend**：在 `scoreir/singers/` 新建文件，实现 `emit(track, voice, **kw) -> str` 和 `render(track, voice, out_wav, **kw) -> dict`，用 `@register("my-backend")` 注册；在 `backend.get_backend` / `list_backends` 的延迟导入里加上这个模块。
2. **登记声库**：在 `voices.json` 的 `voices` 数组加一项 `VoiceSpec` 字段（`id`、`backend`、`name`、`path`、`lang`、`gender`、`range_low/high`、`license`、`credit`、`default_gender_shift`）。
3. **补语义映射**：在 `SEMANTIC_MAP` 里给新后端加一列，说明每个语义对应它的哪个控制参数。

### 现有声库

| id | backend | 声库 | 许可要点 |
|---|---|---|---|
| `qixuan-v2.7` | `diffsinger-warble` | 绮萱 Qixuan v2.7.0（DiffSinger，OpenUtau 格式） | 产出音频可商用；禁止逆向/格式转换/拆分合并蒸馏权重；再分发须完整未改动且免费 |

声库清单：`experiments/diffsinger-choir/voices.json`。云端渲染流水线：`.github/workflows/diffsinger-choir.yml` + `experiments/diffsinger-choir/run_actions.sh`（下载声库与声码器 → `scoreir.singers render` 四个声部 → 分轨推到 `diffsinger-output` 分支）。

### 自训声库（规划中）

`experiments/self-trained-voice/` 用 ACE-Opencpop 开源数据训练 DiffSinger 声学模型，导出 ONNX 后同样是 OpenUtau/warble 兼容格式，登记进 `voices.json` 即可复用同一个 `diffsinger-warble` backend，无需新写代码。

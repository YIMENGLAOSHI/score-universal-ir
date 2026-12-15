# 产出流水线契约

`tools/pipeline.py` 是作品产出的唯一编排入口：按 JSON spec 顺序跑 stage，为每个 stage
声明的产物记 sha256 与大小，写出 `pipeline.json`。CI 会用同一 spec 连跑两次并比对哈希，
不一致即失败。

## spec 字段

| 字段 | 作用 |
|---|---|
| `work` | 作品标识，写进 manifest |
| `stages[].id` | 唯一名，`--only` 用它选跑 |
| `stages[].cmd` | 命令数组；占位符 `{python}` `{out}` `{root}` |
| `stages[].outputs` | 相对 `--out` 的 glob，逐文件记哈希 |
| `stages[].requires` | 外部二进制名；找不到时该 stage 记 `skipped`，不算通过 |
| `stages[].env` | 追加环境变量 |

## 可复现规则

- 未显式设置时，runner 自动把 `SOURCE_DATE_EPOCH` 锚到当前 commit 时间，避免 IR 里的
  `createdAt` 每次构建都变。
- `compare` 只比 `status=ok` 的 stage 产物；`skipped` 不会伪装成一致。
- `verify` 重新算哈希，产物被改动或丢失都会报出来。

## 加一条作品

1. 复制 `pipelines/piano-demo.json`，改 `work`、谱面路径与 stage 列表；
2. 需要 MuseScore 的 MIDI/音频 stage 写 `"requires": "musescore"`，并在机器上设
   `MUSESCORE_BIN`；
3. 本地 `run` 两次 + `compare` 通过后，再把它加进 CI 矩阵。

## 现状

- 已接入 CI：`piano-demo`（compile → render-pages → midi），10 个产物双跑哈希一致。
- MIDI 由 `scoreir/midi.py` 原生写出，不再依赖 MuseScore；MuseScore 只剩音频渲染这一条外部链路，用 `"requires": "musescore"` 显式声明。
- 尚未接入：14 套件的生成 stage 仍依赖 `compositions/*.py` 的历史脚本；它们会在后续
  逐步改成 spec，而不是继续加一次性工具。

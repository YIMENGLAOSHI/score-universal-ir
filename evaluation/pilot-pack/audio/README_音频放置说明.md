# audio/ — 盲听音频目录

盲听文件命名为 `blind/P1.wav … P4.wav`，**文件名不含作品信息**。
当前生成包时未在运行环境中找到《秋日独白》与 A/B/C 三个样带的音频文件
（已检查：workspace 全部目录、git 全部分支历史、GitHub Releases v1.0.0 / weiding-v2-audio），
因此 `blind/` 暂为空，表单与协议已就绪。

## 如何导入并生成盲听音频

1. 把四份音频（wav/flac/m4a/mp3 均可，建议无损）放到 `audio/inbox/`。
2. 在 `audio/inbox/clips_inbox.json` 写明槽位与文件（可选 start_s/end_s 选段）：

```json
{
  "autumn-monologue": {"path": "audio/inbox/qiuri.mp3", "start_s": 0, "end_s": 45},
  "tape-a": {"path": "audio/inbox/A.wav"},
  "tape-b": {"path": "audio/inbox/B.wav"},
  "tape-c": {"path": "audio/inbox/C.flac"}
}
```

3. 回到仓库根目录重跑（已填写的评分不会被覆盖，除非显式 --force-forms）：

```bash
python -m evaluation.prepare_pilot_pack \
    --audio-map-json evaluation/pilot-pack/audio/inbox/clips_inbox.json
```

脚本会：校验时长（每段 ≥30 秒，不足则报错不使用）→ 截取代表段（默认前 45 秒，
可用 `--segment-seconds` 或 inbox 的 start/end 指定）→ 统一响度到 **-16 LUFS**、
真峰值 ≤ **-1 dBTP** → 转 `audio/blind/P<n>.wav`（44.1 kHz 立体声优先）→
把盲听安全的响度/时长写入 `clips.json`，把来源路径与 sha256 写入评分结束后才可开启的
`sealed_audio_manifest.json`。

也可用重复参数直接映射：`--audio-map autumn-monologue=/path/qiuri.wav --audio-map tape-a=/path/a.wav …`。

> 注意：导入前请自行确认音频来源允许用于内部试听评测；本工具不抓取、不绕过任何限制。

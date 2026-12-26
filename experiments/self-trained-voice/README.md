# 自训中文歌声声库（ACE-Opencpop → DiffSinger，CPU 小规模初版）

用**开源数据集**训练我们自己的 DiffSinger 声学模型，导出 ONNX 后按 OpenUtau 声库目录格式打包，
登记进 `experiments/diffsinger-choir/voices.json`，就能复用 ScoreIR 歌声合成中间层的
`diffsinger-warble` backend —— 即「ScoreIR → 中间层适配器 → 自训声库」全链路。

> 为什么不用初音未来 / 洛天依：两者都是商业授权声库，条款禁止拿声库数据训练其他模型。
> 这里用的是明确开源、允许研究/训练用途的社区数据集。

## 数据

| 项 | 内容 |
|---|---|
| 数据集 | `espnet/ace-opencpop-segments`（ACE-Opencpop，HuggingFace） |
| 内容 | 中文女声歌声片段，带音素级时长标注（`phn` / `phn_start_time` / `phn_end_time`）与歌词 |
| 许可 | 非商用（研究 / 学习用途）；数据集来自 Opencpop（网易）衍生标注 |
| 用法 | 取前 `SHARDS` 个 parquet 分片（默认 8 片），转成 DiffSinger 原始格式 `wavs/ + transcriptions.csv` |

`prepare_dataset.py` 的处理：

1. 只保留 `phn` 序列里音素都在 `dictionaries/opencpop-extension.txt` 里的样本；
2. 遇到字典里没有的音素**不整条丢弃**，而是把它的时长并到相邻音素（总时长不变）；
3. 裁剪字典：只保留数据里实际出现的音素（`dict_pruned.txt`），并对只出现在转写里、
   没被任何音节行覆盖的音素补一行 `ph\tph`；
4. 输出 `test_prefixes.txt`（前 4 条做验证集）。

## 训练配置（`config_sv.yaml`）

- 框架：`openvpi/DiffSinger`（声学模型 `AcousticTask`，`lynxnet2` backbone，`hidden_size=192`）
- 声码器：`pc_nsf_hifigan_44.1k_hop512_128bin_2025.02`（社区声码器，CC BY-NC-SA 4.0，仅非商用）
- 浅扩散：`use_shallow_diffusion: true`，`K_step=300`，`T_start=0.4`
- 优化器：Muon_AdamW，`lr=6e-4`，`max_updates=3000`，`val_check_interval=250`
- 训练在 GitHub Actions `ubuntu-latest`（4 核 CPU / 16 GB，无 GPU）上跑，墙钟上限 `TRAIN_TIMEOUT=2700s`

## 流水线（`.github/workflows/self-train-voice.yml`）

```
run_actions.sh
  [1] 环境检查
  [2] 装 CPU torch + DiffSinger requirements
  [3] clone openvpi/DiffSinger
  [4] 下载声码器 ckpt
  [5] 下载 ACE-Opencpop 分片 → prepare_dataset.py → data/sv/raw
  [6] 生成 configs/sv.yaml → scripts/binarize.py
  [7] timeout 2700 python scripts/train.py --exp_name sv1
  [8] scripts/export.py acoustic --exp sv1 → artifacts/sv1
      build_ds.py（《玉门》第三乐章女高音 293–296 小节）→ scripts/infer.py → out/*.wav
```

产物（日志、配置、ONNX、试听 wav）推到 `sv-output` 分支。

## 已知问题与修复记录

| 现象 | 原因 | 修复 |
|---|---|---|
| `BinarizationError: The following phonemes are not covered in transcriptions: ['E','En','er','i0','ir']` | 字典（opencpop-extension）含 5 个音素在转写里没出现，DiffSinger 的覆盖率检查要求字典音素集 ⊆ 转写音素集 | 裁剪字典为转写实际用到的音素（`dict_pruned.txt`），并补齐单音素行；config 指向裁剪字典 |
| 1130 条只留下 118 条 | 遇到字典外音素整条丢弃 | 未知音素时长并入相邻音素，不再丢样本；并改为多分片下载 |
| 配置里字典路径没替换 | 上一轮 run 用的是修复前的 commit | 加 `assert "opencpop-pruned.txt" in tpl` 防回归 |

## 结果

见本文件末尾「训练结果」一节（每次跑完更新）。

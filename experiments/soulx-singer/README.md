# SoulX-Singer 试跑（GitHub Codespaces，CPU）

目标：用开源零样本歌声合成模型 **SoulX-Singer**（Soul-AILab，Apache-2.0）把《玉门》第三乐章女高音
第 293–296 小节（"烽火城西百尺楼 / 黄昏独上海风秋 / 更吹羌笛关山月 / 无那金闺万里愁"）
按谱面（score 控制：歌词 + 音高 + 时值）唱出来，和《玉门》采样母带里的同一声部做听感对照。

## 文件

- `notes_sop_mv3.json`：从 `artifacts/yumen/parts/sop.musicxml` 第 293–296 小节抽出的 32 个音符
  （28 个音节 + 4 个一字多音的拖腔音符，note_type=3），♩=84，八分音符 0.357s，共 11.43s。
- `build_meta.py`：把 notes 转成 SoulX-Singer 的 target metadata（用仓库自带的 g2pM 生成 `zh_` 音素）。
- `run_codespace.sh`：Codespaces 里一键跑完（克隆仓库 → CPU torch → 下 model.pt → 推理 → 输出 wav）。

## 在 Codespaces 里跑

1. 在仓库页点 **Code → Codespaces → Create codespace on main**（2 核 CPU 即可，磁盘 32GB）。
2. 打开终端，执行：

   ```bash
   bash experiments/soulx-singer/run_codespace.sh
   ```

3. 预计耗时：装依赖 3–5 分钟，下载 5.6GB 权重 2–5 分钟，CPU 推理 15–40 分钟（2 核）。
4. 产物：`~/soulx-run/yumen-sop-mv3-soulx.wav`（24 kHz 单声道，约 11.4 秒）。
5. 用完在 Codespaces 页面 **Stop codespace**（免费额度 120 核时/月、存储 15GB/月）。

## 备注

- 参考音色用仓库自带 `example/audio/zh_prompt.mp3`（零样本，不克隆任何真人）。
- 模型只有 CUDA 版权重，这里用 `--device cpu` 跑 PyTorch 推理；没有 GGUF/audio.cpp 的官方量化版，
  网上流传的 "GGUF Q8_0" 没有找到可核实的官方来源。
- 若 `hf download` 连不上，脚本会自动切 `HF_ENDPOINT=https://hf-mirror.com` 重试。

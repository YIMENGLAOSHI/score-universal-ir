#!/usr/bin/env bash
# GitHub Actions 上用 ACE-Opencpop 开源数据集自训 DiffSinger 中文歌声声库（CPU 小规模初版）
# 环境变量：LIMIT（话语数，默认 800）、MAX_UPDATES（默认 3000）、TRAIN_TIMEOUT（秒，默认 2700）
set -euo pipefail

WORK="${RUNNER_TEMP:-/tmp}/sv-run"
mkdir -p "$WORK"
LOG="$WORK/run.log"
exec > >(tee -a "$LOG") 2>&1

LIMIT="${LIMIT:-600}"
MAX_UPDATES="${MAX_UPDATES:-2000}"
TRAIN_TIMEOUT="${TRAIN_TIMEOUT:-2700}"
EXP_NAME="${EXP_NAME:-sv2}"
RESUME="${RESUME:-0}"

echo "== [1/8] 环境 $(date -u +%H:%M:%S)"
uname -a; nproc; free -h; df -h / | tail -1
python --version

echo "== [2/8] 安装依赖（CPU torch + DiffSinger requirements）"
python -m pip install -q --upgrade pip
python -m pip install -q torch==2.4.1 torchaudio==2.4.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -q -r "$GITHUB_WORKSPACE/experiments/self-trained-voice/requirements.txt"
python -c "import torch, lightning, librosa, parselmouth; print('torch', torch.__version__, 'lightning', lightning.__version__)"

echo "== [3/8] 克隆 DiffSinger"
cd "$WORK"
if [ ! -d DiffSinger ]; then
  git clone -q --depth 1 https://github.com/openvpi/DiffSinger.git
fi
cd DiffSinger
git log --oneline -1

echo "== [4/8] 下载社区声码器 pc_nsf_hifigan 44.1k"
mkdir -p checkpoints
if [ ! -f "$WORK/voc.zip" ]; then
  curl -fL --retry 3 -o "$WORK/voc.zip" \
    "https://github.com/openvpi/vocoders/releases/download/pc-nsf-hifigan-44.1k-hop512-128bin-2025.02/pc_nsf_hifigan_44.1k_hop512_128bin_2025.02.zip"
fi
unzip -q -o "$WORK/voc.zip" -d checkpoints
VOC_CKPT=$(find checkpoints -name "*.ckpt" | head -1)
echo "vocoder ckpt: $VOC_CKPT"
ls -lh "$VOC_CKPT"

echo "== [5/8] 下载 ACE-Opencpop 分片并转成 DiffSinger 原始格式 $(date -u +%H:%M:%S)"
SHARDS="${SHARDS:-8}"
python - <<PY
from huggingface_hub import hf_hub_download
import os
shards = int(os.environ.get("SHARDS", "8"))
paths = []
for i in range(shards):
    fn = f"data/train-{i:05d}-of-00089.parquet"
    p = hf_hub_download(repo_id="espnet/ace-opencpop-segments", repo_type="dataset",
                        filename=fn, local_dir="$WORK/hf")
    paths.append(p)
    print("parquet:", p)
open("$WORK/parquets.txt", "w").write("\n".join(paths))
PY
mapfile -t PQ < "$WORK/parquets.txt"
python "$GITHUB_WORKSPACE/experiments/self-trained-voice/prepare_dataset.py" \
  --parquet "${PQ[@]}" \
  --out data/sv/raw --limit "$LIMIT" --dict dictionaries/opencpop-extension.txt
ls data/sv/raw/wavs | wc -l
head -2 data/sv/raw/transcriptions.csv | cut -c1-200
cp data/sv/raw/dict_pruned.txt dictionaries/opencpop-pruned.txt
wc -l dictionaries/opencpop-pruned.txt
head -3 dictionaries/opencpop-pruned.txt

echo "== [6/8] 生成配置并二值化 $(date -u +%H:%M:%S)"
python - <<PY
import json, pathlib
tpl = pathlib.Path("$GITHUB_WORKSPACE/experiments/self-trained-voice/config_sv.yaml").read_text(encoding="utf-8")
tp = [x for x in pathlib.Path("data/sv/raw/test_prefixes.txt").read_text(encoding="utf-8").split() if x]
tpl = tpl.replace("__VOC_CKPT__", "$VOC_CKPT").replace("__TEST_PREFIXES__", json.dumps(tp, ensure_ascii=False))
tpl = tpl.replace("max_updates: 2000", "max_updates: $MAX_UPDATES")
tpl = tpl.replace("dictionaries/opencpop-extension.txt", "dictionaries/opencpop-pruned.txt")
pathlib.Path("configs/sv.yaml").write_text(tpl, encoding="utf-8")
assert "opencpop-pruned.txt" in tpl, "字典路径未替换"
print([l for l in tpl.splitlines() if "dictionaries" in l or "max_updates" in l or "val_check_interval" in l])
PY
time python scripts/binarize.py --config configs/sv.yaml
ls -la data/sv/binary | head

echo "== [7/8] 训练（CPU，最多 ${TRAIN_TIMEOUT}s）$(date -u +%H:%M:%S)"
# 续训：上一轮缓存的 ckpt 可能落在 resume_ckpt 或 ckpt_out（actions/cache 按原绝对路径还原），两处都找
RESUMED=0
if [ "$RESUME" = "1" ]; then
  RESUME_CKPT=$(find "$WORK/resume_ckpt" "$WORK/ckpt_out" -maxdepth 3 -name "*.ckpt" 2>/dev/null | head -1 || true)
  if [ -n "$RESUME_CKPT" ]; then
    mkdir -p "checkpoints/$EXP_NAME"
    cp "$RESUME_CKPT" "checkpoints/$EXP_NAME/"
    RESUMED=1
    echo "resume from: $RESUME_CKPT"
  fi
fi
set +e
if [ "$RESUMED" = "1" ]; then
  timeout "$TRAIN_TIMEOUT" python scripts/train.py --config configs/sv.yaml --exp_name "$EXP_NAME"
else
  timeout "$TRAIN_TIMEOUT" python scripts/train.py --config configs/sv.yaml --exp_name "$EXP_NAME" --reset
fi
echo "train exit: $?"
set -e
ls -la "checkpoints/$EXP_NAME" || true
CKPT=$(ls -t "checkpoints/$EXP_NAME"/*.ckpt 2>/dev/null | head -1 || true)
if [ -z "$CKPT" ]; then echo "NO CHECKPOINT SAVED (val_check_interval 太大或训练未到首个校验点)"; fi
echo "ckpt: $CKPT"
# 把最新 ckpt 拷到 $WORK/ckpt_out，供 workflow 缓存到下一轮
mkdir -p "$WORK/ckpt_out"
if [ -n "$CKPT" ]; then rm -f "$WORK/ckpt_out"/*.ckpt; cp "$CKPT" "$WORK/ckpt_out/"; fi
ls -lh "$WORK/ckpt_out" || true

echo "== [8/8] 导出 ONNX 并用《玉门》女高音片段试渲染 $(date -u +%H:%M:%S)"
CKPT_STEP=$(basename "${CKPT:-}" | sed -n 's/.*steps_\([0-9]*\).*/\1/p')
echo "export ckpt step: ${CKPT_STEP:-unknown}"
if [ -n "$CKPT_STEP" ]; then
  python scripts/export.py acoustic --exp "$EXP_NAME" --ckpt "$CKPT_STEP" --out "artifacts/$EXP_NAME" || echo "EXPORT FAILED"
else
  python scripts/export.py acoustic --exp "$EXP_NAME" --out "artifacts/$EXP_NAME" || echo "EXPORT FAILED"
fi
ls -lh "artifacts/$EXP_NAME" || true

cp "$GITHUB_WORKSPACE/experiments/self-trained-voice/build_ds.py" .
cp "$GITHUB_WORKSPACE/experiments/soulx-singer/notes_sop_mv3.json" .
python build_ds.py --notes notes_sop_mv3.json --dict dictionaries/opencpop-pruned.txt --out yumen.ds
if [ -n "$CKPT_STEP" ]; then
  python scripts/infer.py acoustic yumen.ds --exp "$EXP_NAME" --ckpt "$CKPT_STEP" --out out --title yumen-sop-mv3-selftrained || echo "INFER FAILED"
else
  python scripts/infer.py acoustic yumen.ds --exp "$EXP_NAME" --out out --title yumen-sop-mv3-selftrained || echo "INFER FAILED"
fi
ls -lh out || true

cp "$GITHUB_WORKSPACE/experiments/self-trained-voice/config_sv.yaml" "$WORK/config_sv.yaml"
cp "$WORK/config_sv.yaml" "$WORK/config_used.yaml" 2>/dev/null || true
cp configs/sv.yaml "$WORK/config_used.yaml"
cp -r "artifacts/$EXP_NAME" "$WORK/artifacts_$EXP_NAME" 2>/dev/null || true
echo "ALL DONE $(date -u +%H:%M:%S)"

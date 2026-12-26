#!/usr/bin/env bash
# GitHub Actions 上跑 SoulX-Singer 零样本试唱（CPU）。
# 所有输出同时写入 $RUNNER_TEMP/soulx-run/run.log，由 workflow 的后续步骤推到 soulx-output 分支。
set -euo pipefail

WORK="${RUNNER_TEMP:-/tmp}/soulx-run"
mkdir -p "$WORK"
LOG="$WORK/run.log"
exec > >(tee -a "$LOG") 2>&1

echo "== [1/6] 环境"
uname -a; nproc; free -h; df -h / | tail -1
python --version

echo "== [2/6] 安装 CPU torch 与最小依赖"
python -m pip install -q --upgrade pip
python -m pip install -q torch==2.2.0 torchaudio==2.2.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -q "numpy<2" omegaconf soundfile librosa scipy \
  transformers==4.41.2 accelerate tqdm "huggingface_hub[cli]" g2pM
python -c "import torch; print('torch', torch.__version__, 'threads', torch.get_num_threads())"

echo "== [3/6] 克隆 SoulX-Singer"
if [ ! -d "$WORK/SoulX-Singer" ]; then
  git clone --depth 1 https://github.com/Soul-AILab/SoulX-Singer.git "$WORK/SoulX-Singer"
fi
cd "$WORK/SoulX-Singer"

echo "== [4/6] 下载权重 model.pt"
if [ ! -f pretrained_models/SoulX-Singer/model.pt ]; then
  mkdir -p pretrained_models/SoulX-Singer
  hf download Soul-AILab/SoulX-Singer model.pt --local-dir pretrained_models/SoulX-Singer \
    || HF_ENDPOINT=https://hf-mirror.com hf download Soul-AILab/SoulX-Singer model.pt --local-dir pretrained_models/SoulX-Singer
fi
ls -lh pretrained_models/SoulX-Singer/

echo "== [5/6] 准备 prompt 与 target metadata"
python - <<'PY'
import soundfile as sf, librosa
d, sr = sf.read("example/audio/zh_prompt.mp3")
if d.ndim > 1:
    d = d.mean(axis=1)
if sr != 24000:
    d = librosa.resample(d.astype("float32"), orig_sr=sr, target_sr=24000)
sf.write("example/audio/zh_prompt.wav", d, 24000)
print("prompt wav:", d.shape, "sr=24000")
PY
cp "$GITHUB_WORKSPACE/experiments/soulx-singer/notes_sop_mv3.json" .
cp "$GITHUB_WORKSPACE/experiments/soulx-singer/build_meta.py" .
python build_meta.py --notes notes_sop_mv3.json --out target_meta.json
head -c 800 target_meta.json; echo

echo "== [6/6] 推理（CPU，score 控制）"
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
export OMP_NUM_THREADS="$(nproc)"
time python -m cli.inference \
  --device cpu \
  --model_path pretrained_models/SoulX-Singer/model.pt \
  --config soulxsinger/config/soulxsinger.yaml \
  --prompt_wav_path example/audio/zh_prompt.wav \
  --prompt_metadata_path example/audio/zh_prompt.json \
  --target_metadata_path target_meta.json \
  --phoneset_path soulxsinger/utils/phoneme/phone_set.json \
  --save_dir "$WORK/out" \
  --auto_shift --pitch_shift 0 \
  --control "${CONTROL:-score}"

cp "$WORK/out/generated.wav" "$GITHUB_WORKSPACE/yumen-sop-mv3-soulx.wav"
cd "$GITHUB_WORKSPACE"
python - <<'PY'
import soundfile as sf
w, sr = sf.read("yumen-sop-mv3-soulx.wav")
print(f"done: {len(w)/sr:.2f}s @ {sr} Hz, shape={w.shape}")
PY
ls -lh "$GITHUB_WORKSPACE/yumen-sop-mv3-soulx.wav"
echo "ALL DONE"

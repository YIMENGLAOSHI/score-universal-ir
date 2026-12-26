#!/usr/bin/env bash
# SoulX-Singer 零样本歌声合成：在 GitHub Codespaces（CPU）上跑《玉门》第三乐章女高音片段
# 用法：bash experiments/soulx-singer/run_codespace.sh
# 每一步都会把日志推到本仓库的 soulx-output 分支（用 Codespaces 自带的 GITHUB_TOKEN），
# 结束时把 wav 一并推上去，便于外部轮询进度。
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$HOME/soulx-run"
mkdir -p "$WORK"
LOG="$WORK/run.log"
exec > >(tee -a "$LOG") 2>&1

push_out() {
  # $1 = 附加文件（可选）
  if [ -z "${GITHUB_TOKEN:-}" ]; then
    echo "(no GITHUB_TOKEN, skip push)"
    return 0
  fi
  local OUT="$WORK/outbox"
  rm -rf "$OUT" && mkdir -p "$OUT"
  cp "$LOG" "$OUT/run.log"
  if [ -n "${1:-}" ] && [ -f "$1" ]; then cp "$1" "$OUT/"; fi
  (
    cd "$OUT"
    git init -q
    git checkout -q -b soulx-output
    git add -A
    git -c user.name="codespace" -c user.email="codespace@users.noreply.github.com" \
      commit -q -m "SoulX-Singer 进度：$2" || true
    git push -q -f "https://x-access-token:${GITHUB_TOKEN}@github.com/YIMENGLAOSHI/score-universal-ir.git" soulx-output
  ) || { echo "[push] 失败：$2"; return 0; }
  echo "[push] soulx-output ← $2"
}

echo "== [0/7] 环境"
uname -a; nproc; free -h; df -h "$HOME" | tail -1
python3 --version
push_out "" "step0 环境"

echo "== [1/7] clone SoulX-Singer"
if [ ! -d "$WORK/SoulX-Singer" ]; then
  git clone --depth 1 https://github.com/Soul-AILab/SoulX-Singer.git "$WORK/SoulX-Singer"
fi
cd "$WORK/SoulX-Singer"
push_out "" "step1 clone 完成"

echo "== [2/7] python venv + CPU torch"
if [ ! -x "$WORK/venv/bin/python" ]; then
  python3 -m venv "$WORK/venv"
fi
source "$WORK/venv/bin/activate"
python -m pip install -q --upgrade pip
python -m pip install -q torch==2.2.0 torchaudio==2.2.0 \
  --index-url https://download.pytorch.org/whl/cpu
python -c "import torch; print('torch', torch.__version__)"
push_out "" "step2 torch 装好"

echo "== [3/7] 推理所需的最小依赖"
python -m pip install -q "numpy<2" omegaconf soundfile librosa scipy \
  transformers==4.41.2 accelerate tqdm "huggingface_hub[cli]" g2pM
push_out "" "step3 依赖装好"

echo "== [4/7] 下载 SoulX-Singer 权重（model.pt，约 5.6 GB）"
export HF_HUB_ENABLE_HF_TRANSFER=0
if [ ! -f pretrained_models/SoulX-Singer/model.pt ]; then
  hf download Soul-AILab/SoulX-Singer model.pt \
    --local-dir pretrained_models/SoulX-Singer \
    || HF_ENDPOINT=https://hf-mirror.com hf download Soul-AILab/SoulX-Singer model.pt \
       --local-dir pretrained_models/SoulX-Singer
fi
ls -lh pretrained_models/SoulX-Singer/model.pt
push_out "" "step4 权重下载完成"

echo "== [5/7] 准备参考音色与目标 metadata"
if command -v ffmpeg >/dev/null 2>&1; then
  ffmpeg -y -loglevel error -i example/audio/zh_prompt.mp3 -ac 1 -ar 24000 example/audio/zh_prompt.wav
else
  python - <<'PY'
import librosa, soundfile as sf
wav, sr = librosa.load("example/audio/zh_prompt.mp3", sr=24000, mono=True)
sf.write("example/audio/zh_prompt.wav", wav, sr)
print("prompt wav:", wav.shape, sr)
PY
fi
cp "$HERE/notes_sop_mv3.json" "$HERE/build_meta.py" .
python build_meta.py --notes notes_sop_mv3.json --out target_meta.json
push_out "" "step5 metadata 就绪"

echo "== [6/7] 推理（score 控制，CPU，32 步）"
export PYTHONPATH="$PWD:$PYTHONPATH"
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
  --auto_shift \
  --pitch_shift 0 \
  --control score
push_out "" "step6 推理完成"

echo "== [7/7] 输出"
cp "$WORK/out/generated.wav" "$WORK/yumen-sop-mv3-soulx.wav"
python - "$WORK/yumen-sop-mv3-soulx.wav" <<'PY'
import sys, soundfile as sf
w, sr = sf.read(sys.argv[1])
print(f"done: {len(w)/sr:.2f}s @ {sr} Hz")
PY
ls -lh "$WORK/yumen-sop-mv3-soulx.wav"
push_out "$WORK/yumen-sop-mv3-soulx.wav" "step7 完成，附 wav"
echo "ALL DONE"

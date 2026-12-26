#!/usr/bin/env bash
# SoulX-Singer 零样本歌声合成：在 GitHub Codespaces（CPU）上跑《玉门》第三乐章女高音片段
# 用法：bash experiments/soulx-singer/run_codespace.sh
# 结束后会把 wav 和日志推到本仓库的 soulx-output 分支（用 Codespaces 自带的 GITHUB_TOKEN）。
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$HERE/../.." && pwd)"
WORK="$HOME/soulx-run"
mkdir -p "$WORK"
LOG="$WORK/run.log"
exec > >(tee -a "$LOG") 2>&1

echo "== [1/7] clone SoulX-Singer"
if [ ! -d "$WORK/SoulX-Singer" ]; then
  git clone --depth 1 https://github.com/Soul-AILab/SoulX-Singer.git "$WORK/SoulX-Singer"
fi
cd "$WORK/SoulX-Singer"

echo "== [2/7] python venv + CPU torch"
if [ ! -x "$WORK/venv/bin/python" ]; then
  python3 -m venv "$WORK/venv"
fi
source "$WORK/venv/bin/activate"
python -m pip install -q --upgrade pip
python -m pip install -q torch==2.2.0 torchaudio==2.2.0 \
  --index-url https://download.pytorch.org/whl/cpu

echo "== [3/7] 推理所需的最小依赖"
python -m pip install -q "numpy<2" omegaconf soundfile librosa scipy \
  transformers==4.41.2 accelerate tqdm "huggingface_hub[cli]" g2pM

echo "== [4/7] 下载 SoulX-Singer 权重（model.pt，约 5.6 GB）"
export HF_HUB_ENABLE_HF_TRANSFER=0
if [ ! -f pretrained_models/SoulX-Singer/model.pt ]; then
  hf download Soul-AILab/SoulX-Singer model.pt \
    --local-dir pretrained_models/SoulX-Singer \
    || HF_ENDPOINT=https://hf-mirror.com hf download Soul-AILab/SoulX-Singer model.pt \
       --local-dir pretrained_models/SoulX-Singer
fi
ls -lh pretrained_models/SoulX-Singer/model.pt

echo "== [5/7] 准备参考音色与目标 metadata"
# 参考音色用仓库自带中文样例（zh_prompt.mp3 → wav）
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

echo "== [7/7] 输出"
cp "$WORK/out/generated.wav" "$WORK/yumen-sop-mv3-soulx.wav"
python - "$WORK/yumen-sop-mv3-soulx.wav" <<'PY'
import sys, soundfile as sf
w, sr = sf.read(sys.argv[1])
print(f"done: {len(w)/sr:.2f}s @ {sr} Hz")
PY
ls -lh "$WORK/yumen-sop-mv3-soulx.wav"

echo "== 回传结果到 soulx-output 分支"
if [ -n "${GITHUB_TOKEN:-}" ]; then
  OUT="$WORK/outbox"
  rm -rf "$OUT" && mkdir -p "$OUT"
  cp "$WORK/yumen-sop-mv3-soulx.wav" "$OUT/"
  cp "$LOG" "$OUT/run.log"
  cd "$OUT"
  git init -q
  git checkout -q -b soulx-output
  git add -A
  git -c user.name="codespace" -c user.email="codespace@users.noreply.github.com" \
    commit -q -m "SoulX-Singer 试唱：玉门 第三乐章 女高音 293-296 小节"
  git push -f "https://x-access-token:${GITHUB_TOKEN}@github.com/YIMENGLAOSHI/score-universal-ir.git" soulx-output
  echo "pushed soulx-output"
else
  echo "GITHUB_TOKEN 未设置，跳过回传"
fi

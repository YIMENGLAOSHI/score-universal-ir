#!/usr/bin/env bash
# GitHub Actions 上用 OpenUtau 兼容的 DiffSinger 声库（绮萱 Qixuan v2.7.0）+ warble 渲染《玉门》第三乐章 SATB 合唱。
set -euo pipefail

WORK="${RUNNER_TEMP:-/tmp}/ds-run"
mkdir -p "$WORK"
LOG="$WORK/run.log"
exec > >(tee -a "$LOG") 2>&1

echo "== [1/7] 环境"
uname -a; nproc; free -h; df -h / | tail -1
python --version

echo "== [2/7] 安装 warble（DiffSinger 渲染引擎）"
python -m pip install -q --upgrade pip
python -m pip install -q "setuptools<81" soundfile numpy scipy
python -m pip install -q "git+https://github.com/erz0r/warble.git"
warble --help | head -5

echo "== [3/7] 下载绮萱 Qixuan v2.7.0 声库"
mkdir -p "$WORK/banks/qixuan" "$WORK/vocoders"
if [ ! -f "$WORK/bank.zip" ]; then
  curl -fL --retry 3 -o "$WORK/bank.zip" \
    "https://github.com/yqzhishen/qixuan-diffsinger/releases/download/v2.7.0/Qixuan_v2.7.0_DiffSinger_OpenUtau.zip"
fi
ls -lh "$WORK/bank.zip"
unzip -q -o "$WORK/bank.zip" -d "$WORK/banks/qixuan"
echo "--- bank tree"
find "$WORK/banks/qixuan" -maxdepth 3 | head -80
echo "--- candidates"
for d in $(find "$WORK/banks/qixuan" -name dsconfig.yaml | xargs -n1 dirname); do
  echo "candidate: $d"; ls "$d" | head -20
done
BANKDIR=$(find "$WORK/banks/qixuan" -name dsconfig.yaml | xargs -n1 dirname | while read d; do
  if ls "$d" | grep -qi "acoustic"; then echo "$d"; break; fi
done)
if [ -z "$BANKDIR" ]; then
  BANKDIR=$(find "$WORK/banks/qixuan" -name dsconfig.yaml | awk '{print length, $0}' | sort -n | head -1 | cut -d' ' -f2- | xargs dirname)
fi
echo "BANKDIR=$BANKDIR"
ls -la "$BANKDIR" | head -30

echo "== [4/7] 下载社区声码器 pc_nsf_hifigan 44.1k 2025.02（OpenUtau 依赖包 .oudep = zip，内含 vocoder.yaml + onnx）"
VOCNAME="pc_nsf_hifigan_44.1k_hop512_128bin_2025.02"
VOCDIR="$WORK/vocoders/$VOCNAME"
mkdir -p "$VOCDIR"
if [ ! -f "$WORK/voc.oudep" ]; then
  curl -fL --retry 3 -o "$WORK/voc.oudep" \
    "https://github.com/openvpi/vocoders/releases/download/pc-nsf-hifigan-44.1k-hop512-128bin-2025.02/pc_nsf_hifigan_44.1k_hop512_128bin_2025.02.oudep"
fi
unzip -q -o "$WORK/voc.oudep" -d "$VOCDIR"
echo "--- oudep contents"
find "$VOCDIR" -maxdepth 3 -type f | head -20
# 若 onnx 在子目录里，摊平到 VOCDIR 根
ONNX=$(find "$VOCDIR" -name "*.onnx" | head -1)
if [ -n "$ONNX" ] && [ "$(dirname "$ONNX")" != "$VOCDIR" ]; then
  cp "$ONNX" "$VOCDIR/$(basename "$ONNX")"
  ONNX="$VOCDIR/$(basename "$ONNX")"
fi
if [ -z "$ONNX" ]; then echo "NO ONNX IN OUDEP"; exit 1; fi
if [ ! -f "$VOCDIR/vocoder.yaml" ]; then
  echo "no vocoder.yaml, generating for $(basename "$ONNX")"
  cat > "$VOCDIR/vocoder.yaml" <<EOF
name: $VOCNAME
model: $(basename "$ONNX")
sample_rate: 44100
hop_size: 512
win_size: 2048
fft_size: 2048
num_mel_bins: 128
mel_fmin: 40.0
mel_fmax: 16000.0
mel_base: e
mel_scale: slaney
EOF
fi
echo "--- vocoder.yaml"
cat "$VOCDIR/vocoder.yaml"
ls -lh "$VOCDIR"
python - <<'PY2'
import glob, os, onnxruntime as ort
for f in glob.glob(os.environ["RUNNER_TEMP"] + "/ds-run/vocoders/*/*.onnx"):
    s = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
    print(f, [(i.name, i.shape) for i in s.get_inputs()], [(o.name, o.shape) for o in s.get_outputs()])
PY2

echo "== [5/7] 生成声库清单（绝对路径）并自检中间层"
cd "$GITHUB_WORKSPACE"
sed "s#banks/qixuan/Qixuan_v2.7.0_DiffSinger_OpenUtau#$BANKDIR#" \
  experiments/diffsinger-choir/voices.json > "$WORK/voices.json"
cat "$WORK/voices.json"
export WARBLE_BANKS="$WORK/banks"
export WARBLE_VOCODERS="$WORK/vocoders"
warble banks || true
warble probe --check "$BANKDIR" | head -c 2500 || true
python -m scoreir.singers list
python -m scoreir.singers emit artifacts/yumen/score.txt --part sop \
  --voices "$WORK/voices.json" --voice qixuan-v2.7 --out "$WORK/sop_check.txt"
head -20 "$WORK/sop_check.txt"

echo "== [6/7] 渲染四个声部（ScoreIR → 中间层 → 绮萱声库，CPU，32 步）"
mkdir -p "$WORK/out"
declare -A SHIFT=( [sop]=0 [alt]=0 [ten]=45 [bs]=70 )
declare -A TRANS=( [sop]=0 [alt]=0 [ten]=0 [bs]=0 )
for p in sop alt ten bs; do
  echo "--- sing $p  $(date -u +%H:%M:%S)"
  time python -m scoreir.singers render artifacts/yumen/score.txt --part "$p" \
    --voices "$WORK/voices.json" --voice qixuan-v2.7 \
    --out "$WORK/out/$p.wav" --steps 32 --seed 1 \
    --gender-shift "${SHIFT[$p]}" --transpose "${TRANS[$p]}" \
    --workdir "$WORK/wd_$p" || { echo "SING FAILED $p"; exit 1; }
  ls -lh "$WORK/out/$p.wav" || true
done

echo "== [7/7] 汇总分轨"
mkdir -p "$GITHUB_WORKSPACE/deliver"
cp "$WORK/out"/*.wav "$GITHUB_WORKSPACE/deliver/" 2>/dev/null || true
ls -lh "$GITHUB_WORKSPACE/deliver"
echo "ALL DONE"

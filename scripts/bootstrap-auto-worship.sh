#!/bin/zsh
set -euo pipefail

project_root="${0:A:h:h}"
local_ai_root="$project_root/local-ai"
uv_bin="${UV_BIN:-$HOME/.local/bin/uv}"
uv_cache="${UV_CACHE_DIR:-/private/tmp/worship-auto-uv-cache}"

if [[ ! -x "$uv_bin" ]]; then
  echo "Không tìm thấy uv tại $uv_bin"
  exit 1
fi

cd "$project_root"
UV_CACHE_DIR="$uv_cache" "$uv_bin" venv --python 3.12 "$local_ai_root/.venv"
UV_CACHE_DIR="$uv_cache" "$uv_bin" pip install \
  --python "$local_ai_root/.venv/bin/python" \
  -r "$local_ai_root/requirements.txt"

HF_HUB_DISABLE_XET=1 "$local_ai_root/.venv/bin/hf" download \
  mlx-community/whisper-large-v3-turbo \
  --local-dir "$local_ai_root/models/whisper-large-v3-turbo"

HF_HUB_DISABLE_XET=1 "$local_ai_root/.venv/bin/hf" download \
  mlx-community/whisper-small-mlx-q4 \
  --local-dir "$local_ai_root/models/whisper-small-mlx-q4"

qwen_source="$local_ai_root/models/qwen3-asr-1.7b-lyrics-viet"
qwen_mlx="$local_ai_root/models/qwen3-asr-1.7b-lyrics-viet-mlx-8bit"

qwen_downloaded=0
for attempt in 1 2 3 4 5; do
  if HF_HUB_DISABLE_XET=1 HF_HUB_DOWNLOAD_TIMEOUT=120 \
    "$local_ai_root/.venv/bin/hf" download \
      sunbv56/Qwen3-ASR-1.7B-Lyrics-Viet \
      --exclude model.safetensors \
      --local-dir "$qwen_source"; then
    qwen_downloaded=1
    break
  fi
  echo "Tải Qwen bị ngắt (lần $attempt/5), đang tiếp tục từ phần đã có..."
done

if [[ "$qwen_downloaded" != "1" ]]; then
  echo "Không thể tải đủ Qwen Lyrics-Viet sau 5 lần thử."
  exit 1
fi

"$local_ai_root/.venv/bin/python" "$project_root/scripts/download-qwen-viet.py" \
  --output "$qwen_source/model.safetensors" \
  --workers 8 \
  --chunk-mib 8

if [[ ! -f "$qwen_mlx/weights.safetensors" ]]; then
  "$local_ai_root/.venv/bin/python" "$project_root/scripts/convert-qwen-viet-mlx.py" \
    --model "$qwen_source" \
    --output-dir "$qwen_mlx" \
    --bits 8 \
    --group-size 64
fi

echo "Auto Worship local đã sẵn sàng."

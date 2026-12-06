#!/usr/bin/env bash
# Download the pinned Kokoro model files and verify their SHA-256 hashes.
# The build also re-checks the hashes before loading (src/audiobook/render.py).
set -euo pipefail

BASE="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
DIR="${1:-models}"
mkdir -p "$DIR"

fetch() {
  local name="$1" sum="$2"
  if [ ! -f "$DIR/$name" ]; then
    curl --fail --location --proto '=https' --tlsv1.2 -o "$DIR/$name.part" "$BASE/$name"
    mv "$DIR/$name.part" "$DIR/$name"
  fi
  echo "$sum  $DIR/$name" | sha256sum --check --strict
}

fetch kokoro-v1.0.int8.onnx 6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb
fetch voices-v1.0.bin       bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d

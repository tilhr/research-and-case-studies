#!/usr/bin/env bash
# Fetch pinned build inputs before the offline narration render.
set -euo pipefail
dir=${1:?Usage: bash scripts/paper-reader/prepare_narrator.sh /absolute/build-cache}
[[ "$dir" = /* ]] || { printf '%s\n' "Narrator directory must be absolute" >&2; exit 2; }
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$dir/models"
python="${PROVENLOOM_BUILD_PYTHON:-/usr/bin/python3}"
"$python" -c 'import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else "Narrator setup needs Python 3.12")'
"$python" -m venv "$dir/venv"
"$dir/venv/bin/python" -m pip install --disable-pip-version-check --require-hashes \
  --index-url https://pypi.org/simple --only-binary=:all: -r "$source_dir/narrator-requirements.txt"
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get_model() {
  local name=$1 hash=$2
  curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    --connect-timeout 10 --max-time 120 --retry 2 "$base/$name" -o "$dir/models/$name.tmp"
  printf '%s  %s\n' "$hash" "$dir/models/$name.tmp" | sha256sum --status -c -
  mv -- "$dir/models/$name.tmp" "$dir/models/$name"
}
get_model kokoro-v1.0.int8.onnx 6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb
get_model voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d
if [[ -n "${GITHUB_ENV:-}" ]]; then
  printf 'PROVENLOOM_NARRATOR_PYTHON=%s\nPROVENLOOM_NARRATOR_MODEL=%s\n' \
    "$dir/venv/bin/python" "$dir/models" >> "$GITHUB_ENV"
fi

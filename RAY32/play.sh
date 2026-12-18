#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
if ! command -v stella >/dev/null; then
  echo "Stella is not on PATH. Install it with: sudo apt install stella" >&2
  exit 1
fi
bash "$ROOT/build.sh"
exec stella "$ROOT/examples/cripta/build/CRIPTA_2600_16K.bin"

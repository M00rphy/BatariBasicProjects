#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PROJECT="$(realpath "${1:-$ROOT/examples/cripta}")"
OUT="$(realpath -m "${OUT_DIR:-$PROJECT/build}")"
mkdir -p "$OUT"
# Explicit override; otherwise prefer the project-local pinned installation.
TC="${RAY32_TOOLCHAIN:-}"
if [[ -z "$TC" && -f "$ROOT/.toolchain/bb-1.9/2600basic.wasm" ]]; then
  TC="$ROOT/.toolchain/bb-1.9"
fi
if [[ -z "$TC" ]]; then TC="${BB_TOOLCHAIN:-${bB:-}}"; fi
if [[ -z "$TC" && -f "$ROOT/../../toolchain/2600basic.wasm" ]]; then
  TC="$ROOT/../../toolchain"
fi
if [[ -n "$TC" ]]; then TC="$(realpath "$TC")"; fi
if [[ -n "$TC" && -f "$TC/2600basic.wasm" ]]; then
  # Use the release's WASM executables and a local WASI runner, or wasmtime.
  if command -v wasmtime >/dev/null && [[ "${RAY32_NODE_WASI:-0}" != 1 ]]; then
    RUN=(wasmtime run --dir=. --dir="$TC")
  else
    if ! command -v node >/dev/null; then
      echo "RAY32: Node.js or Wasmtime is required. Run bash $ROOT/setup.sh --install-deps." >&2
      exit 1
    fi
    RUN=(node --no-warnings "$ROOT/tools/wasi-run.cjs")
  fi
  PRE=("${RUN[@]}" "$TC/preprocess.wasm")
  BB=("${RUN[@]}" "$TC/2600basic.wasm" -i "$TC")
  ASSEMBLER=("${RUN[@]}" "$TC/dasm.wasm")
else
  if [[ -n "$TC" ]]; then
    PRE=("$TC/preprocess")
    BB=("$TC/2600basic" -i "$TC")
  else
    PRE=(preprocess)
    BB=(2600basic)
  fi
  ASSEMBLER=(dasm)
fi
if [[ -n "${DASM:-}" ]]; then ASSEMBLER=("$DASM"); fi
# Never edit bB/includes or a different project's generated files.
cp "$ROOT"/kernel/*.inc "$ROOT/kernel/ray32.asm" "$OUT/"
cp "$PROJECT"/{raydata0,raydata1,radar,gamedata,sprites}.inc "$OUT/"
cd "$OUT"
"${PRE[@]}" < "$PROJECT/game.bas" | "${BB[@]}" > game.bas.generated.asm
# The stock compiler's ROM space report is not used by our custom linker.
sed -i.bak 's/^ECHOFIRST = 1/ECHOFIRST SET 1/' game.bas.generated.asm
rm -f game.bas.generated.asm.bak
"${ASSEMBLER[@]}" ray32.asm -I"$OUT" -f3 -v1 -lcripta.lst -scripta.sym -oCRIPTA_2600_16K.bin
test "$(wc -c < CRIPTA_2600_16K.bin)" -eq 16384

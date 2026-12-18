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
  POST=("${RUN[@]}" "$TC/postprocess.wasm" -i "$TC")
  ASSEMBLER=("${RUN[@]}" "$TC/dasm.wasm")
else
  if [[ -n "$TC" ]]; then
    PRE=("$TC/preprocess")
    BB=("$TC/2600basic" -i "$TC")
    POST=("$TC/postprocess" -i "$TC")
  else
    PRE=(preprocess)
    BB=(2600basic)
    POST=(postprocess)
  fi
  ASSEMBLER=(dasm)
fi
if [[ -n "${DASM:-}" ]]; then ASSEMBLER=("$DASM"); fi
# The same standard preprocessing, compilation and postprocessing used by
# Atari Dev Studio. A staging directory simply keeps generated files out of source.
cp "$PROJECT/game.bas" "$PROJECT/ray32.inc" "$OUT/"
if [[ -f "$PROJECT/ray32.asm" ]]; then cp "$PROJECT/ray32.asm" "$OUT/"; fi
if [[ -d "$PROJECT/ray32" ]]; then cp -a "$PROJECT/ray32" "$OUT/"; fi
for asset in raydata0.inc raydata1.inc radar.inc gamedata.inc sprites.inc; do
  if [[ -f "$PROJECT/$asset" ]]; then cp "$PROJECT/$asset" "$OUT/"; fi
done
cd "$OUT"
"${PRE[@]}" < game.bas | "${BB[@]}" > bB.asm
"${POST[@]}" > game.bas.asm
INCLUDES=(-I"$OUT")
if [[ -n "$TC" ]]; then INCLUDES+=(-I"$TC/includes"); fi
"${ASSEMBLER[@]}" game.bas.asm "${INCLUDES[@]}" -f3 -v1 -R -lgame.bas.lst -p20 -sgame.bas.sym -ogame.bas.bin
test "$(wc -c < game.bas.bin)" -eq 16384
# Retain the convenient reference filename used by existing tests and launcher.
cp game.bas.bin CRIPTA_2600_16K.bin

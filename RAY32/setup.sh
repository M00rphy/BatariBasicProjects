#!/usr/bin/env bash
# Install a pinned RAY32-only bB/DASM toolchain; leave other bB kernels alone.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
CACHE="$ROOT/.toolchain"
TC="$CACHE/bb-1.9"
ARCHIVE_URL="https://github.com/batari-Basic/batari-Basic/releases/download/v1.9/bB-1.9-wasm.tar.gz"
ARCHIVE_SHA="f6042c6e2318f8a272cabb2a8838d15372309075ef876aa19999ffaa8875c5eb"
INSTALL_DEPS=0
TOOLCHAIN_ONLY=0
case "${1:-}" in
  "") ;;
  --install-deps) INSTALL_DEPS=1 ;;
  --toolchain-only) TOOLCHAIN_ONLY=1 ;;
  -h|--help) echo "Usage: bash setup.sh [--toolchain-only] [--install-deps]  (--toolchain-only: just download the pinned batari Basic into .toolchain/ for tools/ray32.py; --install-deps: optional Debian/Ubuntu/Pop!_OS packages)"; exit 0 ;;
  *) echo "Unknown option: $1" >&2; exit 2 ;;
esac
if (( INSTALL_DEPS )); then
  if ! command -v apt-get >/dev/null; then
    echo "--install-deps requires Debian/Ubuntu/Pop!_OS." >&2
    exit 1
  fi
  packages=()
  command -v curl >/dev/null || packages+=(curl ca-certificates)
  if ! command -v wasmtime >/dev/null && ! command -v node >/dev/null; then packages+=(nodejs); fi
  command -v python3 >/dev/null || packages+=(python3)
  command -v stella >/dev/null || packages+=(stella)
  if (( ${#packages[@]} )); then
    printf 'Packages to install: %s\n' "${packages[*]}"
    admin=()
    if (( EUID != 0 )); then admin=(sudo); fi
    "${admin[@]}" apt-get update
    "${admin[@]}" apt-get install "${packages[@]}"
  fi
fi
if ! command -v node >/dev/null && ! command -v wasmtime >/dev/null; then
  echo "Install Node.js or Wasmtime, or use bash setup.sh --install-deps." >&2
  exit 1
fi
for dependency in tar sha256sum; do
  command -v "$dependency" >/dev/null || { echo "Missing dependency: $dependency" >&2; exit 1; }
done
mkdir -p "$CACHE"
valid_install() {
  local f
  for f in preprocess.wasm 2600basic.wasm postprocess.wasm dasm.wasm includes; do
    [[ -e "$TC/$f" ]] || return 1
  done
  [[ -f "$TC/.release-sha256" ]] && [[ "$(cat "$TC/.release-sha256")" == "$ARCHIVE_SHA" ]]
}
if ! valid_install; then
  command -v curl >/dev/null || { echo "Install curl, or use --install-deps." >&2; exit 1; }
  tmp="$(mktemp -d "$CACHE/.install.XXXXXX")"
  trap 'rm -rf -- "$tmp"' EXIT
  echo "Downloading pinned batari Basic 1.9 (with DASM)..."
  curl --fail --location --retry 3 --output "$tmp/bb.tar.gz" "$ARCHIVE_URL"
  printf '%s  %s\n' "$ARCHIVE_SHA" "$tmp/bb.tar.gz" | sha256sum -c -
  mkdir -p "$tmp/bb"
  tar -xzf "$tmp/bb.tar.gz" -C "$tmp/bb" --strip-components=1
  for f in preprocess.wasm 2600basic.wasm postprocess.wasm dasm.wasm; do
    [[ -f "$tmp/bb/$f" ]] || { echo "Release missing $f" >&2; exit 1; }
  done
  [[ -d "$tmp/bb/includes" ]] || { echo "Release missing includes" >&2; exit 1; }
  printf '%s\n' "$ARCHIVE_SHA" > "$tmp/bb/.release-sha256"
  if [[ -e "$TC" ]]; then
    # Retain an incomplete or customized prior installation instead of deleting it.
    backup="$(mktemp -d "$CACHE/.backup.XXXXXX")"
    mv "$TC" "$backup/bb-1.9"
    printf 'Previous installation kept at %s\n' "$backup/bb-1.9"
  fi
  mv "$tmp/bb" "$TC"
else
  echo "Using the existing project-local batari Basic 1.9 installation."
fi
if (( TOOLCHAIN_ONLY )); then
  command -v wasmtime >/dev/null || echo "NOTE: the compiler runs on Wasmtime, which is not installed yet: curl https://wasmtime.dev/install.sh -sSf | bash"
  echo "batari Basic 1.9 is ready in $TC"
  echo "tools/ray32.py finds it by itself:  python3 tools/ray32.py games/wood/WooD.r32 --build --run"
  exit 0
fi
# Force the tested local toolchain only for this build; ignore stale global bB/DASM settings.
env -u DASM RAY32_TOOLCHAIN="$TC" bash "$ROOT/build.sh"
ROM="$ROOT/examples/cripta/build/CRIPTA_2600_16K.bin"
echo "ROM: $ROM"
sha256sum "$ROM"
if cmp -s "$ROM" "$ROOT/dist/CRIPTA_2600_16K.bin"; then
  echo "PASS: ROM matches the checked-in reference byte-for-byte."
else
  echo "NOTE: ROM differs from the reference (expected if the game/kernel was edited)."
fi
if command -v stella >/dev/null; then
  echo "Stella is ready. Run: bash '$ROOT/play.sh'"
else
  echo "Build is ready. To install Stella: sudo apt install stella"
  echo "Then run: bash '$ROOT/play.sh'"
fi

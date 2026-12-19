#!/usr/bin/env bash
# Build a game and run it in Stella:  bash play.sh [game.r32]   (default: WooD)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
exec python3 "$ROOT/tools/ray32.py" "${1:-$ROOT/games/wood/game.r32}" --build --run

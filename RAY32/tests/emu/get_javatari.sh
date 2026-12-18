#!/usr/bin/env bash
# Download the Javatari emulator core (AGPL-3.0, so it is fetched, not bundled) into RAY32/.toolchain/javatari.
# The emulator tests in tests/emu use it as a library; nothing of it is copied into this repository.
set -euo pipefail
DEST="$(cd "$(dirname "$0")/../.." && pwd)/.toolchain/javatari"
REV=f954960ddfbd8b8645de447bc7dc7a1eda066877
if [ -d "$DEST/src/main/atari" ]; then echo "javatari already in $DEST"; exit 0; fi
mkdir -p "$(dirname "$DEST")"
git clone -q https://github.com/ppeccin/javatari.js.git "$DEST"
git -C "$DEST" checkout -q "$REV"
echo "javatari $REV installed in $DEST"

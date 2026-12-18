#!/usr/bin/env python3
"""Download the Javatari emulator core (AGPL-3.0, so it is fetched, not bundled) into RAY32/.toolchain/javatari.
The emulator tests in tests/emu use it as a library; nothing of it is copied into this repository.
Pure Python standard library (no git needed): works on Windows, macOS and Linux.   python3 tests/emu/get_javatari.py"""
import io, shutil, sys, urllib.request, zipfile
from pathlib import Path
REV = "f954960ddfbd8b8645de447bc7dc7a1eda066877"
DEST = Path(__file__).resolve().parent.parent.parent / ".toolchain" / "javatari"
if (DEST / "src" / "main" / "atari").exists(): sys.exit(f"javatari already in {DEST}")
data = urllib.request.urlopen(f"https://codeload.github.com/ppeccin/javatari.js/zip/{REV}", timeout=120).read()
with zipfile.ZipFile(io.BytesIO(data)) as z:
    names = z.namelist(); top = names[0].split("/")[0]
    if any(".." in Path(n).parts or n.startswith("/") for n in names): sys.exit("unexpected entry in the archive")
    if DEST.exists(): shutil.rmtree(DEST)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    z.extractall(DEST.parent)
(DEST.parent / top).rename(DEST)
print(f"javatari {REV} installed in {DEST}")

#!/usr/bin/env python3
"""Download the pinned batari Basic 1.9 (with DASM) into RAY32/.toolchain/ so that tools/ray32.py finds it.
Pure Python 3 standard library: works the same on Windows, macOS and Linux.

    python3 tools/install_toolchain.py          (Windows: py tools\\install_toolchain.py)
    python3 tools/install_toolchain.py --dest FOLDER

The compiler itself runs on Wasmtime; this script tells you how to install it if it is missing.
"""
import hashlib, io, os, shutil, sys, tarfile, tempfile, urllib.request
from pathlib import Path

URL = "https://github.com/batari-Basic/batari-Basic/releases/download/v1.9/bB-1.9-wasm.tar.gz"
SHA256 = "f6042c6e2318f8a272cabb2a8838d15372309075ef876aa19999ffaa8875c5eb"   # same archive as setup.sh
ROOT = Path(__file__).resolve().parent.parent
NEEDED = ("preprocess.wasm", "2600basic.wasm", "postprocess.wasm", "dasm.wasm", "includes")

def main():
    dest = Path(sys.argv[sys.argv.index("--dest") + 1]) if "--dest" in sys.argv else ROOT / ".toolchain" / "bb-1.9"
    if all((dest / n).exists() for n in NEEDED) and (dest / ".release-sha256").exists() and (dest / ".release-sha256").read_text(encoding="utf-8").strip() == SHA256:
        print(f"batari Basic 1.9 is already installed in {dest}")
    else:
        print("Downloading batari Basic 1.9 ...")
        data = urllib.request.urlopen(URL, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != SHA256: sys.exit("The downloaded file does not match the expected SHA-256; refusing to install it.")
        with tempfile.TemporaryDirectory() as tmp:
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
                for m in t.getmembers():       # no path tricks: only plain files and folders inside the archive
                    if m.name.startswith(("/", "..")) or ".." in Path(m.name).parts or not (m.isfile() or m.isdir()): sys.exit("unexpected entry in the archive: " + m.name)
                t.extractall(tmp)
            top = [p for p in Path(tmp).iterdir() if p.is_dir()]
            src = top[0] if len(top) == 1 else Path(tmp)
            missing = [n for n in NEEDED if not (src / n).exists()]
            if missing: sys.exit("the release does not contain: " + ", ".join(missing))
            if dest.exists(): shutil.rmtree(dest)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dest)
            with open(dest / ".release-sha256", "w", encoding="utf-8", newline="\n") as f: f.write(SHA256 + "\n")
        print(f"batari Basic 1.9 installed in {dest}")
    if shutil.which("wasmtime"):
        print("Wasmtime found: " + shutil.which("wasmtime"))
    else:
        print("\nNOTE: the compiler runs on Wasmtime, which was not found on your PATH. Install it:")
        print("  Linux / macOS:  curl https://wasmtime.dev/install.sh -sSf | bash")
        print("  Windows:        winget install BytecodeAlliance.Wasmtime      (or the installer from https://wasmtime.dev)")
    print("\nNext:  python3 tools/ray32.py prototype/cripta_3d/game.r32 --build --run")

if __name__ == "__main__":
    main()

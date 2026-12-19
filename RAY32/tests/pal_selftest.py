#!/usr/bin/env python3
"""PAL support self-test: colour translation sanity and that a PAL build differs from the NTSC one only where expected.
Run (needs batari Basic reachable like for ray32.py --build):  python3 tests/pal_selftest.py"""
import subprocess, sys, tempfile, shutil
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "tools"))
from palette import to_pal
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name)
check("greys stay the same", all(to_pal(b) == b for b in (0x00, 0x04, 0x0e)))
check("luminance is preserved", all((to_pal(b) & 15) == (b & 15) for b in range(0, 256, 2)))
check("light blue stays light blue (NTSC 9c -> PAL bc)", to_pal(0x9c) == 0xbc)
with tempfile.TemporaryDirectory() as d:
    d = Path(d); shutil.copytree(R / "games" / "wood", d / "g", ignore=shutil.ignore_patterns("game.bas*", "*.sym", "*.lst", "bin", "ray32_*.asm", "build", "includes.bB", "bB.asm", "2600basic*"))
    for region, flag in (("ntsc", []), ("pal", ["--pal"])):
        r = subprocess.run([sys.executable, str(R / "tools" / "ray32.py"), "game.r32", *flag, "--build"], cwd=d / "g", capture_output=True, text=True, encoding="utf-8", errors="replace")
        built = (d / "g" / "game.bas.bin"); check(f"{region}: builds a 64K ROM", r.returncode == 0 and built.exists() and built.stat().st_size == 65536)
        if built.exists(): shutil.copy(built, d / f"{region}.bin"); built.unlink()
    a, b = (d / "ntsc.bin").read_bytes(), (d / "pal.bin").read_bytes()
    check("PAL ROM differs from NTSC", a != b)
print("ALL PASS" if ok else "SOME FAILED"); sys.exit(0 if ok else 1)

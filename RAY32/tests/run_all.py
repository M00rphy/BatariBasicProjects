#!/usr/bin/env python3
"""Run every RAY32 check with one command:  python3 tests/run_all.py [--quick]

  1. Python self-tests (music tool, PAL colours + NTSC/PAL builds)
  2. builds prototype/cripta_3d for NTSC and PAL and plays each in a headless emulator (tests/emu)
  3. drives both browser editors in headless Chrome (skipped if Chrome or Node 22+ is missing)
--quick skips the browser tests. Needs batari Basic (see docs/GETTING_STARTED.md) and, for step 2, `bash tests/emu/get_javatari.sh` once.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent
results = []

def run(name, cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    results.append((name, p.returncode == 0))
    print(("PASS  " if p.returncode == 0 else "FAIL  ") + name)
    if p.returncode != 0: print("      " + "\n      ".join(out.splitlines()[-12:]))
    return p.returncode == 0

def skip(name, why): results.append((name, None)); print(f"SKIP  {name} ({why})")

run("music tool self-test", [sys.executable, str(R / "tests" / "music_selftest.py")])
run("PAL colours and builds self-test", [sys.executable, str(R / "tests" / "pal_selftest.py")])

node = shutil.which("node")
if not node: skip("emulator tests", "node not found")
elif not (R / ".toolchain" / "javatari" / "src" / "main").exists(): skip("emulator tests", "run: bash tests/emu/get_javatari.sh")
else:
    with tempfile.TemporaryDirectory() as d:
        for region, flag in (("NTSC", []), ("PAL", ["--pal"])):
            g = Path(d) / region; shutil.copytree(R / "prototype" / "cripta_3d", g, ignore=shutil.ignore_patterns("game.bas*", "*.sym", "*.lst", "bin", "ray32_*.asm", "includes.bB", "bB.asm", "2600basic*"))
            if run(f"cripta_3d builds ({region})", [sys.executable, str(R / "tools" / "ray32.py"), "game.r32", *flag, "--build"], cwd=g):
                env = dict(os.environ, ROM=str(g / "game.bas.bin"), SYM=str(g / "game.bas.sym"), STD=region)
                run(f"cripta_3d plays correctly in the emulator ({region})", [node, str(R / "tests" / "emu" / "cripta_test.cjs")], env=env)

chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
if "--quick" in sys.argv: skip("browser editor tests", "--quick")
elif not (node and chrome): skip("browser editor tests", "needs Node 22+ and Chrome/Chromium")
else:
    with tempfile.TemporaryDirectory() as d:
        run("level editor in Chrome", [node, str(R / "tests" / "level_editor_browser_test.cjs"), str(R / "tools" / "level_editor.html"), str(R / "prototype" / "cripta_3d" / "game.r32"), f"{d}/l.r32", f"{d}/l.png"])
        run("music editor in Chrome", [node, str(R / "tests" / "music_editor_browser_test.cjs"), str(R / "tools" / "music_editor.html"), f"{d}/m.r32m", f"{d}/m.png"])

bad = [n for n, ok in results if ok is False]
print(f"\n{sum(1 for _, ok in results if ok)} passed, {len(bad)} failed, {sum(1 for _, ok in results if ok is None)} skipped")
sys.exit(1 if bad else 0)

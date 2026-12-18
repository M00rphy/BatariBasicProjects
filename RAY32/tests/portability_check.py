#!/usr/bin/env python3
"""Static check that the tools do not depend on the operating system (Windows / macOS / Linux).
Fails on: text files read or written without an explicit encoding, shell=True, hard-coded /tmp or home paths,
bash/sh-only invocations, `which`/`cp`/`rm` shelled out. Run:  python3 tests/portability_check.py"""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
FILES = [p for d in ("tools", "tests") for p in sorted((R / d).glob("*.py")) if p.name != "portability_check.py"]
RULES = [
    (r"\.read_text\(\s*\)", "read_text() without encoding= (Windows would use cp1252)"),
    (r"\.write_text\(", "write_text() (use the _w helper: UTF-8 and LF)"),
    (r"shell\s*=\s*True", "shell=True"),
    (r"[\"'](/tmp|/home|/usr|/opt)[/\"']", "hard-coded Unix path"),
    (r"\[\s*[\"'](cp|rm|mv|cat|ls|grep|sed|which|bash)[\"']", "shelling out to a Unix tool"),
]
bad = 0
for p in FILES:
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        code = line.split("#", 1)[0]
        if "portability-ok" in line: continue
        for m in re.finditer(r"(?<![\w.])open\(([^()]*)\)", code):       # builtin open(): needs encoding= or a binary mode
            if not re.search(r"encoding|[\"'][rwa]b[\"']", m.group(1)): bad += 1; print(f"{p.relative_to(R)}:{n}: open() without encoding= or a binary mode\n    {line.strip()[:140]}")
        for rx, msg in RULES:
            if re.search(rx, code):
                if "wave.open" in code or "Image.open" in code or "def _w" in code: continue
                bad += 1; print(f"{p.relative_to(R)}:{n}: {msg}\n    {line.strip()[:140]}")
print("portability check: " + ("FAILED (%d)" % bad if bad else "OK (%d files)" % len(FILES)))
sys.exit(1 if bad else 0)

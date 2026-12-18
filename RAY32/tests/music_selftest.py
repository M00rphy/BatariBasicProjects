#!/usr/bin/env python3
"""Self-test of tools/r32music.py: text parsing, MIDI import, pitch fitting, event building. Run: python3 tests/music_selftest.py"""
import struct, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import r32music as m

ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

s = m.parse_text("tempo 120\nv0: C5/4 D5/4 r/4 E5/2\nv1: C3/1\n")
ev, rep = m.compile_song(s)
check("5 beats at 120 bpm = 150 frames", sum(d for d, _ in ev) == 150)
check("rest is silent", any(st[0] == (0, 0, 0) for d, st in ev))
check("note number C4 is 60, A4 is 69", m.note_number("C4") == 60 and m.note_number("A4") == 69)
c, t, f = m.fit_note(69, (4, 12)); check("A4 fits within 40 cents", abs(c) < 40)
rs, _ = m.compile_song(m.parse_text("tempo 120\nv0: E5/4 E5/4\n"))
check("repeated note is re-struck (separate steps)", len(rs) >= 2 and rs[0][1] == rs[1][1] or len(rs) >= 3)
long, _ = m.compile_song(m.parse_text("tempo 40\nv0: C5/1 C5/1\n"))
check("no step longer than 255 frames", all(d <= 255 for d, _ in long))
code = m.bb_code(ev, "T", "a", False, True, False)
check("bB code has the three entry points", all(k in code for k in ("TInit", "TTick", "TStop")))
try:
    m.bb_code([(10, ((8, 4, 20), (0, 0, 0)))] * 40, "T", "a", False, True, True); refused = False
except SystemExit: refused = True
check("--data variant refuses more than 255 bytes", refused)

def vlq(n):
    b = [n & 0x7f]; n >>= 7
    while n: b.append((n & 0x7f) | 0x80); n >>= 7
    return bytes(reversed(b))
def track(evts):
    d = b""; last = 0
    for t, msg in sorted(evts, key=lambda e: e[0]): d += vlq(t - last) + msg; last = t
    d += vlq(0) + b"\xff\x2f\x00"; return b"MTrk" + struct.pack(">I", len(d)) + d
mel = []; t = 0
for p in (72, 74, 76, 77):
    mel += [(t, bytes([0x90, p, 90])), (t + 400, bytes([0x80, p, 0]))]; t += 480
bass = [(0, bytes([0x91, 48, 70])), (1900, bytes([0x81, 48, 0]))]
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "t.mid"
    f.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, 3, 480) + track([(0, b"\xff\x51\x03" + (500000).to_bytes(3, "big"))]) + track(mel) + track(bass))
    ms = m.song_from_midi(f)
    check("MIDI: melody has 4 notes, bass 1", len(ms.notes[0]) == 4 and len(ms.notes[1]) == 1)
    check("MIDI: first note is C5 (72) at frame 0, 1 beat = 30 frames", ms.notes[0][0][2] == 72 and ms.notes[0][1][0] == 30)
g = m.compile_grid(m.parse_text("tempo 120\ntone0 4\ntone1 12\nv0: C5/4 C5/4 r/4 E5/4\nv1: C3/1\n"), 6)
check("grid: 4 beats at 6-frame steps = 20 steps, one byte per step and voice", g["n"] == 20 and len(g["d0"]) == 20 and len(g["d1"]) == 20)
check("grid: repeated note is not tied on its first step, tied after", g["d0"][0] & 0x20 == 0 and g["d0"][1] & 0x20 and g["d0"][5] & 0x20 == 0)
check("grid: rest is 0", g["d0"][10] == 0)
check("grid asm has the player entry points", all(k in m.grid_asm(g) for k in ("R32_MusicTick", "R32_MusicInit", "R32_MData1")))
print("ALL PASS" if ok else "SOME FAILED"); sys.exit(0 if ok else 1)

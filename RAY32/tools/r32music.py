#!/usr/bin/env python3
"""r32music.py -- songs for the Atari 2600 without visualbB: a text song or a real MIDI file -> batari Basic code.

  python3 r32music.py song.r32m                     text song  -> song.music.bas  (data + player, paste/include in your bB code)
  python3 r32music.py tune.mid                      MIDI file  -> tune.music.bas  (2 voices, fitted to what the TIA can play)
  python3 r32music.py tune.mid --to-text            MIDI file  -> tune.r32m       (edit it by hand or in music_editor.html)
  python3 r32music.py song.r32m --play song.wav     render a WAV preview with TIA-style tones

MIDI options:  --melody 1,2  --bass 3   tracks to use (numbers as printed with --info; default: all, auto split)
               --voices 1|2   --max-seconds 45   --tempo-scale 1.0   --info (list tracks and exit)
               --start S --end S   use only that window (seconds) of the file, to make a clean loop
               --split E4   one instrument with a riff and a lead: notes below E4 -> voice 0, from E4 up -> voice 1
Output options: --name Title   --var q   (variable for the note timer, default 'a')   --pal (50 fps)   --no-loop
                --data  (use 'data' instead of 'sdata': max 255 bytes, no x/y variables)
                --no-shift  (do not move voices by octaves to fit the TIA's range)  --mono (one voice only)

Text song format (.r32m):
    tempo 120                 quarter notes per minute
    tone0 auto                tone of voice 0: auto, or 4 12 1 6 7 14 (see TONES)
    tone1 12
    vol0 8                    volume 0-15
    vol1 6
    v0: C5/4 D5/4 E5/4 G5/2 r/4        voice 0 (melody); NOTE[/DIV][.]  r = rest;  /4 quarter /8 eighth, '.' dotted
    v1: C3/2 G3/2 C3/1                 voice 1 (bass);  C4 = middle C;  C#4 / Db4;  also  C5*12 = exactly 12 frames
Limits: the TIA has 2 voices, one note each, and a coarse pitch table; r32music picks, for every note, the tone and
frequency value with the smallest error and reports the notes that are noticeably out of tune.
"""
import math, re, struct, sys, wave
from pathlib import Path

def _w(path, text):
    """write UTF-8 with LF line endings on every OS (Windows would otherwise use cp1252 and CRLF)"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)

# ---- TIA tones: AUDC value -> (name, divider);  frequency = 31440 / divider / (AUDF + 1) ----
TONES = {4: ("Pure", 2), 12: ("Pure lower", 6), 1: ("Buzzy", 15), 6: ("Pure buzzy", 31), 7: ("Reedy", 31), 14: ("Electronic", 93)}
BASE = 31440.0
AUTO_TONES = (4, 12)

def midi_hz(n): return 440.0 * 2 ** ((n - 69) / 12.0)

def fit_note(midi, tones):
    """best (cents_error, tone, audf) for a MIDI note among the allowed tones"""
    hz = midi_hz(midi); best = None
    for t in tones:
        div = TONES[t][1]
        for f in range(32):
            c = 1200 * math.log2((BASE / div / (f + 1)) / hz)
            if best is None or abs(c) < abs(best[0]) - 0.5: best = (c, t, f)
    return best

NOTE_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def note_number(name):
    m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d)", name)
    if not m: raise ValueError(f"bad note '{name}'")
    return 12 * (int(m[3]) + 1) + NOTE_BASE[m[1].upper()] + (1 if m[2] == "#" else -1 if m[2] == "b" else 0)

def note_name(n): return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][n % 12] + str(n // 12 - 1)

def die(msg): sys.exit(f"r32music: {msg}")

# ---------------------------------------------------------------- song model
class Song:
    def __init__(self):
        self.tempo = 120.0; self.fps = 60
        self.tone = {0: "auto", 1: "auto"}; self.vol = {0: 8, 1: 6}
        self.notes = {0: [], 1: []}        # voice -> [(start_frame, end_frame, midi)]

def parse_text(text, fps=None):
    s = Song(); pos = {0: 0.0, 1: 0.0}; last = {0: "4", 1: "4"}; pending = []
    for ln, raw in enumerate(text.split("\n"), 1):
        line = re.sub(r"\s*(;|#\s|//).*$", "", raw).strip()
        if not line: continue
        m = re.match(r"(?i)(tempo|fps)\s+([\d.]+)$", line)
        if m:
            if m[1].lower() == "tempo": s.tempo = float(m[2])
            else: s.fps = int(float(m[2]))
            continue
        m = re.match(r"(?i)(tone|vol)([01])\s+(\w+)$", line)
        if m:
            if m[1].lower() == "tone":
                if m[3] != "auto" and int(m[3]) not in TONES: die(f"line {ln}: tone must be auto or one of {sorted(TONES)}")
                s.tone[int(m[2])] = m[3] if m[3] == "auto" else int(m[3])
            else: s.vol[int(m[2])] = max(0, min(15, int(m[3])))
            continue
        m = re.match(r"(?i)v([01])\s*:\s*(.*)$", line)
        if not m: die(f"line {ln}: don't understand '{raw.strip()}'")
        pending.append((int(m[1]), ln, m[2]))
    # lengths depend on the final tempo, so parse the note lines last
    quarter = s.fps * 60.0 / s.tempo
    for v, ln, body in pending:
        for tok in body.split():
            m = re.fullmatch(r"([A-Ga-g][#b]?-?\d|[rR])(?:/(\d+)(\.?)|\*(\d+))?", tok)
            if not m: die(f"line {ln}: bad token '{tok}'")
            if m[4]: frames = float(m[4])
            else:
                div = m[2] or last[v]; last[v] = div
                frames = quarter * 4.0 / int(div) * (1.5 if m[3] else 1.0)
            if m[1] in "rR": pos[v] += frames; continue
            a, b = int(round(pos[v])), int(round(pos[v] + frames))
            if b > a: s.notes[v].append((a, b, note_number(m[1])))
            pos[v] += frames
    if fps and fps != s.fps:       # play it at the same speed on a TV with another frame rate (50 Hz PAL): frames are rescaled
        k = fps / s.fps
        for v in (0, 1): s.notes[v] = [(int(round(a * k)), max(int(round(a * k)) + 1, int(round(b * k))), p) for a, b, p in s.notes[v]]
        s.fps = fps
    return s

# ---------------------------------------------------------------- MIDI reading (no dependencies)
def read_midi(path):
    d = Path(path).read_bytes()
    if d[:4] != b"MThd": die("not a MIDI file")
    fmt, ntr, div = struct.unpack(">HHH", d[8:14])
    if div & 0x8000: die("SMPTE-timed MIDI files are not supported")
    p = 14; tracks = []; tempos = [(0, 500000)]
    for ti in range(ntr):
        if d[p:p + 4] != b"MTrk": die("damaged MIDI file")
        ln = struct.unpack(">I", d[p + 4:p + 8])[0]; q = p + 8; end = q + ln; p = end
        tick = 0; status = 0; open_ = {}; notes = []; name = ""
        def vlq():
            nonlocal q
            v = 0
            while True:
                b = d[q]; q += 1; v = (v << 7) | (b & 0x7F)
                if not b & 0x80: return v
        while q < end:
            tick += vlq(); b = d[q]
            if b == 0xFF:
                typ = d[q + 1]; q += 2; l = vlq(); data = d[q:q + l]; q += l
                if typ == 0x51 and l == 3: tempos.append((tick, int.from_bytes(data, "big")))
                elif typ == 0x03: name = data.decode("latin1", "replace")
                continue
            if b in (0xF0, 0xF7): q += 1; l = vlq(); q += l; continue
            if b & 0x80: status = b; q += 1
            kind = status & 0xF0; ch = status & 0x0F
            n = 1 if kind in (0xC0, 0xD0) else 2
            args = d[q:q + n]; q += n
            if kind == 0x90 and args[1] > 0: open_[(ch, args[0])] = (tick, args[1])
            elif kind == 0x80 or (kind == 0x90 and args[1] == 0):
                st = open_.pop((ch, args[0]), None)
                if st: notes.append((st[0], tick, args[0], st[1], ch))
        tracks.append({"name": name or f"track {ti}", "notes": notes})
    tempos = sorted(set(tempos))
    def seconds(tick):
        t = 0.0; last_t, last_us = 0, tempos[0][1] if tempos[0][0] == 0 else 500000
        for tk, us in tempos:
            if tk > tick: break
            t += (tk - last_t) * last_us / 1e6 / div; last_t, last_us = tk, us
        return t + (tick - last_t) * last_us / 1e6 / div
    return tracks, seconds

def skyline(notes, top=True):
    """monophonic line from overlapping notes: highest (top) or lowest note sounding at each moment"""
    pts = sorted({n[0] for n in notes} | {n[1] for n in notes}); out = []
    for a, b in zip(pts, pts[1:]):
        live = [n for n in notes if n[0] <= a and n[1] >= b]
        if not live: continue
        pitch = (max if top else min)(live, key=lambda n: n[2])
        if out and out[-1][1] == a and out[-1][2] == pitch[2]: out[-1] = (out[-1][0], b, pitch[2])
        else: out.append((a, b, pitch[2]))
    return out

def song_from_midi(path, melody=None, bass=None, voices=2, max_seconds=45.0, tempo_scale=1.0, fps=60, info=False, split=None, start=0.0, end=None):
    tracks, seconds = read_midi(path)
    if info:
        for i, t in enumerate(tracks):
            ns = t["notes"]
            if ns: print(f"  track {i}: {t['name']!r:30} {len(ns):5} notes, pitches {note_name(min(n[2] for n in ns))}..{note_name(max(n[2] for n in ns))}, channels {sorted({n[4] for n in ns})}")
        sys.exit(0)
    def pick(sel):
        out = []
        for i, t in enumerate(tracks):
            if sel is None and any(n[4] == 9 for n in t["notes"]) and all(n[4] == 9 for n in t["notes"]): continue   # drum tracks
            if sel is None or i in sel: out += [(a, b, p, v, c) for a, b, p, v, c in t["notes"] if c != 9]
        return out
    allm = pick(melody)
    if not allm: die("no notes found (check --melody; --info lists the tracks)")
    s = Song(); s.fps = fps
    def to_frames(line):
        out = []
        for a, b, p in line:
            sa, sb = seconds(a), seconds(b)
            if sb <= start or (end is not None and sa >= end): continue      # outside the chosen window
            sa, sb = max(sa, start) - start, (min(sb, end) if end is not None else sb) - start
            fa, fb = int(round(sa / tempo_scale * fps)), int(round(sb / tempo_scale * fps))
            if fb - fa >= 1 and fa < max_seconds * fps: out.append((fa, min(fb, int(max_seconds * fps)), p))
        return out
    if split is not None:      # one instrument carrying a riff and a lead: low notes -> voice 0, high notes -> voice 1
        notes = [n for n in allm]
        s.notes[0] = to_frames(skyline([n for n in notes if n[2] < split], True))
        if voices == 2: s.notes[1] = to_frames(skyline([n for n in notes if n[2] >= split], True))
        s.tempo = 120.0
        return s
    # auto split: with several tracks the highest one is the melody and the lowest one the bass;
    # with a single track the melody is the top note and the bass is whatever lies below it
    per_track = [(i, [n for n in t["notes"] if n[4] != 9]) for i, t in enumerate(tracks)]
    per_track = [(i, ns) for i, ns in per_track if ns and (melody is None or i in melody)]
    mean = lambda ns: sum(n[2] for n in ns) / len(ns)
    if melody is None and bass is None and len(per_track) >= 2:
        hi = max(per_track, key=lambda x: mean(x[1])); lo = min(per_track, key=lambda x: mean(x[1]))
        s.notes[0] = to_frames(skyline(hi[1], True))
        if voices == 2 and lo[0] != hi[0]: s.notes[1] = to_frames(skyline(lo[1], False))
    else:
        s.notes[0] = to_frames(skyline(allm, True))
        if voices == 2:
            lows = pick(bass) if bass is not None else allm
            low = skyline(lows, False)
            if bass is None: low = [(a, b, p) for a, b, p in low if any(n[0] <= a and n[1] >= b and n[2] > p for n in allm)]
            s.notes[1] = to_frames(low)
    s.tempo = 120.0
    return s

# ---------------------------------------------------------------- compile a song for the TIA
def octave_shift(line, tones):
    """pick the octave shift (multiple of 12) with the smallest total tuning error"""
    if not line: return 0, 0.0
    best = None
    for sh in range(-36, 37, 12):
        err = sum(min(abs(fit_note(p + sh, tones)[0]), 150) ** 2 for _, _, p in line) + (abs(sh) * 4) ** 2 * 0.01 * len(line)
        if best is None or err < best[0]: best = (err, sh)
    return best[1], best[0]

def compile_song(s, tones_override=None, shift=True):
    """-> (events[(duration, (v,c,f), (v,c,f))], report dict)"""
    rep = {"shifts": {}, "bad": [], "notes": 0}
    voices = {}
    for v in (0, 1):
        pref = s.tone[v] if tones_override is None else tones_override
        tones = AUTO_TONES if pref == "auto" else (pref,)
        line = s.notes[v]
        sh = octave_shift(line, tones)[0] if (shift and line) else 0
        rep["shifts"][v] = sh
        seg = []
        for k, (a, b, p) in enumerate(line):
            # a repeated note right after itself needs a 1-frame gap or it would sound like one long note
            if k + 1 < len(line) and line[k + 1][0] == b and line[k + 1][2] == p and b - a > 2: b -= 1
            c, t, f = fit_note(p + sh, tones)
            rep["notes"] += 1
            if abs(c) > 35: rep["bad"].append((v, a, note_name(p + sh), round(c)))
            seg.append((a, b, (s.vol[v], t, f)))
        voices[v] = seg
    cuts = sorted({x for v in voices for a, b, _ in voices[v] for x in (a, b)})
    def state(v, a, b):
        for x, y, reg in voices[v]:
            if x <= a and y >= b: return reg
        return (0, 0, 0)
    ev = []
    for a, b in zip(cuts, cuts[1:]):
        st = (state(0, a, b), state(1, a, b))
        if ev and ev[-1][1] == st and ev[-1][0] + (b - a) <= 255: ev[-1][0] += b - a
        else: ev.append([b - a, st])
    if ev and ev[0][1] == ((0, 0, 0), (0, 0, 0)): pass
    # split anything longer than 255 frames; a leading silence before the first note is kept
    out = []
    for d, st in ev:
        while d > 255: out.append((255, st)); d -= 255
        out.append((d, st))
    if cuts and cuts[0] > 0:       # leading rest
        d = cuts[0]
        while d > 255: out.insert(0, (255, ((0, 0, 0), (0, 0, 0)))); d -= 255
        out.insert(0, (d, ((0, 0, 0), (0, 0, 0))))
    return out, rep


# ---------------------------------------------------------------- 3D engine music (fixed step grid)
def compile_grid(s, step=None, shift=True):
    """Quantise a song to a fixed grid for RAY32's in-3D player.
    -> dict(step=frames per step, n=steps, d0=[bytes], d1=[bytes], tones=[[c..],[c..]], vol=[v0,v1], bad=[..], shifts)
    byte = tone_code<<6 | tie<<5 | AUDF   (tone_code 0 = silence, 1-3 = index in the voice's tone list; tie = no re-strike)"""
    ends = [b for v in (0, 1) for a, b, p in s.notes[v]]
    if not ends: die("the song is empty")
    def build(G):
        out = {"bad": [], "shifts": {}}
        for v in (0, 1):
            pref = s.tone[v]; tones = AUTO_TONES if pref == "auto" else (pref,)
            line = s.notes[v]; sh = octave_shift(line, tones)[0] if (shift and line) else 0
            out["shifts"][v] = sh; out[v] = (line, tones, sh)
        n = max(1, int(round(max(ends) / G)))
        return n, out
    if step is None:    # pick the step (3-8 frames) whose grid fits note starts and ends best; the song must fit 255 steps
        best = None
        pts = [x for v in (0, 1) for a, b, p in s.notes[v] for x in (a, b)]
        for G in range(3, 9):
            if round(max(ends) / G) > 255: continue
            err = sum(abs(x / G - round(x / G)) for x in pts) / len(pts)
            if best is None or err < best[0] - 0.005: best = (err, G)
        if best is None: die("the song is too long for the 3D player (255 steps of up to 8 frames = 34 s); use --max-seconds")
        step = best[1]
    if not 1 <= step <= 8: die("--step must be 1-8 frames")
    n, info = build(step)
    if n > 255: die(f"the song has {n} steps of {step} frames; the 3D player holds 255 (use a shorter song, --max-seconds, or a longer --step)")
    res = {"fps": s.fps, "step": step, "n": n, "tones": [], "vol": [s.vol[0], s.vol[1]], "bad": info["bad"], "shifts": info["shifts"]}
    for v in (0, 1):
        line, tones, sh = info[v]
        cells = [None] * n; used = []
        for a, b, p in line:
            i0, i1 = int(round(a / step)), int(round(b / step))
            i1 = max(i1, i0 + 1)
            c, t, f = fit_note(p + sh, tones)
            if abs(c) > 35: res["bad"].append((v, a, note_name(p + sh), round(c)))
            if t not in used: used.append(t)
            for i in range(i0, min(i1, n)): cells[i] = (t, f, i != i0)
        if len(used) > 3: die(f"voice {v} uses {len(used)} different tones; the 3D player supports 3 per voice (set tone{v} explicitly)")
        res["tones"].append(used)
        res[f"d{v}"] = [0 if c is None else ((used.index(c[0]) + 1) << 6) | (0x20 if c[2] else 0) | c[1] for c in cells]
    return res


def grid_asm(g):
    """Assembly (dasm) for the in-3D music player: data + R32_MusicTick; included in the engine's main bank."""
    G, n = g["step"], g["n"]
    def v(k):
        t = g["tones"][k] + [0] * (3 - len(g["tones"][k]))
        n_ = str(k)
        return f"""R32_MTone{n_}
 .byte 0,{','.join(str(x) for x in t)}
R32_MVoice{n_}
 ldy R32_mail+1
 lda R32_MData{n_},y
 tax
 and #$1f
 sta AUDF{n_}
 txa
 and #$c0
 beq R32_MOff{n_}
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 tay
 lda R32_MTone{n_},y
 sta AUDC{n_}
 txa
 and #$20
 bne R32_MOn{n_}
 bit R32_mail
 bvs R32_MOff{n_}
R32_MOn{n_}
 lda #{g['vol'][k]}
 sta AUDV{n_}
 rts
R32_MOff{n_}
 lda #0
 sta AUDV{n_}
 rts
"""
    rows = lambda k: "\n".join(" .byte " + ",".join(str(b) for b in g[f"d{k}"][i:i + 16]) for i in range(0, n, 16))
    return f"""; RAY32 in-3D music (generated by ray32.py / r32music.py): {n} steps of {G} frames = {n * G / g['fps']:.1f} s
R32_MSTEPS = {n}
R32_MusicInit
 lda R32_mail
 and #7
 sta R32_mail
 lda #$ff
 sta R32_mail+1
 rts
R32_MusicTick
 lda R32_mail
 and #$38
 beq R32_MtNew
 lda R32_mail
 sec
 sbc #8
 and #$bf
 sta R32_mail
 jmp R32_MtGo
R32_MtNew
 ldy R32_mail+1
 iny
 cpy #R32_MSTEPS
 bcc R32_MtStore
 ldy #0
R32_MtStore
 sty R32_mail+1
 lda R32_mail
 and #$07
 ora #{((G - 1) << 3) | 0x40}
 sta R32_mail
R32_MtGo
 lda R32_flash
 bne R32_MtV1
 jsr R32_MVoice0
R32_MtV1
 jmp R32_MVoice1
{v(0)}{v(1)}R32_MData0
{rows(0)}
R32_MData1
{rows(1)}
"""

# ---------------------------------------------------------------- bB code
def bb_code(events, name="Music", var="a", mono=False, loop=True, use_data=False, fps=60):
    nbytes = sum((3 if mono else 6) + 1 for _ in events) + 1
    if use_data and nbytes > 256: die(f"{nbytes} bytes does not fit in 'data' (256); drop --data to use sdata")
    L = []
    P = name
    L += [f"   rem  ==============================================================",
          f"   rem  {name}: {len(events)} steps, {nbytes} bytes, {sum(d for d, _ in events) / fps:.1f} s  (made by r32music.py)",
          f"   rem  Use:  gosub {P}Init once, then  gosub {P}Tick  once per frame (after drawscreen / your title loop),",
          f"   rem        gosub {P}Stop to silence it.  Keep this block in the same bank as the code that calls it.",
          f"   rem  Variables: {var} (note timer){'' if use_data else ', x and y (used by sdata)'}",
          f"   rem  ==============================================================",
          f"   dim {P}Timer = {var}"]
    if use_data: L.append(f"   dim {P}Pos = z")
    L += ["", f"{P}Init", f"   {P}Timer = 1"]
    if use_data: L.append(f"   {P}Pos = 0")
    L.append("   AUDV0 = 0 : AUDV1 = 0")
    if use_data: L.append(f"   return")
    else: L.append(f"   goto {P}Setup")
    L += ["", f"{P}Tick", f"   {P}Timer = {P}Timer - 1", f"   if {P}Timer > 0 then goto {P}TickDone"]
    rd = (lambda: f"{P}Data[{P}Pos] : {P}Pos = {P}Pos + 1") if use_data else (lambda: f"sread({P}Data)")
    for t in ("temp4", "temp5", "temp6"): L.append(f"   {t} = {rd()}")
    L.append(f"   if temp4 = 255 then goto {P}End")
    L.append("   AUDV0 = temp4 : AUDC0 = temp5 : AUDF0 = temp6")
    if not mono:
        for t in ("temp4", "temp5", "temp6"): L.append(f"   {t} = {rd()}")
        L.append("   AUDV1 = temp4 : AUDC1 = temp5 : AUDF1 = temp6")
    L += [f"   {P}Timer = {rd()}", f"{P}TickDone", "   return", "", f"{P}End"]
    if loop: L += [f"   gosub {P}Init", "   return"]
    else: L += ["   AUDV0 = 0 : AUDV1 = 0", f"   {P}Timer = 255", "   return"]
    L += ["", f"{P}Stop", "   AUDV0 = 0 : AUDV1 = 0", f"   {P}Timer = 255", "   return", ""]
    kw = "data" if use_data else "sdata"
    rows = []
    for d, (a, b) in events:
        rows.append(f"  {a[0]},{a[1]},{a[2]}" + ("" if mono else f"\n  {b[0]},{b[1]},{b[2]}") + f"\n  {d}")
    if use_data:
        L += [f"{P}Setup", "   return", f"   data {P}Data", *rows, "  255", "end"]
    else:
        L += [f"{P}Setup", f"   sdata {P}Data = x", *rows, "  255", "end", "   return"]
    return "\n".join(L) + "\n"

# ---------------------------------------------------------------- text export & WAV preview
def to_text(s):
    q = s.fps * 60.0 / s.tempo
    out = [f"tempo {s.tempo:g}", "tone0 auto", "tone1 auto", f"vol0 {s.vol[0]}", f"vol1 {s.vol[1]}"]
    for v in (0, 1):
        if not s.notes[v]: continue
        t = 0; toks = []
        for a, b, p in s.notes[v]:
            if a > t: toks.append(f"r*{a - t}")
            toks.append(f"{note_name(p)}*{b - a}"); t = b
        out.append(f"v{v}: " + " ".join(toks))
    return "\n".join(out) + "\n"

def render_wav(events, path, fps=60):
    sr = 22050; samples = []; ph = [0.0, 0.0]
    for d, regs in events:
        n = int(sr * d / fps)
        fr = []
        for (v, c, f) in regs:
            if v and c in TONES: fr.append((v / 15.0, BASE / TONES[c][1] / (f + 1)))
            else: fr.append((0.0, 0.0))
        for i in range(n):
            x = 0.0
            for k in (0, 1):
                a, hz = fr[k]
                if a:
                    ph[k] = (ph[k] + hz / sr) % 1.0
                    x += a * (0.5 if ph[k] < 0.5 else -0.5)
            samples.append(int(max(-1, min(1, x * 0.6)) * 32000))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack("<%dh" % len(samples), *samples))

# ---------------------------------------------------------------- command line
def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): sys.exit(__doc__)
    flags = {"--to-text", "--info", "--pal", "--no-loop", "--data", "--mono", "--no-shift"}
    opt = {}; pos = []; i = 0
    while i < len(a):
        if a[i] in flags: opt[a[i]] = True
        elif a[i].startswith("--"):
            if i + 1 >= len(a): die(f"{a[i]} needs a value")
            opt[a[i]] = a[i + 1]; i += 1
        else: pos.append(a[i])
        i += 1
    if len(pos) != 1: die("give exactly one song file (.r32m or .mid)")
    src = Path(pos[0]); fps = 50 if "--pal" in opt else 60
    ints = lambda k: None if k not in opt else {int(x) for x in opt[k].split(",")}
    if src.suffix.lower() in (".mid", ".midi"):
        s = song_from_midi(src, ints("--melody"), ints("--bass"), int(opt.get("--voices", 2)), float(opt.get("--max-seconds", 45)),
                           float(opt.get("--tempo-scale", 1.0)), fps, "--info" in opt,
                           note_number(opt["--split"]) if "--split" in opt else None, float(opt.get("--start", 0)), float(opt["--end"]) if "--end" in opt else None)
    else:
        s = parse_text(src.read_text(encoding="utf-8")); s.fps = fps if "--pal" in opt else s.fps
    if "--to-text" in opt:
        dest = src.with_suffix(".r32m"); _w(dest, to_text(s)); print(f"r32music: wrote {dest}"); return
    events, rep = compile_song(s, None, "--no-shift" not in opt)
    if not events: die("the song is empty")
    mono = "--mono" in opt or not s.notes[1]
    name = opt.get("--name", re.sub(r"\W", "", src.stem).capitalize() or "Music")
    code = bb_code(events, name, opt.get("--var", "a"), mono, "--no-loop" not in opt, "--data" in opt, s.fps)
    dest = src.with_suffix(".music.bas"); _w(dest, code)
    secs = sum(d for d, _ in events) / s.fps
    print(f"r32music: wrote {dest}: {len(events)} steps, {len(code)} chars of source, {secs:.1f} s, "
          f"{sum((3 if mono else 6) + 1 for _ in events) + 1} bytes of data")
    for v, sh in rep["shifts"].items():
        if sh: print(f"  voice {v} moved {sh // 12:+d} octave(s) to fit the TIA's range")
    if rep["bad"]:
        worst = max(rep["bad"], key=lambda x: abs(x[3]))
        print(f"  {len(rep['bad'])} of {rep['notes']} notes are more than 35 cents out of tune (worst: {worst[2]} {worst[3]:+d} cents) -- the TIA pitch table is coarse")
    if "--play" in opt: render_wav(events, opt["--play"], s.fps); print(f"  preview: {opt['--play']}")

if __name__ == "__main__":
    main()

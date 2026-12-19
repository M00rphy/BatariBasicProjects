#!/usr/bin/env python3
"""RAY32 middleware: turns a friendly <name>.r32 into a plain batari Basic <name>.bas (+ ray32_*.asm); the ROM is
<name>.bas.bin.

The bB compiler and libraries are never touched: this only generates the files that bB compiles.
    python3 ray32.py new <folder> [--full]       create a commented starter game (or the full example)
    python3 ray32.py <name>.r32 [-o outdir] [--build] [--run]

--build  also compiles <name>.bas with the batari Basic found in $bB or in the Atari Dev Studio VS Code extension
--run    after --build, opens the ROM in Stella (if `stella` is on PATH)
"""
import glob, os, re, shutil, subprocess, sys
from pathlib import Path

def _w(path, text):
    """write UTF-8 with LF line endings on every OS (Windows would otherwise use cp1252 and CRLF)"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)

HERE = Path(__file__).resolve().parent
KERNEL = HERE.parent / "kernel" / "ray32"

def fail(msg, line=None):
    sys.exit(f"ray32: error{f' (line {line})' if line else ''}: {msg}")

# ---------- default sprite pages (used for anything the game does not redefine) ----------
def default_pages():
    t = (KERNEL / "defaults" / "sprites.inc").read_text(encoding="utf-8")
    pages = {}
    for pg in re.split(r"\n align 256\n", "\n" + t)[1:]:
        lines = pg.strip().splitlines()
        pages[lines[0].strip()] = [int(x) for l in lines[1:] for x in l.split(".byte")[1].split(",")]
    return pages


# ---------- end-screen text: 3x5 font, 2 letters per player, up to 4 letters ----------
FONT = {
 "A":("010","101","111","101","101"),"B":("110","101","110","101","110"),"C":("011","100","100","100","011"),
 "D":("110","101","101","101","110"),"E":("111","100","110","100","111"),"F":("111","100","110","100","100"),
 "G":("011","100","101","101","011"),"H":("101","101","111","101","101"),"I":("111","010","010","010","111"),
 "J":("001","001","001","101","010"),"K":("101","101","110","101","101"),"L":("100","100","100","100","111"),
 "M":("101","111","111","101","101"),"N":("110","101","101","101","101"),"O":("010","101","101","101","010"),
 "P":("110","101","110","100","100"),"Q":("010","101","101","110","011"),"R":("110","101","110","101","101"),
 "S":("011","100","010","001","110"),"T":("111","010","010","010","010"),"U":("101","101","101","101","111"),
 "V":("101","101","101","101","010"),"W":("101","101","111","111","101"),"X":("101","101","010","101","101"),
 "Y":("101","101","010","010","010"),"Z":("111","001","010","100","111"),
 "0":("111","101","101","101","111"),"1":("010","110","010","010","111"),"2":("110","001","010","100","111"),
 "3":("110","001","010","001","110"),"4":("101","101","111","001","001"),"5":("111","100","110","001","110"),
 "6":("011","100","111","101","111"),"7":("111","001","010","010","010"),"8":("111","101","111","101","111"),
 "9":("111","101","111","001","110"),"!":("010","010","010","000","010"),"-":("000","000","111","000","000"),
 " ":("000","000","000","000","000"),
}
DEFAULT_TEXT = {"win": "WIN", "defeat": "RIP"}
# win text lives in the enemy0 pages, defeat text in the enemy1 pages (the kernel reads them at offset 128)
TEXT_PAGE = {"win": "SpriteVel", "defeat": "SpriteSkull"}

def text_pages(text, pages):
    """Write 'text' (<= 4 letters) as two 8x20 bitmaps: player 0 gets letters 1-2, player 1 letters 3-4."""
    text = text.upper().ljust(4)
    return [[sum((1 if FONT[c][r][b] == "1" else 0) << (7 - (k * 4 + b)) for k, c in enumerate(text[h * 2:h * 2 + 2]) for b in range(3))
             for r in range(5) for _ in range(4)] for h in range(2)]

PAGE = {"enemy0": "SpriteVel", "enemy1": "SpriteSkull", "enemy2": "SpriteKing", "medkit": "SpriteMed", "exit": "SpriteMed", "key": "SpriteMed"}
SLOT = {"exit": 70, "key": 140}   # their art sits further down the medkit pages, over 60 bytes apart: the view reads 80 bytes

def emit_page(name, data):
    o = [f" R32_PAGE R32_{name}"]
    i = 0
    while i < 256:
        if data[i] == 0:
            i += 1; continue
        j = i
        while j < 256 and not (data[j] == 0 and all(d == 0 for d in data[j:j + 8])):
            j += 1
        while data[j - 1] == 0:
            j -= 1
        o.append(f" R32_AT {i}")   # short lines: DASM truncates long ones inside a macro
        o += [" .byte " + ",".join(map(str, data[k:min(k + 16, j)])) for k in range(i, j, 16)]
        i = j
    o.append(" R32_PAGEEND")
    return "\n".join(o)

def art_bytes(rows, ln):
    out = []
    for r in rows:
        r = r.strip()
        if len(r) != 8 or set(r) - set(".X#xo0"):
            fail("sprite rows are 8 characters of '.' and 'X'", ln)
        out.append(int("".join("1" if c in "X#x" else "0" for c in r), 2))
    return out

# ---------- parser ----------
MUSIC3D = {}
ART = {}        # r32 icon / texture / weapon
FX = {}
REGION = {"name": "ntsc"}

def parse(text):
    user, levels, sprites, colors, logic = [], [], {}, {}, None
    lines = text.splitlines()
    i = 0
    def block(i):
        body, depth = [], 0
        i += 1
        while i < len(lines):
            t = lines[i].strip().lower()
            if t == "end":
                if depth == 0: break
                depth -= 1
            elif t == "map":
                depth += 1
            body.append((i + 1, lines[i])); i += 1
        if i >= len(lines): fail("block is missing its 'end'", i)
        return body, i + 1
    while i < len(lines):
        raw = lines[i]; w = raw.split()
        if not w or w[0].lower() != "r32":
            user.append(" " + raw if re.match(r"rem\b", raw) else raw); i += 1; continue
        kind = w[1].lower() if len(w) > 1 else ""
        if kind == "level":
            body, i2 = block(i)
            lv = {"map": [], "enemies": [], "meds": []}
            j = 0
            while j < len(body):
                ln, l = body[j]; l = re.sub(r"\s*(;|\brem\b).*$", "", l); t = l.split()
                if not t: j += 1; continue
                if t[0] == "map":
                    j += 1
                    while j < len(body) and body[j][1].strip().lower() != "end":
                        if body[j][1].strip(): lv["map"].append((body[j][0], body[j][1].strip()))
                        j += 1
                    j += 1
                elif t[0] == "enemy":
                    m = re.fullmatch(r"enemy\s+(\d+)\s*,\s*(\d+)(?:\s+hp\s+(\d+))?(?:\s+look\s+([0-2]))?", l.strip())
                    if not m: fail("use: enemy x,y hp N look 0|1|2", ln)
                    lv["enemies"].append((int(m[1]), int(m[2]), int(m[3] or 2), int(m[4] or 0), ln)); j += 1
                elif t[0] == "medkit":
                    m = re.fullmatch(r"medkit\s+(\d+)\s*,\s*(\d+)", l.strip())
                    if not m: fail("use: medkit x,y", ln)
                    lv["meds"].append((int(m[1]), int(m[2]), ln)); j += 1
                elif t[0] == "start":
                    m = re.fullmatch(r"start\s+(\d+)\s*,\s*(\d+)(?:\s+(east|south|west|north))?", l.strip(), re.I)
                    if not m: fail("use: start x,y  (optionally: east, south, west or north)", ln)
                    lv["start"] = (int(m[1]), int(m[2]), ("east", "south", "west", "north").index((m[3] or "east").lower()) * 8, ln); j += 1
                elif t[0] in ("key", "exit"):
                    m = re.fullmatch(r"(?:key|exit)\s+(\d+)\s*,\s*(\d+)", l.strip())
                    if not m: fail(f"use: {t[0]} x,y", ln)
                    lv[t[0]] = (int(m[1]), int(m[2]), ln); j += 1
                else:
                    fail(f"unknown level line '{l.strip()}'", ln)
            if ("key" in lv) != ("exit" in lv): fail("a level with a key needs an exit, and the other way round", i + 1)
            if "key" in lv:
                if len(lv["meds"]) > 1: fail("a level with key and exit has room for one medkit", i + 1)
                if any("key" not in o for o in levels): fail("levels with key and exit must come before the others", i + 1)
                lv["meds"] = (lv["meds"] or [(15, 15, 0)]) + [lv["exit"], lv["key"]]   # slot 0 medkit, 1 exit, 2 key
                FX["keys"] = FX.get("keys", 0) + 1
            levels.append(lv); i = i2
        elif kind == "sprite":
            if len(w) < 4: fail("use: r32 sprite <enemy0|enemy1|enemy2|medkit> <far|near>", i + 1)
            body, i2 = block(i)
            if w[2] not in PAGE or w[3] not in ("far", "near", "far2", "near2"): fail("sprite names: enemy0 enemy1 enemy2 medkit key exit, then far|near", i + 1)
            sprites[(w[2], w[3])] = art_bytes([l for _, l in body if l.strip()], i + 1); i = i2
        elif kind == "music":
            if len(w) < 4: fail("use: r32 music <Name> <file.r32m|file.mid> [mono] [noloop] [var q]", i + 1)
            user.append(make_music(w[2], w[3], [x.lower() for x in w[4:]], i + 1)); i += 1
        elif kind == "region":
            if len(w) < 3 or w[2].lower() not in ("ntsc", "pal"): fail("use: r32 region ntsc   or   r32 region pal", i + 1)
            REGION["name"] = w[2].lower(); i += 1
        elif kind == "fx":
            FX["on"] = True; i += 1
        elif kind == "djent":
            m = re.fullmatch(r"r32\s+djent\s+(\S+)\s+riff\s+([\d@,]+)\s+drums\s+(\d+)\s+hz\s+([\d.]+)", raw.strip(), re.I)
            if not m: fail("use: r32 djent <file.mid> riff TRACK@STEP,... drums TRACK hz N", i + 1)
            FX["song"] = m[1]; FX["riff"] = [tuple(map(int, p.split("@"))) for p in m[2].split(",")]
            FX["drums"] = int(m[3]); FX["hz"] = float(m[4]); i += 1
        elif kind == "rules":
            body, i = block(i)
            FX["rules"] = "\n".join(l for _, l in body)
        elif kind == "music3d":
            if len(w) < 3: fail("use: r32 music3d <file.r32m|file.mid> [step N]", i + 1)
            opts = [x.lower() for x in w[3:]]
            MUSIC3D.clear(); MUSIC3D.update(file=w[2], step=int(opts[opts.index("step") + 1]) if "step" in opts else None, line=i + 1); i += 1
        elif kind == "text":
            if len(w) < 3 or w[2].lower() not in DEFAULT_TEXT: fail("use: r32 text win WIN   or   r32 text defeat RIP", i + 1)
            txt = raw.split(None, 3)[3].strip().strip('"').upper() if len(w) > 3 else ""
            if not 1 <= len(txt) <= 4 or any(c not in FONT for c in txt): fail("end-screen text: 1-4 characters from A-Z 0-9 ! - and space", i + 1)
            sprites[("text", w[2].lower())] = txt; i += 1
        elif kind == "icon":
            if len(w) < 3 or w[2] not in ("1", "2", "3", "4", "5", "6"): fail("use: r32 icon 1..6  (8 rows of 8, '.' and 'X'; 4-6 are the victory screen)", i + 1)
            body, i2 = block(i)
            rows = art_bytes([l for _, l in body if l.strip()], i + 1)
            if len(rows) != 8: fail("a HUD icon has 8 rows", i + 1)
            ART[f"icon{w[2]}"] = rows; i = i2
        elif kind == "wide":
            if len(w) != 3 or w[2] not in ("0", "1", "2"): fail("use: r32 wide 0|1|2  (that enemy look is drawn twice as wide)", i + 1)
            FX["wide"] = int(w[2]); i += 1
        elif kind == "sfx":
            if len(w) != 3 or not re.fullmatch(r"\w+", w[2]): fail("use: r32 sfx NAME, then lines 'control pitch volume frames'", i + 1)
            body, i2 = block(i)
            steps = []
            for ln, l in body:
                t = l.split(";")[0].split()
                if not t: continue
                if len(t) != 4 or not all(x.isdigit() for x in t): fail("sfx lines: control(0-15) pitch(0-31) volume(1-15) frames", ln)
                c, f, v, n = map(int, t)
                if c > 15 or f > 31 or not 1 <= v <= 15 or n < 1: fail("sfx out of range: control 0-15, pitch 0-31, volume 1-15", ln)
                steps += [(c << 4 | v, f)] * n
            ART.setdefault("sfx", {})[w[2]] = steps; i = i2
        elif kind == "texture":
            body, i2 = block(i)
            v = [int(x) for _, l in body for x in re.split(r"[,\s]+", l.split(";")[0].strip()) if x]
            if len(v) != 40 or any(x < 0 or x > 14 or x & 1 for x in v): fail("r32 texture: 40 even numbers 0..14 (brightness from the horizon outwards)", i + 1)
            ART["texture"] = v; i = i2
        elif kind == "weapon":
            second = len(w) > 2 and w[2].lower() == "shotgun"   # r32 weapon shotgun: the second weapon (needs r32 fx)
            body, i2 = block(i)
            rows = []
            for ln, l in body:
                t = l.split(";")[0].split()
                if not t: continue
                if len(t) != 3 or len(t[0]) != 12 or set(t[0]) - set(".X"): fail("weapon rows: 12 characters of '.' and 'X', colour, colour while firing", ln)
                bits = [c == "X" for c in t[0]]
                rows.append((sum(1 << k for k in range(8) if bits[k]), sum(16 << k for k in range(4) if bits[8 + k]), int(t[1].lstrip("$"), 16), int(t[2].lstrip("$"), 16)))
            if not 9 <= len(rows) <= 11: fail("r32 weapon: 9 to 11 rows", i + 1)
            ART["weapon2" if second else "weapon"] = rows + [rows[-1]] * (11 - len(rows)); i = i2
        elif kind == "colors":
            body, i2 = block(i)
            for ln, l in body:
                l = re.sub(r"\s*(;|\brem\b).*$", "", l)
                t = l.split(None, 1)
                if not t: continue
                if t[0] not in ("walls", "shade", "sprites", "sky", "hud", "map", "mapwalls", *ENGINE_COLORS): fail("colors lines: walls / shade / sprites / sky / hud / map / mapwalls / " + " / ".join(ENGINE_COLORS), ln)
                vals = [v.strip() for v in re.split(r"[,\s]+", t[1].strip()) if v.strip()]
                colors[t[0]] = colors.get(t[0], []) + vals if t[0] == "sky" else vals   # sky may take several lines
            i = i2
        elif kind == "logic":
            body, i2 = block(i)
            logic = "default" if (len(w) > 2 and w[2].lower() == "default") else "\n".join(l for _, l in body)
            i = i2
        else:
            fail(f"unknown directive 'r32 {kind}'", i + 1)
    return user, levels, sprites, colors, logic

def make_music3d(out):
    """r32 music3d: background music played by the 3D engine itself (2 bytes of mailbox RAM, 2 bytes per step of ROM)"""
    import r32music
    f = SRC_DIR / MUSIC3D["file"]
    if not f.exists(): fail(f"music file not found: {f}", MUSIC3D["line"])
    fps = 50 if REGION["name"] == "pal" else 60
    song = r32music.song_from_midi(f, fps=fps) if f.suffix.lower() in (".mid", ".midi") else r32music.parse_text(f.read_text(encoding="utf-8"), fps)
    g = r32music.compile_grid(song, MUSIC3D["step"])
    _w((out / "ray32_music.asm"), r32music.grid_asm(g))
    print(f"ray32: music3d: {g['n']} steps of {g['step']} frames = {g['n'] * g['step'] / g['fps']:.1f} s, {2 * g['n']} bytes of data" + (f", {len(g['bad'])} notes out of tune" if g["bad"] else ""))

def make_music(name, path, opts, line):
    """r32 music: turn a song file into bB code (player + data) placed in the game's own bank"""
    import r32music
    if not re.fullmatch(r"[A-Za-z]\w*", name): fail("music name must be a plain word", line)
    f = (SRC_DIR / path)
    if not f.exists(): fail(f"music file not found: {f}", line)
    var = opts[opts.index("var") + 1] if "var" in opts else "a"
    fps = 50 if REGION["name"] == "pal" else 60
    if f.suffix.lower() in (".mid", ".midi"): song = r32music.song_from_midi(f, fps=fps)
    else: song = r32music.parse_text(f.read_text(encoding="utf-8"), fps)
    events, rep = r32music.compile_song(song)
    if not events: fail("the song is empty", line)
    code = r32music.bb_code(events, name, var, "mono" in opts or not song.notes[1], "noloop" not in opts, "data" in opts, song.fps)
    print(f"ray32: music {name}: {len(events)} steps, {sum(d for d, _ in events) / song.fps:.1f} s" + (f", {len(rep['bad'])} notes out of tune" if rep["bad"] else ""))
    return code

# ---------- generation ----------
def gen_levels(levels):
    if not 1 <= len(levels) <= 8: fail("a game needs 1 to 8 levels")
    o = ["R32_CUSTOM_LEVELS = 1", f"R32_NLEVELS = {len(levels)}", ""]
    for k, lv in enumerate(levels):
        if not lv["map"]: fail(f"level {k + 1} has no map")
        if len(lv["map"]) > 16: fail(f"level {k + 1}: map has more than 16 rows")
        mx = 6 if MUSIC3D else 7
        if len(lv["enemies"]) > mx: fail(f"level {k + 1}: more than {mx} enemies" + (" (r32 music3d uses two of the enemy slots' RAM bytes)" if MUSIC3D else ""))
        width = max(len(r) for _, r in lv["map"])
        if width > 16: fail(f"level {k + 1}: map wider than 16 cells")
        o.append(f" MAC R32_L{k}\nR32_MAPW SET {width}")
        for ln, r in lv["map"]:
            cells = []
            for c in r:
                if c in ".0 ": cells.append("0")
                elif c in "#1": cells.append("1")
                elif c in "23": cells.append(c)
                else: fail(f"map characters: '.' floor, '#' or 1-3 wall (got '{c}')", ln)
            cells += ["1"] * (16 - len(cells))
            o.append(" R32_ROW " + ",".join(cells))
        rows = len(lv["map"])
        for x, y, hp, look, ln in lv["enemies"]:
            if y >= rows or x >= len(lv["map"][y][1]) or lv["map"][y][1][x] not in ".0": fail(f"level {k + 1}: enemy at {x},{y} is not on a floor cell", ln)
            o.append(f" R32_ENEMY {x},{y},{hp},{look}")
        for x, y, ln in lv["meds"]:
            if (x, y) == (15, 15): o.append(" R32_MED 15,15"); continue   # empty slot
            if y >= rows or x >= len(lv["map"][y][1]) or lv["map"][y][1][x] not in ".0": fail(f"level {k + 1}: medkit at {x},{y} is not on a floor cell", ln)
            o.append(f" R32_MED {x},{y}")
        o.append(" ENDM\n")
    starts = []
    for k, lv in enumerate(levels):
        x, y, a, ln = lv.get("start", (1, 1, 0, None))
        if y >= len(lv["map"]) or x >= len(lv["map"][y][1]) or lv["map"][y][1][x] not in ".0": fail(f"level {k + 1}: the player start {x},{y} is not on a floor cell (use: start x,y)", ln)
        starts.append((x * 16 + 8, y * 16 + 8, a * 2 if FX.get("on") else a))   # r32 fx has 64 headings
    o.append(" MAC R32_STARTS")
    for n, name in enumerate(("R32_StartX", "R32_StartY", "R32_StartA")):
        o.append(f"{name}\n .byte " + ",".join(str(v[n]) for v in starts))
    o.append(" ENDM\n")
    return "\n".join(o)

# colours the engine uses for items, effects and end screens: name -> defaults, in the order written
ENGINE_COLORS = {"items": (0x0e, 0x1c, 0xca), "mapitems": (0x1e, 0x86), "hurt": (0x44,), "keyhud": (0x14,), "victory": (0xce,), "defeat": (0x44, 0x4a)}

def color_values(colors, name):
    """one of the ENGINE_COLORS entries as bytes, translated on PAL"""
    v = [int(x.lstrip("$"), 16) for x in colors[name]] if name in colors else list(ENGINE_COLORS[name])
    if len(v) != len(ENGINE_COLORS[name]): fail(f"colors {name}: {len(ENGINE_COLORS[name])} value(s)")
    if REGION["name"] == "pal":
        from palette import to_pal
        v = [to_pal(x) for x in v]
    return v

def gen_color_consts(colors):
    v = {n: color_values(colors, n) for n in ENGINE_COLORS}
    hue = v["hurt"][0] & 0xf0
    c = {"Medkit": v["items"][0], "Key": v["items"][1], "Exit": v["items"][2], "Hurt": v["hurt"][0], "HurtHud": hue | 2, "HurtHue": hue,
         "KeyHud": v["keyhud"][0], "Victory": v["victory"][0], "Defeat": v["defeat"][0], "DefeatText": v["defeat"][1]}
    return [f"R32_C{k} = ${x:02x}" for k, x in c.items()]

def gen_assets(sprites, colors, nlev):
    pages = default_pages()
    texts = dict(DEFAULT_TEXT)
    for (name, size), rows in list(sprites.items()):
        if name == "text": texts[size] = rows; del sprites[(name, size)]
    walk = {k: sprites.pop(k) for k in list(sprites) if k[1] in ("far2", "near2")}   # optional second frames (r32 fx)
    for (name, size), rows in sprites.items():
        base = PAGE[name] + ("Far" if size == "far" else "Near")
        if len(rows) not in (8, 16): fail(f"sprite {name} {size}: use 8 or 16 rows")
        data = pages[base][:]
        at = 80 + SLOT.get(name, 0)
        for n in range(at, at + 16): data[n] = 0
        if size == "near" and len(rows) == 8: rows = [r for r in rows for _ in (0, 1)]
        for n, b in enumerate(rows): data[at + n] = b
        pages[base] = data
    # a 'far' sprite without a 'near' gets a doubled near automatically
    for (name, size), rows in list(sprites.items()):
        if size == "far" and (name, "near") not in sprites and len(rows) == 8:
            base = PAGE[name] + "Near"
            data = pages[base][:]
            at = 80 + SLOT.get(name, 0)
            for n in range(at, at + 16): data[n] = 0
            for n, b in enumerate([r for r in rows for _ in (0, 1)]): data[at + n] = b
            pages[base] = data
    if FX.get("on"):
        # walking frame B lives 106 bytes further down the page (the kernel moves its pointer by 106)
        for name in ("enemy0", "enemy1", "enemy2"):
            for size, h in (("Far", 8), ("Near", 16)):
                data = pages[PAGE[name] + size]
                own = walk.get((name, size.lower() + "2"))
                if own and len(own) not in (8, 16): fail(f"sprite {name} {size.lower()}2: use 8 or 16 rows")
                if own: b = [r for r in own for _ in (0, 1)] if h == 16 and len(own) == 8 else own[:h]
                else:                                     # automatic: mirror the legs, or nudge them if symmetric
                    a = data[80:80 + h]; cut = h - h // 4
                    legs = [int(f"{v:08b}"[::-1], 2) for v in a[cut:]]
                    if legs == a[cut:]: legs = [v >> 1 for v in a[cut:]]
                    b = a[:cut] + legs
                if any(data[150:234]): fail(f"sprite page of {name} has no room for the walking frame")
                for n, v in enumerate(b): data[186 + n] = v
    for kind_, txt in texts.items():
        for half, glyph in enumerate(text_pages(txt, pages)):
            base = TEXT_PAGE[kind_] + ("Far", "Near")[half]
            data = pages[base][:]
            for n in range(128, 160): data[n] = 0
            for n, b in enumerate(glyph): data[128 + n] = b
            pages[base] = data
    if FX.get("on"):
        # close up an enemy is drawn 3 times taller (4 for the 'r32 wide' look), centred on the horizon:
        # first walking frame from the top of the page, second one 176 bytes on; the end-screen text stays at 128
        for look, name in enumerate(("enemy0", "enemy1", "enemy2")):
            data = pages[PAGE[name] + "Near"]
            scale = 3 if FX.get("wide") == look else 2
            page = [0] * 256
            page[128:160] = data[128:160]
            for base, art in ((0, data[80:96]), (176, data[186:202])):
                tall = [b for b in art for _ in range(scale)]
                at = base + 28 - 8 * scale
                page[at:at + len(tall)] = tall
            pages[PAGE[name] + "Near"] = page
    o = ["R32_CUSTOM_ASSETS = 1", " MAC R32_SPRITES"]
    o += [emit_page(n, d) for n, d in pages.items()]
    o.append(" ENDM")
    def lst(key, dflt):
        v = colors.get(key, dflt)
        if len(v) < nlev: v = (v * nlev)[:nlev]
        v = [x if x.startswith("$") else "$" + x for x in v]
        if REGION["name"] == "pal":      # colours are written as NTSC bytes; translate them to the closest PAL hue
            from palette import to_pal
            v = ["$%02x" % to_pal(int(x[1:], 16)) for x in v]
        return ",".join(v)
    o += [f" MAC R32_WALLCOLORS\n .byte {lst('walls', ['9c','4c','6c'])}\n ENDM",
          f" MAC R32_WALLDARKS\n .byte {lst('shade', ['96','46','66'])}\n ENDM",
          f" MAC R32_SPRITECOLORS\n .byte {lst('sprites', ['2e','0e','1e'])}\n ENDM"]
    main_ = (KERNEL / "main.inc").read_text(encoding="utf-8")
    def table(name, nl=" "):
        t = re.search(rf"(?m)^{name}{nl}\.byte ([^\n]+)$", main_)[1]
        return [int(x[1:], 16) if x.startswith("$") else int(x) for x in t.split(",")]
    def pal(c):
        if REGION["name"] != "pal": return c
        from palette import to_pal
        return to_pal(c)
    sky = [pal(int(x.lstrip("$"), 16)) for x in colors["sky"]] if "sky" in colors else [pal(x) for x in table("Background", "\n ")]
    if len(sky) != 80: fail(f"colors sky: 80 values (one per view row), got {len(sky)}")
    w_ = ART.get("weapon") or list(zip(*(table(n) for n in ("TorchL", "TorchR", "TorchColor", "TorchColorFlash"))))
    cols = list(zip(*w_))
    if FX.get("on") and ART.get("weapon2"): cols = [a + b for a, b in zip(cols, zip(*ART["weapon2"]))]
    if FX.get("on"): sky = [sky[i * 80 // 56] for i in range(56)]   # the r32 fx view has 56 rows
    for mac, vals in (("R32_SKY", sky), ("R32_TORCHL", cols[0]), ("R32_TORCHR", cols[1]), ("R32_TORCHC", [pal(c) for c in cols[2]]), ("R32_TORCHF", [pal(c) for c in cols[3]])):
        lines = "".join(" .byte " + ",".join(f"${v:02x}" for v in vals[i:i + 16]) + "\n" for i in range(0, len(vals), 16))
        o.append(f" MAC {mac}\n{lines} ENDM")   # short lines: DASM truncates long ones inside a macro
    return "\n".join(o)

def find_bb():
    """Where batari Basic is: --bb FOLDER, the bB environment variable, the project's own .toolchain (bash setup.sh --toolchain-only),
    or the Atari Dev Studio extension of VS Code."""
    script = "2600basic.bat" if os.name == "nt" else "2600basic.sh"
    cands = []
    if "--bb" in sys.argv[1:]: cands.append(sys.argv[sys.argv.index("--bb") + 1])
    cands.append(os.environ.get("bB", ""))
    cands += sorted(glob.glob(str(HERE.parent / ".toolchain" / "bb-*")), reverse=True)
    home = Path.home()
    for root in (home / ".vscode" / "extensions", home / ".vscode-server" / "extensions", home / ".vscode-insiders" / "extensions"):
        cands += sorted(glob.glob(str(root / "chunkypixel.atari-dev-studio-*" / "out" / "bin" / "compilers" / "bB")), reverse=True)
    for c in cands:
        if c and (Path(c) / script).exists():
            return Path(c)
    fail("batari Basic not found. Easiest: run  python3 tools/install_toolchain.py  (downloads the pinned compiler into .toolchain/),\n"
         "       or pass --bb FOLDER, or set the environment variable bB to a folder that contains " + script + " (see docs/GETTING_STARTED.md).")

def find_wasmtime_dir():
    """The compiler runs on Wasmtime. Return a folder to add to PATH when it is installed but not on PATH (its installers put it there)."""
    if shutil.which("wasmtime"): return None
    home = Path.home()
    for d in [HERE.parent / ".toolchain" / "wasmtime", home / ".wasmtime" / "bin", home / ".cargo" / "bin",
              Path(os.environ.get("LOCALAPPDATA", "")) / "wasmtime" / "bin", Path("C:/Program Files/Wasmtime/bin"), Path("/usr/local/bin"), Path("/opt/homebrew/bin")]:   # portability-ok: candidate folders, each one checked for existence
        if (d / ("wasmtime.exe" if os.name == "nt" else "wasmtime")).exists(): return d
    return None

def find_stella():
    st = shutil.which("stella") or shutil.which("Stella")
    if st: return [st]
    for c in (Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Stella" / "Stella.exe",
              Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Stella" / "Stella.exe",
              Path.home() / "AppData" / "Local" / "Programs" / "Stella" / "Stella.exe"):
        if c.exists(): return [str(c)]
    if sys.platform == "darwin" and (Path("/Applications/Stella.app").exists() or (Path.home() / "Applications" / "Stella.app").exists()):
        return ["open", "-a", "Stella"]
    return None

def pal_title(folder):
    """Translate the colour tables (labels *_colors / *_background) of the copied title screen images to PAL."""
    from palette import to_pal
    for f in folder.glob("*_image.asm"):
        lines, colour = f.read_text(encoding="utf-8").split("\n"), False
        for i, line in enumerate(lines):
            label = re.match(r"^(\w+)", line)
            if label: colour = label.group(1).lower().endswith(("colors", "color", "background"))
            elif colour:
                lines[i] = re.sub(r"(?i)^(\s+\.?byte\s+)\$([0-9a-f]{2})\b", lambda m: f"{m[1]}${to_pal(int(m[2], 16)):02x}", line)
        _w(f, "\n".join(lines))

def build(out, run, name):
    bb = find_bb()
    script = bb / ("2600basic.bat" if os.name == "nt" else "2600basic.sh")
    cmd = [str(script), f"{name}.bas"] if os.name == "nt" else ["sh", str(script), f"{name}.bas"]
    env = dict(os.environ, bB=str(bb))
    wd = find_wasmtime_dir()
    if wd: env["PATH"] = str(wd) + os.pathsep + env.get("PATH", "")
    elif not shutil.which("wasmtime") and "dasm.wasm" in " ".join(p.name for p in bb.iterdir()):
        fail("Wasmtime (the program that runs the compiler) was not found.\n"
             "       Linux/macOS: curl https://wasmtime.dev/install.sh -sSf | bash      Windows: winget install BytecodeAlliance.Wasmtime  (or the MSI from https://wasmtime.dev)")
    r = subprocess.run(cmd, cwd=out, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = r.stdout + r.stderr
    rom = out / f"{name}.bas.bin"
    if not rom.exists() or "Fatal assembly error" in log or "Compilation failed" in log:
        print(log[-3000:]); fail(f"batari Basic could not compile {name}.bas (see the log above)")
    if rom.stat().st_size != 65536:
        fail(f"the ROM is {rom.stat().st_size} bytes instead of 65536: your BASIC (r32 logic or code in banks 1-8/13-16) overflowed a bank. Shorten the logic block.")
    free = re.findall(r"RAY32: bank has \$?([0-9a-fx]+) bytes free", log)
    print(f"ray32: compiled {rom} ({rom.stat().st_size} bytes)")
    blocks = re.findall(r"RAY32 FX: free before the call block \$?([0-9a-f]+)", log)
    if len(blocks) >= 2: print(f"ray32: your game rules (bank 6) have about {int(blocks[1], 16)} bytes free")
    elif len(free) >= 3: print(f"ray32: your game logic (bank 11) has about {int(free[2], 16)} bytes free")
    if run:
        st = find_stella()
        if st: subprocess.Popen(st + [str(rom)])
        else: print("ray32: Stella not found; open " + str(rom) + " in your emulator (https://stella-emu.github.io)")

def new_project(args):
    name = args[1] if len(args) > 1 and not args[1].startswith("-") else "mygame"
    dest = Path(name)
    if Path.cwd() == HERE.parent and dest.parts == (name,): dest = Path("games") / name   # from the RAY32 folder, next to WooD
    tpl = HERE / "templates" / ("full.r32" if "--full" in args else "starter.r32")
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"{dest.resolve().name}.r32"
    if target.exists(): fail(f"{target} already exists; choose another folder")
    shutil.copy(tpl, target)
    print(f"ray32: created {target} from {tpl.name}.\n       Build it with:  python3 {Path(__file__).resolve()} {target} --build --run")

SRC_DIR = Path(".")

def main():
    global SRC_DIR
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"): sys.exit(__doc__)
    if args[0] == "new": return new_project(args)
    stem = Path(args[0]).stem   # the generated .bas and the ROM carry the name of the .r32
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", stem): fail(f"rename {Path(args[0]).name}: the batari Basic scripts only accept letters, digits, _ . - in the name")
    src = Path(args[0]); SRC_DIR = src.resolve().parent; # games kept under a games/ folder get everything generated in their build/; any other project stays flat
    out = Path(args[args.index("-o") + 1]) if "-o" in args else (src.parent / "build" if SRC_DIR.parent.name == "games" else src.parent)
    out.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8")
    rm = re.search(r"(?mi)^\s*r32\s+region\s+(ntsc|pal)\b", text)      # known before parsing: music and colours depend on it
    if rm: REGION["name"] = rm.group(1).lower()
    if "--pal" in args: REGION["name"] = "pal"
    user, levels, sprites, colors, logic = parse(text)
    if not levels: fail("no 'r32 level' blocks found")
    if logic is None: logic = "default"
    if logic == "default":
        logic = (HERE / "templates" / "logic_default.bas").read_text(encoding="utf-8").replace("@LAST@", str(len(levels) - 1))
    user_code = "\n".join(user).strip("\n")
    if "set romsize" not in user_code: user_code = (" set romsize 64kSC\n" if FX.get("on") else " set romsize 64k\n") + user_code
    if FX.get("on"):
        if MUSIC3D: fail("r32 fx plays its own song: use r32 djent instead of r32 music3d")
        if "song" not in FX: fail("r32 fx needs a song: r32 djent <file.mid>")
        if len(levels) > 3: fail("r32 fx supports up to 3 levels")
        if "rules" not in FX: fail("r32 fx needs an 'r32 rules' block: the game's rules are written in bB")
        logic = " asm\n jmp R32_XEnter\nend"
    if REGION["name"] == "pal" and "set tv" not in user_code: user_code = " set tv pal\n" + user_code
    if not re.search(r"\bR32Start\b", user_code):
        user_code += "\n rem RAY32: start the 3D engine\n goto R32Start bank12"
    used = {int(n) for n in re.findall(r"(?m)^\s*bank\s+(\d+)", user_code)} | {1}
    fxbanks = {}
    if FX.get("on"):
        if used & {3, 4, 5, 6, 13, 14, 15}: fail("r32 fx uses banks 3-6 and 13-15")
        import ray32fx
        ray32fx.djent(SRC_DIR / FX["song"], out, FX["riff"], FX["drums"], FX["hz"])
        ART["mapitems"] = color_values(colors, "mapitems")
        ray32fx.level_data(levels, colors, out, sprites, ART)
        for n, key in ((3, "fx0"), (4, "fx1"), (5, "fx2")):
            fxbanks[n] = "\n".join([f" bank {n}", " asm", f' include "ray32_{key}.asm"', "end", ""])
    if FX.get("on"):
        rules = FX["rules"]
        for name in ("Move", "CollectMed", "Chase", "Step2D", "Aim2D", "Near2D", "Hunt", "Yield"):
            rules = re.sub(rf"\bR32{name}\b", f"R32X{name}", rules)   # calls that cross banks
        rules = rules.replace("@LAST@", str(len(levels) - 1))
        consts = [f" const sfx_{n} = {v}" for n, v in ray32fx.sfx_table(ART.get("sfx", {}))[1].items()]
        fxbanks[6] = "\n".join([*consts, " bank 6", " rem the game's rules (r32 rules)", " asm", "R32_RulesTop", "end", rules,
                                " asm", ' include "ray32_rules.asm"', "end", ""])
    spare = [fxbanks.get(n, f" bank {n}\n rem (free bank {n})\n") for n in range(2, 9) if n not in used]
    if any(n > 8 and n < 13 for n in used): fail("banks 9-12 are used by the RAY32 engine; keep your own code in banks 1-8 and 13-16")
    if MUSIC3D: make_music3d(out)
    m3 = ["R32_SLOTS = 6", "R32_MUSIC = 1"] if MUSIC3D else []
    start = [" asm", " jsr R32_MusicInit", " jmp R32_Reset", "end"] if MUSIC3D else [" asm", " jmp R32_Reset", "end"]
    gen = [
        user_code, "", *spare,
        " rem ================================================================",
        " rem  Generated by ray32.py -- the RAY32 3D engine lives in banks 9-12",
        " bank 9", " asm", *(["R32_FX = 1"] if FX.get("on") else []), *([f"R32_KEYS = {FX['keys']}"] if FX.get("on") and FX.get("keys") else []), *([f"R32_WIDE = {FX['wide']}"] if FX.get("on") and "wide" in FX else []), *(["R32_GUN2 = 1"] if FX.get("on") and ART.get("weapon2") else []), *m3, *gen_color_consts(colors), gen_levels(levels), gen_assets(sprites, colors, len(levels)),
        " include \"ray32_common.asm\"", " include \"ray32_b0.asm\"", "end",
        " bank 10", " asm", " include \"ray32_b1.asm\"", "end",
        " bank 11", " asm", "R32_UserCallback", "end", logic,
        " asm", " include \"ray32_b2.asm\"", "end",
        " bank 12", "R32Start", *start,
        " asm", " include \"ray32_b3.asm\"", "end", ""]
    if FX.get("on"):
        for k in range(3): gen += [f" bank {13 + k}", " asm", f' include "ray32_path{k}.asm"', "end", ""]
    _w((out / f"{stem}.bas"), "\n".join(gen))
    title = SRC_DIR / "titlescreen"   # bB includes it relative to the generated .bas
    if title.is_dir() and out.resolve() != SRC_DIR:
        shutil.copytree(title, out / "titlescreen", dirs_exist_ok=True)
        if REGION["name"] == "pal": pal_title(out / "titlescreen")   # the copy: your art stays NTSC
    env = dict(os.environ, R32_REGION=REGION["name"], R32_FX="1" if FX.get("on") else "0")
    subprocess.run([sys.executable, str(HERE / "bundle_ef.py"), str(out)], check=True, stdout=subprocess.DEVNULL, env=env)
    print(f"ray32: wrote {out / (stem + '.bas')} + ray32_*.asm  ({len(levels)} levels).")
    if "--build" in args or "--run" in args: build(out, "--run" in args, stem)
    else: print(f"ray32: compile {stem}.bas with batari Basic / Atari Dev Studio (or re-run with --build --run).")

if __name__ == "__main__":
    main()

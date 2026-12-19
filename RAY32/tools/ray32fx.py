"""RAY32 FX data: texture hues, 2D view tables and the two-voice "djent" song. Used by ray32.py."""
import math, struct
from pathlib import Path

def _tab(n, v, align=False):
    return (" align 256\n" if align else "") + n + "\n" + "".join(" .byte " + ",".join(map(str, v[i:i + 16])) + "\n" for i in range(0, len(v), 16))

def _midi(path):
    d = Path(path).read_bytes(); div = struct.unpack(">H", d[12:14])[0]; p = 14; tracks = []
    while p < len(d):
        n = struct.unpack(">I", d[p + 4:p + 8])[0]; t = d[p + 8:p + 8 + n]; p += 8 + n
        i = 0; tick = 0; st = 0; on = {}; notes = []
        def var():
            nonlocal i
            v = 0
            while True:
                b = t[i]; i += 1; v = v << 7 | b & 127
                if b < 128: return v
        while i < len(t):
            tick += var()
            if t[i] >= 128: st = t[i]; i += 1
            if st == 255: i += 1; l = var(); i += l
            elif st in (240, 247): l = var(); i += l
            else:
                k = st >> 4; a = t[i]; i += 1; b = 0
                if k not in (12, 13): b = t[i]; i += 1
                if k == 9 and b: on[a] = tick
                elif k in (8, 9) and a in on:
                    s = on.pop(a); q = div // 4
                    notes.append((round(s / q), max(1, round((tick - s) / q)), a))
        tracks.append(notes)
    return tracks

TEXTURE = [2, 2, 0, 4, 2, 2, 0, 6, 4, 4, 4, 0, 8, 6, 6, 6, 6, 0, 8, 6, 6, 6, 6, 6, 0, 8, 8, 8, 8, 8, 8, 8, 8, 0, 10, 8, 8, 8, 8, 8]
HUDICON = [[60, 126, 219, 219, 255, 118, 42, 0], [56, 56, 254, 254, 254, 56, 56, 0], [16, 56, 56, 56, 56, 124, 124, 0]]

def sfx_table(sfx):
    """Effects as (control|volume, pitch) per frame, 0 ends one; index 0 means silence."""
    data, start = [0, 0], {}
    for name, steps in sfx.items():
        start[name] = len(data)
        for cv, f in steps: data += [cv, f]
        data.append(0)
    if len(data) > 255: raise SystemExit("ray32: error: r32 sfx blocks are too long (about 120 frames in total)")
    return data, start


def path_tables(rows):
    """Per level: cell -> floor number, and for every goal cell the first step from every floor cell (2 bits)."""
    grid = [(r + "1" * 16)[:16] for r in rows]
    floor = [x | y << 4 for y, r in enumerate(grid) for x, c in enumerate(r) if c in ".0"]
    number = {c: i for i, c in enumerate(floor)}
    steps = (1, 16, -1, -16)                      # right, down, left, up
    idx = [number.get(c, 255) for c in range(len(grid) * 16)]
    table = []
    for goal in floor:
        first, queue = {goal: 0}, [goal]
        for c in queue:                           # breadth first, outwards from the goal
            for d, s in enumerate(steps):
                n = c - s                         # from n, step s reaches c
                if n in number and n not in first and abs((n & 15) - (c & 15)) <= 1:
                    first[n] = d; queue.append(n)
        packed = [0] * ((len(floor) + 3) // 4)
        for i, c in enumerate(floor): packed[i >> 2] |= first.get(c, 0) << (2 * (i & 3))
        table.append(packed)
    return idx, table


def path_asm(rows):
    idx, table = path_tables(rows)
    o = _tab(".idx", idx or [255])
    for name, half in ((".lo", "<"), (".hi", ">")):       # short lines: DASM limits the operands per line
        o += name + "\n" + "".join(" .byte " + ",".join(f"{half}.r{i}" for i in range(k, min(k + 8, len(table)))) + "\n" for k in range(0, len(table), 8))
    return o + "".join(_tab(f".r{i}", t) for i, t in enumerate(table))


def djent(path, out, parts, drum_track, hz):
    """At Doom's Gate arrangement (tracks: 0 riff, 1 drums, 2 guitar, 7 lead). One byte per 16th note and channel.
    Channel 1 plays only the riff (the shot sound never cuts it), channel 0 only the drums. The TIA cannot play the
    MIDI's D1 (37 Hz): the pedal D is moved to 69 Hz with AUDC 1, the tuning where the riff's intervals stay closest."""
    tr = _midi(path); steps = 512
    def audf(note):
        f = hz * 2 ** ((note - 26) / 12)
        return min(range(32), key=lambda n: abs(1200 * math.log2(31440 / 15 / (n + 1) / f)))
    riff = [0] * steps; drums = [0] * steps
    for (t, lo), hi in zip(parts, [p[1] for p in parts[1:]] + [steps]):
        for s, l, a in tr[t]:
            for k in range(l):
                if lo <= s + k < hi: riff[s + k] = (0x40 if k == 0 else 0x80) | audf(a)
    drum = {35: 0, 36: 0, 41: 0, 38: 1, 40: 1, 52: 2}
    for s, l, a in sorted(tr[drum_track], key=lambda x: drum.get(x[2], 0)):
        if s < steps and a in drum: drums[s] = 0xc0 | drum[a]
    _w(out / "fxmusic.inc", "".join(_tab(n, v, True) for n, v in (("MusA0", riff[:256]), ("MusA1", riff[256:]), ("MusB0", drums[:256]), ("MusB1", drums[256:]))))

def _icon(art):
    return [int(r.replace(".", "0").replace("#", "1"), 2) for r in art][::-1]

ICONS = {"IBlank": ["........"] * 10,
    "IEast": ["........", "..#.....", "..###...", "..#####.", "########", "..#####.", "..###...", "..#.....", "........", "........"],
    "ISouth": ["........", "...##...", "...##...", "...##...", "########", ".######.", "..####..", "...##...", "........", "........"],
    "IWest": ["........", ".....#..", "...###..", ".#####..", "########", ".#####..", "...###..", ".....#..", "........", "........"],
    "INorth": ["........", "...##...", "..####..", ".######.", "########", "...##...", "...##...", "...##...", "........", "........"],
    "IVel": ["...##...", "..####..", ".##..##.", ".#.##.#.", ".######.", "#.####.#", "#.####.#", "..####..", ".##..##.", "........"],
    "ISkull": [".######.", "########", "#..##..#", "#..##..#", "########", "###..###", ".######.", ".#.##.#.", "........", "........"],
    "IKing": ["#..##..#", "##.##.##", "########", ".#....#.", ".##..##.", ".######.", "########", "#.####.#", ".##..##.", "........"],
    "IMed": ["........", "..####..", "########", "###..###", "#......#", "###..###", "########", "........", "........", "........"]}

# victory screen: minutes (clock), seconds (hourglass), score (star); 8 rows, top first
WINICON = [[0x3c, 0x52, 0x91, 0x91, 0x9d, 0x81, 0x42, 0x3c], [0x7e, 0x42, 0x24, 0x18, 0x18, 0x24, 0x5a, 0x7e], [0x18, 0x18, 0xff, 0x7e, 0x3c, 0x7e, 0x66, 0x42]]


def _w(path, text):
    """write UTF-8 with LF line endings on every OS"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)


def level_data(levels, colors, out, sprites, art):
    """levels: ray32.py level dicts; walls: the level wall colours ('$9c'...)."""
    n = len(levels)
    num = lambda key, dflt: [int(v.lstrip("$"), 16) for v in colors.get(key, dflt)]
    walls = num("walls", ["9c", "4c", "6c"])
    hue = [walls[i % len(walls)] & 0xf0 for i in range(n)]
    hud = num("hud", ["1e", "0e", "04"]); mp = num("map", ["8a", "0e", "46", "ca", "1e"])
    if len(hud) != 3: raise SystemExit("ray32: error: colors hud: left, right, background")
    if len(mp) != 5: raise SystemExit("ray32: error: colors map: enemy0 enemy1 enemy2 medkit player")
    _w(out / "fxdata0.inc", _tab("LevelHue", hue) + _tab("TexLum", [art.get("texture", TEXTURE)[(27 - y if y < 28 else y - 28) * 40 // 28] for y in range(56)])
        + "".join(f"HudColor{k} = ${v:02x}\n" for k, v in zip("LRB", hud)) + f"MeColor = ${mp[4]:02x}\n")
    if len(levels) > 3: raise SystemExit("ray32: error: r32 fx supports up to 3 levels")
    for k in range(3):
        rows = [r for _, r in levels[min(k, len(levels) - 1)]["map"]]
        _w(out / f"fxpath{k}.inc", path_asm(rows))
    _w(out / "fxsfx.inc", _tab("SfxTab", sfx_table(art.get("sfx", {}))[0]))
    # HUD icons are stored bottom row first; this file is included on a page boundary
    _w(out / "fxicons.inc", "".join(_tab(t, art.get(f"icon{k}", HUDICON[k - 1] if k <= 3 else WINICON[k - 4])[::-1]) for k, t in enumerate(("IconSkull", "IconCross", "IconBullet", "IconClock", "IconSecs", "IconStar"), 1)))
    def solid(lv, x, y):
        rows = [r for _, r in lv["map"]]
        return 0 if y < len(rows) and x < len(rows[y]) and rows[y][x] in ".0 " else 1
    o = ""
    for j, lv in enumerate(levels):
        o += _tab(f"W{j}", [solid(lv, x, y) for y in range(16) for x in range(16)], True)
    o += "WHi\n .byte " + ",".join(f">W{j}" for j in range(n)) + "\n"
    pf = [[], [], [], []]
    for lv in levels:
        for y in range(12):
            cols = [0] * 32
            for x in range(12): cols[4 + 2 * x] = cols[5 + 2 * x] = solid(lv, x, y)
            for g in range(4):
                v = 0
                for j in range(8):
                    if cols[g * 8 + j]: v |= 1 << (7 - j) if g in (0, 2) else 1 << j
                pf[g].append(v)
    o += " align 256\n" + "".join(_tab(nm, v) for nm, v in zip(("Map1L", "Map2L", "Map2R", "Map1R"), pf))
    looks = []
    for j, lv in enumerate(levels):
        m = [(y << 4) | x for x, y, _ in lv["meds"]]
        o += _tab(f"WMed{j}", m + [255] * (3 - len(m)))
        lk = [e[3] for e in lv["enemies"]]
        looks += lk + [0] * (8 - len(lk))
    o += "WMeds\n .byte " + ",".join(f"<WMed{j}" for j in range(n)) + "\nWMedsHi\n .byte " + ",".join(f">WMed{j}" for j in range(n)) + "\n"
    o += _tab("Looks", looks)
    mw = num("mapwalls", []) or [h | 4 for h in hue]
    o += "RowBase\n .byte " + ",".join(str(12 * j) for j in range(n)) + "\nWallC\n .byte " + ",".join(str(mw[j % len(mw)]) for j in range(n)) + "\n"
    o += _tab("IconC", [0] + mp[:4] + list(art["mapitems"][::-1]))   # then exit and key
    icons = {k: _icon(a) for k, a in ICONS.items()}
    for icon, name in (("IVel", "enemy0"), ("ISkull", "enemy1"), ("IKing", "enemy2"), ("IMed", "medkit"), ("IExit", "exit"), ("IKey", "key")):
        if icon in ("IExit", "IKey"): icons[icon] = icons["IMed"]      # without its own art: the medkit shape
        art = sprites.get((name, "far"))   # the game's own art, two blank rows below
        if art: icons[icon] = ([0, 0] + (art if len(art) == 8 else art[::2])[::-1])[:10]
    o += " align 256\n" + "".join(_tab(k, v) for k, v in icons.items())
    _w(out / "fxdata2.inc", o)

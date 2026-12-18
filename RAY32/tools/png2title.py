#!/usr/bin/env python3
"""png2title.py -- turn a PNG into titlescreen-kernel image code, without visualbB.

  python3 png2title.py logo.png --kernel 48x2 --slot 1 --out titlescreen        PNG -> bmp_48x2_1 image file
  python3 png2title.py --decode titlescreen/48x2_1_image.asm out.png            image file -> PNG (to inspect it)

Kernels (the width of the picture, in pixels, must match):
  48x1   48 wide, ONE colour for the whole picture            (file 48x1_<slot>_image.asm)
  48x2   48 wide, a colour per line                           (file 48x2_<slot>_image.asm)
  96x2   96 wide, a colour per line (flickers, 2 frames)      (file 96x2_<slot>_image.asm)
Options:
  --slot N        which copy of the minikernel (1-3 for 48x1/48x2/96x2; match draw_48x2_N in titlescreen_layout.asm)
  --out DIR       titlescreen folder (default: current folder)
  --color HEX     colour byte for 48x1 (e.g. 34 = red); default: the picture's average colour
  --bg HEX        background colour byte of the picture area (48x1/48x2); default 00 (black)
  --pal           write PAL colour bytes (the NTSC ones are translated to the closest PAL hue)
  --threshold N   a pixel is lit when its brightness is >= N (0-255, default 30); --invert lights the dark ones
  --dither MODE   floyd (error diffusion), bayer (ordered pattern) or none (default): grey tones become dot patterns
  --contrast N    -100..100, makes the picture flatter or harsher before converting (default 0)
  --fit           shrink a wider picture to the kernel width (otherwise it must be exactly that wide, narrower is centred)
Needs Pillow (pip install pillow).
"""
import re, sys
from pathlib import Path

def _w(path, text):
    """write UTF-8 with LF line endings on every OS (Windows would otherwise use cp1252 and CRLF)"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)
sys.path.insert(0, str(Path(__file__).resolve().parent))

NTSC = [  # Atari 2600 NTSC colours as 0xRRGGBB, index = TIA colour byte >> 1 (hue*8 + luminance/2)
    0x000000, 0x404040, 0x6c6c6c, 0x909090, 0xb0b0b0, 0xc8c8c8, 0xdcdcdc, 0xf4f4f4,
    0x444400, 0x646410, 0x848424, 0xa0a034, 0xb8b840, 0xd0d050, 0xe8e85c, 0xfcfc68,
    0x702800, 0x844414, 0x985c28, 0xac783c, 0xbc8c4c, 0xcca05c, 0xdcb468, 0xecc878,
    0x841800, 0x983418, 0xac5030, 0xc06848, 0xd0805c, 0xe09470, 0xeca880, 0xfcbc94,
    0x880000, 0x9c2020, 0xb03c3c, 0xc05858, 0xd07070, 0xe08888, 0xeca0a0, 0xfcb4b4,
    0x78005c, 0x8c2074, 0xa03c88, 0xb0589c, 0xc070b0, 0xd084c0, 0xdc9cd0, 0xecb0e0,
    0x480078, 0x602090, 0x783ca4, 0x8c58b8, 0xa070cc, 0xb484dc, 0xc49cec, 0xd4b0fc,
    0x140084, 0x302098, 0x4c3cac, 0x6858c0, 0x7c70d0, 0x9488e0, 0xa8a0ec, 0xbcb4fc,
    0x000088, 0x1c209c, 0x3840b0, 0x505cc0, 0x6874d0, 0x7c8ce0, 0x90a4ec, 0xa4b8fc,
    0x00187c, 0x1c3890, 0x3854a8, 0x5070bc, 0x6888cc, 0x7c9cdc, 0x90b4ec, 0xa4c8fc,
    0x002c5c, 0x1c4c78, 0x386890, 0x5084ac, 0x689cc0, 0x7cb4d4, 0x90cce8, 0xa4e0fc,
    0x003c2c, 0x1c5c48, 0x387c64, 0x509c80, 0x68b494, 0x7cd0ac, 0x90e4c0, 0xa4fcd4,
    0x003c00, 0x205c20, 0x407c40, 0x5c9c5c, 0x74b474, 0x8cd08c, 0xa4e4a4, 0xb8fcb8,
    0x143800, 0x345c1c, 0x507c38, 0x6c9850, 0x84b468, 0x9ccc7c, 0xb4e490, 0xc8fca4,
    0x2c3000, 0x4c501c, 0x687034, 0x848c4c, 0x9ca864, 0xb4c078, 0xccd488, 0xe0ec9c,
    0x442800, 0x644818, 0x846830, 0xa08444, 0xb89c58, 0xd0b46c, 0xe8cc7c, 0xfce08c,
]

def tia_rgb(byte):
    return NTSC[(byte & 0xFE) >> 1]

def nearest_tia(rgb):
    best = min(range(128), key=lambda k: sum((a - b) ** 2 for a, b in zip(rgb, ((NTSC[k] >> 16) & 255, (NTSC[k] >> 8) & 255, NTSC[k] & 255))))
    return best * 2

def die(msg): sys.exit(f"png2title: {msg}")

WIDTH = {"48x1": 48, "48x2": 48, "96x2": 96}

# ---------------- decode: image file -> PNG ----------------
def decode(asm, out):
    from PIL import Image
    text = Path(asm).read_text(encoding="utf-8")
    m = re.search(r"bmp_(\w+?)_window\s*=\s*(\d+)", text)
    if not m: die("not a titlescreen image file")
    tag, window = m[1], int(m[2])
    cols = {}
    cur = None
    for line in text.split("\n"):
        l = line.strip()
        mm = re.fullmatch(rf"bmp_{tag}_(\d\d)", l)
        if mm: cur = int(mm[1]); cols[cur] = []; continue
        mm = re.match(r"(?i)(?:BYTE|\.byte)\s+%([01]{8})", l)
        if mm and cur is not None: cols[cur].append(int(mm[1], 2))
    colors = []
    mm = re.search(rf"bmp_{tag}_colors\s*\n((?:\s*(?i:BYTE|\.byte)\s+\$[0-9a-fA-F]{{2}}.*\n)+)", text)
    if mm: colors = [int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", mm[1])]
    else:
        mc = re.search(rf"bmp_{tag}_color\s*\n(?:.*\n)*?\s*(?i:\.byte|BYTE)\s+\$([0-9a-fA-F]{{2}})", text)
        colors = [int(mc[1], 16)] * window if mc else [0x0e] * window
    ncol = max(cols) + 1
    img = Image.new("RGB", (ncol * 8, window), (0, 0, 0))
    for c in range(ncol):
        data = cols[c][:window]
        for y, b in enumerate(reversed(data)):          # data is stored bottom-up
            col = colors[len(data) - 1 - y] if len(colors) >= len(data) else colors[0]
            v = tia_rgb(col)
            for bit in range(8):
                if b >> (7 - bit) & 1: img.putpixel((c * 8 + bit, y), ((v >> 16) & 255, (v >> 8) & 255, v & 255))
    img.save(out)
    print(f"png2title: decoded {ncol * 8}x{window} -> {out}")

# ---------------- encode: PNG -> image file ----------------
BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

def load_mask(path, width, thr, invert, fit, dither="none", contrast=0):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if im.width > width:
        if not fit: die(f"the picture is {im.width} pixels wide but this kernel is {width}; resize it or add --fit")
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    if im.width < width:
        canvas = Image.new("RGBA", (width, im.height), (0, 0, 0, 0))
        canvas.paste(im, ((width - im.width) // 2, 0)); im = canvas
    if im.height > 250: die(f"the picture is {im.height} lines tall; a title screen has about 192 lines in total")
    k = 1 + contrast / 100.0 if contrast >= 0 else 1 / (1 - contrast / 100.0)   # -100..100 -> 0.5x..2x
    px = [[im.getpixel((x, y)) for x in range(width)] for y in range(im.height)]
    lum = [[(0.299 * r + 0.587 * g + 0.114 * b) if al >= 128 else 0.0 for (r, g, b, al) in row] for row in px]
    if contrast: lum = [[max(0.0, min(255.0, (v - 128) * k + 128)) for v in row] for row in lum]
    if invert: lum = [[(255.0 - v) if px[y][x][3] >= 128 else 0.0 for x, v in enumerate(row)] for y, row in enumerate(lum)]
    h = im.height
    lit = [[False] * width for _ in range(h)]
    if dither == "none":
        for y in range(h):
            for x in range(width): lit[y][x] = px[y][x][3] >= 128 and lum[y][x] >= thr
    elif dither == "bayer":
        for y in range(h):
            for x in range(width): lit[y][x] = px[y][x][3] >= 128 and lum[y][x] > (BAYER4[y % 4][x % 4] + 0.5) * 16
    elif dither == "floyd":
        err = [row[:] for row in lum]
        for y in range(h):
            for x in range(width):
                old = err[y][x]; new = 255.0 if old >= 128 else 0.0
                lit[y][x] = new > 0 and px[y][x][3] >= 128
                e = old - new
                if x + 1 < width: err[y][x + 1] += e * 7 / 16
                if y + 1 < h:
                    if x > 0: err[y + 1][x - 1] += e * 3 / 16
                    err[y + 1][x] += e * 5 / 16
                    if x + 1 < width: err[y + 1][x + 1] += e * 1 / 16
    else: die("--dither: floyd, bayer or none")
    rows = []
    for y in range(h):
        cols = []
        for x in range(width):
            if lit[y][x]:
                r, g, b, _ = px[y][x]
                if dither != "none":                      # dithering lights mid-grey pixels: keep the hue, restore the brightness
                    m = max(r, g, b, 1); r, g, b = (min(255, c * 255 // m) for c in (r, g, b))
                cols.append((r, g, b))
        rows.append((lit[y], cols))
    return rows

def row_color(cols, fallback):
    if not cols: return fallback
    n = len(cols)
    return nearest_tia(tuple(sum(c[i] for c in cols) // n for i in range(3)))

ALIGN = "\n   if >. != >[.+(bmp_{t}_height)]\n      align 256\n   endif\n"

def encode(rows, kernel, slot, color, bg, width):
    tag = f"{kernel}_{slot}"
    h = len(rows)
    ncol = width // 8
    o = [f"bmp_{tag}_window = {h}", f"bmp_{tag}_height = {h}", ""]
    colors, last = [], 0x0e
    for bits, cols in rows:
        last = row_color(cols, last); colors.append(last)
    if "--pal" in sys.argv:          # NTSC colour bytes -> closest PAL hue (tools/palette.py)
        from palette import to_pal
        colors = [to_pal(c) for c in colors]; bg = to_pal(bg)
        if color is not None: color = to_pal(color)
    if kernel == "48x1":
        if color is None:
            allc = [c for _, cs in rows for c in cs]
            color = row_color(allc, 0x0e)
            if "--pal" in sys.argv: color = to_pal(color)
        o += [f" ifnconst bmp_{tag}_PF1", f"bmp_{tag}_PF1", " endif", "        BYTE %00000000",
              f" ifnconst bmp_{tag}_PF2", f"bmp_{tag}_PF2", " endif", "        BYTE %00000000",
              f" ifnconst bmp_{tag}_background", f"bmp_{tag}_background", " endif", f"        BYTE ${bg:02x}", "",
              f" ifnconst bmp_{tag}_color", f"bmp_{tag}_color", " endif", f"\t.byte ${color:02x}"]
        o.append(ALIGN.format(t=tag))
    else:
        o.append(ALIGN.format(t=tag))
        o.append(f" BYTE 0 ; leave this here!" if kernel == "48x2" else "   BYTE $00 ; leave this here!")
        o += ["", f"  ;*** The color of each line in the bitmap, in reverse order...", f"bmp_{tag}_colors "]
        o += [f"\tBYTE ${c:02x}" for c in reversed(colors)]
        if kernel == "48x2":
            o += ["", f" ifnconst bmp_{tag}_PF1", f"bmp_{tag}_PF1", " endif", "        BYTE %00000000",
                  f" ifnconst bmp_{tag}_PF2", f"bmp_{tag}_PF2", " endif", "        BYTE %00000000",
                  f" ifnconst bmp_{tag}_background", f"bmp_{tag}_background", " endif", f"        BYTE ${bg:02x}"]
        o.append(ALIGN.format(t=tag))
    for c in range(ncol):
        o.append(f"bmp_{tag}_{c:02d}")
        for bits, _ in reversed(rows):                      # the kernel reads each column bottom-up
            o.append("\tBYTE %" + "".join("1" if bits[c * 8 + k] else "0" for k in range(8)))
        o.append(ALIGN.format(t=tag))
    return "\n".join(o) + "\n"

def main():
    a = sys.argv[1:]
    if not a or "-h" in a or "--help" in a: sys.exit(__doc__)
    if a[0] == "--decode": return decode(a[1], a[2])
    opt = {}
    pos = []
    i = 0
    while i < len(a):
        if a[i] in ("--invert", "--fit", "--pal"): opt[a[i]] = True
        elif a[i].startswith("--"):
            if i + 1 >= len(a): die(f"{a[i]} needs a value")
            opt[a[i]] = a[i + 1]; i += 1
        else: pos.append(a[i])
        i += 1
    if len(pos) != 1: die("give exactly one PNG file (see --help)")
    kernel = opt.get("--kernel")
    if kernel not in WIDTH: die("choose a kernel with --kernel 48x1, 48x2 or 96x2")
    slot = int(opt.get("--slot", 1))
    if not 1 <= slot <= (8 if kernel != "96x2" else 8): die("--slot must be 1-8")
    dth = opt.get("--dither", "none")
    rows = load_mask(pos[0], WIDTH[kernel], int(opt.get("--threshold", 30)), "--invert" in opt, "--fit" in opt, dth, int(opt.get("--contrast", 0)))
    color = int(opt["--color"], 16) if "--color" in opt else None
    bg = int(opt.get("--bg", "00"), 16)
    out = Path(opt.get("--out", "."))
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{kernel}_{slot}_image.asm"
    _w(dest, encode(rows, kernel, slot, color, bg, WIDTH[kernel]))
    print(f"png2title: wrote {dest} ({len(rows)} lines).\n  In titlescreen_layout.asm list:  draw_{kernel}_{slot}   (and  draw_space N  between pictures)")

if __name__ == "__main__":
    main()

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
  --threshold N   a pixel is lit when its brightness is >= N (0-255, default 30); --invert lights the dark ones
  --fit           shrink a wider picture to the kernel width (otherwise it must be exactly that wide, narrower is centred)
Needs Pillow (pip install pillow).
"""
import re, sys
from pathlib import Path

NTSC = [  # Atari 2600 NTSC colours, index = TIA colour byte >> 1 (hue*8 + luminance/2)
    0x000000, 0x404040, 0x6c6c6c, 0x909090, 0xb0b0b0, 0xc8c8c8, 0xdcdcdc, 0xf4f4f4,
    0x004444, 0x106464, 0x248484, 0x34a0a0, 0x40b8b8, 0x50d0d0, 0x5ce8e8, 0x68fcfc,
    0x002870, 0x144484, 0x285c98, 0x3c78ac, 0x4c8cbc, 0x5ca0cc, 0x68b4dc, 0x78c8ec,
    0x001884, 0x183498, 0x3050ac, 0x4868c0, 0x5c80d0, 0x7094e0, 0x80a8ec, 0x94bcfc,
    0x000088, 0x20209c, 0x3c3cb0, 0x5858c0, 0x7070d0, 0x8888e0, 0xa0a0ec, 0xb4b4fc,
    0x5c0078, 0x74208c, 0x883ca0, 0x9c58b0, 0xb070c0, 0xc084d0, 0xd09cdc, 0xe0b0ec,
    0x780048, 0x902060, 0xa43c78, 0xb8588c, 0xcc70a0, 0xdc84b4, 0xec9cc4, 0xfcb0d4,
    0x840014, 0x982030, 0xac3c4c, 0xc05868, 0xd0707c, 0xe08894, 0xeca0a8, 0xfcb4bc,
    0x880000, 0x9c201c, 0xb04038, 0xc05c50, 0xd07468, 0xe08c7c, 0xeca490, 0xfcb8a4,
    0x7c1800, 0x90381c, 0xa85438, 0xbc7050, 0xcc8868, 0xdc9c7c, 0xecb490, 0xfcc8a4,
    0x5c2c00, 0x784c1c, 0x906838, 0xac8450, 0xc09c68, 0xd4b47c, 0xe8cc90, 0xfce0a4,
    0x2c3c00, 0x485c1c, 0x647c38, 0x809c50, 0x94b468, 0xacd07c, 0xc0e490, 0xd4fca4,
    0x003c00, 0x205c20, 0x407c40, 0x5c9c5c, 0x74b474, 0x8cd08c, 0xa4e4a4, 0xb8fcb8,
    0x003814, 0x1c5c34, 0x387c50, 0x50986c, 0x68b484, 0x7ccc9c, 0x90e4b4, 0xa4fcc8,
    0x00302c, 0x1c504c, 0x347068, 0x4c8c84, 0x64a89c, 0x78c0b4, 0x88d4cc, 0x9cece0,
    0x002844, 0x184864, 0x306884, 0x4484a0, 0x589cb8, 0x6cb4d0, 0x7ccce8, 0x8ce0fc,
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
    text = Path(asm).read_text()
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
def load_mask(path, width, thr, invert, fit):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if im.width > width:
        if not fit: die(f"the picture is {im.width} pixels wide but this kernel is {width}; resize it or add --fit")
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    if im.width < width:
        canvas = Image.new("RGBA", (width, im.height), (0, 0, 0, 0))
        canvas.paste(im, ((width - im.width) // 2, 0)); im = canvas
    if im.height > 250: die(f"the picture is {im.height} lines tall; a title screen has about 192 lines in total")
    rows = []
    for y in range(im.height):
        bits, cols = [], []
        for x in range(width):
            r, g, b, al = im.getpixel((x, y))
            lit = al >= 128 and (0.299 * r + 0.587 * g + 0.114 * b >= thr)
            if invert: lit = al >= 128 and not lit
            bits.append(lit)
            if lit: cols.append((r, g, b))
        rows.append((bits, cols))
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
    if kernel == "48x1":
        if color is None:
            allc = [c for _, cs in rows for c in cs]
            color = row_color(allc, 0x0e)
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
        if a[i] in ("--invert", "--fit"): opt[a[i]] = True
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
    rows = load_mask(pos[0], WIDTH[kernel], int(opt.get("--threshold", 30)), "--invert" in opt, "--fit" in opt)
    color = int(opt["--color"], 16) if "--color" in opt else None
    bg = int(opt.get("--bg", "00"), 16)
    out = Path(opt.get("--out", "."))
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"{kernel}_{slot}_image.asm"
    dest.write_text(encode(rows, kernel, slot, color, bg, WIDTH[kernel]))
    print(f"png2title: wrote {dest} ({len(rows)} lines).\n  In titlescreen_layout.asm list:  draw_{kernel}_{slot}   (and  draw_space N  between pictures)")

if __name__ == "__main__":
    main()

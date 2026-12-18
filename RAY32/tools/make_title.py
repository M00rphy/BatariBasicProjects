#!/usr/bin/env python3
"""make_title.py -- write the images of a bB titlescreen-kernel title page without any art tool.

    python3 make_title.py <titlescreen folder> "CRIPTA" "FIRE" [--color34] [--color2 0e] [--pal]

Line 1 (up to 6 letters) goes in the 48x1_1 bitmap, line 2 (up to 6 letters) in 48x1_2, each letter 6x20 pixels
in the 3x5 font that ray32.py uses for the end screens.  Colours are hex bytes, e.g. --color 34 (red).
Use together with a titlescreen_layout.asm that lists draw_48x1_1 / draw_space / draw_48x1_2.
"""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ray32 import FONT

def _w(path, text):
    """write UTF-8 with LF line endings on every OS (Windows would otherwise use cp1252 and CRLF)"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)

H = 32
def column(ch, hscale=2, vscale=4):
    glyph = FONT[ch]
    rows = []
    for r in range(5):
        bits = "".join(("1" if glyph[r][b] == "1" else "0") * hscale for b in range(3))
        bits = ("0" + bits).ljust(8, "0")[:8]
        rows += [bits] * vscale
    rows = rows[::-1]   # the kernel reads each column bottom-up
    top = (H - len(rows)) // 2
    return ["00000000"] * top + rows + ["00000000"] * (H - top - len(rows))

def image(n, text, color, bg="c2"):
    if "--pal" in sys.argv:      # colours given as NTSC bytes -> closest PAL hue
        from palette import to_pal
        color = "%02x" % to_pal(int(color, 16)); bg = "%02x" % to_pal(int(bg, 16))
    text = text.upper()[:6].center(6)
    o = [f"bmp_48x1_{n}_window = {H}", f"bmp_48x1_{n}_height = {H}", ""]
    o += [f" ifnconst bmp_48x1_{n}_PF1", f"bmp_48x1_{n}_PF1", " endif", "        BYTE %00000000",
          f" ifnconst bmp_48x1_{n}_PF2", f"bmp_48x1_{n}_PF2", " endif", "        BYTE %00000000",
          f" ifnconst bmp_48x1_{n}_background", f"bmp_48x1_{n}_background", " endif", f"        BYTE ${bg}", "",
          f" ifnconst bmp_48x1_{n}_color", f"bmp_48x1_{n}_color", " endif", f"\t.byte ${color}", "",
          f"   if >. != >[.+bmp_48x1_{n}_height]", "\talign 256", "   endif", ""]
    for k, ch in enumerate(text):
        o.append(f"bmp_48x1_{n}_0{k}")
        o += [f"\tBYTE %{r}" for r in column(ch)]
        o += ["", f"   if >. != >[.+(bmp_48x1_{n}_height)]", "      align 256", "   endif", ""]
    return "\n".join(o) + "\n"

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) < 2 or "-h" in sys.argv: sys.exit(__doc__)
    folder = Path(a[0])
    opts = {sys.argv[i]: sys.argv[i + 1] for i in range(len(sys.argv) - 1) if sys.argv[i].startswith("--")}
    _w((folder / "48x1_1_image.asm"), image(1, a[1], opts.get("--color", "34")))
    if len(a) > 2: _w((folder / "48x1_2_image.asm"), image(2, a[2], opts.get("--color2", "0e")))
    print(f"make_title: wrote images in {folder}")
if __name__ == "__main__":
    main()

"""NTSC -> PAL colour translation for the Atari 2600 (TIA colour byte = hue<<4 | luminance<<1).

PAL hues are not the NTSC ones, so a game written with NTSC colour bytes would show the wrong colours on a PAL TV.
PAL_HUE[(byte >> 1) & 127] gives, for each NTSC (hue, luminance), the PAL hue (same luminance) whose RGB is closest
to the NTSC colour, measured with the two palettes of the Javatari emulator (weighted RGB distance).
"""
PAL_HUE = [
    0, 0, 0, 0, 0, 0, 0, 0,
    3, 3, 3, 3, 2, 2, 2, 2,
    4, 4, 4, 4, 4, 4, 4, 4,
    4, 4, 4, 4, 4, 4, 4, 4,
    6, 6, 6, 6, 6, 6, 6, 6,
    8, 8, 8, 8, 8, 8, 8, 8,
    12, 12, 10, 10, 10, 10, 10, 10,
    13, 13, 13, 13, 13, 13, 13, 12,
    13, 13, 13, 13, 13, 13, 13, 13,
    11, 11, 11, 11, 11, 11, 11, 11,
    11, 9, 9, 9, 9, 9, 9, 9,
    5, 5, 5, 5, 5, 5, 5, 5,
    5, 5, 5, 5, 5, 5, 5, 5,
    5, 3, 3, 3, 3, 3, 3, 3,
    3, 3, 3, 3, 3, 3, 3, 3,
    4, 4, 4, 4, 4, 4, 2, 2,
]

def to_pal(byte):
    """Translate one NTSC colour byte to the closest PAL one (hue 0 = greys stay as they are)."""
    return (PAL_HUE[(byte >> 1) & 127] << 4) | (byte & 0x0F)

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2: sys.exit("usage: python3 palette.py 9c 4c $2e ...   (NTSC colour bytes in hex -> closest PAL bytes)")
    for a in sys.argv[1:]:
        b = int(a.lstrip("$").replace("0x", ""), 16)
        print(f"NTSC ${b:02x} -> PAL ${to_pal(b):02x}")

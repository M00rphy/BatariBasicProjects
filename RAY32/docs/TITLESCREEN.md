# Title screens without visualbB

RAY32 works with the batari Basic **titlescreen kernel** (a bank-2 module that draws a title before the 3D game starts;
see TUTORIAL 6b). visualbB's title editor only runs on Windows, so this project ships two small tools that write the
kernel's image files from the command line (Linux, macOS, Windows; Python 3 + Pillow).

| Tool | Use |
|---|---|
| `tools/make_title.py` | text only: `python3 make_title.py titlescreen "CRIPTA" "FIRE" --color 34` |
| `tools/png2title.py` | any PNG: `python3 png2title.py logo.png --kernel 96x2 --slot 1 --out titlescreen` |

`png2title.py --decode titlescreen/48x2_1_image.asm preview.png` turns an image file back into a PNG, so you can check
(or import) pictures made with visualbB.

## The three picture kernels

| Kernel | Width | Colour | File | List in `titlescreen_layout.asm` |
|---|---|---|---|---|
| 48x1 | 48 px | one colour for the whole picture | `48x1_N_image.asm` | `draw_48x1_N` |
| 48x2 | 48 px | one colour per line | `48x2_N_image.asm` | `draw_48x2_N` |
| 96x2 | 96 px | one colour per line (two-frame flicker) | `96x2_N_image.asm` | `draw_96x2_N` |

`N` is the slot (1-8 exist; the layout uses whichever you list). Put `draw_space N` between pictures. A pixel is lit when
its brightness is at least `--threshold` (default 30, so dark Atari colours work); `--invert` lights the dark ones.
Transparent pixels are off.

**Dithering and contrast** (same idea as visualbB's ImgtoCode): a picture with grey tones turns into dot patterns.
`--dither floyd` (error diffusion, smoother) or `--dither bayer` (regular pattern, steadier on the flickering 96x2);
`--contrast -100..100` flattens or hardens the picture before converting. Without `--dither` a pixel is simply on or off.
Example: `python3 png2title.py planet.png --kernel 96x2 --dither floyd --contrast 20 --out titlescreen`. A wider picture needs `--fit`; a narrower one is centred. Picture colours are matched to the
nearest Atari NTSC colour (per line for 48x2/96x2; `--color HEX` forces one colour).

## How the format was found (no visualbB available)
The files were reverse-engineered from the sample files that ship with visualbB's titlescreen folder and from real
pictures in the AnimsRevenge project:
- each picture is stored as 6 (48 px) or 12 (96 px) columns of one byte per line, bit 7 = leftmost pixel, **bottom line first**;
- 48x2 and 96x2 add a colour table (one byte per line, also bottom-up) preceded by a spare byte the kernel reads;
- the `window` constant is the number of displayed lines, `height` the stored lines (may be larger).

Colours: pixel colours become the nearest Atari NTSC colour; checked in the emulator with red, blue, green, yellow,
orange and purple stripes (they appear as the same colours). The colour table is read bottom-up like the bitmap.

Verification (all done with the real files): decoding a picture and encoding it again reproduces the original
**bitmap bytes exactly** for 48x2 (Bentley's mask) and 96x2 (191 visible lines; the original stores one spare line the
kernel never shows) and 48x1 (the original has one stray extra byte at the end of its last column). The encoded files
also compile and display in the emulator: a new 96x2 picture with a colour gradient and a 48x2 picture rendered correctly.

## Known limits
- Frame length depends on the pictures: a title of 48-wide pictures only measured 262-368 lines per frame in the
  emulator; the 96x2 test title measured about 500 lines. This is the titlescreen kernel's own timing, not RAY32's; test
  your title in Stella before shipping.
- The 96x2 kernel flickers (half of the pixels per frame), so it looks striped on a still image.
- Only the NTSC palette is used for matching colours (PAL machines show different hues for the same colour byte).
- The tools do not edit `titlescreen_layout.asm`; list the pictures there yourself.
- visualbB's music tool is not replaced.

## PAL
`make_title.py` and `png2title.py` take `--pal`: the colour bytes are translated to the closest PAL hue (`tools/palette.py`). See PAL.md.

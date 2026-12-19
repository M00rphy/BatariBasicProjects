#!/usr/bin/env python3
"""Embed the RAY32 kernel into four bank sections of a bB 64K (EF / EFSC) ROM.

Usage: python3 tools/bundle_ef.py [out_dir] [first_bank=9]

Writes ray32_b0.asm .. ray32_b3.asm. In game.bas each file is pulled into its
own bank with a plain asm block:

    bank 9
    asm
    include "ray32_b0.asm"
    end

All RAY32 symbols get an R32_ prefix so they cannot collide with the user's bB
labels or dim aliases. The bank-switch stubs sit at $1F90 of every bank (below
bB's own stub at $1FBC) and hotspots are the EF ones ($1FE0 + bank - 1).
"""
import os, re, sys, pathlib

FX = os.environ.get("R32_FX") == "1"
# FX: three extra banks (bB banks 3-5) share the switching stubs
FX_FILES = (("fx0", "frame.inc", 3), ("fx1", "music.inc", 4), ("fx2", "view2d.inc", 5))
FX_ENTRIES = (("FxInitCall", 3, "FxInit"), ("FxFrameCall", 3, "FxFrame"), ("HudCall", 3, "HudKernel"), ("MusicCall", 4, "MusicTick"), ("View2DCall", 5, "View2D"), ("RulesCall", 6, "RulesTop"))
def _w(path, text):
    """write UTF-8 with LF line endings on every OS (Windows would otherwise use cp1252 and CRLF)"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
root = pathlib.Path(__file__).resolve().parent.parent
kernel = root / "kernel"
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / "dist" / "ef"
first = int(sys.argv[2]) if len(sys.argv) > 2 else 9
hot = [0x1FE0 + first - 1 + i for i in range(4)]
inc = re.compile(r'^\s*include\s+"(ray32/[^"]+)"\s*$')

def read(rel):
    return (kernel / rel).read_text(encoding="utf-8")

def inline(rel, depth=0):
    res = []
    for line in read(rel).splitlines():
        m = inc.match(line)
        res.append(inline(m.group(1), depth + 1) if m else line)
    return "\n".join(res)

# ---- 1. collect every symbol RAY32 defines --------------------------------

def split_defaults(rel, marker):
    """Split a defaults/*.inc file into (level-independent head, level-specific tail) at `marker`."""
    lines = inline(rel).splitlines()
    i = next(n for n, l in enumerate(lines) if l.strip() == marker)
    if i > 0 and lines[i - 1].strip() == "align 256":
        i -= 1
    return "\n".join(lines[:i]), "\n".join(lines[i:])

NL = 8   # engine supports up to 8 user level macros R32_L0..R32_L7

def run_level(k, mode):
    return (f"R32_MODE SET {mode}\nR32_NE SET 0\nR32_NM SET 0\nR32_ROWS SET 0\n"
            f" if R32_NLEVELS > {k}\n R32_L{k}\n endif")

def per_level(fn):
    return "\n".join(f" if R32_NLEVELS > {k}\n" + fn(k) + "\n endif" for k in range(NL))

def ray_custom(b):
    """Map pages, medkit lists and pointer tables for ray bank b, driven by the user's R32_Lk macros."""
    o = []
    for k in range(NL):
        o.append(f" if R32_NLEVELS > {k}\n align 256\nR{b}Map{k}\n{run_level(k, 1)}\n ds (16 - R32_ROWS) * 16, 1\n endif")
    o.append(f"R{b}MapHi")
    o += [f" if R32_NLEVELS > {k}\n .byte >R{b}Map{k}\n endif" for k in range(NL)]
    for k in range(NL):
        o.append(f" if R32_NLEVELS > {k}\nR{b}Med{k}\n{run_level(k, 2)}\n ds 3 - R32_NM, 255\n endif")
    o.append(f"R{b}MedLo")
    o += [f" if R32_NLEVELS > {k}\n .byte <R{b}Med{k}\n endif" for k in range(NL)]
    o.append(f"R{b}MedHi")
    o += [f" if R32_NLEVELS > {k}\n .byte >R{b}Med{k}\n endif" for k in range(NL)]
    return "\n".join(o)

def game_custom():
    o = []
    for k in range(NL):
        o.append(f" if R32_NLEVELS > {k}\n align 256\nGMap{k}\n{run_level(k, 1)}\n ds (16 - R32_ROWS) * 16, 1\n endif")
    o.append("GMapHi")
    o += [f" if R32_NLEVELS > {k}\n .byte >GMap{k}\n endif" for k in range(NL)]
    for k in range(NL):
        o.append(f" if R32_NLEVELS > {k}\nGEnemy{k}\n{run_level(k, 3)}\n ds 7 - R32_NE, 255\n"
                 f"GHP{k}\n{run_level(k, 4)}\n ds 7 - R32_NE, 0\n"
                 f"GLook{k}\n{run_level(k, 6)}\n ds 7 - R32_NE, 0\n"
                 f"GMed{k}\n{run_level(k, 2)}\n ds 3 - R32_NM, 255\n endif")
    for sfx, op in (("Lo", "<"), ("Hi", ">")):
        o.append(f"GLook{sfx}")
        o += [f" if R32_NLEVELS > {k}\n .byte {op}GLook{k}\n endif" for k in range(NL)]
    for nm in ("Enemy", "HP", "Med"):
        for sfx, op in (("Lo", "<"), ("Hi", ">")):
            o.append(f"G{nm}{sfx}")
            o += [f" if R32_NLEVELS > {k}\n .byte {op}G{nm}{k}\n endif" for k in range(NL)]
    o.append(" R32_STARTS")
    o.append("GCount")
    for k in range(NL):
        o.append(f" if R32_NLEVELS > {k}\n{run_level(k, 0)}\n .byte R32_NE\n endif")
    return "\n".join(o)

def radar_custom():
    o = []
    for k in range(NL):
        o.append(f" if R32_NLEVELS > {k}\nRadarMap{k}\n .byte 248,248,248,248,248,248,248,248,248,248,248,248\n{run_level(k, 5)}\n"
                 " .byte 248,248,248,248,248,248,248,248,248,248,248,248\n endif")
    o.append("RadarLo")
    o += [f" if R32_NLEVELS > {k}\n .byte <RadarMap{k}\n endif" for k in range(NL)]
    o.append("RadarHi")
    o += [f" if R32_NLEVELS > {k}\n .byte >RadarMap{k}\n endif" for k in range(NL)]
    return "\n".join(o)

def with_custom(generic, custom, specific):
    return generic + "\n if R32_CUSTOM_LEVELS\n" + custom + "\n else\n" + specific + "\n endif"

def ray_block(b):
    gen, spec = split_defaults(f"ray32/defaults/raydata{b}.inc", f"R{b}Map0")
    return with_custom(gen, ray_custom(b), spec)

ray_blk = re.compile(r' if R32_CUSTOM_ASSETS\n include "raydata(\d)\.inc"\n else\n include "ray32/defaults/raydata\d\.inc"\n endif')
def ray_src(b):
    t = read(f"ray32/ray{b}.inc")
    t, n = ray_blk.subn(lambda m: "\n" + ray_block(b) + "\n", t)
    assert n == 1
    return "\n".join(inline_text(t))

def inline_text(t):
    out_ = []
    for line in t.splitlines():
        m = inc.match(line)
        out_.append(inline(m.group(1)) if m else line)
    return out_

rad_gen, rad_spec = split_defaults("ray32/defaults/radar.inc", "RadarMap0")
rad_gen, rad_row = rad_spec.split("RadarRow", 1)[0], "RadarRow" + rad_spec.split("RadarRow", 1)[1]
gd_spec, gd_gen = split_defaults("ray32/defaults/gamedata.inc", "GMoveX")
# split_defaults(... "GMoveX") returned (head-before-GMoveX, GMoveX-and-after) -> specific=head
_g = inline("ray32/game.inc")
_old = _g[_g.index(" lda #0\n sta s0kind\n lda level\n cmp #1"):_g.index("GEnemySize\n ldx tray")]
_new = (" if R32_CUSTOM_LEVELS\n ldy level\n lda GLookLo,y\n sta ptr\n lda GLookHi,y\n sta ptr+1\n txa\n tay\n"
        " lda (ptr),y\n sta s0kind\n else\n" + _old + " endif\n")
_g = _g.replace(_old, _new)
game_text = (_g + "\n"
             + with_custom("", radar_custom() + "\n" + rad_row, inline("ray32/defaults/radar.inc")) + "\n"
             + with_custom("", game_custom(), gd_spec) + "\n" + gd_gen)
PAL = os.environ.get("R32_REGION", "ntsc").lower() == "pal"
PAL_VBLANK, PAL_OVERSCAN = int(os.environ.get("R32_PAL_VB", 72)), int(os.environ.get("R32_PAL_OS", 66))   # TIM64T values: 43 / 37 on NTSC
PAL_FX_VBLANK, PAL_FX_OVERSCAN = int(os.environ.get("R32_PAL_FX_VB", 69)), int(os.environ.get("R32_PAL_FX_OS", 70))   # with r32 fx: 40 / 39 on NTSC

def pal_main(t):
    """PAL build of main.inc: longer blanking (312 lines instead of 262) and PAL colour bytes."""
    from palette import to_pal
    def conv_hex(m): return m.group(1) + ",".join("$%02x" % to_pal(int(x, 16)) for x in re.findall(r"\$([0-9a-fA-F]{2})", m.group(2)))
    for nm in ("WallColor", "WallDark", "SpriteColor", "TorchColor", "TorchColorFlash"):
        t, n = re.subn(rf"(?m)^({nm} \.byte )([^\n]+)$", conv_hex, t); assert n == 1, nm
    t, n = re.subn(r"(?ms)^(Background\n \.byte )([^\n]+)$", lambda m: m.group(1) + ",".join(str(to_pal(int(x))) for x in m.group(2).split(",")), t); assert n == 1
    t, n = re.subn(r"(?m)^ lda #\$(ce|02|0e|1c|44|4a)$", lambda m: " lda #$%02x" % to_pal(int(m.group(1), 16)), t); assert n >= 7, n   # the rest of the colours come from the game file, already translated
    for old_, new_ in ((" lda #43\n sta TIM64T", f" lda #{PAL_VBLANK}\n sta TIM64T"), (" lda #37\n sta TIM64T", f" lda #{PAL_OVERSCAN}\n sta TIM64T")):
        assert t.count(old_) == 1, old_; t = t.replace(old_, new_)
    for old_, new_ in ((" lda #40\n bne MVBSet", f" lda #{PAL_FX_VBLANK}\n bne MVBSet"), (" lda #68\nMVBSet", f" lda #{PAL_FX_VBLANK + 27}\nMVBSet"),
                       (" lda #39\n bne MOSSet", f" lda #{PAL_FX_OVERSCAN}\n bne MOSSet"), (" lda #66\nMOSSet", f" lda #{PAL_FX_OVERSCAN + 27}\nMOSSet")):
        assert t.count(old_) == 1, old_; t = t.replace(old_, new_)      # the r32 fx timers (2D map / 3D view)
    return t

def main_src():
    t = read("ray32/main.inc")
    if PAL: t = pal_main(t)
    blk = re.compile(r' if R32_CUSTOM_ASSETS\n include "sprites\.inc"\n else\n include "ray32/defaults/sprites\.inc"\n endif')
    t, n = blk.subn(lambda m: " if R32_CUSTOM_ASSETS\n R32_SPRITES\n else\n" + inline("ray32/defaults/sprites.inc") + "\n endif", t)
    assert n == 1
    for nm, mac in (("WallColor", "R32_WALLCOLORS"), ("WallDark", "R32_WALLDARKS"), ("SpriteColor", "R32_SPRITECOLORS")):
        pat_ = re.compile(rf'(?m)^{nm} (\.byte [^\n]+)$')
        t, n = pat_.subn(lambda m: f"{nm}\n if R32_CUSTOM_ASSETS\n {mac}\n else\n {m.group(1)}\n endif", t)
        assert n == 1, nm
    for nm, mac in (("TorchL", "R32_TORCHL"), ("TorchR", "R32_TORCHR"), ("TorchColor", "R32_TORCHC"), ("TorchColorFlash", "R32_TORCHF")):
        t, n = re.subn(rf'(?m)^{nm} (\.byte [^\n]+)$', lambda m: f"{nm}\n if R32_CUSTOM_ASSETS\n {mac}\n else\n {m.group(1)}\n endif", t)
        assert n == 1, nm
    t, n = re.subn(r"(?m)^Background\n (\.byte [^\n]+)$", lambda m: f"Background\n if R32_CUSTOM_ASSETS\n R32_SKY\n else\n {m.group(1)}\n endif", t)
    assert n == 1, "Background"
    return "\n".join(inline_text(t))

sources = {
    "b0": ray_src(0),
    "b1": ray_src(1),
    "b2": game_text,
    "b3": main_src(),
}
layout = inline("ray32/layout.inc")
if os.environ.get("R32_FX") == "1":
    layout += "\n" + read("ray32fx/layout.inc")
    for _k, _f in (("fx0", "frame.inc"), ("fx1", "music.inc"), ("fx2", "view2d.inc")):
        sources[_k] = re.sub(r'(?m)^ include "(fx\w+\.inc)"$', lambda m: (out / m.group(1)).read_text(encoding="utf-8"), read("ray32fx/" + _f))
        if PAL:   # 50 frames per second: the djent beat and the play clock keep their real speed
            for old_, new_ in (("fx1", " adc #46\n"), ("fx0", " and #15 ; clock-extra\n cmp #15 ; clock-extra\n")):
                if _k == old_:
                    assert sources[_k].count(new_) == 1, new_
                    sources[_k] = sources[_k].replace(new_, " adc #55\n" if old_ == "fx1" else " and #3\n cmp #3\n")
KEEP = {"processor", "include", "ifconst", "ifnconst", "endif", "if", "else", "align",
        "echo", "ORG", "RORG", "repeat", "repend", "ds", "SEG", "subroutine"}
labels = set()
for text in list(sources.values()) + [layout]:
    for m in re.finditer(r'^([A-Za-z_][A-Za-z0-9_]*)(?=\s|$|=)', text, re.M):
        if m.group(1) not in KEEP:
            labels.add(m.group(1))
# hardware registers come from bB's own vcs.h with identical values: never rename
HW = set("""VSYNC VBLANK WSYNC NUSIZ0 NUSIZ1 COLUP0 COLUP1 COLUPF COLUBK CTRLPF PF0 PF1 PF2
RESP0 RESP1 AUDC0 AUDF0 AUDV0 AUDC1 AUDF1 AUDV1 GRP0 GRP1 ENAM0 ENAM1 HMP0 HMP1 HMOVE HMCLR VDELP0 VDELP1
INPT4 INPT5 SWCHA SWCHB INTIM TIM64T""".split())
labels -= HW
if FX: labels |= {name for name, _, _ in FX_ENTRIES}
labels = sorted(labels, key=len, reverse=True)
pat = re.compile(r'(?<![A-Za-z0-9_.$%])(' + "|".join(map(re.escape, labels)) + r')(?![A-Za-z0-9_])')

def rename(text):
    out_lines = []
    for line in text.splitlines():
        code, sep, comment = line.partition(";")
        # keep dotted aliases (.R32Move) for bB's compiled gosub/goto
        code = re.sub(r'(?<![A-Za-z0-9_.])\.(R32[A-Za-z0-9_]*)', r'.\1', code)
        code = pat.sub(lambda m: "R32_" + m.group(1) if not m.group(1).startswith("R32") else m.group(1), code)
        out_lines.append(code + sep + comment)
    return "\n".join(out_lines)

# ---- 2. per-bank text ------------------------------------------------------
STUB_AT = 0x1F90
RULES_AT = 0x1F10   # calls between the game's bB rules (bank 6) and the engine
RULE_CALLS = (("Move", 11, "R32Move"), ("CollectMed", 11, "R32CollectMed"), ("Chase", 11, "R32Chase"),
              ("Step2D", 5, "Step2D"), ("Aim2D", 5, "Aim2D"), ("Near2D", 5, "Near2D"))

PATH_BANK, PATH_AT = 13, 0x1200

def rules_block():
    hot_of = lambda bank: 0x1FE0 + bank - 1
    o = f""" if (* & $1FFF) > {RULES_AT}
 echo "*** RAY32 ERROR: bank too big for the rules call block. Remove about", ((* & $1FFF) - {RULES_AT}), "bytes"
 err
 endif
 echo "RAY32 FX: free before the call block", ({RULES_AT} - (* & $1FFF))
 ds ({RULES_AT} - (* & $1FFF)), 0
"""
    for _, bank, label in RULE_CALLS:
        o += f" lda ${hot_of(bank):04X}\n jsr [{label if label.startswith("R32") else "R32_" + label} & $FFFF]\n lda ${hot_of(6):04X}\n rts\n"
    # seventh call: the path bank of the current level (13, 14 or 15), same code and address in each
    o += f" ldx R32_level\n lda ${hot_of(PATH_BANK):04X},x\n jsr [R32_HuntCode & $FFFF]\n lda ${hot_of(6):04X}\n rts\n"
    o += f" lda ${hot_of(11):04X}\n jmp [R32Yield & $FFFF]\n lda ${hot_of(6):04X}\n jmp [R32_RulesTop & $FFFF]\n"
    return o

def rules_names():
    names = [n for n, _, _ in RULE_CALLS] + ["Hunt"]
    o = "".join(f"R32_X{n} = ${RULES_AT + 10 * i:04X}\n" for i, n in enumerate(names))
    o += f"R32_XYield = ${RULES_AT + 72:04X}\nR32_XEnter = ${RULES_AT + 78:04X}\n"
    # the dotted names are what bB's gosub / goto compile to; plain addresses, no forward references
    return o + "".join(f".R32X{n} = ${RULES_AT + 10 * i:04X}\n" for i, n in enumerate(names)) + f".R32XYield = ${RULES_AT + 72:04X}\n"
FX_AT = 0x1F68   # FX stubs: only in the banks that call them (kernel + FX banks)
def stubs(fx=False):
    lead = ""
    if fx:
        lead = f""" if (* & $1FFF) > {FX_AT}
 echo "*** RAY32 ERROR: FX bank too big. Remove about", ((* & $1FFF) - {FX_AT}), "bytes"
 err
 endif
 echo "RAY32 FX: kernel bank has", ({FX_AT} - (* & $1FFF)), "bytes free"
 ds ({FX_AT} - (* & $1FFF)), 0
""" + "".join(f" lda ${0x1FE0 + bank - 1:04X}\n jmp [R32_{label} & $FFFF]\n" for _, bank, label in FX_ENTRIES)
    return lead + f""" if (* & $1FFF) > {STUB_AT}
 echo "*** RAY32 ERROR: this bank is too big (RAY32 code + your BASIC logic). Remove about", ((* & $1FFF) - {STUB_AT}), "bytes of BASIC"
 err
 endif
 {"; (free space reported above)" if fx else f'echo "RAY32: bank has", ({STUB_AT} - (* & $1FFF)), "bytes free"'}
 ds ({STUB_AT} - (* & $1FFF)), 0
 lda ${hot[0]:04X}
 jmp [R32_B0 & $FFFF]
 lda ${hot[1]:04X}
 jmp [R32_B1 & $FFFF]
 lda ${hot[2]:04X}
 jmp [R32_GEntry & $FFFF]
 lda ${hot[3]:04X}
 rts
 lda ${hot[3]:04X}
 jmp [R32_Reset & $FFFF]
 lda ${hot[2]:04X}
 jmp [R32_GRadar & $FFFF]
"""

hdr = ("; RAY32 v0.1 embedded kernel bank %s (generated by tools/bundle_ef.py - do not edit)\n"
       "; Hotspots %s\n")
files = {}
for i, key in enumerate(("b0", "b1", "b2", "b3")):
    body = rename(sources[key])
    body = body.replace("jmp game", "jmp R32_UserCallback")
    if key == "b3":
        old = " lda SWCHB\n and #1\n bne R32_MNoReset"
        assert old in body, "main.inc reset check not found"
        body = body.replace(old, " ifconst R32_EXIT\n lda SWCHB\n and #8\n beq R32_MNoSelect\n jmp R32_ExitHook\nR32_MNoSelect\n endif\n" + old)
    # drop the original F6 absolute origin
    body = re.sub(r'(?m)^\s*(ORG|RORG)\s.*$', '', body)
    if key == "b3":
        # in-3D music (r32 music3d): tick once per frame inside the timed vblank, and let the music take voice 0 back after a sound effect
        q = f" lda #{PAL_VBLANK if PAL else 43}\n sta TIM64T\n"
        assert body.count(q) == 1, "vblank timer not found"
        body = body.replace(q, q + " ifconst R32_MUSIC\n jsr R32_MusicTick\n endif\n")
        q = "R32_MQuiet\n lda #0\n sta AUDV0\n"
        assert body.count(q) == 1, "MQuiet not found"
        body = body.replace(q, "R32_MQuiet\n ifconst R32_MUSIC\n jsr R32_MVoice0\n else\n lda #0\n sta AUDV0\n endif\n")
        body += "\n ifconst R32_MUSIC\n include \"ray32_music.asm\"\n endif\n"
    head = hdr % (i, ", ".join("$%04X" % h for h in hot))
    start = {"b0": "R32_B0", "b1": "R32_B1", "b2": "R32_B2", "b3": "R32_B3"}[key]
    text = head + start + "\n" + body + "\n" + (rules_block() if FX and key == "b2" else "") + stubs(FX and key == "b3")
    files[key] = text
common = rename(layout)
common = re.sub(r'(?m)^R32_(Ray0Call|Ray1Call|GameCall|MainReturn|ResetCall|RadarCall)\s*=.*$', '', common)
common += "\nR32_mail0 = R32_mail\nR32_mail1 = R32_mail+1\nR32_mail2 = R32_mail+2\nR32_mail3 = R32_mail+3\nR32_mail4 = R32_mail+4\nR32_mail5 = R32_mail+5\nR32_mail6 = R32_mail+6\nR32_mail7 = R32_mail+7\n"
common += "\n ifnconst R32_CUSTOM_ASSETS\nR32_CUSTOM_ASSETS = 0\n endif\n"
common += "\n ifnconst R32_CUSTOM_LEVELS\nR32_CUSTOM_LEVELS = 0\n endif\n ifnconst R32_NLEVELS\nR32_NLEVELS = 3\n endif\n"
rx = []
for x in range(12):
    t = []
    for n in range(5):
        i = x + n - 2
        t.append(f"({'1' if i < 0 else f'R32_S{i}'}<<{7-n})")
    rx.append(" .byte " + "|".join(t) + "\n")
common += """
 MAC R32_ROW
 if R32_MODE == 1
 .byte {1},{2},{3},{4},{5},{6},{7},{8},{9},{10},{11},{12},{13},{14},{15},{16}
 endif
 if R32_MODE == 5
""" + "".join(f"R32_C{i} SET {{{i+1}}}\nR32_S{i} SET 1-((R32_MAPW>{i})&&(R32_C{i}==0))\n" for i in range(16)) + "".join(rx) + """
 endif
R32_ROWS SET R32_ROWS+1
 ENDM
 MAC R32_ENEMY
 if R32_MODE == 3
 .byte {1}|({2}<<4)
 endif
 if R32_MODE == 4
 .byte {3}
 endif
 if R32_MODE == 6
 .byte {4}
 endif
R32_NE SET R32_NE+1
 if R32_NE > R32_SLOTS
 echo "*** RAY32 ERROR: too many enemies in a level; R32_SLOTS =", R32_SLOTS
 err
 endif
 ENDM
 MAC R32_PAGE
 align 256
{1}
R32_PG SET *
 ENDM
 MAC R32_AT
 if (* - R32_PG) > {1}
 echo "*** RAY32 ERROR: sprite data overlaps offset", {1}
 err
 endif
 ds {1} - (* - R32_PG), 0
 ENDM
 MAC R32_PAGEEND
 if (* - R32_PG) > 256
 echo "*** RAY32 ERROR: sprite page larger than 256 bytes"
 err
 endif
 ds 256 - (* - R32_PG), 0
 ENDM
 MAC R32_MED
 if R32_MODE == 2
 .byte {1}|({2}<<4)
 endif
R32_NM SET R32_NM+1
 ENDM
"""
common += f"\nR32_Ray0Call = ${STUB_AT:04X}\nR32_Ray1Call = ${STUB_AT+6:04X}\nR32_GameCall = ${STUB_AT+12:04X}\n"
common += f"R32_MainReturn = ${STUB_AT+18:04X}\nR32_ResetCall = ${STUB_AT+22:04X}\nR32_RadarCall = ${STUB_AT+28:04X}\n"
out.mkdir(parents=True, exist_ok=True)
if FX:
    common += "".join(f"R32_{name} = ${FX_AT + 6 * i:04X}\n" for i, (name, _, _) in enumerate(FX_ENTRIES))
    for key, _, bank in FX_FILES:
        body = rename(sources[key])
        _w((out / f"ray32_{key}.asm"), f"; RAY32 FX bank {bank} (generated by tools/bundle_ef.py - do not edit)\n" + body + "\n" + (rules_block() if key == "fx2" else "") + stubs(True))
    common += rules_names()
    bank6 = rules_block() + "".join(f" ds ({FX_AT + 6 * i} - (* & $1FFF)), 0\n lda ${0x1FE0 + bank - 1:04X}\n jmp [R32_{label} & $FFFF]\n" for i, (_, bank, label) in enumerate(FX_ENTRIES))
    _w((out / "ray32_rules.asm"), bank6)
    routine = (kernel / "ray32fx" / "path.inc").read_text(encoding="utf-8")
    for k in range(3):
        body = (out / f"fxpath{k}.inc").read_text(encoding="utf-8")
        code = routine + body
        # local labels, made unique per bank
        code = re.sub(r"(?<![A-Za-z0-9_])\.(idx|lo|hi|r\d+|alive|apart|done|dx|dy|near|shift|got|step|other|free)(?![A-Za-z0-9_])", rf"R32_P{k}_\1", code)
        head = f"; RAY32 FX bank {PATH_BANK + k} (generated by tools/bundle_ef.py - do not edit)\n ds (${PATH_AT:04X} - (* & $1FFF)), 0\n"
        _w((out / f"ray32_path{k}.asm"), head + ("R32_HuntCode\n" if k == 0 else "") + code + rules_block())
_w((out / "ray32_common.asm"), common)
for i, key in enumerate(("b0", "b1", "b2", "b3")):
    _w((out / f"ray32_{key}.asm"), files[key])
    print("wrote", out / f"ray32_{key}.asm", len(files[key]), "bytes")
print("wrote", out / "ray32_common.asm")

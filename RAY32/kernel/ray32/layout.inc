; SLOTS = enemy slots per level (default 7). Each slot below 7 frees two bytes: the freed bytes
; become a MAILBOX (mail..mail+MAILSIZE-1) that survives the 3D Reset, so a host game can park state.
 ifnconst SLOTS
SLOTS = 7
 endif
MAILSIZE = 14 - 2 * SLOTS
; 128 bytes, no Superchip
r0 = $80
r1 = $8a
r2 = $94
r3 = $9e
; 32-ray fork representation: 4 PF byte groups, 4 side bits bytes, 16 packed heights
ColorsData = $a8
RayHeights = $ac
px = $bc
py = $bd
angle = $be
level = $bf
health = $c0
kills = $c1
tick = $c2
cooldown = $c3
enemy = $c4
ehp = $c4 + SLOTS
mail = $c4 + 2 * SLOTS ; mail0 bits0-2 = 3D start level
medmask = $d2
ray = $d3
sweeps = $d4
target = $d5
tdist = $d6
tray = $d7
medtarget = $d8
mdist = $d9
mray = $da
; render state latched only after a full ray sweep
s0kind = $db
s0x = $dc
castMode = $dd ; 0 full, 1 idle, 2 turn left, 3 turn right
s0size = $de
s1x = $df
s1top = $e0
s1size = $e1
status = $e2 ; 0 running, 1 initializing, 2 dead, 3 victorious, 4 level passed
flash = $e3
stagecount = $e4
; temporary registers shared by mutually exclusive tasks
tx = $e5
ty = $e6
dx = $e7
dy = $e8
stepx = $e9
stepy = $ea
cell = $eb
hit = $ec
tmp = $ed
mask = $ee
inv = $ef
height = $f0
row = $f1
band = $f2
ptr = $f3 ; f3-f4
ptr2 = $f5 ; f5-f6
paircount = $f7
; F8-FF stack
Ray0Call = $ffc0
Ray1Call = $ffc6
GameCall = $ffcc
MainReturn = $ffd2
ResetCall = $ffd6

RayCount = 32
RadarCall = $ffdc

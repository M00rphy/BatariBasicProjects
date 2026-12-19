; RAY32 FX: Superchip map. Write port $F000, read port $F080 (64kSC).
SC_W = $f000
SC_R = $f080
SCKey1 = 0           ; HUD: last value drawn
SCKey2 = 1
SCKey3 = 2
SCHud1 = 4           ; HUD numbers, written by the game
SCHud2 = 5
SCHud3 = 125
SCTarget = 6
SCIndex = 7
SCFrame = 8
SCFrameR = SC_R+SCFrame
SCTex = SC_R+10      ; 80 rows of wall colour
HUDHP = 90
HUDAMMO = 97        ; the three digit buffers share their always-blank rows (0, 1 and 7)
HUDCNT = 104
SCClockS = 112      ; play time: seconds and minutes, stopped on the end screens
SCClockM = 113
SCStep = 114         ; 2 bytes
SCBeat = 116
SCMode = 117         ; 0 = 3D, 1 = 2D, written by the game
SCLastMode = 120
SCFresh = 119        ; set by the engine when a level starts
SCHurt = 121         ; frames left of the red "you were hit" tint, written by the game
SCHit = 127          ; frames left of the enemy blinking (hit or dying), written by the game
SCSfx = 89           ; position in the sound effect table, 0 = none (texture row 79 is never shown)
SCSmX = 122          ; drawn enemy position (glides towards its cell)
SCSmY = 123
SCSmT = 124
; names used by the bB rules (read port ...R, write port ...W)
HurtW = SC_W+SCHurt
HitW = SC_W+SCHit
SfxW = SC_W+SCSfx
ModeR = SC_R+SCMode
ModeW = SC_W+SCMode
FreshR = SC_R+SCFresh
FreshW = SC_W+SCFresh
Hud1W = SC_W+SCHud1
Hud2W = SC_W+SCHud2
Hud3W = SC_W+SCHud3
; play time, read by the game
ClockS = SC_R+SCClockS
ClockM = SC_R+SCClockM
; free for the game (bit 1 of Sel also picks the second weapon, when the game has one)
AmmoR = SC_R+3
AmmoW = SC_W+3
TimerR = SC_R+9
TimerW = SC_W+9
SelR = SC_R+118
SelW = SC_W+118
WalkR = SC_R+126
WalkW = SC_W+126

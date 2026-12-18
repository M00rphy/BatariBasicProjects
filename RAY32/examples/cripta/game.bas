 includesfile ray32.inc
 const R32_CUSTOM_ASSETS = 1
 rem CRIPTA / RAY32 — gameplay callback. Called after each ray sweep.
 rem This source is compiled by the actual batari Basic frontend.
 dim playerhp = health
 dim fragcount = kills
 dim worldlevel = level
 dim gamephase = status
 dim foes = stagecount
 dim attackdelay = cooldown
 dim muzzle = flash
 dim visenemy = target
 dim hitray = tray
 dim hitdepth = tdist
 dim foehp = ehp
 dim enemysize = s0size
 dim itemsize = s1size
 dim viewangle = angle
 dim mode = castMode
 dim usedkits = medmask
 dim oldkits = tmp
 dim gametick = tick
 rem Combat: only the centered visible enemy can be hit.
 if attackdelay > 0 then attackdelay = attackdelay - 1 : goto movement
 if !joy0fire then goto movement
 attackdelay = 3
 muzzle = 3
 AUDC0 = 8
 AUDF0 = 5
 AUDV0 = 8
 if visenemy = 255 then goto movement
 if hitray < 11 then goto movement
 if hitray >= 21 then goto movement
 if foehp[visenemy] = 0 then goto movement
 foehp[visenemy] = foehp[visenemy] - 1
 if foehp[visenemy] > 0 then goto movement
 fragcount = fragcount + 1
 enemysize = 0
 if fragcount <> foes then goto movement
 if worldlevel = 2 then goto victory
 worldlevel = worldlevel + 1
 mode = 0
 gamephase = 1
 goto finish
movement
 rem Turn cache modes: 1 = unchanged; 2/3 = left/right; 0 = recast all.
 mode = 1
 if joy0left then viewangle = viewangle - 1 : mode = 2
 if !joy0right then goto headingdone
 viewangle = viewangle + 1
 if mode = 2 then mode = 1 : goto headingdone
 mode = 3
headingdone
 viewangle = viewangle & 31
 gosub R32Move
 rem Native collision has now moved the player, if the path was clear.
 rem Medkit healing: engine detects the pickup; BASIC defines its effect.
 if playerhp = 100 then goto chase
 oldkits = usedkits
 gosub R32CollectMed
 if usedkits = oldkits then goto chase
 playerhp = playerhp + 35
 if playerhp > 100 then playerhp = 100
 itemsize = 0
chase
 rem Only the nearest visible living enemy attacks or pursues.
 if visenemy = 255 then goto finish
 if foehp[visenemy] = 0 then goto finish
 if hitdepth >= 12 then goto pursuit
 if gametick & 1 then goto finish
 if playerhp < 2 then playerhp = 0 : goto defeat
 playerhp = playerhp - 2
 if playerhp > 0 then goto finish
defeat
 gamephase = 2
 goto gameover
pursuit
 if gametick & 7 then goto finish
 gosub R32Chase
 goto finish
victory
 gamephase = 3
gameover
 enemysize = 0
 itemsize = 0
 AUDV0 = 0
finish
 rem Yield to the native renderer and begin the next ray sweep.
 goto R32Yield

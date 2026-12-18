; 128 bytes, no Superchip
R32_r0 = $80
R32_r1 = $8a
R32_r2 = $94
R32_r3 = $9e
; 32-ray fork representation: 4 PF byte groups, 4 side bits bytes, 16 packed heights
R32_ColorsData = $a8
R32_RayHeights = $ac
R32_px = $bc
R32_py = $bd
R32_angle = $be
R32_level = $bf
R32_health = $c0
R32_kills = $c1
R32_tick = $c2
R32_cooldown = $c3
R32_enemy = $c4
R32_ehp = $cb
R32_medmask = $d2
R32_ray = $d3
R32_sweeps = $d4
R32_target = $d5
R32_tdist = $d6
R32_tray = $d7
R32_medtarget = $d8
R32_mdist = $d9
R32_mray = $da
; render state latched only after a full ray sweep
R32_s0kind = $db
R32_s0x = $dc
R32_castMode = $dd ; 0 full, 1 idle, 2 turn left, 3 turn right
R32_s0size = $de
R32_s1x = $df
R32_s1top = $e0
R32_s1size = $e1
R32_status = $e2 ; 0 running, 1 initializing, 2 dead, 3 victorious, 4 level passed
R32_flash = $e3
R32_stagecount = $e4
; temporary registers shared by mutually exclusive tasks
R32_tx = $e5
R32_ty = $e6
R32_dx = $e7
R32_dy = $e8
R32_stepx = $e9
R32_stepy = $ea
R32_cell = $eb
R32_hit = $ec
R32_tmp = $ed
R32_mask = $ee
R32_inv = $ef
R32_height = $f0
R32_row = $f1
R32_band = $f2
R32_ptr = $f3 ; f3-f4
R32_ptr2 = $f5 ; f5-f6
R32_paircount = $f7
; F8-FF stack






R32_RayCount = 32

 ifnconst R32_CUSTOM_ASSETS
R32_CUSTOM_ASSETS = 0
 endif

R32_Ray0Call = $1F90
R32_Ray1Call = $1F96
R32_GameCall = $1F9C
R32_MainReturn = $1FA2
R32_ResetCall = $1FA6
R32_RadarCall = $1FAC

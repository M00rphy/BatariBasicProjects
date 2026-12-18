 rem Combat: only the centered visible enemy can be hit.
 if R32_cooldown > 0 then R32_cooldown = R32_cooldown - 1 : goto R32LMove
 if !joy0fire then goto R32LMove
 R32_cooldown = 3
 R32_flash = 3
 AUDC0 = 8
 AUDF0 = 5
 AUDV0 = 8
 if R32_target = 255 then goto R32LMove
 if R32_tray < 11 then goto R32LMove
 if R32_tray >= 21 then goto R32LMove
 if R32_ehp[R32_target] = 0 then goto R32LMove
 R32_ehp[R32_target] = R32_ehp[R32_target] - 1
 if R32_ehp[R32_target] > 0 then goto R32LMove
 R32_kills = R32_kills + 1
 R32_s0size = 0
 if R32_kills <> R32_stagecount then goto R32LMove
 if R32_level = @LAST@ then goto R32LVictory
 R32_level = R32_level + 1
 R32_castMode = 0
 R32_status = 1
 goto R32LFinish
R32LMove
 rem Turn cache modes: 1 = unchanged; 2/3 = left/right; 0 = recast all.
 R32_castMode = 1
 if joy0left then R32_angle = R32_angle - 1 : R32_castMode = 2
 if !joy0right then goto R32LHeadingDone
 R32_angle = R32_angle + 1
 if R32_castMode = 2 then R32_castMode = 1 : goto R32LHeadingDone
 R32_castMode = 3
R32LHeadingDone
 R32_angle = R32_angle & 31
 gosub R32Move
 rem Medkit healing: engine detects the pickup; BASIC defines its effect.
 if R32_health = 100 then goto R32LChase
 R32_tmp = R32_medmask
 gosub R32CollectMed
 if R32_medmask = R32_tmp then goto R32LChase
 R32_health = R32_health + 35
 if R32_health > 100 then R32_health = 100
 R32_s1size = 0
R32LChase
 rem Only the nearest visible living enemy attacks or pursues.
 if R32_target = 255 then goto R32LFinish
 if R32_ehp[R32_target] = 0 then goto R32LFinish
 if R32_tdist >= 12 then goto R32LPursuit
 if R32_tick & 1 then goto R32LFinish
 if R32_health < 2 then R32_health = 0 : goto R32LDefeat
 R32_health = R32_health - 2
 if R32_health > 0 then goto R32LFinish
R32LDefeat
 R32_status = 2
 goto R32LGameOver
R32LPursuit
 if R32_tick & 7 then goto R32LFinish
 gosub R32Chase
 goto R32LFinish
R32LVictory
 R32_status = 3
R32LGameOver
 R32_s0size = 0
 R32_s1size = 0
 AUDV0 = 0
R32LFinish
 goto R32Yield

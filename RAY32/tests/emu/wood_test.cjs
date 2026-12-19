// Plays games/wood (WooD) in the headless emulator: engine behaviour and the game's rules.
// Env: ROM, SYM (from `ray32.py game.r32 --build`), STD=NTSC|PAL, SHOT_DIR (optional: saves screenshots)
const assert = require('assert'), path = require('path'), e = require('./ef.cjs');
const PAL = (process.env.STD || 'NTSC') === 'PAL', LINES = PAL ? 312 : 262;
let failed = 0;
const T = (name, fn) => { try { fn(); console.log('PASS ' + name); } catch (err) { failed++; console.log('FAIL ' + name + ' -- ' + err.message); } };
const frameLengthsOk = () => { const h = e.hist(), odd = Object.entries(h).filter(([k]) => +k !== LINES).reduce((s, [, n]) => s + n, 0); assert(odd <= 2, `frame lengths ${JSON.stringify(h)} (expected ${LINES})`); };
const shot = n => process.env.SHOT_DIR && e.image(path.join(process.env.SHOT_DIR, n + '.ppm'));
// what the levels hold comes from the game file, so editing a level does not break the tests
const levels = require('fs').readFileSync(path.join(__dirname, '../../games/wood/game.r32'), 'utf8').split(/^r32 level/m).slice(1).map(t => {
  const b = t.split(/^r32 /m)[0], at = n => { const m = b.match(new RegExp('^\\s*' + n + '\\s+(\\d+),(\\d+)', 'm')); return m && [+m[1], +m[2]]; };
  return { map: b.split(/^\s*map\s*$/m)[1].split(/^\s*end/m)[0].trim().split(/\s+/), enemies: (b.match(/^\s*enemy /gm) || []).length, medkit: at('medkit'), key: at('key'), exit: at('exit') };
});
const fire = n => { e.press('JOY0_BUTTON', true); e.frames(n); e.press('JOY0_BUTTON', false); };

e.frames(40);
T('title screen runs from bank 1 with ' + LINES + '-line frames', () => { assert.equal(e.bank(), 1); frameLengthsOk(); shot('title'); });
fire(4); e.frames(40);
T('FIRE starts the 3D engine (bank 11)', () => { assert.equal(e.bank(), 11); assert.equal(e.mem('R32_status'), 0); assert.equal(e.mem('R32_health'), 99); shot('3d'); });
T('3D frames are ' + LINES + ' lines', () => { e.resetHist(); e.frames(120); frameLengthsOk(); });

T('medkit heals +35 once', () => {
  e.poke('R32_health', 50);
  for (let i = 0; i < 4; i++) { e.poke('R32_px', 8 * 16 + 8); e.poke('R32_py', 5 * 16 + 8); e.frames(1); }
  e.frames(10); const hp = e.mem('R32_health'); assert(hp >= 80 && hp <= 85, 'health ' + hp);
  assert.equal(e.mem('R32_medmask') & 1, 1);
  e.poke('R32_health', 50); for (let i = 0; i < 4; i++) { e.poke('R32_px', 8 * 16 + 8); e.poke('R32_py', 5 * 16 + 8); e.frames(1); }
  assert(e.mem('R32_health') <= 52, 'a used medkit healed again');
});

T('every level loads with the enemies of game.r32 (' + levels.map(l => l.enemies).join(', ') + ')', () => {
  const want = levels.map(l => l.enemies);
  for (let l = 0; l < want.length; l++) { e.poke('R32_level', l); e.poke('R32_status', 1); e.frames(40); assert.equal(e.mem('R32_stagecount'), want[l], 'level ' + l); }
});
T('end screens draw with ' + LINES + '-line frames', () => {
  e.resetHist(); e.poke('R32_status', 2); e.frames(20); shot('defeat'); e.poke('R32_status', 3); e.frames(20); shot('victory'); frameLengthsOk();
});

// ---- minimap and distant walls (regressions: facing was a white cell that looked like a wall; far rays flickered when the frame ran short of time) ----
e.poke('R32_level', 0); e.poke('R32_status', 1); e.frames(10); e.poke('R32_health', 100);
const lit = (file, x0, x1, y0, y1) => {              // 1 = white pixel, rows y0..y1-1, columns x0..x1-1
  const b = require('fs').readFileSync(file), hdr = b.indexOf('255\n') + 4, rows = [];
  if (y0 < 0) {                                       // y0 < 0: find the top of the radar strip (first white pixel in the arrow columns, below line 150)
    y0 = 150; const white = (x, y) => { const i = hdr + (y * 160 + x) * 3; return b[i] > 200 && b[i + 1] > 200 && b[i + 2] > 200; };
    while (y0 < 300 && ![...Array(16).keys()].some(x => white(x, y0))) y0++; y1 = y0 + 18;   // 9 entries of two lines
  }
  for (let y = y0; y < y1; y++) { let r = ''; for (let x = x0; x < x1; x++) { const i = hdr + (y * 160 + x) * 3; r += (b[i] > 200 && b[i + 1] > 200 && b[i + 2] > 200) ? '#' : '.'; } rows.push(r); }
  return rows;
};
T('minimap: a distinct arrow for each heading (right way round) and the map itself does not change', () => {
  const dir = require('fs').mkdtempSync(require('path').join(require('os').tmpdir(), 'r32map-')), arrow = {}, map = {};
  e.poke('R32_px', 3 * 16 + 8); e.poke('R32_py', 3 * 16 + 8);
  for (const [name, a] of [['E', 0], ['S', 16], ['W', 32], ['N', 48]]) {
    e.poke('R32_angle', a); e.frames(8); const f = dir + '/' + name + '.ppm'; e.image(f);
    arrow[name] = lit(f, 0, 16, -1, 0); map[name] = lit(f, 20, 40, -1, 0).join('|');
  }
  const flipV = r => r.slice().reverse().join('|'), flipH = r => r.map(l => l.split('').reverse().join('')).join('|');
  const n = Object.values(arrow).map(r => r.join('').split('#').length - 1);
  assert(n.every(c => c > 40), 'an arrow is missing (lit pixels: ' + n.join(',') + ')');
  assert(new Set(Object.values(arrow).map(r => r.join('|'))).size === 4, 'two headings draw the same arrow');
  assert(flipV(arrow.N) === arrow.S.join('|'), 'south is not the mirror image of north');
  assert(flipH(arrow.E) === arrow.W.join('|'), 'west is not the mirror image of east');
  assert(new Set(Object.values(map)).size === 1, 'the map changes when only the heading changes');
});
T('distant walls do not flicker while standing still (14 frames, 6 spots)', () => {
  const snap = () => Array.from({ length: 60 }, (_, i) => e.mem(0x80 + i)).join(',');
  for (const [cx, cy, a] of [[4, 2, 24], [4, 1, 16], [4, 2, 8], [5, 1, 16], [1, 1, 16], [1, 1, 0]]) {
    e.poke('R32_px', cx * 16 + 8); e.poke('R32_py', cy * 16 + 8); e.poke('R32_angle', a); e.frames(14);
    let prev = snap(), changes = 0; for (let f = 0; f < 14; f++) { e.frames(1); const s = snap(); if (s !== prev) changes++; prev = s; }
    assert(changes === 0, `the walls changed in ${changes} of 14 frames at cell ${cx},${cy} heading ${a}`);
  }
});

T('every ray sweep finishes (no freeze): all floor cells of level 1, 8 headings, forced full recast', () => {
  const map = levels[0].map;
  let slow = 0, slowAt = '';
  for (let cy = 1; cy < 9; cy++) for (let cx = 1; cx < 9; cx++) {
    if (map[cy][cx] !== '.') continue;
    for (const a of [0, 9, 16, 25, 32, 41, 48, 57]) {
      e.poke('R32_health', 99); e.poke('R32_px', cx * 16 + 8); e.poke('R32_py', cy * 16 + 8); e.poke('R32_angle', a); e.poke('R32_castMode', 0); e.poke('R32_ray', 0);
      const s0 = e.mem('R32_sweeps'); let f = 0; while (f < 60 && e.mem('R32_sweeps') === s0) { e.frames(1); f++; }
      if (f > slow) { slow = f; slowAt = `${cx},${cy} heading ${a}`; }
    }
  }
  assert(slow < 40, `a full ray sweep took ${slow} frames at cell ${slowAt} (the game would look frozen)`);
});

// ---- music (only when the game uses r32 music3d) ----
if (e.sym.R32_MusicTick !== undefined) {
  e.poke('R32_level', 0); e.poke('R32_status', 1); e.frames(10); e.poke('R32_health', 100);
  const stepAt = () => e.mem(e.sym.R32_mail + 1);
  const quiet = () => { for (let k = 0; k < 7; k++) e.poke(e.sym.R32_ehp + k, 0); e.frames(60); };   // no bites, no hurt sounds
  const drums = n => { let on = 0; for (let i = 0; i < n; i++) { e.frames(1); if (e.aud.C0 === 8 && e.aud.F0 !== 5 && e.aud.V0 > 0) on++; } return on; };
  T('shot: voice 0 is taken for the shot and the drums get it back', () => {
    quiet(); let sawShot = false;
    e.press('JOY0_BUTTON', true);
    for (let i = 0; i < 40; i++) { e.frames(1); if (e.aud.C0 === 8 && e.aud.F0 === 5 && e.aud.V0 > 0) sawShot = true; }
    e.press('JOY0_BUTTON', false); assert(sawShot, 'no shot sound'); assert(drums(1800) > 20, 'the drums did not come back after a shot');   // the song has drumless stretches
  });
  T('music: riff and drums play, the song loops, frames stay ' + LINES, () => {
    e.poke('R32_status', 1); e.frames(5); quiet(); e.resetHist();
    let v0 = 0, v1 = 0, changes = 0, wraps = 0, prev = '', prevStep = stepAt(), maxStep = 0;
    for (let i = 0; i < 2400; i++) {
      e.frames(1); if (e.aud.V0 > 0) v0++; if (e.aud.C1 === 1 && e.aud.V1 > 0) v1++;
      const k = [e.aud.C0, e.aud.F0, e.aud.V0, e.aud.C1, e.aud.F1, e.aud.V1].join(','); if (k !== prev) { changes++; prev = k; }
      const s = stepAt(); if (s < prevStep) wraps++; prevStep = s; maxStep = Math.max(maxStep, s);
    }
    assert(v0 > 60, 'drums silent (' + v0 + ')'); assert(v1 > 600, 'riff silent (' + v1 + ')'); assert(changes > 100, 'few register changes (' + changes + ')');
    assert(wraps >= 1, 'the song never looped (steps up to ' + maxStep + ')'); frameLengthsOk();
  });
}

// ---- WooD's rules (r32 rules in game.r32) ----
const g = n => e.mem('R32_' + n), EN = e.sym.R32_enemy, EHP = e.sym.R32_ehp;
const tap = k => { e.press(k, true); e.frames(8); e.press(k, false); e.frames(30); };
const hps = (first, rest) => { for (let k = 0; k < 7; k++) e.poke(EHP + k, k ? rest : first); };
const stand = (cell, n = 40) => { for (let i = 0; i < n; i++) { hps(2, 0); e.poke(EN, 8 | (8 << 4)); e.poke('R32_px', cell[0] * 16 + 8); e.poke('R32_py', cell[1] * 16 + 8); e.frames(1); } };
const load = l => { e.poke('R32_status', 0); e.poke('R32_level', l); e.poke('R32_status', 1); e.frames(40); };
const face = (n, holdFire, x = 3) => { if (holdFire) e.press('JOY0_BUTTON', true); for (let i = 0; i < n; i++) { e.poke(EN, x | (1 << 4)); e.poke('R32_px', 24); e.poke('R32_py', 24); e.poke('R32_angle', 0); e.frames(1); } e.press('JOY0_BUTTON', false); };

levels.forEach((lv, l) => { if (!lv.key) return;
  T(`level ${l + 1}: the exit is locked until you have the key`, () => {
    load(l); stand(lv.exit); assert.equal(g('level'), l, 'left without the key');
    stand(lv.key); assert(g('medmask') & 4, 'the key was not picked up');
    stand(lv.exit, 60); assert.equal(g('level'), l + 1, 'the exit did not open');
  });
});
T('a shot hurts the enemy in front of you, in 3D and on the 2D map (SELECT)', () => {
  for (const view of [0, 1]) {
    load(0); e.poke('R32_health', 99); hps(5, 0); if (view) tap('SELECT'); assert.equal(e.sc(117), view, 'view');
    e.poke('R32_castMode', 0); face(30); face(30, true); assert(e.mem(EHP) < 5, `no damage in ${view ? '2D' : '3D'}`);
    if (view) tap('SELECT');
  }
});
T('pistol on level 1 (1 damage), shotgun from level 2 (2, and 3 point blank), frames stay ' + LINES, () => {
  const shot1 = (l, x) => { load(l); hps(9, 0); e.poke('R32_castMode', 0); face(40, false, x); const ammo = e.sc(3); e.press('JOY0_BUTTON', true); face(8, true, x); face(30, false, x); return [9 - e.mem(EHP), ammo - e.sc(3)]; };
  e.poke('R32_health', 99); assert.deepEqual(shot1(0, 3), [1, 1], 'pistol');
  e.resetHist(); assert.deepEqual(shot1(1, 4), [2, 1], 'shotgun'); e.poke('R32_health', 99); assert.deepEqual(shot1(1, 2), [3, 1], 'point blank'); frameLengthsOk();
});
T('victory shows minutes, seconds and score, and the clock stops', () => {
  load(0); e.press('RESET', true); e.frames(8); e.press('RESET', false); e.frames(20);
  for (let i = 0; i < 75 * (PAL ? 50 : 60); i++) { e.poke('R32_health', 99); e.frames(1); }
  const t = () => e.sc(113) * 60 + e.sc(112); assert(t() >= 71 && t() <= 79, 'clock after 75 s: ' + t());
  e.poke('R32_health', 80); e.poke('R32_TimerW', 0); e.poke('R32_status', 3); e.frames(60); const stopped = t(); e.frames(400);
  assert.equal(t(), stopped, 'the clock kept running'); assert.equal(e.sc(4) * 60 + e.sc(5), stopped, 'time on screen');
  assert.equal(e.sc(125), 40 + 50 - e.sc(113) * 8 - Math.floor(e.sc(112) / 8), 'score'); shot('score');
});
T('dying ends the game and FIRE retries the level', () => {
  load(0); hps(9, 0); e.poke('R32_health', 2); e.poke('R32_castMode', 0); face(200, false, 2); assert.equal(g('status'), 2, 'not dead');
  e.frames(90); tap('JOY0_BUTTON'); assert.equal(g('status'), 0); assert.equal(g('health'), 99);
});
T('the last enemy of the last level wins, and FIRE goes back to the title', () => {
  load(levels.length - 1); hps(1, 0); e.poke('R32_kills', g('stagecount') - 1); e.poke('R32_castMode', 0); face(30); face(40, true); assert.equal(g('status'), 3, 'no victory');
  e.frames(120); tap('JOY0_BUTTON'); e.frames(30); assert(e.bank() < 3, 'still in bank ' + e.bank());
});
console.log(failed ? `${failed} FAILED` : 'ALL PASS'); process.exit(failed ? 1 : 0);

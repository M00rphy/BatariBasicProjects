// Plays prototype/cripta_3d in the headless emulator and checks the engine's behaviour.
// Env: ROM, SYM (from `ray32.py game.r32 --build`), STD=NTSC|PAL, SHOT_DIR (optional: saves screenshots)
const assert = require('assert'), path = require('path'), e = require('./ef.cjs');
const PAL = (process.env.STD || 'NTSC') === 'PAL', LINES = PAL ? 312 : 262;
let failed = 0;
const T = (name, fn) => { try { fn(); console.log('PASS ' + name); } catch (err) { failed++; console.log('FAIL ' + name + ' -- ' + err.message); } };
const frameLengthsOk = () => { const h = e.hist(), odd = Object.entries(h).filter(([k]) => +k !== LINES).reduce((s, [, n]) => s + n, 0); assert(odd <= 2, `frame lengths ${JSON.stringify(h)} (expected ${LINES})`); };
const shot = n => process.env.SHOT_DIR && e.image(path.join(process.env.SHOT_DIR, n + '.ppm'));
const fire = n => { e.press('JOY0_BUTTON', true); e.frames(n); e.press('JOY0_BUTTON', false); };

e.frames(40);
T('title screen runs from bank 1 with ' + LINES + '-line frames', () => { assert.equal(e.bank(), 1); frameLengthsOk(); shot('title'); });
fire(4); e.frames(40);
T('FIRE starts the 3D engine (bank 11)', () => { assert.equal(e.bank(), 11); assert.equal(e.mem('R32_status'), 0); assert.equal(e.mem('R32_health'), 100); shot('3d'); });
T('3D frames are ' + LINES + ' lines', () => { e.resetHist(); e.frames(120); frameLengthsOk(); });

T('medkit heals +35 once', () => {
  e.poke('R32_health', 50);
  for (let i = 0; i < 4; i++) { e.poke('R32_px', 8 * 16 + 8); e.poke('R32_py', 5 * 16 + 8); e.frames(1); }
  e.frames(10); const hp = e.mem('R32_health'); assert(hp >= 80 && hp <= 85, 'health ' + hp);
  assert.equal(e.mem('R32_medmask') & 1, 1);
  e.poke('R32_health', 50); for (let i = 0; i < 4; i++) { e.poke('R32_px', 8 * 16 + 8); e.poke('R32_py', 5 * 16 + 8); e.frames(1); }
  assert(e.mem('R32_health') <= 52, 'a used medkit healed again');
});

T('3 levels load with 5, 6 and 3 enemies', () => {
  const want = [5, 6, 3];
  for (let l = 0; l < 3; l++) { e.poke('R32_level', l); e.poke('R32_status', 1); e.frames(40); assert.equal(e.mem('R32_stagecount'), want[l], 'level ' + l); }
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
    while (y0 < 300 && ![...Array(16).keys()].some(x => white(x, y0))) y0++; y1 = y0 + 20;
  }
  for (let y = y0; y < y1; y++) { let r = ''; for (let x = x0; x < x1; x++) { const i = hdr + (y * 160 + x) * 3; r += (b[i] > 200 && b[i + 1] > 200 && b[i + 2] > 200) ? '#' : '.'; } rows.push(r); }
  return rows;
};
T('minimap: a distinct arrow for each heading (right way round) and the map itself does not change', () => {
  const dir = require('fs').mkdtempSync(require('path').join(require('os').tmpdir(), 'r32map-')), arrow = {}, map = {};
  e.poke('R32_px', 3 * 16 + 8); e.poke('R32_py', 3 * 16 + 8);
  for (const [name, a] of [['E', 0], ['S', 8], ['W', 16], ['N', 24]]) {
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
  for (const [cx, cy, a] of [[4, 2, 12], [4, 1, 8], [4, 2, 4], [5, 1, 8], [1, 1, 8], [1, 1, 0]]) {
    e.poke('R32_px', cx * 16 + 8); e.poke('R32_py', cy * 16 + 8); e.poke('R32_angle', a); e.frames(14);
    let prev = snap(), changes = 0; for (let f = 0; f < 14; f++) { e.frames(1); const s = snap(); if (s !== prev) changes++; prev = s; }
    assert(changes === 0, `the walls changed in ${changes} of 14 frames at cell ${cx},${cy} heading ${a}`);
  }
});

T('every ray sweep finishes (no freeze): all floor cells of level 1, 8 headings, forced full recast', () => {
  const map = ['##########', '#........#', '#.22...3.#', '#.2....3.#', '#....#...#', '#....#...#', '#.3....22#', '#.3.2....#', '#...2....#', '##########'];
  let slow = 0, slowAt = '';
  for (let cy = 1; cy < 9; cy++) for (let cx = 1; cx < 9; cx++) {
    if (map[cy][cx] !== '.') continue;
    for (const a of [0, 4, 8, 12, 16, 20, 24, 28]) {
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
  T('shot: voice 0 is taken for the shot and the song gets it back', () => {
    e.poke('R32_health', 100); e.frames(30); let sawShot = false, sawSong = false, firstSong = false;
    e.press('JOY0_BUTTON', true);
    for (let i = 0; i < 120; i++) { e.frames(1); if (e.aud.C0 === 8 && e.aud.F0 === 5 && e.aud.V0 > 0) sawShot = true; if (sawShot && (e.aud.C0 === 4 || e.aud.C0 === 12) && e.aud.V0 > 0) sawSong = true; }
    e.press('JOY0_BUTTON', false); assert(sawShot, 'no shot sound'); assert(sawSong, 'the song did not resume after a shot');
  });
  T('3D music: both voices play, notes change, the song loops, frames stay ' + LINES, () => {
    e.poke('R32_status', 1); e.frames(5); e.resetHist();
    let v0 = 0, v1 = 0, changes = 0, wraps = 0, prev = '', prevStep = stepAt(), maxStep = 0;
    for (let i = 0; i < 1400; i++) {
      e.frames(1); if (e.aud.V0 > 0) v0++; if (e.aud.V1 > 0) v1++;
      const k = [e.aud.C0, e.aud.F0, e.aud.V0, e.aud.C1, e.aud.F1, e.aud.V1].join(','); if (k !== prev) { changes++; prev = k; }
      const s = stepAt(); if (s < prevStep) wraps++; prevStep = s; maxStep = Math.max(maxStep, s);
    }
    assert(v0 > 300, 'voice 0 silent (' + v0 + ')'); assert(v1 > 30, 'voice 1 silent (' + v1 + ')'); assert(changes > 100, 'few register changes (' + changes + ')');
    assert(wraps >= 1, 'the song never looped (steps up to ' + maxStep + ')'); frameLengthsOk();
  });
}
console.log(failed ? `${failed} FAILED` : 'ALL PASS'); process.exit(failed ? 1 : 0);

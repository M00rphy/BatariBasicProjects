// RAY32's independent, asset-complete starter runs using only the SDK files.
const assert = require('node:assert/strict');
assert(process.env.RAY32_ROM, 'Set RAY32_ROM to the independently compiled starter ROM.');
const e = require('./emulator.cjs');
e.frames(100);
const initial = e.state();
assert.equal(initial.status, 0);
assert.equal(initial.health, 100);
e.press('JOY0_UP', true);
e.frames(24);
e.press('JOY0_UP', false);
const moved = e.state();
assert.notEqual(moved.px, initial.px, 'forward motion must alter player position');
e.press('JOY0_RIGHT', true);
e.frames(44);
e.press('JOY0_RIGHT', false);
assert.notEqual(e.state().angle, moved.angle, 'rotation must alter heading');
assert.deepEqual(Object.keys(e.hist()), ['262']);
console.log('PASS independent starter: default assets, motion, rotation, all steady NTSC frames 262 lines', e.hist());

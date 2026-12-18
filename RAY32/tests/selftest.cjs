const assert=require('assert'),e=require('./emulator.cjs');
e.frames(30);e.press('JOY0_UP',true);e.frames(450);e.press('JOY0_UP',false);e.frames(2000);
assert.equal(e.state().status,2);assert.equal(e.state().health,0);console.log('Death real joystick PASS',e.state().frame);e.image('loss');
e.press('RESET',true);e.frames(2);e.press('RESET',false);e.frames(60);
assert.equal(e.state().status,0);assert.equal(e.state().health,100);assert.equal(e.state().level,0);console.log('Reset PASS');
function checkCache(){
 for(let ray=0;ray<32;ray++){
  const packed=e.mem(0xac+(ray>>1)),h=ray&1?packed&15:packed>>4,group=ray>>3,bit=group%2?1<<(ray%8):128>>(ray%8);
  assert(h<=10,'packed height out of range');
  for(let row=0;row<10;row++)assert.equal(!!(e.mem(0x80+group*10+row)&bit),row<h,'raster/height cache mismatch');
 }
}
let seed=1234567;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
for(let i=0;i<300;i++){
 for(let k of ['UP','DOWN','LEFT','RIGHT','BUTTON'])e.press('JOY0_'+k,rnd()<.26);
 for(let f=8+Math.floor(rnd()*16);f>0;f--){e.frames(1);checkCache()}if(e.state().status>=2){e.press('RESET',true);e.frames(2);e.press('RESET',false);e.frames(3)}
}
console.log('Stress test',e.state().frame,e.hist());
assert.deepEqual(Object.keys(e.hist()),['262']);console.log('All steady frames 262 lines PASS');

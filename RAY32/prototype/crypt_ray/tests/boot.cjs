const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const R=n=>e.ram.read(sym['R32_'+n]);
e.frames(60);console.log('boot: bank',e.state().bank,'sweeps',R('sweeps'),'health',R('health'),'level',R('level'),'px,py',R('px'),R('py'));
P('JOY0_LEFT',1);e.frames(30);P('JOY0_LEFT',0);P('JOY0_UP',1);e.frames(40);P('JOY0_UP',0);
console.log('played: angle',R('angle'),'px,py',R('px'),R('py'),'sweeps',R('sweeps'));
P('BLACK_WHITE',1);P('BLACK_WHITE',0);e.frames(40);console.log('after B/W toggle: bank',e.state().bank,'sweeps',R('sweeps'));
console.log('frames',JSON.stringify(e.hist()));e.image('boot3d');

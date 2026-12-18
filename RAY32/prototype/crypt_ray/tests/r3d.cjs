const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const R=n=>e.mem(sym['R32_'+n]);
e.frames(40);
P('JOY0_UP',1);P('JOY0_BUTTON',1);e.frames(4);P('JOY0_BUTTON',0);P('JOY0_UP',0);
for(let i=0;i<6;i++){e.frames(20);console.log('f',i*20+20,'bankCounts',JSON.stringify(e.state().bankCounts.slice(8)),'px,py',R('px'),R('py'),'angle',R('angle'),'status',R('status'),'sweeps',R('sweeps'),'level',R('level'),'health',R('health'))}
e.image('r3d_a');
P('JOY0_LEFT',1);e.frames(40);P('JOY0_LEFT',0);console.log('turn left: angle',R('angle'));
P('JOY0_UP',1);e.frames(60);P('JOY0_UP',0);console.log('forward: px,py',R('px'),R('py'));
e.image('r3d_b');console.log('frame lengths',JSON.stringify(e.hist()));

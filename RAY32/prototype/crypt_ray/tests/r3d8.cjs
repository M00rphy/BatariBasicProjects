const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const R=n=>e.mem(sym['R32_'+n]);
e.frames(40);e.image('x0_title');
P('JOY0_UP',1);P('JOY0_BUTTON',1);e.frames(4);P('JOY0_BUTTON',0);P('JOY0_UP',0);
e.frames(30);P('JOY0_RIGHT',1);e.frames(25);P('JOY0_RIGHT',0);e.frames(40);e.image('x1_3d');
console.log('in 3D: bank',e.state().bank,'angle',R('angle'));
P('SELECT',1);e.frames(3);P('SELECT',0);e.frames(30);
console.log('after SELECT: bank',e.state().bank,'tick(a)',v('a'),'state(b)',v('b'));
e.image('x2_back');
// can we play bB again after returning? fire from title (no UP)
e.frames(40);P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(30);
console.log('bB game after return: level',v('c'),'x,y',v('player0x'),v('player0y'),'lives',v('lives'));
console.log('frame lengths',JSON.stringify(e.hist()));

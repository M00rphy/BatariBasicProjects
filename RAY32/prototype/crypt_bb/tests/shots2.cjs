const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
e.frames(30);e.image('t1');e.frames(40);e.image('t2');
P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(5);
const nf=()=>{e.ram.write(sym.l,0);e.ram.write(sym.player1y,200)};
P('JOY0_RIGHT',1);for(let i=0;i<14;i++){nf();e.frames(1)}e.image('g1');for(let i=0;i<14;i++){nf();e.frames(1)}e.image('g2');P('JOY0_RIGHT',0);

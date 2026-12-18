const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const R=n=>e.ram.read(sym['R32_'+n]);const W=(n,x)=>e.ram.write(sym['R32_'+n],x);
e.frames(40);P('JOY0_UP',1);P('JOY0_BUTTON',1);e.frames(4);P('JOY0_BUTTON',0);P('JOY0_UP',0);e.frames(30);
console.log('start level',R('level'),'stagecount',R('stagecount'));
for(let i=0;i<5;i++)e.ram.write(sym.R32_ehp+i,1);W('kills',R('stagecount')-1);
P('JOY0_BUTTON',1);
for(let i=0;i<400&&R('level')==0;i++){P('JOY0_RIGHT',i%2==0);e.frames(2)}
P('JOY0_BUTTON',0);P('JOY0_RIGHT',0);e.frames(60);
console.log('after kill: level',R('level'),'status',R('status'),'stagecount',R('stagecount'),'ehp',[0,1,2,3,4].map(i=>e.ram.read(sym.R32_ehp+i)).join(','),'frames',JSON.stringify(e.hist()));

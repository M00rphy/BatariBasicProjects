const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const R=n=>e.mem(sym['R32_'+n]);
e.frames(40);P('JOY0_UP',1);P('JOY0_BUTTON',1);e.frames(4);P('JOY0_BUTTON',0);P('JOY0_UP',0);e.frames(30);
const ehp=()=>[0,1,2,3,4,5,6].map(i=>e.mem(sym['R32_ehp']+i)).join(',');
console.log('start ehp',ehp(),'kills',R('kills'),'stagecount',R('stagecount'),'health',R('health'));
P('JOY0_BUTTON',1);let seen=new Set();
for(let i=0;i<900;i++){ // sweep turning right while firing
  if(i%2==0)P('JOY0_RIGHT',1);else P('JOY0_RIGHT',0);
  e.frames(2); if(R('flash')>0)seen.add('flash'); if(R('target')!==255)seen.add('target'+R('target')+' tray'+R('tray'));
  if(i%150==149)console.log(i,'ehp',ehp(),'kills',R('kills'),'angle',R('angle'),'status',R('status'),'health',R('health'),[...seen].slice(0,4).join(' '));
}
console.log('frames',JSON.stringify(e.hist()));

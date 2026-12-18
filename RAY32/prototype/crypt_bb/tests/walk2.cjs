const {e,v,sym}=require('./drive.cjs');
const P=(k,on)=>e.press(k,on);
const pos=()=>[v('player0x'),v('player0y')];
const noFoe=()=>{e.ram.write(sym.l,0);e.ram.write(sym.player1y,200)};
e.frames(40);P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(5);noFoe();
const run=(k,n)=>{P(k,1);for(let i=0;i<n;i++){noFoe();e.frames(1)}P(k,0)};
for(const y of [20,44,68]){e.ram.write(sym.player0x,26);e.ram.write(sym.player0y,y);e.frames(2);run('JOY0_RIGHT',30);console.log('corridor y',y,'right ->',pos())}
let found=[];
for(let tx=22;tx<=134;tx+=2){e.ram.write(sym.player0x,tx);e.ram.write(sym.player0y,20);e.frames(2);run('JOY0_DOWN',24);if(pos()[1]>=40)found.push(tx)}
console.log('descent x positions from corridor 1:',found.join(','));
// route: use first descent then walk and descend again
if(found.length){e.ram.write(sym.player0x,found[0]);e.ram.write(sym.player0y,20);e.frames(2);run('JOY0_DOWN',60);console.log('after long down',pos())}
// pickup
noFoe();e.ram.write(sym.player0x,v('ballx'));e.ram.write(sym.player0y,v('bally'));e.frames(3);console.log('ball',v('ballx'),v('bally'),'keys',v('f'));

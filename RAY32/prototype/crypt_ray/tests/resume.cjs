const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const r=n=>e.ram.read(sym[n]);
const mail=()=>[0,1,2,3].map(i=>e.ram.read(sym.R32_mail+i).toString(16)).join(' ');
e.frames(40);P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(30);
e.ram.write(sym.lives,230);e.ram.write(sym.keys,2);
P('SELECT',1);e.frames(3);P('SELECT',0);e.frames(30);
console.log('mail before',mail(),'bank',e.state().bank,'pc',e.state().pc.toString(16),'wait',r('wait'));
P('JOY0_UP',1);P('JOY0_BUTTON',1);
for(let i=0;i<8;i++){e.frames(i<3?1:15);console.log(i,'mail',mail(),'bank',e.state().bank,'pc',e.state().pc.toString(16),'3Dstatus',e.ram.read(sym.R32_status),'sweeps',e.ram.read(sym.R32_sweeps))}
P('JOY0_UP',0);P('JOY0_BUTTON',0);
e.ram.write(sym.keys,0);
P('SELECT',1);e.frames(4);P('SELECT',0);e.frames(5);
console.log('after SELECT: bank',e.state().bank,'pc',e.state().pc.toString(16));
e.frames(40);
console.log('resumed level',r('level'),'lives',r('lives'),'keys',r('keys'),'state',r('state'),'px,py',r('player0x'),r('player0y'),'tick',r('tick'));
console.log('frames',JSON.stringify(e.hist()));e.image('resumed');

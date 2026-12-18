const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const r=n=>e.ram.read(sym[n]);const R=n=>e.ram.read(sym['R32_'+n]);
const st=()=>`bank=${e.state().bank} 2D[level=${r('level')} lives=${r('lives')} keys=${r('keys')} tick=${r('tick')} px=${r('player0x')}] 3D[sweeps=${R('sweeps')} status=${R('status')}]`;
e.frames(40);P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(30);
e.ram.write(sym.lives,230);e.ram.write(sym.keys,2);
P('JOY0_RIGHT',1);e.frames(20);P('JOY0_RIGHT',0);console.log('2D      ',st());
for(let n=1;n<=3;n++){
 P('BLACK_WHITE',1);P('BLACK_WHITE',0);e.frames(60);console.log('->3D #'+n,st());
 if(n==2){P('JOY0_LEFT',1);e.frames(30);P('JOY0_LEFT',0);console.log('   turned: angle',R('angle'))}
 P('BLACK_WHITE',1);P('BLACK_WHITE',0);e.frames(60);console.log('->2D #'+n,st());
}
console.log('frames',JSON.stringify(e.hist()));

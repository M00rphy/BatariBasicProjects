const {e,v,sym,audio}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const S=()=>`state=${v('b')} level=${v('c')} keys=${v('f')} door=${v('t')} lives=${v('lives')} song=${v('g')} x=${v('player0x')} y=${v('player0y')}`;
const nf=()=>{e.ram.write(sym.l,0);e.ram.write(sym.player1y,200)};
const fire=(n=3)=>{P('JOY0_BUTTON',1);e.frames(n);P('JOY0_BUTTON',0);e.frames(3)};
e.frames(40);console.log('title      ',S());fire();e.frames(5);console.log('playing    ',S());
let ok=true;
for(let lv=0;lv<8;lv++){
  nf();e.ram.write(sym.f,3);e.frames(3);const door=v('t');
  e.ram.write(sym.player0x,138);e.ram.write(sym.player0y,44);nf();e.frames(4);
  console.log(`level ${lv}: door=${door} -> ${S()}`);
}
e.frames(120);console.log('win screen ',S());fire(3);e.frames(40);console.log('after fire ',S());
// game over path
fire();e.frames(5);e.ram.write(sym.lives,128);e.frames(5);console.log('lives=128  ',S());
e.frames(120);fire(3);e.frames(40);console.log('after GO   ',S());
// pause
fire();e.frames(10);P('SELECT',1);e.frames(3);P('SELECT',0);e.frames(40);const a=v('a');e.frames(30);console.log('pause: tick frozen?',v('a')===a? 'yes':'no',S());
console.log('frame lengths',JSON.stringify(e.hist()));
console.log('bank use',JSON.stringify(e.state().bankCounts));

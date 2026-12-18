const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const nf=()=>{e.ram.write(sym.l,0);e.ram.write(sym.player1y,200)};
const cx=()=>(e.tia.read(0x02)>>7)&1;
e.frames(40);P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(5);nf();
const dirs=['JOY0_LEFT','JOY0_RIGHT','JOY0_UP','JOY0_DOWN'];
let seed=777;const rnd=()=>(seed=(seed*1103515245+12345)&0x7fffffff)/0x7fffffff;
let frames=0,hw=0;const why={};let lastLv=v('c'),sinceLv=99,sinceDoor=99,lastDoor=v('t'),lastKeys=v('f');const ev=[];
let run=0,maxRun=0;
for(let seg=0;seg<250;seg++){
  const held=dirs.filter(()=>rnd()<.5);held.forEach(k=>P(k,1));
  const n=10+Math.floor(rnd()*50);
  for(let i=0;i<n;i++){nf();e.frames(1);frames++;
    const lv=v('c'),d=v('t'),k=v('f');
    sinceLv=lv!==lastLv?0:sinceLv+1;sinceDoor=d!==lastDoor?0:sinceDoor+1;
    const h=cx();
    if(h){hw++;run++;maxRun=Math.max(maxRun,run);
      const cause=sinceLv<3?'levelchange':(sinceDoor<3?'door':(k!==lastKeys?'pickup':'other'));why[cause]=(why[cause]||0)+1;
      if(cause==='other'&&ev.length<5)ev.push({f:frames,x:v('player0x'),y:v('player0y'),lv,keys:k,door:d,held:held.map(x=>x.slice(5))})}
    else run=0;
    lastLv=lv;lastDoor=d;lastKeys=k}
  held.forEach(k=>P(k,0));
}
console.log({frames,hardwareOverlapFrames:hw,longestOverlapRun:maxRun,causes:why});console.log(JSON.stringify(ev));

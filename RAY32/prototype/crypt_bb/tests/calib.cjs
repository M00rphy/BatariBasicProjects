const fs=require('fs');const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const nf=()=>{e.ram.write(sym.l,0);e.ram.write(sym.player1y,200)};
const rows=JSON.parse(fs.readFileSync(__dirname+'/lvl0.json'));
e.frames(40);P('JOY0_BUTTON',1);e.frames(3);P('JOY0_BUTTON',0);e.frames(5);
const H={};
for(let y=16;y<=90;y++){for(let x=20;x<=136;x++){nf();e.ram.write(sym.player0x,x);e.ram.write(sym.player0y,y);e.frames(1);H[x+','+y]=(e.tia.read(0x02)>>7)&1}}
function pred(x,y,ox,oy,wx,hy){
  const c0=Math.floor((x+ox-16)/4),c1=Math.floor((x+ox+wx-1-16)/4),r0=Math.floor((y+oy-8)/8),r1=Math.floor((y+oy+hy-1-8)/8);
  for(let r=r0;r<=r1;r++)for(let c=c0;c<=c1;c++){if(r<0||r>10||c<0||c>31)return 1;if(rows[r][c]==='X')return 1}return 0}
let best=[];
for(let ox=-6;ox<=6;ox++)for(let oy=-8;oy<=8;oy++){let bad=0,fp=0,fn=0;
  for(let y=16;y<=90;y++)for(let x=20;x<=136;x++){const p=pred(x,y,ox,oy,8,8),h=H[x+','+y];if(p!==h){bad++;if(p&&!h)fp++;else fn++}}
  best.push({ox,oy,bad,fp,fn})}
best.sort((a,b)=>a.bad-b.bad);console.log(best.slice(0,5));
// also current formula (ox=0,oy=0)
console.log('current(ox0,oy0)',best.find(b=>b.ox===0&&b.oy===0));

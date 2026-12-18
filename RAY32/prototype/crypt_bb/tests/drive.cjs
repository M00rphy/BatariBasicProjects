const fs=require('fs');
const e=require('./ef.cjs');
const symf=process.env.SYM;const sym={};
for(const l of fs.readFileSync(symf,'utf8').split('\n')){const m=l.match(/^(\S+)\s+([0-9a-f]{4,5})\b/i);if(m)sym[m[1]]=parseInt(m[2],16)}
const v=n=>e.mem(sym[n]);
const audio=[];const tw=e.tia.write?.bind(e.tia);
if(tw){e.tia.write=(a,b)=>{const r=a&0x3f;if(r>=0x15&&r<=0x19)audio.push([r,b]);return tw(a,b)}}
module.exports={e,v,sym,audio};

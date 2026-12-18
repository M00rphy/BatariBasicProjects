// Automated joystick-only walkthrough of the compiled 2600 ROM.
// Uses ROM state and source map for navigation; never writes emulated RAM.
const e=require('./emulator.cjs'),{maps,levels}=require('../examples/cripta/original-levels.json');
const delta=[6,7,8,9,10,12,14,16,20,24,30,40,56,80,112,127];
const code=v=>Math.abs(v)<.03?15:delta.reduce((b,d,i)=>Math.abs(Math.log(d/(8/Math.abs(v))))<Math.abs(Math.log(delta[b]/(8/Math.abs(v))))?i:b,0);
function cast(s,a){
 const t=a*Math.PI/16,cos=Math.cos(t),sin=Math.sin(t);let best={id:255,d:255,i:0};
 const map=maps[s.level], cell=((s.py>>4)<<4)|(s.px>>4);
 for(let i=0;i<32;i+=2){
  if(i%4!==0&&i!==14&&i!==18)continue;
  const cam=Math.tan((i-15.5)*Math.PI*2/256)*2,dx=cos-sin*cam*.5,dy=sin+cos*cam*.5,ix=delta[code(dx)],iy=delta[code(dy)];
  let tx=Math.round(ix*(dx<0?s.px%16:16-s.px%16)/16),ty=Math.round(iy*(dy<0?s.py%16:16-s.py%16)/16),p=cell;
  for(let n=0;n<32;n++){
   let h;if(tx<ty){h=tx;tx=Math.min(255,tx+ix);p+=dx<0?-1:1}else{h=ty;ty=Math.min(255,ty+iy);p+=dy<0?-16:16}
   if(map[p>>4]?.[p&15]!=='0')break;
   if(h+4>=64)continue;
   let j=s.cells.findIndex((c,j)=>s.hp[j]&&c===p);
   if(j!==-1&&(h+4<best.d||(h+4===best.d&&Math.abs(i-15.5)<Math.abs(best.i-15.5))))best={id:j,d:h+4,i};
  }
 }return best;
}
const turnDiff=(a,b)=>((b-a+48)%32)-16;
function aim(s){
 let opts=[];
 for(let a=0;a<32;a++){
  let c=cast(s,a);if(c.id!==255&&c.d<31&&c.i>=11&&c.i<=20)opts.push({a,...c});
 }
 opts.sort((a,b)=>Math.abs(turnDiff(s.angle,a.a))-Math.abs(turnDiff(s.angle,b.a))+0.04*(a.d-b.d));
 return opts[0];
}
function path(s,goals){
 let cell=((s.py>>4)<<4)|(s.px>>4),map=maps[s.level],q=[cell],seen=new Set(q),from={};
 while(q.length){let c=q.shift();if(goals.has(c)&&c!==cell){let first=c;while(from[first]!==cell)first=from[first];return first}
  for(let n of [c+1,c-1,c+16,c-16]){if(seen.has(n)||map[n>>4]?.[n&15]!=='0'||s.cells.some((c,i)=>s.hp[i]&&c===n))continue;seen.add(n);from[n]=c;q.push(n)}
 }return null;
}
let stepCount=0,frames=0,events=[],shots=[],lastStep;
function step(control){
 for(let k of ['LEFT','RIGHT','UP','DOWN','BUTTON'])e.press('JOY0_'+k,control.includes(k));
 const old=e.state();for(let i=0;i<130;i++){e.frames(1);frames++;let s=e.state();if(s.sweeps!==old.sweeps||s.status!==old.status){stepCount++;return s}}
 console.log('hist at stall',e.hist());throw Error('sweep stalled '+JSON.stringify(e.state()));
}
function snap(name){e.frames(1);frames++;e.image(name)}
e.frames(10);frames+=10;
let old=e.state(),phase=0,lastKey='',still=0;
for(let i=0;i<4000;i++){
 let s=e.state();if(s.status>=2){console.log('END',s);snap('end');break}
 if(s.status===1){e.frames(1);frames++;continue}
 if(old.level!==s.level||old.kills!==s.kills||old.medmask!==s.medmask){console.log('EVENT',i,s.level,s.kills,s.health,s.medmask,s.hp);events.push({i,...s});snap('event-'+i)}
 old=s;
 let a=aim(s),ctrl=[],goal;
 if(a){
  const d=turnDiff(s.angle,a.a);
  if(d)ctrl.push(d<0?'LEFT':'RIGHT');
  else ctrl.push('BUTTON');
 }else{
  let goals=new Set(),m=maps[s.level];
  for(let [i,c] of s.cells.entries())if(s.hp[i])for(let n of [c+1,c-1,c+16,c-16])if(m[n>>4]?.[n&15]==='0')goals.add(n);
  if(s.health<65)for(let [i,m] of levels[s.level].m.entries())if(!(s.medmask&(1<<i)))goals.add((Math.floor(m[1])<<4)|Math.floor(m[0]));
  goal=path(s,goals);
  if(goal===null){console.log('no path',s);break}
  // target center of adjacent cell
  const gx=(goal&15)*16+8,gy=(goal>>4)*16+8,dx=gx-s.px,dy=gy-s.py;
  const angle=(Math.round(Math.atan2(dy,dx)*16/Math.PI)+32)%32,d=turnDiff(s.angle,angle);
  if(d)ctrl.push(d<0?'LEFT':'RIGHT');else ctrl.push('UP');
 }
 const key=[s.level,s.px,s.py,s.angle,s.cells.join(','),s.hp.join(','),ctrl.join(',')].join('|');
 if(key===lastKey)still++;else still=0;lastKey=key;
 if(still>45){console.log('STUCK',s,a,goal,ctrl);break}
 if(i%100===0)console.log('progress',i,s.level,s.kills,s.health,s.px,s.py,s.angle,ctrl,a,goal)
 step(ctrl);
}
console.log('RESULT',JSON.stringify({frames,stepCount,hist:e.hist(),events:events.map(({i,level,kills,health,medmask})=>({i,level,kills,health,medmask})),state:e.state()}));
const assert=require('assert');
assert.equal(e.state().status,3,'must reach victory via joystick');
assert.equal(e.state().level,2);
assert.equal(e.state().kills,3);
assert.deepEqual(e.state().hp,[0,0,0,0,0,0,0]);
assert.deepEqual(Object.keys(e.hist()),['262'],'all steady NTSC frames must be 262 lines');
console.log('PASS: three levels, boss, victory, steady NTSC timing.');

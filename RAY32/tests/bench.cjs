const e=require('./emulator.cjs');
for(let [name,key] of [['idle',''],['turn-right','JOY0_RIGHT'],['turn-left','JOY0_LEFT'],['forward','JOY0_UP']]){
 let n=0,c=0,last=e.state().sweeps;
 e.press('RESET',true);e.frames(2);e.press('RESET',false);e.frames(30);last=e.state().sweeps;
 if(key)e.press(key,true);
 for(let i=0;i<600;i++){
  e.frames(1);let s=e.state();
  if(s.sweeps!==last){n++;if(s.castMode===0)c++;}
  last=s.sweeps;
  if(s.status===2){e.press('RESET',true);e.frames(2);e.press('RESET',false);last=e.state().sweeps;}
 }
 if(key)e.press(key,false);
 console.log(JSON.stringify({name,sweeps:n,rate:n/10,full:c,history:e.hist()}))
}

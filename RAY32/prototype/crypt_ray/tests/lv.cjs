const {e,v,sym}=require('./drive.cjs');const P=(k,on)=>e.press(k,on);
const rom=require('fs').readFileSync(process.env.RAY32_ROM);
// read tables from ROM via symbols: bank = (sym>>12)&15 of EF address (addr/0x1000)
const rd=(a,n)=>{const o=a; return [...rom.slice(o,o+n)]};
const hex=n=>sym[n]; 
for(const n of ['R32_GMap0','R32_GMapHi','R32_GEnemy0','R32_GHP0','R32_GMed0','R32_GCount','R32_RadarMap0','R32_R0Map0']) console.log(n,sym[n]===undefined?'?':sym[n].toString(16));
const g=sym['R32_GMap0']; // EF image offset: symbols use RORG 0x1000+(n-1)*0x2000? map to file offset

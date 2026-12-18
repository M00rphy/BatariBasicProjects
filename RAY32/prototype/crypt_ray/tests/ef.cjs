const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
global.jt={};global.window=global;global.Javatari={AUDIO_MONITOR_BUFFER_BASE:5,AUDIO_MONITOR_BUFFER_SIZE:512,AUDIO_SIGNAL_BUFFER_RATIO:2,AUDIO_SIGNAL_ADD_FRAMES:2};
for(const f of ['Util','ConsoleControls','M6502','Pia','Ram','TiaPalettes','TiaAudioChannel','AudioSignal','TiaAudio','VideoSignal','VideoStandard','Tia','Bus','Cartridge'])vm.runInThisContext(fs.readFileSync(path.join(process.env.JAVATARI_DIR || path.resolve(__dirname,'../../../toolchain/jat'),f+'.js'),'utf8'),{filename:f});
const bytes=fs.readFileSync(process.env.RAY32_ROM || path.join(__dirname,'../examples/cripta/build/CRIPTA_2600_16K.bin'));assert.equal(bytes.length,65536);
// F6 conventional 16K, read/write hotspots $1FF6-$1FF9, no cartridge RAM.
let bank=15,swaps=0,bankCounts=new Array(16).fill(0);const cart=Object.create(jt.Cartridge.base);cart.powerOn=()=>{bank=15};cart.read=a=>{const n=a&4095;if(n>=0xfe0&&n<=0xfef){bank=n-0xfe0;swaps++;bankCounts[bank&15]=(bankCounts[bank&15]||0)+1}return bytes[bank*4096+n]};cart.write=(a,v)=>{const n=a&4095;if(n>=0xfe0&&n<=0xfef){bank=n-0xfe0;swaps++;bankCounts[bank&15]=(bankCounts[bank&15]||0)+1}};
const SC=process.env.SC==='1';const sc=new Uint8Array(128);
const _r=cart.read,_w=cart.write;
cart.read=a=>{const n=a&4095;if(SC&&n<0x100){if(n>=0x80)return sc[n-0x80];sc[n]=0xff;return 0xff}return _r(a)};
cart.write=(a,v)=>{const n=a&4095;if(SC&&n<0x80){sc[n]=v;return}return _w(a,v)};
const cpu=new jt.M6502(),pia=new jt.Pia(),ram=new jt.Ram();
const audio={connectAudioSignal(a){this.signal=a;a.setFps(60)},disconnectAudioSignal(){},audioClockPulse(){this.signal?.audioClockPulse()}};
const tia=new jt.Tia(cpu,pia,audio),bus=new jt.Bus(cpu,tia,pia,ram);tia.getAudioOutput().connectAudioSocket(audio);bus.setCartridge(cart);
let lines=[],sync=false,last=[],lengths=[],frame=0;
const monitor={setVideoStandard(){},nextLine(pixels,vs){lines.push(Uint32Array.from(pixels));let rising=vs&&!sync;sync=vs;if(rising||lines.length>=600){last=lines;lengths.push(lines.length);lines=[];frame++;return true}return false},refresh(){},currentLine(){return lines.length},showOSD(){},videoSignalOff(){}};
tia.getVideoOutput().connectMonitor(monitor);tia.setVideoStandard(jt.VideoStandard.NTSC);bus.powerOn();
function press(key,on){pia.controlStateChanged(jt.ConsoleControls[key],on);tia.controlStateChanged(jt.ConsoleControls[key],on)}
function mem(a){return ram.read(a)}
function state(){return {frame,bank,swaps,bankCounts:[...bankCounts],px:mem(0xbc),py:mem(0xbd),angle:mem(0xbe),level:mem(0xbf),health:mem(0xc0),kills:mem(0xc1),tick:mem(0xc2),cooldown:mem(0xc3),cells:Array.from({length:7},(_,i)=>mem(0xc4+i)),hp:Array.from({length:7},(_,i)=>mem(0xcb+i)),medmask:mem(0xd2),ray:mem(0xd3),sweeps:mem(0xd4),target:mem(0xd5),dist:mem(0xd6),tray:mem(0xd7),medtarget:mem(0xd8),mdist:mem(0xd9),mray:mem(0xda),kind:mem(0xdb),s0x:mem(0xdc),castMode:mem(0xdd),s0size:mem(0xde),s1x:mem(0xdf),s1top:mem(0xe0),s1size:mem(0xe1),status:mem(0xe2),pc:cpu.saveState().PC,sp:cpu.saveState().SP,lines:lengths.at(-1)}}
function frames(n){for(let i=0;i<n;i++)tia.frame()}
function image(name){let pixels=Buffer.alloc(160*last.length*3);for(let y=0;y<last.length;y++)for(let x=0;x<160;x++){const c=last[y][x+68],i=(y*160+x)*3;pixels[i]=c&255;pixels[i+1]=c>>>8&255;pixels[i+2]=c>>>16&255}fs.writeFileSync(path.join(process.env.SHOT_DIR||__dirname,name+'.ppm'),Buffer.concat([Buffer.from('P6\n160 '+last.length+'\n255\n'),pixels]))}
function hist(){return lengths.slice(3).reduce((a,n)=>(a[n]=(a[n]||0)+1,a),{})}
module.exports={sc,press,mem,state,frames,image,hist,lengths,ram,cpu,tia,bus}

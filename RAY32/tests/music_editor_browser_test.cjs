// Drives tools/music_editor.html in a real headless Chrome with real mouse events.
// Usage: node tests/music_editor_browser_test.cjs <abs path to music_editor.html> <out.r32m> <out.png>
// Needs google-chrome on the PATH and Node 22+ (built-in WebSocket).
const {spawn}=require('child_process'),fs=require('fs');
const PORT=9333,PROFILE=require('os').tmpdir()+'/r32_chrome_test_'+process.pid;
const ch=spawn(process.env.CHROME||'google-chrome',['--headless=new','--no-sandbox','--disable-gpu',`--remote-debugging-port=${PORT}`,`--user-data-dir=${PROFILE}`,'--window-size=1300,950','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
  let tabs;for(let i=0;i<50;i++){try{tabs=await (await fetch(`http://127.0.0.1:${PORT}/json`)).json();if(tabs.length)break}catch(e){}await sleep(200)}
  const ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
  let id=0;const pend={};ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id&&pend[d.id]){pend[d.id](d);delete pend[d.id]}};
  const send=(method,params={})=>new Promise(r=>{pend[++id]=r;ws.send(JSON.stringify({id,method,params}))});
  const ev=async(expr)=>{const r=await send('Runtime.evaluate',{expression:expr,returnByValue:true,awaitPromise:true});if(r.result.exceptionDetails)throw new Error(JSON.stringify(r.result.exceptionDetails.exception));return r.result.result.value};
  const mouse=async(type,x,y,btn='left')=>send('Input.dispatchMouseEvent',{type,x,y,button:btn,buttons:type==='mouseReleased'?0:1,clickCount:1});
  const click=async(x,y)=>{await mouse('mouseMoved',x,y);await mouse('mousePressed',x,y);await mouse('mouseReleased',x,y)};
  const center=async sel=>JSON.parse(await ev(`(()=>{const r=document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect();return JSON.stringify([r.left+r.width/2,r.top+r.height/2,r.left,r.top])})()`));
  await send('Page.enable');await send('Page.navigate',{url:require('url').pathToFileURL(process.argv[2]).href});await sleep(800);
  const log=[];const T=(n,ok,extra='')=>{log.push((ok?'PASS ':'FAIL ')+n+(extra?'  '+extra:''));};
  const geo=async()=>center('#roll');
  const cellXY=async(step,pitch)=>{const g=await geo();const LEFT=44,CW=22,RH=12,HIGH=96;return [g[2]+LEFT+step*CW+6,g[3]+(HIGH-pitch)*RH+6]};
  await ev('document.getElementById("wrap").scrollTop=0');
  T('page loads empty',await ev('S.notes[0].length+S.notes[1].length')===0);
  // length 1/4 (4 steps), voice 0: C4 E4 G4 (rows are 12px; scroll so pitches 60-72 are visible)
  await ev('document.getElementById("wrap").scrollTop=(96-76)*12');await sleep(100);
  const sel=async(id,val)=>ev(`(()=>{const e=document.getElementById('${id}');e.value='${val}';e.dispatchEvent(new Event('change'))})()`);
  await sel('len','4');
  const g=await geo();const wrapTop=await ev('document.getElementById("wrap").scrollTop');
  const pt=(step,pitch)=>[g[2]+44+step*22+6, g[3]+(96-pitch)*12+6]; // canvas rect already reflects scroll
  for(const [st,p] of [[0,64],[4,67],[8,71],[12,72]]){const [x,y]=pt(st,p);await click(x,y)}
  T('4 notes added to voice 0 by clicking',await ev('S.notes[0].length')===4,await ev('JSON.stringify(S.notes[0])'));
  // voice 1 via the real radio button
  const [rx,ry]=await center('input[name=voice][value="1"]');await click(rx,ry);
  await sel('len','8');{const [x,y]=pt(0,48);await click(x,y)}{const [x,y]=pt(8,43);await click(x,y)}
  T('2 notes added to voice 1',await ev('S.notes[1].length')===2);
  // click on an existing note removes it
  {const [x,y]=pt(4,67);await click(x,y)}T('clicking a note removes it',await ev('S.notes[0].length')===3&&await ev('S.notes[0].every(n=>n.p!==67)'));
  // overlapping note of the same voice replaces the old one
  const [r0x,r0y]=await center('input[name=voice][value="0"]');await click(r0x,r0y);await sel('len','4');
  {const [x,y]=pt(1,60);await click(x,y)}T('a new note over an old one of the same voice replaces it',await ev('S.notes[0].filter(n=>n.s<4).length')===1,await ev('JSON.stringify(S.notes[0])'));
  // tempo, bars, tone via the controls
  await sel('tempo','100');await sel('bars','2');await sel('tone1','12');
  T('tempo/bars/tone apply',await ev('S.tempo')===100&&await ev('S.bars')===2&&await ev('S.tone[1]')==='12');
  const txt=await ev('toText()');T('text export has both voices',/v0: /.test(txt)&&/v1: /.test(txt)&&/tempo 100/.test(txt)&&/tone1 12/.test(txt),JSON.stringify(txt.split('\n').slice(0,3)));
  // load it back
  await ev(`fromText(${JSON.stringify(txt)})`);T('text -> editor -> text is stable',await ev('toText()')===txt);
  fs.writeFileSync(process.argv[3],txt);
  // playback: check it schedules and then stops
  const [px,py]=await center('#play');await click(px,py);await sleep(300);T('Play starts (button shows Stop)',(await ev('document.getElementById("play").textContent')).includes('Stop'));
  await click(px,py);await sleep(200);T('Play again stops',!(await ev('document.getElementById("play").textContent')).includes('Stop'));
  const shot=await send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(process.argv[4],Buffer.from(shot.result.data,'base64'));
  console.log(log.join('\n'));
  ws.close();ch.kill();process.exit(0);
})().catch(e=>{console.error('ERR',e.message);ch.kill();process.exit(1)});

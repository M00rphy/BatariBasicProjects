// Drives tools/level_editor.html in a real headless Chrome with real mouse events.
// Usage: node tests/level_editor_browser_test.cjs <abs path to level_editor.html> <game.r32 to open> <out.r32> <out.png>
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
  // load the cripta project through the same function the Open button uses
  const src=fs.readFileSync(process.argv[3],'utf8');
  await ev(`parseFile(${JSON.stringify(src)});refresh();0`);
  T('opened WooD.r32: 3 levels',await ev('levels.length')===3);
  // saving an untouched file must keep the game: keys, exits and every other block
  const round=await ev('fullText()'),lines=t=>t.split('\n').map(l=>l.trim()).filter(l=>/^(start|key|exit|medkit|enemy|r32) /.test(l)&&!/^r32 sprite/.test(l)).sort().join('|');
  T('save keeps every enemy, medkit, key, exit and r32 block',lines(round)===lines(src));
  fs.writeFileSync(process.argv[4]+'.roundtrip.r32',round);
  const [,,mx0,my0]=await center('#map');const cell=await ev('Math.floor(512/Math.max(cur().w,cur().h))');
  let GEO=[mx0,my0];const cc=(x,y)=>[GEO[0]+x*cell+cell/2,GEO[1]+y*cell+cell/2];
  // choose tool by clicking the real button, paint by real mouse drag
  const tb=async t=>{const [x,y]=await center(`#tools button[data-t="${t}"]`);await click(x,y)};
  await tb('#');let [x,y]=cc(4,7);await mouse('mouseMoved',x,y);await mouse('mousePressed',x,y);[x,y]=cc(6,7);await mouse('mouseMoved',x,y);await mouse('mouseReleased',x,y);
  T('dragging wall 1 over 4..6,7',await ev(`['#','#','#'].every((c,i)=>cur().cells[7][4+i]===c)`),await ev(`cur().cells[7].join('')`));
  await tb('2');[x,y]=cc(2,5);await click(x,y);T('wall 2 painted',await ev('cur().cells[5][2]')==='2');
  await tb('.');[x,y]=cc(4,7);await click(x,y);T('floor erases a wall',await ev('cur().cells[7][4]')==='.');
  await ev(`document.getElementById('hp').value='5'`);await ev(`document.getElementById('look').value='1'`);
  const n0=await ev('cur().enemies.length');await tb('E');[x,y]=cc(3,8);await click(x,y);
  T('enemy placed with hp 5 look 1',await ev(`cur().enemies.length`)===n0+1&&await ev(`JSON.stringify(cur().enemies.at(-1))`)===JSON.stringify({x:3,y:8,hp:5,look:1}),await ev(`JSON.stringify(cur().enemies.at(-1))`));
  const m0=await ev('cur().meds.length');await tb('M');[x,y]=cc(7,3);await click(x,y);T('medkit placed',await ev('cur().meds.length')===m0+1);
  await tb('K');[x,y]=cc(5,2);await click(x,y);T('key placed (moves, one per level)',await ev('JSON.stringify(cur().key)')===JSON.stringify({x:5,y:2}));
  await tb('P');[x,y]=cc(6,2);await click(x,y);await click(x,y);T('player start placed, a second click turns it',await ev('JSON.stringify(cur().start)')===JSON.stringify({x:6,y:2,dir:'south'}),await ev('JSON.stringify(cur().start)'));
  T('the start is written to the file',(await ev('levelText(cur())')).includes('start 6,2 south'));
  await tb('X');[x,y]=cc(3,8);await click(x,y);T('erase removes the enemy',await ev('cur().enemies.length')===n0);
  // level management through the real buttons
  let [bx,by]=await center('#addlv');await click(bx,by);T('add level -> 4 levels, new one selected',await ev('levels.length')===4&&await ev('sel')===3);
  [bx,by]=await center('#uplv');await click(bx,by);T('move up -> selected 3rd',await ev('sel')===2);
  [bx,by]=await center('#dellv');await click(bx,by);T('delete level -> 3 levels',await ev('levels.length')===3);
  const g0=await center('#map');T('map does not move when the level list text changes',Math.abs(g0[2]-mx0)<1);
  // resize with the real input
  await ev(`sel=0;refresh();0`);await ev(`(()=>{const w=document.getElementById('w');w.value='8';w.dispatchEvent(new Event('change'))})()`);
  T('resize width to 8 (enemies outside are dropped)',await ev('cur().w')===8&&await ev('cur().cells.every(r=>r.length===8)')&&await ev('cur().enemies.every(e=>e.x<8)'));
  // sprite pixel
  await ev(`document.getElementById('spsel').value='enemy1 far';document.getElementById('spsel').dispatchEvent(new Event('change'))`);
  const [sx0,sy0,sl,st]=await center('#spr');await click(sl+3*32+5,st+2*32+5);
  T('sprite pixel toggled on (3,2)',(await ev(`sprites['enemy1 far'][2]`))[3]==='X',await ev(`sprites['enemy1 far'][2]`));
  await click(sl+3*32+5,st+2*32+5);T('toggled off again',(await ev(`sprites['enemy1 far'][2]`))[3]!=='X');
  // warnings (recompute the cell size: the map was resized)
  const cell2=await ev('Math.floor(512/Math.max(cur().w,cur().h))');const g2=await center('#map');const cc2=(a,b)=>[g2[2]+a*cell2+cell2/2,g2[3]+b*cell2+cell2/2];
  await tb('#');[x,y]=cc2(1,1);await click(x,y);if(0)console.log('DBG',await ev('JSON.stringify([sel,levels.map(l=>l.w+"x"+l.h),cur().w,cur().h,cur().cells[1].join(""),tool,document.getElementById("info").innerText])'),cell2,mx0,my0,x,y);T('wall on the player start shows a warning',(await ev(`document.getElementById('info').innerText`)).includes('player starts'));
  await tb('.');await click(x,y);T('floor restores it: no player warning',!(await ev(`document.getElementById('info').innerText`)).includes('player starts'));
  await click(...cc2(0,4));T('floor on the border shows the open-border warning',(await ev(`document.getElementById('info').innerText`)).includes('border'));
  await ev(`document.getElementById('lvsel').value='0'`);
  const shot=await send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(process.argv[5],Buffer.from(shot.result.data,'base64'));
  fs.writeFileSync(process.argv[4],await ev('fullText()'));
  console.log(log.join('\n'));
  ws.close();ch.kill();process.exit(0);
})().catch(e=>{console.error('ERR',e.message);ch.kill();process.exit(1)});

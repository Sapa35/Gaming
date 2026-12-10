const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PAGE = 'file:///' + ROOT + '/taoist_game.html';
const OUT = ROOT + '/game/shots_single';
const PORT = 9523;
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new','--disable-gpu','--no-sandbox','--disable-dev-shm-usage',
    '--window-size=1300,760', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, PAGE], {stdio:'ignore'});
  let t=null;
  for (let i=0;i<80;i++){ await sleep(250); try{ const l=await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); t=l.find(x=>x.type==='page'&&x.url.startsWith('file:')); if(t)break; }catch(e){} }
  const ws=new WebSocket(t.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
  let id=0; const pend=new Map();
  ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&pend.has(m.id)){pend.get(m.id)(m);pend.delete(m.id);}};
  const send=(m,p={})=>new Promise(res=>{const i=++id;pend.set(i,res);ws.send(JSON.stringify({id:i,method:m,params:p}));});
  const ev=async x=>(await send('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true})).result.result.value;
  const shot=async n=>{const r=await send('Page.captureScreenshot',{format:'png'}); fs.writeFileSync(path.join(OUT,n+'.png'), Buffer.from(r.result.data,'base64'));};
  await send('Runtime.enable'); await sleep(1200);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(200);

  // 用真实 rAF 计数，模拟真人：开始后一直按住右
  await ev("window.__n = 0; (function tick(){ window.__n++; requestAnimationFrame(tick); })();");
  await ev('DBG.start()');
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight'}))");
  for (let s=1; s<=8; s++) {
    await sleep(1000);
    const info = await ev("JSON.stringify({n: window.__n, errors: DBG.errors.slice(0,2), state: DBG.state().pstate, hp: DBG.state().hp, enemies: DBG.state().enemies})");
    console.log('t+' + s + 's ' + info);
    if (s === 3 || s === 6) await shot('freeze_' + s);
  }
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

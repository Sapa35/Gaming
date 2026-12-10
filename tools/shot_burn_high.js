const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PAGE = 'file:///' + ROOT + '/taoist_game.html';
const OUT = ROOT + '/game/shots_single';
const PORT = 9551;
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
  const ev=async x=>(await send('Runtime.evaluate',{expression:x,returnByValue:true})).result.result.value;
  const shot=async n=>{const r=await send('Page.captureScreenshot',{format:'png'}); fs.writeFileSync(path.join(OUT,n+'.png'), Buffer.from(r.result.data,'base64'));};
  await send('Runtime.enable'); await sleep(1200);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(200);
  await ev('DBG.start(); DBG.killAll(); player.iframes=999999');
  await ev("DBG.spawn('reaper', player.x + 24); DBG.step(0.05); DBG.attackNow(); DBG.step(0.06)");
  await sleep(500);
  await ev('hitstop = 999; charms.length = 0; particles.length = 0');   // 清掉符纸碎片，只看符咒本体
  await ev('words.forEach(w => { w.t = 0.78 })');                         // burn ≈ 0.6
  await ev('render(1/60)');
  await shot('burn_high');
  console.log('words', await ev('JSON.stringify(words.map(w=>({t:+w.t.toFixed(2)})))'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

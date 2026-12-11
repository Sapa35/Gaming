const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const OUT = ROOT + '/game/shots_single';
const PORT = 9781;
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new','--disable-gpu','--no-sandbox','--disable-dev-shm-usage','--window-size=1300,760',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, 'file:///' + ROOT + '/taoist_game.html'], {stdio:'ignore'});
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
  await ev('DBG.start(); player.iframes=999999');
  // 模拟清 3 波
  for (let i=0;i<3;i++){
    await ev('clearedGroups='+(i)+'; gateX=500; pendingSpawns.length=0; enemies.length=0; DBG.step(0.1)');
  }
  console.log('cleared', await ev('clearedGroups'), 'pack', await ev('pack? "yes":"no"'));
  if (await ev('!!pack')) { await shot('pack_0'); }
  // 走过去拾取
  await ev('if(pack){ player.x = pack.x; player.y = pack.y + 30; } DBG.step(0.2)');
  console.log('拾取后 dialogT', await ev('+dialogT.toFixed(2)'), 'pack', await ev('pack? "yes":"no"'));
  await ev('DBG.step(0.4)');
  await shot('pack_dialog');
  console.log('errors', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

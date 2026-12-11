const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PORT = 9741;
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new','--disable-gpu','--no-sandbox','--disable-dev-shm-usage','--window-size=900,500',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, 'file:///' + ROOT + '/taoist_game.html'], {stdio:'ignore'});
  let t=null;
  for (let i=0;i<80;i++){ await sleep(250); try{ const l=await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); t=l.find(x=>x.type==='page'&&x.url.startsWith('file:')); if(t)break; }catch(e){} }
  const ws=new WebSocket(t.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
  let id=0; const pend=new Map();
  ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&pend.has(m.id)){pend.get(m.id)(m);pend.delete(m.id);}};
  const send=(m,p={})=>new Promise(res=>{const i=++id;pend.set(i,res);ws.send(JSON.stringify({id:i,method:m,params:p}));});
  const ev=async x=>(await send('Runtime.evaluate',{expression:x,returnByValue:true})).result.result.value;
  await send('Runtime.enable'); await sleep(1200);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(200);
  await ev('DBG.start(); player.iframes=999999');
  // 普通时停
  await ev('DBG.spawn("reaper", 300); DBG.step(0.1); DBG.stopNow()');
  const x0 = await ev('Math.round(enemies[0].x)');
  await ev('DBG.step(0.4)');
  const x1 = await ev('Math.round(enemies[0].x)');
  console.log('普通时停：敌人移动', x0, '->', x1, '(会缓慢移动)');
  // 大招时停
  await ev('ts.active=false; ts.t=0; DBG.killAll(); enemies.length=0; killCount=10; ultReady=true; tryUlt(); DBG.step(0.05); ts.active=false; ts.t=0; DBG.spawn("reaper", 400); DBG.step(0.05); DBG.stopNow()');
  console.log('大招时停时长 ts.t =', await ev('+ts.t.toFixed(2)'), '(max', await ev('ts.max'), ')');
  const y0 = await ev('Math.round(enemies[0].x)');
  await ev('DBG.step(0.5)');
  const y1 = await ev('Math.round(enemies[0].x)');
  console.log('大招时停：敌人移动', y0, '->', y1, '(应完全不动)');
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

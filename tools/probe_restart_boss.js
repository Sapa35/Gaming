const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PORT = 9721;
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
  await ev('DBG.start(); player.x=3400; DBG.step(0.4)');
  console.log('打Boss前 alive', await ev('boss.alive'), 'x', await ev('Math.round(boss.x)'));
  await ev('player.iframes=0; DBG.hurt(); DBG.step(0.2)');
  await ev('startGame(); DBG.step(0.3)');
  console.log('重开后 alive', await ev('boss.alive'), 'dead', await ev('boss.dead'), 'x', await ev('Math.round(boss.x)'), 'player', await ev('Math.round(player.x)'), 'state', await ev('gameState'));
  await ev('DBG.step(1.0)');
  console.log('1秒后 alive', await ev('boss.alive'), 'x', await ev('Math.round(boss.x)'), 'player', await ev('Math.round(player.x)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

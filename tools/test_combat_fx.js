const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PAGE = 'file:///' + ROOT + '/taoist_game.html';
const PORT = 9493;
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
  await send('Runtime.enable'); await sleep(1000);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(150);

  // 1) 挥空不掉血不抖屏
  await ev('DBG.start(); DBG.killAll(); player.iframes=999999; shake.mag=0; shake.t=0');
  await ev('DBG.attackNow(); DBG.step(0.1)');
  console.log('挥空 shake =', await ev('+shake.mag.toFixed(2)'), ' blood =', await ev('particles.filter(p=>p.blood).length'));

  // 2) 命中：抖屏 + 血
  await ev('shake.mag=0; shake.t=0');
  await ev("DBG.spawn('reaper', player.x + 30); DBG.step(0.05); DBG.attackNow(); DBG.step(0.1)");
  console.log('命中 shake =', await ev('+shake.mag.toFixed(2)'), ' blood =', await ev('particles.filter(p=>p.blood).length'));

  // 3) 空中翻滚
  await ev('DBG.start(); player.iframes=999999; DBG.jumpNow(); DBG.step(0.15)');
  const airBefore = await ev('JSON.stringify({onGround: player.onGround, y: Math.round(player.y), state: player.state})');
  await ev('DBG.key("roll", true); DBG.step(0.05)');
  const airAfter = await ev('JSON.stringify({onGround: player.onGround, state: player.state, iframes: +player.iframes.toFixed(2)})');
  console.log('空中翻滚 前', airBefore, ' 后', airAfter);
  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

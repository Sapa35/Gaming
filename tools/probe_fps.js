const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PAGE = 'file:///' + ROOT + '/taoist_game.html';
const PORT = 9513;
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
  await send('Runtime.enable');
  await send('Emulation.setCPUThrottlingRate', { rate: 6 });   // 模拟中低端手机
  await sleep(1200);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(200);
  await ev('DBG.start(); DBG.killAll(); player.iframes=999999');
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight'}))");
  // 真实 rAF 计时 8 秒
  const fps = await ev(`new Promise(res => {
    let n = 0, t0 = performance.now(), worst = 0, prev = t0;
    function tick(now) {
      const d = now - prev; prev = now;
      if (n > 3) worst = Math.max(worst, d);
      n++;
      if (now - t0 < 8000) requestAnimationFrame(tick);
      else res(JSON.stringify({ fps: +(n / ((now - t0) / 1000)).toFixed(1), worstMs: +worst.toFixed(1), ghosts: ghosts.length }));
    }
    requestAnimationFrame(tick);
  })`);
  console.log('throttle 6x ->', fps);
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

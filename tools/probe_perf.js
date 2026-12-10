const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PAGE = 'file:///' + ROOT + '/taoist_game.html';
const PORT = 9511;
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
  await send('Runtime.enable'); await sleep(1000);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(150);

  await ev('DBG.start(); DBG.killAll(); player.iframes=999999');
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight'}))");

  // 每 10 秒游戏时间采样一次：数组长度 + 单帧渲染耗时
  for (let round=0; round<8; round++) {
    const info = await ev(`(() => {
      const t0 = performance.now();
      for (let i=0;i<30;i++) render(1/60);
      const dt = (performance.now() - t0) / 30;
      return JSON.stringify({
        round: ${round}, ghosts: ghosts.length, particles: particles.length,
        rings: rings.length, charms: charms.length, words: words.length,
        slashes: slashes.length, steam: steam.length,
        frameMs: +dt.toFixed(2), heapMB: (performance.memory ? +(performance.memory.usedJSHeapSize/1048576).toFixed(1) : -1)
      });
    })()`);
    console.log(info);
    await ev('DBG.step(10)');
  }
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

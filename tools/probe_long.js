const { spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PAGE = 'file:///' + ROOT + '/taoist_game.html';
const PORT = 9515;
const sleep = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new','--disable-gpu','--no-sandbox','--disable-dev-shm-usage',
    '--window-size=900,500', `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`, PAGE], {stdio:'ignore'});
  let t=null;
  for (let i=0;i<80;i++){ await sleep(250); try{ const l=await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json(); t=l.find(x=>x.type==='page'&&x.url.startsWith('file:')); if(t)break; }catch(e){} }
  const ws=new WebSocket(t.webSocketDebuggerUrl); await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
  let id=0; const pend=new Map();
  ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&pend.has(m.id)){pend.get(m.id)(m);pend.delete(m.id);}};
  const send=(m,p={})=>new Promise(res=>{const i=++id;pend.set(i,res);ws.send(JSON.stringify({id:i,method:m,params:p}));});
  const ev=async x=>(await send('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true})).result.result.value;
  await send('Runtime.enable'); await sleep(1200);
  for(let i=0;i<40;i++) if(await ev('!!(window.DBG&&DBG.ready())')) break; else await sleep(200);

  await ev('DBG.start(); player.iframes=999999');
  // 3 分钟模拟：持续移动 + 每 0.6s 挥刀 + 每 6s 时停
  for (let sec=0; sec<180; sec+=1) {
    await ev(`(() => {
      if (${sec} % 6 === 0) { ts.active = true; ts.t = 3; }
      for (let i=0;i<60;i++) {
        if (i % 36 === 0) { DBG.attackNow(); }
        update(1/60);
      }
      render(1/60);
    })()`);
    if (sec % 45 === 0) {
      const info = await ev(`JSON.stringify({
        sec: ${sec}, ghosts: ghosts.length, particles: particles.length,
        words: words.length, charms: charms.length, rings: rings.length,
        ghostCache: ghostCache.size,
        heapMB: performance.memory ? +(performance.memory.usedJSHeapSize/1048576).toFixed(1) : -1,
        errors: DBG.errors.slice(0,3)
      })`);
      console.log(info);
    }
  }
  ws.close(); proc.kill(); process.exit(0);
})().catch(e=>{console.log('FAIL',e.message);process.exit(1);});

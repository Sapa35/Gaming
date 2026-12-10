/* 抓一组连续帧：站立 / 跑动 / 攻击，用于拼 GIF 和对照图 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const OUT = path.join(ROOT, 'game', 'shots_single');
const PORT = 9399;
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--disable-dev-shm-usage', '--window-size=1300,760',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, PAGE], { stdio: 'ignore' });

  let target = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      target = list.find(t => t.type === 'page' && t.url.startsWith('file:'));
      if (target) break;
    } catch (e) { }
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0; const pend = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
  const send = (m, p = {}) => new Promise(res => { const i = ++id; pend.set(i, res); ws.send(JSON.stringify({ id: i, method: m, params: p })); });
  const ev = async x => (await send('Runtime.evaluate', { expression: x, returnByValue: true })).result.result.value;
  const shot = async name => {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT, name + '.png'), Buffer.from(r.result.data, 'base64'));
  };

  await send('Runtime.enable'); await send('Page.enable');
  await sleep(1000);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  await ev('DBG.start()');
  await ev('DBG.step(0.2)');
  await ev('DBG.killAll()');
  await ev('player.iframes = 99999');
  await ev('DBG.step(0.35)');
  await shot('seq_idle');

  // 跑动：按住右，连拍 8 帧
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'ArrowRight'}))");
  for (let i = 0; i < 8; i++) {
    await ev('DBG.step(0.05)');
    await shot(`seq_run_${i}`);
  }
  await ev("window.dispatchEvent(new KeyboardEvent('keyup',{code:'ArrowRight'}))");
  console.log('RUN', JSON.stringify(await ev('DBG.state()')));

  // 攻击：先重开回到起点，再连拍 5 帧
  await ev('DBG.start()');
  await ev('DBG.step(0.25)');
  await ev('player.iframes = 99999');
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyJ'}))");
  for (let i = 0; i < 5; i++) {
    await ev('DBG.step(0.05)');
    await shot(`seq_attack_${i}`);
  }
  await ev("window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyJ'}))");
  console.log('ATTACK', JSON.stringify(await ev('DBG.state()')));

  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

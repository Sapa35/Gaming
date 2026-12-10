/* 截一张有无人机的图，确认悬停高度与位置 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9451;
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
  const shot = async n => {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(ROOT, 'game', 'shots_single', n + '.png'), Buffer.from(r.result.data, 'base64'));
  };

  await send('Runtime.enable');
  await sleep(900);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  await ev('DBG.start()');
  await ev('DBG.step(0.2)');
  await ev('DBG.killAll()');
  await ev('player.iframes = 999999');
  await ev("DBG.spawn('drone', 620)");
  for (let i = 0; i < 40; i++) await ev('DBG.step(0.05)');
  console.log('drone', await ev("JSON.stringify(enemies.filter(e=>e.type==='drone').map(e=>({x:Math.round(e.x),y:Math.round(e.y)})))"));
  console.log('player', await ev("JSON.stringify({x:Math.round(player.x), y:Math.round(player.y)})"));
  await shot('drone_pos');

  // 玩家跑远，看它是否跟过来
  await ev('player.x = 520; DBG.step(0.1)');
  for (let i = 0; i < 60; i++) await ev('DBG.step(0.05)');
  console.log('after player runs right', await ev("JSON.stringify(enemies.filter(e=>e.type==='drone').map(e=>({x:Math.round(e.x)})))"));
  await shot('drone_follow');

  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

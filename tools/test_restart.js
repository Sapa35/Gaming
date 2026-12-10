/* Verify the mobile restart button appears on death and actually restarts. */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9371;
const SHOTS = path.join(ROOT, 'game', 'shots_single');
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--disable-dev-shm-usage', '--window-size=900,420',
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
    fs.writeFileSync(path.join(SHOTS, n + '.png'), Buffer.from(r.result.data, 'base64'));
  };

  await send('Runtime.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: 2, mobile: true });
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Page.reload');
  await sleep(1200);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  console.log('TOUCH', await ev('IS_TOUCH'));
  console.log('RESTART_BTN_EXISTS', await ev("!!document.getElementById('restart')"));
  console.log('HIDDEN_WHEN_ALIVE', await ev("getComputedStyle(document.getElementById('restart')).display"));

  await ev('DBG.start(); DBG.step(0.2); player.iframes=0; DBG.hurt(); DBG.step(0.1)');
  console.log('DEAD', await ev('JSON.stringify({dead: player.dead, cls: document.body.classList.contains("can-restart"), display: getComputedStyle(document.getElementById("restart")).display})'));
  await shot('60_dead_restart');

  await ev("document.getElementById('restart').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))");
  await ev('DBG.step(0.1)');
  console.log('AFTER_TAP_RESTART', await ev('JSON.stringify(DBG.state())'));
  await shot('61_after_restart');

  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

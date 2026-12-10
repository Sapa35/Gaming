/* 手机横屏截图：看新控制布局 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9461;
const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--disable-dev-shm-usage', '--window-size=900,460',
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

  await send('Runtime.enable'); await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 844, height: 390, deviceScaleFactor: 2, mobile: true });
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Page.reload');
  await sleep(1400);

  const info = await ev("JSON.stringify({ touch: document.body.classList.contains('touch'), btns: [...document.querySelectorAll('#touch [data-k]')].map(b => b.dataset.k), stick: !!document.getElementById('stick') })");
  console.log('UI', info);

  await ev('DBG.start(); DBG.step(0.3); DBG.killAll()');
  await sleep(300);
  let r = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(ROOT, 'game', 'shots_single', 'ui_mobile.png'), Buffer.from(r.result.data, 'base64'));

  // 按下摇杆与跳跃，看按下态
  await ev("(() => { const st = document.getElementById('stick'); const b = st.getBoundingClientRect(); st.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: b.left + b.width*0.8, clientY: b.top + b.height*0.5, pointerId: 2 })); document.getElementById('btn-jump').classList.add('on'); })()");
  await sleep(200);
  r = await send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(ROOT, 'game', 'shots_single', 'ui_mobile_pressed.png'), Buffer.from(r.result.data, 'base64'));

  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

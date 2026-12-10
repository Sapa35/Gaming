/* 对比两个构建里主角在屏幕上的实际像素高度 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function measure(page, port) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--disable-dev-shm-usage', '--window-size=1300,760',
    `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, page], { stdio: 'ignore' });
  let target = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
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

  await send('Runtime.enable');
  await sleep(900);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);
  const info = await ev(`(() => {
    const c = document.getElementById('game');
    const r = c.getBoundingClientRect();
    return JSON.stringify({
      backing: [c.width, c.height],
      css: [Math.round(r.width), Math.round(r.height)],
      heroBackingPx: 59,
      heroCssPx: +(59 * (r.width / c.width)).toFixed(1)
    });
  })()`);
  const shot = await send('Page.captureScreenshot', { format: 'png' });
  ws.close(); proc.kill();
  return { info: JSON.parse(info), png: Buffer.from(shot.result.data, 'base64') };
}

(async () => {
  const a = await measure('file:///' + path.join(ROOT, 'art', 'out', 'build_old.html').replace(/\\/g, '/'), 9421);
  console.log('旧版(640 画布)', JSON.stringify(a.info));
  fs.writeFileSync(path.join(ROOT, 'art', 'out', 'cmp_old.png'), a.png);

  const b = await measure('file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/'), 9422);
  console.log('新版(1280 画布)', JSON.stringify(b.info));
  fs.writeFileSync(path.join(ROOT, 'art', 'out', 'cmp_new.png'), b.png);
  process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

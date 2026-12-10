/* 验证翻滚：位移、无敌、冷却 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9471;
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

  await send('Runtime.enable');
  await sleep(900);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  await ev('DBG.start(); DBG.step(0.2); DBG.killAll(); player.iframes = 0');
  const before = await ev('JSON.stringify({x: Math.round(player.x), state: player.state})');

  // 按 K 翻滚
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyL'}))");
  await ev('DBG.step(0.06)');
  const mid = await ev('JSON.stringify({x: Math.round(player.x), state: player.state, iframes: +player.iframes.toFixed(2), hp: player.hp})');

  // 翻滚中受击应免疫
  await ev('DBG.hurt()');
  await ev('DBG.step(0.05)');
  const afterHurt = await ev('JSON.stringify({hp: player.hp, dead: player.dead})');

  // 翻滚结束
  await ev("window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyL'}))");
  for (let i = 0; i < 10; i++) await ev('DBG.step(0.05)');
  const end = await ev('JSON.stringify({x: Math.round(player.x), state: player.state, cd: +player.rollCd.toFixed(2)})');

  console.log('before ', before);
  console.log('rolling', mid);
  console.log('hurt in roll', afterHurt);
  console.log('after  ', end);
  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));

  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

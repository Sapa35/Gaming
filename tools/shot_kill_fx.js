/* 截击杀瞬间：血色爆散 + 退散符咒由大到小 + 燃烧 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9481;
const OUT = path.join(ROOT, 'game', 'shots_single');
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
    fs.writeFileSync(path.join(OUT, n + '.png'), Buffer.from(r.result.data, 'base64'));
  };

  await send('Runtime.enable');
  await sleep(900);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  await ev('DBG.start(); DBG.step(0.2); DBG.killAll(); player.iframes = 999999');
  // 放一个敌人到玩家正前方
  await ev("DBG.spawn('reaper', player.x + 34)");
  await ev('DBG.step(0.05)');

  // 挥空：记录抖动值
  await ev('shake.mag = 0; shake.t = 0');
  const shakeWhiff0 = await ev('JSON.stringify({shake: +shake.mag.toFixed(2)})');
  await ev("DBG.attackNow()");
  await ev('DBG.step(0.06)');
  const shakeWhiff = await ev('JSON.stringify({shake: +shake.mag.toFixed(2), whiffWords: words.length})');
  console.log('挥空后 shake', shakeWhiff, '(应接近 0)');

  // 等攻击冷却后打中敌人
  await ev('DBG.step(0.5)');
  await ev("enemies.forEach(e => { e.x = player.x + 30 })");
  await ev("DBG.attackNow()");
  await ev('DBG.step(0.08)');
  const shakeHit = await ev('JSON.stringify({shake: +shake.mag.toFixed(2), blood: particles.filter(p=>p.blood).length, words: words.length})');
  console.log('命中后', shakeHit, '(shake 应 > 0，blood 应 > 0)');

  for (let i = 0; i < 10; i++) {
    await shot('kill_' + i);
    await ev('DBG.step(0.035)');
  }
  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

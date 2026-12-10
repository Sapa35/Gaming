/* 验证悬浮机器人：靠近不退、一次只发一发 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9441;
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

  await ev('DBG.start()');
  await ev('DBG.step(0.1)');
  await ev('DBG.killAll()');
  await ev('player.iframes = 999999');
  // 在玩家右侧 200px 处放一架无人机
  await ev("DBG.spawn('drone', player.x + 200)");
  await ev('DBG.step(0.1)');
  const d0 = await ev("JSON.stringify((() => { const d = enemies.filter(e=>e.type==='drone'&&!e.dead)[0]; return d ? {x:Math.round(d.x), y:Math.round(d.y)} : null; })())");
  console.log('drone start', d0);

  // 玩家往无人机方向走，靠近到 60px
  for (let i = 0; i < 30; i++) {
    await ev("player.x = Math.min(player.x + 5, " + (JSON.parse(d0).x - 60) + "); DBG.step(0.05)");
  }
  const d1 = await ev("JSON.stringify((() => { const d = enemies.filter(e=>e.type==='drone'&&!e.dead)[0]; return d ? {x:Math.round(d.x), y:Math.round(d.y), dxToPlayer: Math.round(d.x - player.x)} : null; })())");
  console.log('after approach', d1);

  // 纵向：玩家跳起来靠近，无人机高度不应跟随
  const y0 = JSON.parse(d1).y;
  for (let i = 0; i < 20; i++) await ev('player.y = 200; DBG.step(0.05)');
  const y1 = await ev("JSON.stringify((() => { const d = enemies.filter(e=>e.type==='drone'&&!e.dead)[0]; return d ? Math.round(d.y) : null; })())");
  console.log('player at y=200 -> drone y:', y1, '(初始 ' + y0 + ', 允许 ±12 浮动)');

  // 数一次射击产生几发子弹
  const before = await ev('projectiles.length');
  await ev("enemies.filter(e=>e.type==='drone'&&!e.dead).forEach(e => { e.cd = 0; })");
  await ev('DBG.step(0.02)');
  const after = await ev('projectiles.length');
  console.log('projectiles before/after one shot:', before, after, '=> delta', after - before);

  // 可击中性：站在地面攻击，无人机应被击杀
  await ev('DBG.killAll()');
  await ev("DBG.spawn('drone', player.x + 40)");
  await ev('DBG.step(0.1)');
  const alive0 = await ev("enemies.filter(e=>e.type==='drone'&&!e.dead).length");
  await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyJ'}))");
  await ev("window.dispatchEvent(new KeyboardEvent('keyup',{code:'KeyJ'}))");
  for (let i = 0; i < 6; i++) await ev('DBG.step(0.05)');
  const alive1 = await ev("enemies.filter(e=>e.type==='drone'&&!e.dead).length");
  console.log('ground attack kills drone:', alive0, '->', alive1);

  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1); });

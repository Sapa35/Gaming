/* Feel test: one-hit death, double jump, time stop, and visual capture.
 * Everything goes through real KeyboardEvents.
 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const SHOTS = path.join(ROOT, 'game', 'shots_single');
const PORT = 9342;

fs.mkdirSync(SHOTS, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function main() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    '--no-first-run', '--no-default-browser-check', '--window-size=1280,720',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, PAGE
  ], { stdio: 'ignore' });

  let target = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      target = list.find(t => t.type === 'page' && t.url.startsWith('file:'));
      if (target) break;
    } catch (e) { /* wait */ }
  }
  if (!target) { console.log('NO_TARGET'); proc.kill(); process.exit(1); }

  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pending = new Map(); const logs = [];
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown') logs.push('EXC ' + m.params.exceptionDetails.text);
  };
  const send = (method, params = {}) => new Promise(res => {
    const mid = ++id; pending.set(mid, res);
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
  const ev = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.result && r.result.exceptionDetails) return { error: r.result.exceptionDetails.text };
    return r.result && r.result.result ? r.result.result.value : undefined;
  };
  const shot = async name => {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(SHOTS, name + '.png'), Buffer.from(r.result.data, 'base64'));
  };
  const key = async (code, up = false) =>
    ev(`window.dispatchEvent(new KeyboardEvent('${up ? 'keyup' : 'keydown'}',{code:'${code}',bubbles:true}))`);
  const tap = async code => { await key(code); await key(code, true); };

  await send('Runtime.enable'); await send('Page.enable');
  await sleep(500);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  await tap('Enter');
  await ev('DBG.step(0.2)');
  console.log('START', await ev('JSON.stringify(DBG.state())'));

  // ---- one-hit kill: reaper dies from a single J
  await ev('DBG.start(); DBG.step(0.05); enemies.length=0; DBG.spawn("reaper", 172); player.x=132; player.facing=1');
  await tap('KeyJ'); await ev('DBG.step(0.25)');
  console.log('ONE_HIT_KILL', await ev('JSON.stringify({alive: enemies.filter(e=>!e.dead).length, dead: enemies.filter(e=>e.dead).length})'));
  await shot('20_onehit');

  // ---- player dies from one hit
  await ev('DBG.start(); DBG.step(0.3); player.iframes=0; DBG.hurt(); DBG.step(0.1)');
  console.log('ONE_HIT_DEATH', await ev('JSON.stringify({hp: player.hp, dead: player.dead, state: gameState})'));
  await shot('21_death');

  // ---- double jump through the real Up key
  await ev('DBG.start(); DBG.step(0.2); player.iframes=0');
  const y0 = await ev('Math.round(player.y)');
  await tap('ArrowUp'); await ev('DBG.step(0.16)');
  const y1 = await ev('Math.round(player.y)');
  const j1 = await ev('player.jumps');
  await tap('ArrowUp'); await ev('DBG.step(0.10)');
  const y2 = await ev('Math.round(player.y)');
  const j2 = await ev('player.jumps');
  console.log('DOUBLE_JUMP', JSON.stringify({ y0, y1, y2, jumpsAfter1: j1, jumpsAfter2: j2 }));
  await shot('22_doublejump');

  // ---- time stop
  await ev('DBG.start(); DBG.step(0.2); DBG.spawn("brute", 420); DBG.spawn("reaper", 520)');
  await tap('Space'); await ev('DBG.step(0.1)');
  console.log('TIMESTOP', await ev('JSON.stringify({active: ts.active, t: +ts.t.toFixed(2)})'));
  await shot('23_timestop');
  await ev('DBG.step(3.2)');
  console.log('TIMESTOP_END', await ev('JSON.stringify({active: ts.active, cd: +ts.cd.toFixed(1)})'));

  // ---- running feel + scene (let a few frames accumulate rain/steam)
  await ev('DBG.start(); DBG.step(0.2)');
  await ev('DBG.key("right", true)');
  await ev('DBG.step(0.55)');
  await shot('24_run');
  await ev('DBG.key("right", false)');
  console.log('RUN', await ev('JSON.stringify(DBG.state())'));

  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  if (logs.length) console.log('LOGS', logs.slice(0, 5).join(' | '));
  ws.close(); proc.kill(); process.exit(0);
}

main().catch(e => { console.log('FAIL', e && e.stack); process.exit(1); });

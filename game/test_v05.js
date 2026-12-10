/* v0.5 tests: bullet deflect, banish word, charm burst, run/idle frames. */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const SHOTS = path.join(ROOT, 'game', 'shots_single');
const PORT = 9343;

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

  await tap('Enter'); await ev('DBG.step(0.2)');

  // ---- deflect: a bullet flying at the player, swing J into it
  await ev('DBG.start(); DBG.step(0.1); enemies.length=0; DBG.spawn("reaper", 250); player.x=160; player.facing=1');
  await ev('DBG.shootAt(210, 268, -240, 0)');
  await ev('DBG.step(0.05)');
  await tap('KeyJ');
  await ev('DBG.step(0.12)');
  console.log('DEFLECT', await ev('JSON.stringify(DBG.state())'));
  await shot('30_deflect');
  await ev('DBG.step(0.5)');
  console.log('AFTER_DEFLECT', await ev('JSON.stringify(DBG.state())'));

  // ---- kill: banish word + charms
  await ev('DBG.start(); DBG.step(0.1); enemies.length=0; DBG.spawn("reaper", 190); player.x=150; player.facing=1');
  await tap('KeyJ'); await ev('DBG.step(0.16)');
  console.log('KILL_FX', await ev('JSON.stringify({words: words.length, charms: charms.length})'));
  await shot('31_banish');
  await ev('DBG.step(0.25)');
  await shot('32_banish2');

  // ---- run look: three frames
  await ev('DBG.start(); DBG.step(0.15)');
  await ev('DBG.key("right", true)');
  await ev('DBG.step(0.22)');
  await shot('33_run_a');
  await ev('DBG.step(0.10)');
  await shot('34_run_b');
  await ev('DBG.key("right", false)');

  // ---- double jump charms
  await ev('DBG.start(); DBG.step(0.1)');
  await tap('ArrowUp'); await ev('DBG.step(0.22)');
  await tap('ArrowUp'); await ev('DBG.step(0.06)');
  console.log('DOUBLE_JUMP_FX', await ev('JSON.stringify({charms: charms.length, jumps: player.jumps})'));
  await shot('35_doublejump');

  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  if (logs.length) console.log('LOGS', logs.slice(0, 5).join(' | '));
  ws.close(); proc.kill(); process.exit(0);
}

main().catch(e => { console.log('FAIL', e && e.stack); process.exit(1); });

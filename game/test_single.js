/* Headless-Chrome smoke test for game/index.html (raw CDP, no puppeteer).
 * Uses DBG.step() for deterministic frames instead of wall-clock waits.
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
const PORT = 9340;

fs.mkdirSync(SHOTS, { recursive: true });
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function main() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, [
    '--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    '--no-first-run', '--no-default-browser-check', '--allow-file-access-from-files',
    '--autoplay-policy=no-user-gesture-required', '--window-size=1280,720',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, PAGE
  ], { stdio: 'ignore' });

  let target = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/list`);
      const list = await r.json();
      target = list.find(t => t.type === 'page' && t.url.startsWith('file:'));
      if (target) break;
    } catch (e) { /* not up */ }
  }
  if (!target) { console.log('NO_TARGET'); proc.kill(); process.exit(1); }

  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });

  let id = 0;
  const pending = new Map();
  const logs = [];
  ws.onmessage = ev => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
    if (msg.method === 'Runtime.exceptionThrown') logs.push('EXC ' + msg.params.exceptionDetails.text);
    if (msg.method === 'Runtime.consoleAPICalled') logs.push('LOG ' + msg.params.args.map(a => a.value ?? a.description).join(' '));
  };
  const send = (method, params = {}) => new Promise(res => {
    const mid = ++id; pending.set(mid, res);
    ws.send(JSON.stringify({ id: mid, method, params }));
  });
  const evaluate = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.result && r.result.exceptionDetails) return { error: r.result.exceptionDetails.text };
    return r.result && r.result.result ? r.result.result.value : undefined;
  };
  const shot = async name => {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(SHOTS, name + '.png'), Buffer.from(r.result.data, 'base64'));
  };
  const state = async () => JSON.stringify(await evaluate('DBG.state()'));

  await send('Runtime.enable');
  await send('Page.enable');
  await sleep(600);

  let ready = false;
  for (let i = 0; i < 40; i++) {
    ready = await evaluate('!!(window.DBG && DBG.ready())');
    if (ready) break;
    await sleep(150);
  }
  console.log('READY', ready, await state());
  await shot('01_title');

  // real keyboard path: Enter must start the game
  await evaluate('window.dispatchEvent(new KeyboardEvent("keydown",{code:"Enter"})); DBG.step(0.05)');
  console.log('KB_START', await state());
  await evaluate('DBG.step(1.4)');
  await shot('02_wave1');
  console.log('WAVE1', await state());

  // bring enemies close + a brute, then let them act
  await evaluate('DBG.spawn("brute", 300); DBG.spawn("sniper", 560); DBG.step(1.0)');
  await shot('03_combat');
  console.log('COMBAT', await state());

  // mid-attack frame (FX should be on screen)
  await evaluate('DBG.attackNow(); DBG.step(0.10)');
  await shot('04_attack');
  console.log('ATTACK', await state());

  await evaluate('DBG.step(0.45)');
  await shot('05_after_hit');

  // block absorbs a hit
  await evaluate('DBG.key("block", true); DBG.step(0.1); DBG.hurt(); DBG.step(0.05)');
  await shot('06_block');
  console.log('BLOCK', await state());
  await evaluate('DBG.key("block", false)');

  // clear every wave
  for (let i = 0; i < 8; i++) {
    await evaluate('DBG.killAll(); DBG.step(2.2)');
    const s = JSON.parse(await state());
    console.log('CLEAR', i, JSON.stringify(s));
    if (s.gameState === 'win') break;
  }
  await shot('07_win');

  // death + restart path
  await evaluate('DBG.start(); DBG.step(0.2); player.iframes=0; player.hp=1; DBG.hurt(); DBG.step(0.05)');
  console.log('DEAD', await state());
  await shot('08_dead');
  await evaluate('window.dispatchEvent(new KeyboardEvent("keydown",{code:"KeyR"})); DBG.step(0.1)');
  console.log('RESTART', await state());
  console.log('ERRORS', await evaluate('JSON.stringify(DBG.errors)'));
  console.log('CONSOLE', logs.slice(0, 8).join(' | '));

  ws.close(); proc.kill(); process.exit(0);
}

main().catch(e => { console.log('FAIL', e && e.stack); process.exit(1); });


/* Combat test through REAL keyboard events (the path the player actually uses).
 * Previous tests called DBG.attackNow() and missed the bug where startAttack()
 * was immediately overwritten by state='idle'.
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
const PORT = 9341;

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
  let id = 0; const pending = new Map();
  ws.onmessage = ev => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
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
  // real key events, exactly like a player pressing a key
  const key = async (code, up = false) => {
    await ev(`window.dispatchEvent(new KeyboardEvent('${up ? 'keyup' : 'keydown'}', {code:'${code}', bubbles:true}))`);
  };

  await send('Runtime.enable'); await send('Page.enable');
  await sleep(500);
  for (let i = 0; i < 40; i++) if (await ev('!!(window.DBG && DBG.ready())')) break; else await sleep(150);

  await key('Enter'); await ev('DBG.step(0.1)');
  console.log('START', await ev('JSON.stringify(DBG.state())'));

  // put one reaper right next to the player, face it, then press J for real
  await ev('DBG.start(); DBG.step(0.05); enemies.length = 0; DBG.spawn("reaper", 170)');
  await ev('player.x = 130; player.facing = 1; player.hitSet = new Set(); DBG.step(0.05)');
  const before = await ev('JSON.stringify(enemies.map(e => ({t:e.type, hp:e.hp, x:Math.round(e.x)})))');
  console.log('BEFORE', before);

  await key('KeyJ'); await key('KeyJ', true);
  await ev('DBG.step(0.18)');
  console.log('MID_ATTACK', await ev('JSON.stringify({state: player.state, t: +player.attackT.toFixed(2), particles: particles.length})'));
  await ev('DBG.step(0.30)');
  const after = await ev('JSON.stringify(enemies.map(e => ({t:e.type, hp:e.hp, dead:e.dead})))');
  console.log('AFTER_1_HIT', after);
  await shot('10_hit_1');

  // second hit should kill the 2hp reaper
  await key('KeyJ'); await key('KeyJ', true);
  await ev('DBG.step(0.45)');
  console.log('AFTER_2_HITS', await ev('JSON.stringify({enemies: enemies.length, dead: enemies.filter(e=>e.dead).length, kills: 2})'));
  await shot('11_after_kill');

  // jump through real key
  await ev('DBG.start(); DBG.step(0.1)');
  await key('Space'); await key('Space', true);
  await ev('DBG.step(0.12)');
  console.log('JUMP', await ev('JSON.stringify({y: Math.round(player.y), vy: Math.round(player.vy), onGround: player.onGround})'));

  // walk into the brute and hit it 5 times
  await ev('DBG.start(); DBG.step(0.05); enemies.length = 0; DBG.spawn("brute", 175); player.x=130; player.facing=1');
  for (let i = 0; i < 6; i++) { await key('KeyJ'); await key('KeyJ', true); await ev('DBG.step(0.42)'); }
  console.log('BRUTE', await ev('JSON.stringify({enemies: enemies.length, hp: enemies.map(e=>e.hp)})'));
  await shot('12_brute');

  console.log('ERRORS', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
}

main().catch(e => { console.log('FAIL', e && e.stack); process.exit(1); });

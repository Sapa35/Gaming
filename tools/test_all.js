/* 双端兼容性验收：电脑（键鼠） + 手机（横屏触屏）
 * 任何一项失败都以非 0 退出，方便以后每次改动后跑一遍。
 *
 *   node tools/test_all.js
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
fs.mkdirSync(SHOTS, { recursive: true });
const PORT = 9381;
const sleep = ms => new Promise(r => setTimeout(r, ms));

const results = [];
function check(name, ok, detail) {
  results.push({ name, ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`);
}

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--disable-dev-shm-usage', '--window-size=1280,760',
    `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, PAGE], { stdio: 'ignore' });

  let target = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      target = list.find(t => t.type === 'page' && t.url.startsWith('file:'));
      if (target) break;
    } catch (e) { /* not up */ }
  }
  if (!target) { console.log('NO_TARGET'); proc.kill(); process.exit(1); }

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
  const waitReady = async () => {
    for (let i = 0; i < 60; i++) { if (await ev('!!(window.DBG && DBG.ready())')) return true; await sleep(150); }
    return false;
  };
  const key = async (code, up = false) =>
    ev(`window.dispatchEvent(new KeyboardEvent('${up ? 'keyup' : 'keydown'}',{code:'${code}',bubbles:true}))`);

  await send('Runtime.enable'); await send('Page.enable');

  /* ---------------- 阶段 1：电脑（1280x720，无触摸） ---------------- */
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
  await send('Emulation.setTouchEmulationEnabled', { enabled: false });
  await send('Page.reload');
  await sleep(900);
  check('电脑：资源加载完成', await waitReady());

  const touchInfo = await ev("JSON.stringify({ d: getComputedStyle(document.getElementById('touch')).display, cls: document.body.className })");
  check('电脑：不显示触屏按钮', JSON.parse(touchInfo).d === 'none', touchInfo);
  check('电脑：画布已适配', await ev('document.getElementById("game").clientWidth > 0'));

  await key('Enter'); await ev('DBG.step(0.1)');
  check('电脑：Enter 开始游戏', (await ev('DBG.state().gameState')) === 'play');

  await key('KeyJ'); await key('KeyJ', true); await ev('DBG.step(0.12)');
  check('电脑：J 攻击生效', (await ev('DBG.state().pstate')) === 'attack');

  await key('ArrowRight', true); await ev('DBG.step(0.4)'); await key('ArrowRight', false);
  check('电脑：方向键移动', (await ev('DBG.state().x')) > 120);

  await key('ArrowUp'); await key('ArrowUp', true); await ev('DBG.step(0.1)');
  check('电脑：↑ 跳跃', (await ev('DBG.state().onGround')) === false);
  await shot('70_desktop');

  /* ---------------- 阶段 2：手机（844x390 横屏，触摸） ---------------- */
  await send('Emulation.setDeviceMetricsOverride', {
    width: 844, height: 390, deviceScaleFactor: 2, mobile: true,
    screenOrientation: { type: 'landscapePrimary', angle: 90 }
  });
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Page.reload');
  await sleep(900);
  check('手机：资源加载完成', await waitReady());

  check('手机：进入触屏模式', await ev("document.body.classList.contains('touch')"));
  check('手机：4 个操作键 + 大招键 + 摇杆', (await ev("document.querySelectorAll('#touch [data-k]').length")) === 5 && (await ev("!!document.getElementById('stick')")) && (await ev("!!document.getElementById('btn-ult')")));
  check('手机：按键不遮挡画面', (await ev(`
    (() => {
      const c = document.getElementById('game').getBoundingClientRect();
      const b = [...document.querySelectorAll('#touch [data-k]')].every(x => {
        const r = x.getBoundingClientRect();
        return r.bottom <= window.innerHeight + 1 && r.right <= window.innerWidth + 1 && r.top >= 0 && r.left >= 0;
      });
      return b && c.width > 0;
    })()`)));

  await ev("document.querySelector('[data-k=attack]').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))");
  await ev('DBG.step(0.12)');
  check('手机：点「斩」攻击', (await ev('DBG.state().pstate')) === 'attack');
  await ev("document.querySelector('[data-k=attack]').dispatchEvent(new PointerEvent('pointerup',{bubbles:true}))");
  await ev('DBG.step(0.4)');

  const x0 = await ev('DBG.state().x');
  const downJs = "(() => { const st = document.getElementById('stick'); const r = st.getBoundingClientRect(); const cx = r.left + r.width/2, cy = r.top + r.height/2; st.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: cx + r.width*0.32, clientY: cy, pointerId: 1 })); })()";
  const upJs = "(() => { const st = document.getElementById('stick'); const r = st.getBoundingClientRect(); st.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, clientX: r.left + r.width/2, clientY: r.top + r.height/2, pointerId: 1 })); })()";
  await ev(downJs);
  await ev('DBG.step(0.5)');
  await ev(upJs);
  check('手机：摇杆右推可移动', (await ev('DBG.state().x')) > x0);

  await ev('player.iframes=0; DBG.hurt(); DBG.step(0.1)');
  check('手机：重来按钮已移除', (await ev("!document.getElementById('restart')")));
  await shot('71_mobile_dead');

  await ev("document.getElementById('game').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))");
  await ev('DBG.step(0.1)');
  const st = await ev('DBG.state()');
  check('手机：点画面重开', st.hp === 1 && st.gameState === 'play' && st.x === 96);

  check('全程无 JS 报错', (await ev('JSON.stringify(DBG.errors)')) === '[]');
  await shot('72_mobile');

  /* ---------------- 汇总 ---------------- */
  const failed = results.filter(r => !r.ok);
  console.log('\n===== 结果 =====');
  console.log(`${results.length - failed.length}/${results.length} 通过`);
  if (failed.length) { failed.forEach(f => console.log('  FAILED:', f.name)); }

  ws.close(); proc.kill();
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('FATAL', e.message); process.exit(1); });

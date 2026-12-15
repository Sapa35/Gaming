/* 验证时停开关：用真实按键事件（空格）测试 开启 -> 再按一次提前结束 -> 冷却 -> 自然耗尽 */
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PORT = 9932;
const sleep = ms => new Promise(r => setTimeout(r, ms));

async function main() {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-ts-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    '--window-size=900,500', '--remote-debugging-port=' + PORT, '--user-data-dir=' + prof,
    'file:///' + ROOT + '/taoist_game.html'], { stdio: 'ignore' });
  let t = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const l = await (await fetch('http://127.0.0.1:' + PORT + '/json/list')).json();
      t = l.find(x => x.type === 'page' && x.url.indexOf('file:') === 0);
      if (t) break;
    } catch (e) {}
  }
  const ws = new WebSocket(t.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0; const pend = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
  const send = (m, p = {}) => new Promise(res => { const i = ++id; pend.set(i, res); ws.send(JSON.stringify({ id: i, method: m, params: p })); });
  const ev = async x => (await send('Runtime.evaluate', { expression: x, returnByValue: true })).result.result.value;

  // 模拟按下空格：keydown -> 走一帧 -> keyup
  const tap = async () => {
    await ev("window.dispatchEvent(new KeyboardEvent('keydown',{code:'Space',key:' '})); DBG.step(1/60)");
    await ev("window.dispatchEvent(new KeyboardEvent('keyup',{code:'Space',key:' '})); DBG.step(1/60)");
  };

  await send('Runtime.enable'); await sleep(1200);
  for (let i = 0; i < 40; i++) { if (await ev('!!(window.DBG && DBG.ready())')) break; await sleep(200); }
  await ev('DBG.start(); player.iframes=999999; DBG.step(0.2); ts.cd = 0');

  await tap();
  console.log('第一次空格: active =', await ev('ts.active'), ' 剩余 =', await ev('+ts.t.toFixed(2)'));
  await ev('DBG.step(0.3)');  // 让 ring 超过防误触阈值
  await tap();
  console.log('第二次空格: active =', await ev('ts.active'), ' cd =', await ev('+ts.cd.toFixed(2)'));
  await tap();
  console.log('冷却中再按: active =', await ev('ts.active'), ' cd =', await ev('+ts.cd.toFixed(2)'));
  await ev('ts.cd = 0; DBG.step(0.05)');
  await tap();
  console.log('冷却结束后开启: active =', await ev('ts.active'), ' t =', await ev('+ts.t.toFixed(2)'));
  await ev('DBG.step(3.2)');
  console.log('3.2 秒后自然结束: active =', await ev('ts.active'), ' cd =', await ev('+ts.cd.toFixed(2)'));
  // 法天象地期间时停应 7 秒
  await ev('ts.active=false; ts.t=0; killCount=10; ultReady=true; tryUlt(); DBG.step(0.05); ts.cd=0');
  await tap();
  console.log('法天象地时停: active =', await ev('ts.active'), ' 时长 =', await ev('+ts.t.toFixed(2)'), ' (应为 7)')
  console.log('errors', await ev('JSON.stringify(DBG.errors)'));
  ws.close(); proc.kill(); process.exit(0);
}
main().catch(e => { console.log('FAIL', e.message); process.exit(1); });

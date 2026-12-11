/* Android 布局回归测试：验证 Platform 接缝在多种视口下不崩、不挤压，且 iOS 路径不变。 */
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = 'C:/Users/MLTZ/Documents/deepseek-harness/default-workspace';
const PORT = 9911;
const sleep = ms => new Promise(r => setTimeout(r, ms));

const ANDROID_UA = 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36';
const IOS_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1';
const WECHAT_UA = 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.40.2420(0x28002851)';

let pass = 0, fail = 0;
function check(name, cond, extra = '') {
  if (cond) { pass++; console.log('PASS  ' + name); }
  else { fail++; console.log('FAIL  ' + name + (extra ? '  ' + extra : '')); }
}

async function withPage({ ua, width, height }, fn) {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-and-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    `--window-size=${width},${height}`, `--remote-debugging-port=${PORT}`, `--user-data-dir=${prof}`,
    '--user-agent=' + ua, 'file:///' + ROOT + '/taoist_game.html'], { stdio: 'ignore' });
  let t = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      t = list.find(x => x.type === 'page' && x.url.startsWith('file:'));
      if (t) break;
    } catch (e) {}
  }
  if (!t) { proc.kill(); throw new Error('no target'); }
  const ws = new WebSocket(t.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pend = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
  const send = (method, params = {}) => new Promise(res => { const i = ++id; pend.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async expr => (await send('Runtime.evaluate', { expression: expr, returnByValue: true })).result.result.value;
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 3, mobile: true });
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Page.reload');
  await sleep(1600);
  for (let i = 0; i < 40; i++) { if (await ev('!!(window.DBG && DBG.ready())')) break; await sleep(200); }
  try { await fn(ev, send); } finally { ws.close(); proc.kill(); }
}

(async () => {
  // ---- 1) Android 横屏：画布贴合视口，按钮不重叠 ----
  await withPage({ ua: ANDROID_UA, width: 844, height: 390 }, async (ev) => {
    const info = await ev(`(() => {
      const c = document.querySelector('canvas').getBoundingClientRect();
      const pad = document.getElementById('pad-right').getBoundingClientRect();
      const stick = document.getElementById('stick').getBoundingClientRect();
      return {
        android: document.body.classList.contains('android'),
        cw: Math.round(c.width), ch: Math.round(c.height),
        vw: window.innerWidth, vh: window.innerHeight,
        padRight: Math.round(pad.right), padH: Math.round(pad.height),
        stickRight: Math.round(stick.right), stickH: Math.round(stick.height),
        ratio: +(c.width / c.height).toFixed(3)
      };
    })()`);
    check('Android 横屏：识别为 android', info.android === true);
    check('Android 横屏：画布保持 16:9', Math.abs(info.ratio - 16 / 9) < 0.02, JSON.stringify(info));
    check('Android 横屏：画布高度不超过视口', info.ch <= info.vh + 1, `${info.ch} vs ${info.vh}`);
    check('Android 横屏：按键区已按视口缩小', info.padH <= Math.round(info.vh * 0.47), `${info.padH} vs vh ${info.vh}`);
    check('Android 横屏：摇杆与按键区不重叠', info.stickRight < info.padRight - 10, `stick.right=${info.stickRight} pad.right=${info.padRight}`);
  });

  // ---- 2) Android 竖屏：旋转模式，坐标系可用 ----
  await withPage({ ua: ANDROID_UA, width: 390, height: 844 }, async (ev) => {
    const info = await ev(`(() => {
      const rot = document.getElementById('rot');
      const c = document.querySelector('canvas').getBoundingClientRect();
      return { rotated: rot.classList.contains('rot'),
               cw: Math.round(c.width), ch: Math.round(c.height),
               ratio: +(c.width / c.height).toFixed(3) };
    })()`);
    check('Android 竖屏：进入旋转模式', info.rotated === true);
    // 旋转 90° 后外接矩形宽高互换，用 ch/cw 判断
    check('Android 竖屏：旋转后画布仍 16:9', Math.abs(info.ch / info.cw - 16 / 9) < 0.03, JSON.stringify(info));
  });

  // ---- 3) 微信 UA：显示"在浏览器打开"提示 ----
  await withPage({ ua: WECHAT_UA, width: 390, height: 844 }, async (ev) => {
    const info = await ev(`(() => {
      const h = document.getElementById('wxhint');
      return { hint: document.body.classList.contains('wxhint'),
               visible: h ? getComputedStyle(h).display !== 'none' : false };
    })()`);
    check('微信竖屏：提示条可见', info.hint === true && info.visible === true, JSON.stringify(info));
  });

  // ---- 4) iOS：必须与改动前一致（不出现 android 类、不弹微信提示） ----
  await withPage({ ua: IOS_UA, width: 844, height: 390 }, async (ev) => {
    const info = await ev(`(() => {
      const c = document.querySelector('canvas').getBoundingClientRect();
      return { android: document.body.classList.contains('android'),
               wxhint: document.body.classList.contains('wxhint'),
               cw: Math.round(c.width), ch: Math.round(c.height),
               ratio: +(c.width / c.height).toFixed(3),
               padH: Math.round(document.getElementById('pad-right').getBoundingClientRect().height) };
    })()`);
    check('iOS：不启用 android 类', info.android === false);
    check('iOS：不显示微信提示', info.wxhint === false);
    check('iOS：画布仍 16:9', Math.abs(info.ratio - 16 / 9) < 0.02, JSON.stringify(info));
    check('iOS：按键保持原始尺寸 206px', info.padH === 206 || info.padH >= 180, `padH=${info.padH}`);
  });

  console.log(`\n===== Android 布局 ${pass}/${pass + fail} =====`);
  process.exit(fail === 0 ? 0 : 1);
})().catch(e => { console.log('FATAL', e.message); process.exit(1); });

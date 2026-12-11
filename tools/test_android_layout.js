/* Android 布局回归测试：验证平台接缝在多种视口下不崩、不重叠，且 iOS 路径不变。 */
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const PORT = 9911;
const sleep = ms => new Promise(r => setTimeout(r, ms));

const ANDROID_UA = 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36';
const IOS_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1';
const WECHAT_UA = 'Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 MicroMessenger/8.0.40.2420(0x28002851)';

const BTN_PROBE = "[['btn-jump','btn-attack','btn-roll','btn-stop'].map(function(id){var r=document.getElementById(id).getBoundingClientRect();return [id,Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height)];}), Math.round(document.getElementById('pad-right').getBoundingClientRect().width)]";

let pass = 0, fail = 0;
function check(name, cond, extra) {
  if (cond) { pass++; console.log('PASS  ' + name); }
  else { fail++; console.log('FAIL  ' + name + (extra ? '  ' + extra : '')); }
}

async function withPage(opts, fn) {
  const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-and-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    '--window-size=' + opts.width + ',' + opts.height, '--remote-debugging-port=' + PORT,
    '--user-data-dir=' + prof, '--user-agent=' + opts.ua,
    PAGE], { stdio: 'ignore' });
  let t = null;
  for (let i = 0; i < 80; i++) {
    await sleep(250);
    try {
      const list = await (await fetch('http://127.0.0.1:' + PORT + '/json/list')).json();
      t = list.find(x => x.type === 'page' && x.url.indexOf('file:') === 0);
      if (t) break;
    } catch (e) {}
  }
  if (!t) { proc.kill(); throw new Error('no debug target'); }
  const ws = new WebSocket(t.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pend = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); } };
  const send = (method, params) => new Promise(res => { const i = ++id; pend.set(i, res); ws.send(JSON.stringify({ id: i, method: method, params: params || {} })); });
  const ev = async expr => {
    const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true });
    return r.result && r.result.result ? r.result.result.value : undefined;
  };
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: opts.width, height: opts.height, deviceScaleFactor: 3, mobile: true });
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await send('Page.reload');
  await sleep(1700);
  for (let i = 0; i < 40; i++) { if (await ev('!!(window.DBG && DBG.ready())')) break; await sleep(200); }
  try { await fn(ev); } finally { ws.close(); proc.kill(); }
}

(async () => {
  // ---- 1) Android 横屏 ----
  await withPage({ ua: ANDROID_UA, width: 844, height: 390 }, async (ev) => {
    const info = await ev("(function(){var c=document.querySelector('canvas').getBoundingClientRect();var p=document.getElementById('pad-right').getBoundingClientRect();var s=document.getElementById('stick').getBoundingClientRect();return {android:document.body.classList.contains('android'),cw:Math.round(c.width),ch:Math.round(c.height),vw:window.innerWidth,vh:window.innerHeight,padRight:Math.round(p.right),padW:Math.round(p.width),stickRight:Math.round(s.right),ratio:+(c.width/c.height).toFixed(3)};})()");
    check('Android 横屏：识别为 android', info.android === true);
    check('Android 横屏：画布保持 16:9', Math.abs(info.ratio - 16 / 9) < 0.02, JSON.stringify(info));
    check('Android 横屏：画布不超出视口', info.ch <= info.vh + 2 && info.cw <= info.vw + 2, 'ch=' + info.ch + ' vh=' + info.vh);
    check('Android 横屏：画布占满视口高度', info.ch >= info.vh - 4, 'ch=' + info.ch + ' vh=' + info.vh);
    check('Android 横屏：按键区不超出视口', info.padW <= Math.round(info.vh * 0.62) + 2, 'padW=' + info.padW + ' vh=' + info.vh);
    check('Android 横屏：摇杆与按键区不重叠', info.stickRight < info.padRight - 10, 'stick=' + info.stickRight + ' pad=' + info.padRight);

    const probe = await ev(BTN_PROBE);
    const btns = (probe[0] || []).map(a => ({ id: a[0], l: a[1], t: a[2], w: a[3], h: a[4] }));
    const outside = btns.filter(b => b.l < -2 || b.t < -2 || b.l + b.w > info.vw + 2 || b.t + b.h > info.vh + 2);
    check('Android 横屏：按键都在视口内', outside.length === 0, JSON.stringify(outside));
    const jump = btns.find(b => b.id === 'btn-jump') || { w: 84 };
    check('Android 横屏：跳跃键尺寸合理', jump.w >= 48 && jump.w <= 130, 'w=' + jump.w);
    // 任意两键不重叠
    let overlap = null;
    for (let i = 0; i < btns.length && !overlap; i++) {
      for (let j = i + 1; j < btns.length; j++) {
        const a = btns[i], b = btns[j];
        const ix = Math.min(a.l + a.w, b.l + b.w) - Math.max(a.l, b.l);
        const iy = Math.min(a.t + a.h, b.t + b.h) - Math.max(a.t, b.t);
        if (ix > 2 && iy > 2) { overlap = a.id + '/' + b.id; break; }
      }
    }
    check('Android 横屏：按键之间不重叠', overlap === null, String(overlap));
  });

  // ---- 2) Android 竖屏（旋转模式） ----
  await withPage({ ua: ANDROID_UA, width: 390, height: 844 }, async (ev) => {
    const info = await ev("(function(){var rot=document.getElementById('rot');var c=document.querySelector('canvas').getBoundingClientRect();return {rotated:rot.classList.contains('rot'),cw:Math.round(c.width),ch:Math.round(c.height)};})()");
    check('Android 竖屏：进入旋转模式', info.rotated === true);
    check('Android 竖屏：旋转后画布仍 16:9', Math.abs(info.ch / info.cw - 16 / 9) < 0.03, JSON.stringify(info));
  });

  // ---- 3) 微信 UA 竖屏 ----
  await withPage({ ua: WECHAT_UA, width: 390, height: 844 }, async (ev) => {
    const info = await ev("(function(){var h=document.getElementById('wxhint');return {hint:document.body.classList.contains('wxhint'),visible:h?getComputedStyle(h).display!=='none':false,fs:(function(){var b=document.getElementById('btn-fs');return b?getComputedStyle(b).display!=='none':false;})()};})()");
    check('微信竖屏：提示条可见', info.hint === true && info.visible === true, JSON.stringify(info));
    check('微信竖屏：全屏按钮可见', info.fs === true, JSON.stringify(info));
  });

  // ---- 4) iOS：行为必须与改动前一致 ----
  await withPage({ ua: IOS_UA, width: 844, height: 390 }, async (ev) => {
    const info = await ev("(function(){var c=document.querySelector('canvas').getBoundingClientRect();var p=document.getElementById('pad-right');return {android:document.body.classList.contains('android'),wxhint:document.body.classList.contains('wxhint'),cw:Math.round(c.width),ch:Math.round(c.height),ratio:+(c.width/c.height).toFixed(3),padTransform:p.style.transform||'',fsHidden:(function(){var b=document.getElementById('btn-fs');return !b||getComputedStyle(b).display==='none';})(),fsDisplay:(function(){var b=document.getElementById('btn-fs');return b?getComputedStyle(b).display:'none';})()};})()");
    check('iOS：不启用 android 类', info.android === false);
    check('iOS：不显示微信提示', info.wxhint === false);
    check('iOS：画布仍 16:9', Math.abs(info.ratio - 16 / 9) < 0.02, JSON.stringify(info));
    check('iOS：按键不做缩放变换', info.padTransform === '', 'transform=' + info.padTransform);
    check('iOS：隐藏全屏按钮', info.fsHidden === true, 'display=' + info.fsDisplay);
  });

  console.log('\n===== Android 布局 ' + pass + '/' + (pass + fail) + ' =====');
  process.exit(fail === 0 ? 0 : 1);
})().catch(e => { console.log('FATAL', e.message); process.exit(1); });

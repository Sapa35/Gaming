/* 跳跃专项探针：六帧相位 / 落地缓冲 / 二段跳 / 连续跳跃稳定性
 *
 *   node tools/probe_jump.js
 *
 * 依赖 DBG（window.DBG）：start / jumpNow / heroFrame / step / state / errors。
 * 截图写入 game/shots/（已 gitignore）。任何断言失败退出码非 0。
 */
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file:///' + path.join(ROOT, 'taoist_game.html').replace(/\\/g, '/');
const SHOTS = path.join(ROOT, 'game', 'shots');
fs.mkdirSync(SHOTS, { recursive: true });
const PORT = 9401;
const sleep = ms => new Promise(r => setTimeout(r, ms));

const results = [];
function check(name, ok, detail) {
  results.push({ name, ok });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail !== undefined ? '  — ' + detail : ''}`);
}

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'dsh-chrome-'));
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox',
    '--disable-dev-shm-usage', '--window-size=1280,720',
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
  const shot = async name => {
    const r = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(SHOTS, name + '.png'), Buffer.from(r.result.data, 'base64'));
  };

  await send('Runtime.enable'); await send('Page.enable');
  for (let i = 0; i < 60; i++) { if (await ev('!!(window.DBG && DBG.ready())')) break; await sleep(150); }
  check('资源就绪（含 hero_jump_4/5）', await ev('DBG.ready() && loaded === toLoad'),
    await ev('loaded + "/" + toLoad'));
  check('jump 动画注册为 6 帧', await ev('HERO_ANIMS.jump') === 6);

  await ev('DBG.start(); DBG.killAll(); player.iframes = 999999; enemies.length = 0;');
  await ev('DBG.step(0.2)');

  /* ---------- 1. 单次跳跃：采样六帧相位 ---------- */
  const seq = await ev(`(() => {
    const out = [];
    DBG.jumpNow();
    const v0 = player.vy;
    let mg = 0;
    for (let i = 0; i < 75; i++) {
      DBG.step(1 / 60);
      mg = Math.max(mg, ghosts.length);
      out.push({ f: DBG.heroFrame(), vy: Math.round(player.vy), y: Math.round(player.y),
                 g: player.onGround, lt: +player.landT.toFixed(3) });
    }
    return JSON.stringify({ v0, out, maxGhosts: mg });
  })()`);
  const { v0, out, maxGhosts } = JSON.parse(seq);
  const frames = [...new Set(out.map(o => o.f))];
  check('起跳初速不变（vy=-440）', v0 === -440, v0);
  check('空中相位 0/1/2/3 全部出现', ['hero_jump_0', 'hero_jump_1', 'hero_jump_2', 'hero_jump_3']
    .every(f => frames.includes(f)), frames.join(','));
  check('落地缓冲帧 4/5 出现', frames.includes('hero_jump_4') && frames.includes('hero_jump_5'), frames.join(','));
  check('落地后回到 idle', out[out.length - 1].f.startsWith('hero_idle_'), out[out.length - 1].f);
  check('重落地 landT=0.20 且递减到 0', out.some(o => o.lt === 0.2) && out[out.length - 1].lt === 0,
    'max landT=' + Math.max(...out.map(o => o.lt)));
  check('跳跃高度与旧物理一致（实测基线 60.9px）', (() => {
    const y0 = 300, yMin = Math.min(...out.map(o => o.y));
    return (y0 - yMin) >= 55 && (y0 - yMin) <= 75;
  })(), 300 - Math.min(...out.map(o => o.y)));
  check('空中残影并发受控（≤16 且确实出现）', maxGhosts > 0 && maxGhosts <= 16, 'max ghosts=' + maxGhosts);

  /* ---------- 2. 截图：起跳 / 顶点 / 落地 ---------- */
  // 同一次 evaluate 内完成「重置→跳跃→推进到目标相位→冻结」，避免 rAF 抢跑导致相位漂移
  const grab = async (name, steps) => {
    await ev(`(() => {
      hitstop = 0;
      DBG.start(); enemies.length = 0; player.iframes = 999999; DBG.step(0.2);
      DBG.jumpNow(); DBG.step(${steps});
      hitstop = 9;
    })()`);
    await sleep(150);
    await shot(name);
    await ev('hitstop = 0;');
  };
  await grab('jump_probe_00_takeoff', 0.03);
  await grab('jump_probe_02_apex', 0.29);
  await grab('jump_probe_04_land', 0.60);

  /* ---------- 3. 二段跳：八卦阵 + 团身帧 ---------- */
  const dbl = JSON.parse(await ev(`(() => {
    DBG.start(); enemies.length = 0; player.iframes = 999999; DBG.step(0.1);
    DBG.jumpNow(); DBG.step(0.10);          // 上升途中
    DBG.jumpNow();
    const st = { bagua: bagua.length, tuck: +player.tuckT.toFixed(2), f: DBG.heroFrame(),
                 vy: Math.round(player.vy), jumps: player.jumps };
    DBG.step(0.12);
    st.after = DBG.heroFrame();
    return JSON.stringify(st);
  })()`));
  check('二段跳：初速 vy=-405 且次数耗尽', dbl.vy === -405 && dbl.jumps === 0, JSON.stringify(dbl));
  check('二段跳：八卦阵触发生效', dbl.bagua > 0, 'bagua=' + dbl.bagua);
  check('二段跳：团身帧 02 起手', dbl.f === 'hero_jump_2', dbl.f + ' -> ' + dbl.after);
  await ev(`(() => {
    hitstop = 0;
    DBG.start(); enemies.length = 0; player.iframes = 999999; DBG.step(0.2);
    DBG.jumpNow(); DBG.step(0.10); DBG.jumpNow(); DBG.step(0.05);
    hitstop = 9;
  })()`);
  await sleep(150); await shot('jump_probe_dbl'); await ev('hitstop = 0;');

  /* ---------- 4. 连续跳跃 20 次 ---------- */
  const stress = JSON.parse(await ev(`(() => {
    DBG.start(); enemies.length = 0; player.iframes = 999999;
    let bad = 0, framesSeen = new Set();
    for (let k = 0; k < 20; k++) {
      DBG.jumpNow();
      let n = 0;
      while (!player.onGround && n < 90) {
        DBG.step(1 / 60); n++;
        const f = DBG.heroFrame();
        framesSeen.add(f);
        if (!/^hero_(jump_[0-5]|idle_[0-3]|run_[0-5])$/.test(f)) bad++;
      }
      DBG.step(0.25);   // 等落地缓冲结束
    }
    DBG.step(0.2);
    return JSON.stringify({ bad, errors: DBG.errors.slice(), end: DBG.heroFrame(),
                            onGround: player.onGround, y: Math.round(player.y) });
  })()`));
  check('连续跳跃 20 次：帧名合法、落地稳定', stress.bad === 0 && stress.onGround && stress.y === 300,
    JSON.stringify(stress));
  check('连续跳跃 20 次：DBG.errors 为空', stress.errors.length === 0, JSON.stringify(stress.errors));

  /* ---------- 5. 手感回归：移动/攻击/时停不报错 ---------- */
  const regress = JSON.parse(await ev(`(() => {
    DBG.start(); enemies.length = 0; player.iframes = 999999;
    DBG.jumpNow(); DBG.step(0.10);            // 空中攻击
    DBG.attackNow(); DBG.step(0.3);
    DBG.stopNow(); DBG.step(0.3);             // 时停中行动
    DBG.key('right', true); DBG.step(0.4); DBG.key('right', false); DBG.step(0.5);
    return JSON.stringify({ errors: DBG.errors.slice(), x: Math.round(player.x),
                            onGround: player.onGround, ts: ts.active });
  })()`));
  check('空中攻击/时停/移动无异常', regress.errors.length === 0 && regress.x > 96, JSON.stringify(regress));

  const failed = results.filter(r => !r.ok);
  console.log('\n===== 结果 =====');
  console.log(`${results.length - failed.length}/${results.length} 通过`);
  console.log('截图: game/shots/jump_probe_00_takeoff.png / jump_probe_02_apex.png / jump_probe_04_land.png / jump_probe_dbl.png');

  ws.close(); proc.kill();
  process.exit(failed.length ? 1 : 0);
})().catch(e => { console.log('FATAL', e.message); process.exit(1); });

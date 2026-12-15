/* 赛博道士 · 清场 v0.5
 */
'use strict';

const W = 640, H = 360, GROUND = 300;
const WORLD_W = 3840;                 // 关卡总宽（6 屏）
let camX = 0;
let gateX = 0;
let deathT = 0;                     // 死亡后计时（用于碎裂动画）
const ULT_NEED = 10;                 // 击杀数达标才能放大招
let killCount = 0, ultReady = false;
const ult = { active: false, hp: 0, maxHp: 8, t: 0, swordT: 0, cd: 0 };                        // >0 时玩家不能越过（战斗中）
const pendingSpawns = [];             // 待入场敌人（画面外）                         // 摄像机左边界
const LEVEL_BG = ['bg_a', 'bg_b', 'bg_c'];   // 640 宽背景板，循环平铺
const GRAV = 1500, MAXFALL = 700;

const canvas = document.getElementById('game');
const fsBtn = document.getElementById('btn-fs');
if (fsBtn) fsBtn.addEventListener('click', (e) => { e.preventDefault(); toggleFullscreen(); });
canvas.addEventListener('pointerdown', () => {   // 手机：点击画面重来
  if (dialogT > 0.35) { dialogT = -1; return; }
  if (player.dead || gameState === 'win') startGame();
});
const ctx = canvas.getContext('2d');
ctx.imageSmoothingEnabled = false;
canvas.width = W; canvas.height = H;

const stage = document.getElementById('stage');
const rot = document.getElementById('rot');
const rotatedMQ = window.matchMedia('(orientation: portrait) and (pointer: coarse)');

/* ---------------- 平台适配层 ----------------
   约定：主流程只有一份，平台差异只在这两个接缝里
     Platform.measure()   —— 怎么量可用像素
     Platform.compactUI() —— 按键要不要缩小
   iOS / 桌面走的是未改动的原路径。 */
const UA = navigator.userAgent;
const IS_ANDROID = /Android/i.test(UA);
const IS_IOS = /iPhone|iPad|iPod/i.test(UA) ||
  (/Macintosh/.test(UA) && (navigator.maxTouchPoints || 0) > 1);
const IS_WECHAT = /MicroMessenger/i.test(UA);

const Platform = {
  isAndroid: IS_ANDROID,
  isIOS: IS_IOS,
  isWeChat: IS_WECHAT,

  // 接缝 1：可用像素。Android 用 visualViewport（地址栏收缩会改它），
  // iOS 保持原有 Math.min 逻辑（那是为 iOS 视口滞后专门调的）。
  measure() {
    if (rotatedMQ.matches) {
      return {
        vw: rot.clientWidth || stage.clientHeight || window.innerHeight,
        vh: rot.clientHeight || stage.clientWidth || window.innerWidth
      };
    }
    if (IS_ANDROID) {
      // 布局视口最稳；visualViewport 在部分安卓 WebView 里会滞后或偏小
      const de = document.documentElement;
      let w = de.clientWidth || window.innerWidth || 0;
      let h = de.clientHeight || window.innerHeight || 0;
      const vv = window.visualViewport;
      if (vv && vv.scale && Math.abs(vv.scale - 1) < 0.01 && vv.width > w * 0.9) {
        w = Math.max(w, vv.width);
        h = Math.max(h, vv.height);
      }
      return { vw: Math.floor(w), vh: Math.floor(h) };
    }
    return {
      vw: Math.min(stage.clientWidth || 1e9, document.documentElement.clientWidth || 1e9) || window.innerWidth,
      vh: Math.min(stage.clientHeight || 1e9, document.documentElement.clientHeight || 1e9) || window.innerHeight
    };
  },

  // 接缝 2：小屏横屏时按键按视口比例缩小，避免挤压
  compactUI() { return IS_ANDROID; }
};
function layoutStage() {
  if (!rotatedMQ.matches) {
    rot.classList.remove('rot');
    rot.style.width = rot.style.height = rot.style.transform = '';
    return;
  }
  // 竖屏旋转模式：不用 dvh/dvw（iOS 上会报偏差值），直接量视口矩形定尺寸
  const sr = stage.getBoundingClientRect();
  rot.classList.add('rot');
  rot.style.width = sr.height + 'px';
  rot.style.height = sr.width + 'px';
  rot.style.transform = 'rotate(90deg) translateY(-100%)';
  // 反馈校正：旋转后实测绘制矩形，与视口矩形有偏差就平移补正（兜底 iOS 视口怪癖）
  const rr = rot.getBoundingClientRect();
  const dx = Math.round((sr.left - rr.left) * 10) / 10;
  const dy = Math.round((sr.top - rr.top) * 10) / 10;
  if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) {
    rot.style.transform = `translate(${dx}px, ${dy}px) rotate(90deg) translateY(-100%)`;
  }
}
function fitCanvas() {
  // 平台差异全部收敛在 Platform.measure()（iOS/桌面行为不变）
  const { vw, vh } = Platform.measure();
  let s = Math.min(vw / W, vh / H);
  s = s >= 2 ? Math.floor(s) : Math.max(0.5, s);
  canvas.style.width = (W * s) + 'px';
  canvas.style.height = (H * s) + 'px';
  applyControlScale(s);
}

// 按键跟着画面缩放：画面放大 -> 按键同比放大，保证手感一致
function applyControlScale(s) {
  if (!Platform.compactUI()) return;
  const k = Math.max(0.85, Math.min(1.5, s * 1.02));
  const padEl = document.getElementById('pad-right');
  const stickEl = document.getElementById('stick');
  if (padEl) {
    padEl.style.transform = 'scale(' + k.toFixed(3) + ')';
    padEl.style.transformOrigin = 'bottom right';
  }
  if (stickEl) {
    stickEl.style.transform = 'scale(' + k.toFixed(3) + ')';
    stickEl.style.transformOrigin = 'bottom left';
  }
}
function applyPlatformClasses() {
  document.body.classList.toggle('android', Platform.compactUI());
  // 微信内（非 iOS）竖屏时给一条"在浏览器打开"的提示
  const portraitNow = window.innerHeight > window.innerWidth;
  const showHint = Platform.isWeChat && !Platform.isIOS && portraitNow;
  document.body.classList.toggle('wxhint', showHint);

  // Android 小屏：把按键区整体等比缩小，子按钮不会错位重叠
  if (Platform.compactUI()) {
    // 缩放会产生 containing block，fixed 的「法」键必须先移出 #pad-right
    const ultEl = document.getElementById('btn-ult');
    if (ultEl && ultEl.parentElement && ultEl.parentElement.id === 'pad-right') {
      document.body.appendChild(ultEl);
      ultEl.style.zIndex = '7';
    }
    // 具体缩放由 applyControlScale() 按画布比例统一处理
  }
}

// 启动即应用（不要等 resize），否则微信提示/按键缩放不生效
setTimeout(() => { try { applyPlatformClasses(); syncFullscreenVisible(); syncFullscreenBtn(); layoutStage(); fitCanvas(); } catch (e) {} }, 0);

let fsWanted = false;

function isFullscreen() {
  return !!(document.fullscreenElement || document.webkitFullscreenElement);
}

// iPhone Safari 不支持元素级全屏：只给支持的平台显示按钮
function supportsFullscreen() {
  const el = document.documentElement;
  return !!(el.requestFullscreen || el.webkitRequestFullscreen);
}

function syncFullscreenVisible() {
  const b = document.getElementById('btn-fs');
  if (!b) return;
  // iOS（iPhone Safari）不支持元素级全屏，直接隐藏按钮
  b.style.display = (supportsFullscreen() && !Platform.isIOS) ? '' : 'none';
}

function syncFullscreenBtn() {
  const b = document.getElementById('btn-fs');
  if (!b) return;
  b.textContent = isFullscreen() ? '⤡' : '⛶';
  b.setAttribute('aria-label', isFullscreen() ? '退出全屏' : '全屏');
}

function toggleFullscreen() {
  if (isFullscreen() || fsWanted) {
    fsWanted = false;
    const exit = document.exitFullscreen || document.webkitExitFullscreen;
    try { if (exit) exit.call(document).catch(() => {}); } catch (e) {}
    setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 250);
    setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 700);
    return;
  }
  enterFullscreen();
}

function enterFullscreen() {
  const el = document.documentElement;
  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  try {
    const pr = req.call(el, { navigationUI: 'hide' });
    if (pr && pr.catch) pr.catch(() => { fsWanted = false; });
    else fsWanted = true;
  } catch (e) { fsWanted = false; }
  // 安卓 Chrome 支持锁定方向；微信/部分内核会忽略，忽略也不报错
  try {
    const so = (screen.orientation || {});
    if (so.lock) so.lock('landscape').catch(() => {});
  } catch (e) {}
  setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 300);
  setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 900);
}

document.addEventListener('fullscreenchange', () => {
  fsWanted = isFullscreen();
  layoutStage(); fitCanvas(); syncFullscreenBtn();
});
document.addEventListener('webkitfullscreenchange', () => {
  layoutStage(); fitCanvas(); syncFullscreenBtn();
});

// ---- iOS/安卓通用：阻止双击放大与双指缩放手势 ----
function installZoomGuard() {
  // 手势缩放（Safari 私有事件）
  ['gesturestart', 'gesturechange', 'gestureend'].forEach(evName => {
    document.addEventListener(evName, e => e.preventDefault(), { passive: false });
  });
  // 双击放大：整页拦截（按钮区域除外，避免影响点击）
  let lastTap = 0, lastX = 0, lastY = 0;
  const guard = e => {
    const t = e.changedTouches && e.changedTouches[0];
    if (!t) return;
    // 按钮需要正常的 click，不做拦截
    const tag = (e.target && e.target.tagName) || '';
    if (tag === 'BUTTON' || (e.target && e.target.closest && e.target.closest('button'))) return;
    const now = performance.now();
    if (now - lastTap < 320 && Math.abs(t.clientX - lastX) < 28 && Math.abs(t.clientY - lastY) < 28) {
      e.preventDefault();
      lastTap = 0;
      return;
    }
    lastTap = now; lastX = t.clientX; lastY = t.clientY;
  };
  // Android Chrome 的双击缩放发生在 document 层，必须挂到 document
  document.addEventListener('touchend', guard, { passive: false });
  document.addEventListener('dblclick', e => e.preventDefault(), { passive: false });
  // 双指缩放兜底：多指触摸直接拦掉
  document.addEventListener('touchstart', e => {
    if (e.touches && e.touches.length > 1) e.preventDefault();
  }, { passive: false });
  // 兜底：万一已经被放大，轻点两下视口就复位
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', () => {
      if (window.visualViewport.scale > 1.05 && isFullscreen()) { /* 全屏内不允许缩放 */ }
      layoutStage(); fitCanvas();
    });
  }
}
installZoomGuard();

function refitSoon() {
  applyPlatformClasses();
  layoutStage(); fitCanvas();
  // iOS PWA 旋转后布局要几百毫秒才稳定，延迟补算几次把错尺寸纠正回来
  for (const ms of [150, 400, 900, 1600]) setTimeout(() => { layoutStage(); fitCanvas(); }, ms);
}
if (IS_ANDROID && window.visualViewport) {
  // Android 地址栏收缩/展开会改 visualViewport，需要重算画布
  window.visualViewport.addEventListener('resize', () => { layoutStage(); fitCanvas(); });
  window.visualViewport.addEventListener('scroll', () => { layoutStage(); fitCanvas(); });
}
window.addEventListener('resize', refitSoon);
window.addEventListener('orientationchange', refitSoon);
let __lastFit = 0;
window.addEventListener('pointerdown', () => {
  const now = performance.now();
  if (now - __lastFit < 500) return;      // 连点时不再每次都强制重排
  __lastFit = now;
  layoutStage(); fitCanvas();
}, { passive: true });
if (window.visualViewport) window.visualViewport.addEventListener('resize', refitSoon);

/* ------------------------------------------------------------------ assets */
const HERO_ANIMS = { idle: 4, run: 6, attack: 5, block: 3, jump: 6 };
const BOT_ANIMS = { idle: 4, walk: 4, attack: 4, guard: 3, jump: 3 };
const BOT_TYPES = ['reaper', 'brute', 'sniper', 'drone'];

const IMG = {};
let toLoad = 0, loaded = 0;
const DATA = window.ASSET_DATA || null;
const assetURL = (key, fb) => (DATA && DATA[key]) ? DATA[key] : fb;

function loadImg(key, url) {
  toLoad++;
  const im = new Image();
  im.onload = () => { loaded++; };
  im.onerror = () => { loaded++; DBG.errors.push('missing ' + key); showBroken(); };
  im.src = assetURL(key, url);
  IMG[key] = im;
}
function showBroken() {
  if (document.getElementById('broken')) return;
  const d = document.createElement('div');
  d.id = 'broken';
  d.textContent = '资源加载失败：请改用单文件版 taoist_game.html。';
  document.body.appendChild(d);
}

for (const [a, n] of Object.entries(HERO_ANIMS))
  for (let i = 0; i < n; i++) loadImg(`hero_${a}_${i}`, `assets/sprites/hero_${a}_${String(i).padStart(2, '0')}.png`);
for (const t of BOT_TYPES)
  for (const [a, n] of Object.entries(BOT_ANIMS))
    for (let i = 0; i < n; i++) loadImg(`enemy_${t}_${a}_${i}`, `assets/sprites/enemy_${t}_${a}_${String(i).padStart(2, '0')}.png`);
for (let i = 0; i < 3; i++) loadImg(`fx_slash_${i}`, `assets/fx/fx_slash_${String(i).padStart(2, '0')}.png`);
loadImg('tiles', 'assets/tiles/tileset_16.png');
loadImg('bg', 'assets/bg_city.png');
loadImg('fg', 'assets/fg_near.png');
loadImg('talisman', 'assets/talisman.png');
for (const k of ['bg_a', 'bg_b', 'bg_c']) loadImg(k, 'assets/sprites/' + k + '.png');
for (const k of ['ac', 'billboard', 'awning', 'tank']) loadImg('prop_' + k, 'assets/sprites/prop_' + k + '.png');
loadImg('fx_sky', 'assets/sprites/fx_sky.png');

loadImg('ult_idle', 'assets/sprites/ult_idle.png');
loadImg('txt_victory', 'assets/sprites/txt_victory.png');
loadImg('txt_death', 'assets/sprites/txt_death.png');
for (const k of ['rail', 'debris']) loadImg('fg_' + k, 'assets/sprites/fg_' + k + '.png');
for (const k of ['mid_b1','mid_b2','mid_b3','mid_b4','mid_b5','mid_b6']) loadImg(k, 'assets/sprites/' + k + '.png');

const spr = k => IMG[k];

/* ------------------------------------------------------------------ input */
const keys = {};
const KEYMAP = {
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
  ArrowUp: 'jump', KeyW: 'jump', ArrowDown: 'down', KeyS: 'down',
  KeyK: 'jump',                       // K = 跳跃
  KeyJ: 'attack',
  KeyL: 'roll', ShiftLeft: 'roll',    // L = 翻滚
  Space: 'stop',
  KeyU: 'ult',                        // U = 法天象地
  KeyR: 'restart', Enter: 'start'
};
addEventListener('keydown', e => {
  const a = KEYMAP[e.code];
  if (a) { e.preventDefault(); if (!keys[a]) keys[a + 'Pressed'] = true; keys[a] = true; }
  audioInit();
});
addEventListener('keyup', e => {
  const a = KEYMAP[e.code];
  if (a) { e.preventDefault(); keys[a] = false; }
});
addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
function pressed(a) { const p = keys[a + 'Pressed']; keys[a + 'Pressed'] = false; return !!p; }

/* ------------------------------------------------------------------ audio */
let AC = null;
function audioInit() { if (!AC) { try { AC = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { AC = null; } } }
function sfx(kind) {
  if (!AC) return;
  const t = AC.currentTime;
  const o = AC.createOscillator(), g = AC.createGain();
  o.connect(g); g.connect(AC.destination);
  const P = {
    slash: [540, 170, 0.09, 'sawtooth', 0.09],
    hit:   [170, 60, 0.10, 'square', 0.15],
    hurt:  [220, 60, 0.25, 'triangle', 0.18],
    jump:  [300, 560, 0.10, 'square', 0.06],
    dbljump: [520, 900, 0.12, 'triangle', 0.06],
    shoot: [720, 260, 0.10, 'sawtooth', 0.06],
    die:   [300, 40, 0.45, 'sawtooth', 0.13],
    block: [900, 700, 0.08, 'square', 0.07],
    stop:  [760, 90, 0.55, 'sine', 0.10],
    deflect: [1200, 600, 0.10, 'square', 0.10],
    banish: [880, 220, 0.35, 'triangle', 0.10],
    win:   [440, 880, 0.30, 'triangle', 0.12]
  }[kind];
  if (!P) return;
  o.type = P[3];
  o.frequency.setValueAtTime(P[0], t);
  o.frequency.exponentialRampToValueAtTime(Math.max(20, P[1]), t + P[2]);
  g.gain.setValueAtTime(P[4], t);
  g.gain.exponentialRampToValueAtTime(0.001, t + P[2]);
  o.start(t); o.stop(t + P[2] + 0.02);
}

/* ------------------------------------------------------------------ world */
const SOLIDS = [{ x: -60, y: GROUND, w: WORLD_W + 120, h: H - GROUND }];

// 中景建筑：沿街摆放，底边贴地面线
const MID_META = {
  mid_b1: { w: 168, h: 132, roof: 6, awning: 67 },
  mid_b2: { w: 148, h: 108, roof: 4, awning: 57 },
  mid_b3: { w: 196, h: 156, roof: 6, awning: 92 },
  mid_b4: { w: 212, h: 118, roof: 6, awning: 59 },
  mid_b5: { w: 160, h: 150, roof: 4, awning: 86 },
  mid_b6: { w: 176, h: 124, roof: 6, awning: 72 },
};
const MID_KEYS = ['mid_b1', 'mid_b3', 'mid_b2', 'mid_b4', 'mid_b6', 'mid_b5'];
const MID_BUILDINGS = [];
(() => {
  const gaps = [0, 26, 18, 34, 22, 30];
  let x = 120;
  for (let i = 0; i < 26; i++) {
    const key = MID_KEYS[i % MID_KEYS.length];
    const m = MID_META[key];
    if (x + m.w > WORLD_W - 60) break;
    MID_BUILDINGS.push({ x, key, ...m });
    x += m.w + gaps[i % gaps.length] + Math.round(Math.sin(i * 1.7) * 10 + 10);
  }
})();

// 平台 = 建筑的屋顶 / 雨棚（不再有漂浮物）
const PLATFORMS = [];
for (const b of MID_BUILDINGS) {
  PLATFORMS.push({ x: b.x + 6, y: GROUND - b.h + b.roof, w: b.w - 12, kind: 'roof' });
  PLATFORMS.push({ x: b.x + 10, y: GROUND - b.h + b.awning, w: b.w - 20, kind: 'awning' });
}


// 前景装饰：只在画面底部一带出现，绝不遮挡角色
const FOREGROUND = [
  { x: 200, kind: 'rail' }, { x: 760, kind: 'rail' }, { x: 1320, kind: 'rail' },
  { x: 1880, kind: 'rail' }, { x: 2440, kind: 'rail' }, { x: 3000, kind: 'rail' },
  { x: 3520, kind: 'rail' },
];
function rectsOverlap(a, b) {
  return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
}

/* ------------------------------------------------------------------ fx pools */
const particles = [], slashes = [], rings = [], charms = [], words = [], bagua = [];
const ghosts = [];            // 赛博拖尾残影
const auras = [];             // 移形换影：环绕法阵
const ghostCache = new Map();

const GHOST_BUCKETS = 12;

function tintPixels(g2, w, h, hueDeg) {
  let img;
  try { img = g2.getImageData(0, 0, w, h); } catch (e) { return; }
  const d = img.data;
  for (let i = 0; i < d.length; i += 4) {
    const a = d[i + 3];
    if (!a) continue;
    let r = d[i] / 255, gg = d[i + 1] / 255, b = d[i + 2] / 255;
    // RGB -> HSV
    const mx = Math.max(r, gg, b), mn = Math.min(r, gg, b), df = mx - mn;
    let hh = 0;
    if (df > 1e-6) {
      if (mx === r) hh = ((gg - b) / df) % 6;
      else if (mx === gg) hh = (b - r) / df + 2;
      else hh = (r - gg) / df + 4;
      hh *= 60; if (hh < 0) hh += 360;
    }
    let ss = mx <= 0 ? 0 : df / mx;
    let vv = mx;
    if (hueDeg === null) {
      // 金色：按亮度映射到金色渐变
      const lum = 0.299 * r + 0.587 * gg + 0.114 * b;
      d[i] = Math.min(255, (118 + lum * 137) | 0);
      d[i + 1] = Math.min(255, (74 + lum * 126) | 0);
      d[i + 2] = Math.min(255, (18 + lum * 62) | 0);
      d[i + 3] = Math.min(255, (a * 1.1) | 0);
      continue;
    }
    hh = (hh + hueDeg) % 360;
    ss = Math.min(1, ss * 1.9);
    vv = Math.min(1, vv * 1.25);
    // HSV -> RGB
    const c = vv * ss, x = c * (1 - Math.abs(((hh / 60) % 2) - 1)), m = vv - c;
    let rr = 0, g3 = 0, b3 = 0;
    if (hh < 60) { rr = c; g3 = x; }
    else if (hh < 120) { rr = x; g3 = c; }
    else if (hh < 180) { g3 = c; b3 = x; }
    else if (hh < 240) { g3 = x; b3 = c; }
    else if (hh < 300) { rr = x; b3 = c; }
    else { rr = c; b3 = x; }
    d[i] = ((rr + m) * 255) | 0;
    d[i + 1] = ((g3 + m) * 255) | 0;
    d[i + 2] = ((b3 + m) * 255) | 0;
  }
  g2.putImageData(img, 0, 0);
}

function ghostSprite(key, hue, gold) {
  const bucket = gold ? -1 : Math.floor((((hue % 360) + 360) % 360) / (360 / GHOST_BUCKETS));
  const ck = key + '|' + bucket;
  let c = ghostCache.get(ck);
  if (c) return c;
  const src = spr(key);
  if (!src || !src.complete) return null;
  c = document.createElement('canvas');
  c.width = src.width; c.height = src.height;
  const g2 = c.getContext('2d');
  g2.drawImage(src, 0, 0);
  // iOS Safari 不支持 ctx.filter，改为逐像素着色（各平台一致）
  tintPixels(g2, c.width, c.height, gold ? null : bucket * (360 / GHOST_BUCKETS));
  ghostCache.set(ck, c);
  return c;
}
const shake = { t: 0, mag: 0 };
let hitstop = 0, flash = 0, zoomPunch = 0;

const MAX_PARTICLES = 700;
function puff(x, y, n, col, spd = 120, life = 0.45, grav = 420) {
  if (particles.length > MAX_PARTICLES) return;
  for (let i = 0; i < n; i++) {
    const a = Math.random() * Math.PI * 2, s = spd * (0.3 + Math.random());
    particles.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s - 40,
      life, max: life, col, r: 1 + Math.random() * 2, g: grav });
  }
}
function dust(x, y, n = 3) {
  for (let i = 0; i < n; i++) {
    particles.push({ x: x + (Math.random() - 0.5) * 10, y: y - 2,
      vx: (Math.random() - 0.5) * 26, vy: -18 - Math.random() * 30,
      life: 0.45, max: 0.45, col: '#8b8496', r: 1 + Math.random(), g: 60 });
  }
}
function ring(x, y, r0, r1, col, life = 0.4, width = 2) {
  rings.push({ x, y, r0, r1, col, life, max: life, w: width });
}
/** paper charm particle: falls and tumbles */
function charm(x, y, n = 1, spread = 60, up = 120) {
  for (let i = 0; i < n; i++) {
    const a = -Math.PI / 2 + (Math.random() - 0.5) * 1.6;
    charms.push({
      x, y, vx: Math.cos(a) * spread * (0.4 + Math.random()),
      vy: Math.sin(a) * up * (0.5 + Math.random()),
      rot: Math.random() * 6.28, vr: (Math.random() - 0.5) * 6,
      life: 1.1, max: 1.1, w: 5, h: 8
    });
  }
}
function banishWord(x, y) {
  words.push({ x, y, t: 0, life: 1.15 });
}
function addShake(mag) { shake.mag = Math.max(shake.mag, mag); shake.t = 0.22; }

/* ------------------------------------------------------------------ weather */
const rain = [];
let rainAccum = 0;            // 雨滴生成累积器（开局从 0 逐渐加密）
function newDrop(init, cx) {
  const cam = cx === undefined ? 0 : cx;
  return {
    x: cam + Math.random() * (W + 140) - 70,
    y: -12 - Math.random() * 60,
    vy: 480 + Math.random() * 340, vx: -60 - Math.random() * 90,
    len: 5 + Math.random() * 11, a: 0.14 + Math.random() * 0.45
  };
}
const steam = [], motes = [];
for (let i = 0; i < 24; i++) motes.push({
  x: Math.random() * W, y: Math.random() * (GROUND - 40),
  vy: -6 - Math.random() * 10, vx: (Math.random() - 0.5) * 6,
  r: Math.random() < 0.7 ? 1 : 2, a: 0.15 + Math.random() * 0.3
});
const LIGHTS = [
  { x: 352, y: 214, r: 74, col: [255, 166, 104], ph: 0.0, sp: 2.3, amp: 0.30 },
  { x: 414, y: 214, r: 70, col: [255, 166, 104], ph: 1.7, sp: 1.9, amp: 0.26 },
  { x: 470, y: 214, r: 70, col: [255, 166, 104], ph: 3.1, sp: 2.6, amp: 0.28 },
  { x: 300, y: 250, r: 40, col: [255, 180, 120], ph: 2.2, sp: 3.4, amp: 0.20 },
  { x: 560, y: 250, r: 46, col: [110, 220, 250], ph: 0.9, sp: 1.4, amp: 0.18 },
  { x: 120, y: 268, r: 42, col: [255, 90, 150], ph: 4.0, sp: 2.0, amp: 0.16 }
];
let clock = 0;

/* ------------------------------------------------------------------ player */
const player = {
  x: 120, y: GROUND, vx: 0, vy: 0, w: 22, h: 54,
  facing: 1, onGround: true, jumps: 2, hp: 1, maxHp: 1,
  state: 'idle', animT: 0, iframes: 0, blink: false,
  attackT: 0, hitSet: null, dead: false, rollT: 0, rollCd: 0,
  squash: 1, lean: 0, runPhase: 0, dustT: 0,
  landT: 0, tuckT: 0, airTrailT: 0      // 落地缓冲计时 / 二段跳团身计时 / 空中残影节流
};
const ts = { active: false, t: 4, cd: 0, max: 4.0, cdMax: 0, ring: 0, tStart: 4.0 };
// 时停充能上限：平时 4 秒，法天象地期间 5 秒
function tsCap() { return ult.active ? 5 : 4; }

function playerBox() { return { x: player.x - player.w / 2, y: player.y - player.h, w: player.w, h: player.h }; }

function startAttack() {
  player.state = 'attack';
  player.attackT = 0.30;
  player.animT = 0;
  player.hitSet = new Set();
  player.vx = player.facing * 200;
  player.lean = 0.16 * player.facing;
  const sx = player.x + player.facing * 30, sy = player.y - 34;
  slashes.push({ t: 0, dur: 0.24, delay: 0, x: sx, y: sy, flip: player.facing < 0, scale: 1 });
  slashes.push({ t: 0, dur: 0.20, delay: 0.055, x: sx + player.facing * 6, y: sy + 4, flip: player.facing < 0, scale: 0.7 });
  charm(player.x + player.facing * 16, player.y - 40, 3, 70, 90);
  // 挥空不抖屏：抖动只在命中时触发（见 hitEnemy）
  sfx('slash');
}

function tryRoll() {
  // 移形换影：瞬移到前方约三个身位
  if (player.dead || player.blinkCd > 0) return;
  if (player.state === 'attack') return;
  const dist = 108;
  const fromX = player.x, fromY = player.y;
  const dir = player.facing;
  const toX = Math.max(24, Math.min(WORLD_W - 24, fromX + dir * dist));

  // 起点：残影炸开
  for (let i = 0; i < 6; i++) {
    ghosts.push({
      x: fromX - dir * i * 4, y: fromY, facing: dir,
      t: 0, life: 0.28 + i * 0.02, hue: 190 + i * 12, ts: false
    });
  }
  puff(fromX, fromY - 26, 10, '#9ef0ff', 130, 0.45);
  ring(fromX, fromY - 28, 4, 34, '#9ef0ff', 0.32, 2);

  // 瞬移
  player.x = toX;
  player.iframes = Math.max(player.iframes, 0.22);
  player.blinkCd = 0.75;
  player.squash = 1.06;

  // 终点：符阵 + 残影
  for (let i = 1; i <= 5; i++) {
    ghosts.push({
      x: toX - dir * i * 3, y: fromY, facing: dir,
      t: 0, life: 0.22 + i * 0.01, hue: 280 - i * 10, ts: false
    });
  }
  auras.push({ t: 0, life: 0.55, spin: dir });
  ring(toX, fromY - 30, 6, 52, '#c9a6ff', 0.4, 3);
  puff(toX, fromY - 24, 12, '#c9a6ff', 150, 0.5);
  addShake(3);
  sfx('jump');
}

function tryJump() {
  if (player.dead || player.jumps <= 0) return;
  const first = player.jumps === 2;
  player.vy = first ? -440 : -405;
  player.jumps--;
  player.onGround = false;
  player.squash = first ? 1.22 : 1.14;
  if (!first) {
    // second jump: a cyber bagua array blooms under the feet
    player.tuckT = 0.16;               // 二段跳：短暂团身蓄势（视觉，不影响物理）
    bagua.push({ x: player.x, y: player.y - 2, t: 0, life: 0.8, spin: player.facing });
    ring(player.x, player.y - 4, 3, 42, '#8ef4ff', 0.4, 2);
    puff(player.x, player.y - 6, 10, '#9ef0ff', 80, 0.55, -60);
    sfx('dbljump');
  } else {
    ring(player.x, player.y - 3, 2, 30, '#8ef4ff', 0.26, 2);   // 起跳：小型青色冲击环
    sfx('jump');
  }
  dust(player.x, player.y, 4);
  player.state = 'air';
}

function hurtPlayer(from) {
  if (player.iframes > 0 || player.dead) return;
  if (ult.active) {                       // 法天象地：伤害打在钟馗巨像上
    ult.hp -= 1;
    player.iframes = 0.55;
    addShake(5); flash = Math.max(flash, 0.25);
    puff(player.x, player.y - 40, 14, '#ffd27a', 200, 0.5);
    ring(player.x, player.y - 40, 8, 60, '#ffd27a', 0.4, 3);
    sfx('block');
    return;
  }
  if (player.state === 'block') {
    player.vx = -Math.sign(from.x - player.x) * 60;
    player.iframes = 0.3;
    addShake(3); puff(player.x + player.facing * 20, player.y - 30, 8, '#bfe9ff', 150, 0.3);
    sfx('block');
    return;
  }
  player.hp = 0;
  player.dead = true;
  player.state = 'dead';
  player.squash = 0.6;
  addShake(8); hitstop = 0.12; flash = 0.5;
  puff(player.x, player.y - 30, 20, '#ff5a6e', 240, 0.7);
  ring(player.x, player.y - 26, 4, 60, '#ff6a7e', 0.5, 2);
  sfx('die');
}

function updatePlayer(dt) {
  if (player.dead) { player.animT += dt; player.squash += (1 - player.squash) * 0.1; return; }
  player.iframes = Math.max(0, player.iframes - dt);
  player.attackT = Math.max(0, player.attackT - dt);
  player.rollCd = Math.max(0, player.rollCd - dt);
  player.blinkCd = Math.max(0, (player.blinkCd || 0) - dt);
  player.landT = Math.max(0, player.landT - dt);
  player.tuckT = Math.max(0, player.tuckT - dt);
  player.animT += dt;
  player.squash += (1 - player.squash) * Math.min(1, dt * 12);
  const targetLean = player.state === 'attack' ? 0.14 * player.facing
    : (Math.abs(player.vx) > 40 && player.onGround ? 0.10 * player.facing : 0);
  player.lean += (targetLean - player.lean) * Math.min(1, dt * 10);

  if (player.state === 'attack') {
    player.vx *= Math.pow(0.02, dt);
    if (player.attackT <= 0) player.state = 'idle';
  } else {
    const dir = (keys.right ? 1 : 0) - (keys.left ? 1 : 0);
    if (dir) player.facing = dir;
    const accel = 2100, maxsp = 196;
    player.vx += dir * accel * dt;
    player.vx = Math.max(-maxsp, Math.min(maxsp, player.vx));
    if (!dir) player.vx *= Math.pow(0.0005, dt);
    player.state = player.onGround ? (Math.abs(player.vx) > 12 ? 'run' : 'idle') : 'air';
    if (pressed('jump')) tryJump();
    if (pressed('attack')) startAttack();
    if (pressed('roll')) tryRoll();
  }

  // 赛博拖尾：移动时每 35ms 留一道变色残影
  player.trailT = (player.trailT || 0) - dt;
  if (Math.abs(player.vx) > 70 && player.trailT <= 0) {
    // 时停时：更密、更长寿、色相变化更快
    const tsOn = ts.active;
    player.trailT = tsOn ? 0.055 : 0.035;
    ghosts.push({
      x: player.x, y: player.y, facing: player.facing,
      t: 0, life: tsOn ? 0.55 : 0.30,
      hue: (clock * (tsOn ? 620 : 300) + Math.random() * 40) % 360,
      ts: tsOn
    });
    if (ghosts.length > (tsOn ? 16 : 24)) ghosts.shift();
    if (ghostCache.size > 120) ghostCache.clear();
  }

  if (player.onGround && Math.abs(player.vx) > 90) {
    player.dustT -= dt;
    player.runPhase += dt * (4 + Math.abs(player.vx) * 0.035);
    if (player.dustT <= 0) { player.dustT = 0.1; dust(player.x - player.facing * 8, player.y, 2); }
  } else player.runPhase += dt * 2;

  player.vy += GRAV * dt;
  player.vy = Math.min(player.vy, MAXFALL);
  if (arenaLeft > 0 && player.x < arenaLeft) { player.x = arenaLeft; player.vx = Math.max(player.vx, 0); }
  if (gateX > 0 && player.x > gateX) { player.x = gateX; player.vx = Math.min(player.vx, 0); }
  const wasAir = !player.onGround, fallSpeed = player.vy;
  moveBody(player, dt);
  if (player.onGround) {
    player.jumps = 2;
    if (wasAir) {
      if (fallSpeed > 260) {
        player.squash = 0.78; player.lean = 0;
        player.landT = 0.20;                                   // 重落地：缓冲帧更久
        dust(player.x, player.y, 6); addShake(2);
        ring(player.x, player.y - 4, 6, 54, '#8ef4ff', 0.34, 2);   // 落地冲击环
      } else {
        player.landT = 0.11;                                   // 轻落地：纯视觉，不震屏
      }
    }
  }

  // 空中残影：离地且竖直速度够快时，每 90ms 留一道青色残影（时停沿用金色逻辑，不叠加）
  player.airTrailT = Math.max(0, player.airTrailT - dt);
  if (!player.onGround && Math.abs(player.vy) > 220 && !ts.active && player.airTrailT <= 0) {
    player.airTrailT = 0.09;
    ghosts.push({
      x: player.x, y: player.y, facing: player.facing,
      t: 0, life: 0.22, hue: 190 + Math.random() * 16, ts: false
    });
    if (ghosts.length > 16) ghosts.shift();
  }

  // attack hitbox: kills enemies AND deflects bullets
  if (player.state === 'attack' && player.attackT > 0.10 && player.attackT < 0.22) {
    const hb = { x: player.facing > 0 ? player.x + 2 : player.x - 2 - 52,
                 y: player.y - 78, w: 52, h: 76 };
    for (const e of enemies) {
      if (e.dead || player.hitSet.has(e)) continue;
      if (rectsOverlap(hb, e.box())) { player.hitSet.add(e); hitEnemy(e, 1, player.facing); }
    }
    if (boss.alive && !boss.dead && !player.hitSet.has(boss)) {
      if (rectsOverlap(hb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
        player.hitSet.add(boss);
        hitBoss(player.facing);
      }
    }
    for (let i = projectiles.length - 1; i >= 0; i--) {
      const p = projectiles[i];
      if (p.own !== 'enemy' || p.noParry) continue;   // 黑弹弹不掉
      if (!rectsOverlap(hb, { x: p.x - p.r - 2, y: p.y - p.r - 2, w: p.r * 2 + 4, h: p.r * 2 + 4 })) continue;
      // deflect: send it back at the nearest robot
      let best = null, bd = 1e9;
      for (const e of enemies) {
        if (e.dead) continue;
        const d = Math.abs(e.x - p.x);
        if (d < bd) { bd = d; best = e; }
      }
      const a = best ? Math.atan2((best.y - best.h / 2) - p.y, best.x - p.x)
                     : Math.atan2(-0.2, player.facing);
      p.own = 'player';
      p.col = '#a8f6ff';
      p.vx = Math.cos(a) * 470;
      p.vy = Math.sin(a) * 470;
      p.r = 4; p.life = 2.2;
      hitstop = Math.max(hitstop, 0.05);
      addShake(3); zoomPunch = Math.max(zoomPunch, 0.012);
      ring(p.x, p.y, 2, 22, '#a8f6ff', 0.28, 2);
      puff(p.x, p.y, 8, '#d8fbff', 190, 0.3);
      charm(p.x, p.y, 1, 40, 60);
      sfx('deflect');
    }
  }
}

function moveBody(b, dt) {
  const prevBottom = b.y;
  b.x += b.vx * dt;
  let box = { x: b.x - b.w / 2, y: b.y - b.h, w: b.w, h: b.h };
  for (const s of SOLIDS) {
    if (rectsOverlap(box, s)) {
      if (b.vx > 0) b.x = s.x - b.w / 2; else if (b.vx < 0) b.x = s.x + s.w + b.w / 2;
      b.vx = 0;
      box = { x: b.x - b.w / 2, y: b.y - b.h, w: b.w, h: b.h };
    }
  }
  b.y += b.vy * dt;
  b.onGround = false;
  // 单向平台：只从上方落下时接住，按住↓可穿下
  if (b.vy >= 0 && !b.dropThrough) {
    for (const p of PLATFORMS) {
      const halfW = b.w / 2;
      if (b.x + halfW < p.x || b.x - halfW > p.x + p.w) continue;
      if (prevBottom <= p.y + 1 && b.y >= p.y) {
        b.y = p.y; b.vy = 0; b.onGround = true;
        break;
      }
    }
  }
  box = { x: b.x - b.w / 2, y: b.y - b.h, w: b.w, h: b.h };
  for (const s of SOLIDS) {
    if (rectsOverlap(box, s)) {
      if (b.vy > 0) { b.y = s.y; b.vy = 0; b.onGround = true; }
      else if (b.vy < 0) { b.y = s.y + s.h + b.h; b.vy = 0; }
      box = { x: b.x - b.w / 2, y: b.y - b.h, w: b.w, h: b.h };
    }
  }
  b.x = Math.max(24, Math.min(WORLD_W - 24, b.x));
}

/* ------------------------------------------------------------------ enemies */
const enemies = [];
const projectiles = [];
const BOT = {
  reaper: { spd: 82, w: 22, h: 54, range: 46, cd: 0.85 },
  brute:  { spd: 56, w: 30, h: 58, range: 56, cd: 1.3 },
  sniper: { spd: 60, w: 22, h: 54, cd: 1.5 },
  drone:  { spd: 66, w: 22, h: 30, cd: 1.7 }
};
function spawnEnemy(type, x) {
  const c = BOT[type];
  enemies.push({
    type, x, y: type === 'drone' ? 232 : GROUND, vx: 0, vy: 0,
    w: c.w, h: c.h, hp: 1, spd: c.spd, facing: -1, state: 'idle', t: 0,
    cd: 0.5 + Math.random() * 0.5, dead: false, deathT: 0, hitT: 0, bob: Math.random() * 6,
    box() { return { x: this.x - this.w / 2, y: this.y - this.h, w: this.w, h: this.h }; }
  });
}

function hitBoss(dir) {
  if (boss.dead) return;
  boss.hp -= 1;
  boss.hitT = 0.16;
  addShake(7); flash = Math.max(flash, 0.25); hitstop = Math.max(hitstop, 0.06);
  puff(boss.x + dir * 10, boss.y - boss.h * 0.6, 14, '#ffd9a0', 220, 0.4);
  ring(boss.x, boss.y - boss.h * 0.6, 4, 40, '#ffe0b0', 0.3, 2);
  sfx('hit');
  if (boss.hp <= 0) {
    boss.dead = true; boss.deadT = 1.1; boss.alive = false;
    addShake(14); flash = 1; hitstop = Math.max(hitstop, 0.2);
    ring(boss.x, boss.y - 50, 20, 340, '#ffd0a0', 0.9, 5);
    for (let i = 0; i < 4; i++) charm(boss.x + (Math.random() - 0.5) * 40, boss.y - 40 - i * 14, 3, 120, 160);
    banishWord(boss.x, boss.y - 60);
    gameState = 'win'; winT = 0;
  } else if (boss.hp <= boss.maxHp * 0.5) {
    boss.enraged = true;
  }
}

function hitEnemy(e, dmg, dir) {
  if (e.dead) return;
  e.dead = true;
  e.deathT = 0.62;
  e.hitT = 0.14;          // hit reaction: freeze + white flash + tilt
  e.vx = dir * 260;
  hitstop = Math.max(hitstop, 0.08);
  addShake(6); flash = 0.3; zoomPunch = Math.max(zoomPunch, 0.018);
  puff(e.x, e.y - e.h / 2, 16, '#ffd9a0', 230, 0.45);
  puff(e.x, e.y - e.h / 2, 10, '#7ef0ff', 200, 0.55);
  ring(e.x, e.y - e.h / 2, 4, 46, '#ffe0b0', 0.35, 2);
  charm(e.x, e.y - e.h / 2, 4, 90, 130);
  banishWord(e.x, e.y - e.h / 2);
  sfx('hit'); sfx('banish');
  killCount++;
  if (killCount >= ULT_NEED) ultReady = true;
}

function updateEnemies(dt) {
  for (const e of enemies) {
    if (e.dead) {
      e.deathT -= dt;
      e.hitT = Math.max(0, e.hitT - dt);
      if (e.hitT <= 0) { e.x += e.vx * dt; e.vx *= Math.pow(0.02, dt); }
      continue;
    }
    e.t += dt; e.cd = Math.max(0, e.cd - dt);
    const dx = player.x - e.x;
    e.facing = dx >= 0 ? 1 : -1;
    if (player.dead) { e.state = 'idle'; continue; }

    if (e.type === 'reaper' || e.type === 'brute') {
      const range = BOT[e.type].range;
      if (e.state === 'idle' || e.state === 'walk') {
        if (Math.abs(dx) > range) { e.vx = Math.sign(dx) * e.spd; e.state = 'walk'; }
        else if (e.cd <= 0) { e.state = 'windup'; e.t = 0; }
        else { e.state = 'idle'; e.vx = 0; }
      } else if (e.state === 'windup') {
        e.vx = 0;
        if (e.t > 0.30) {
          e.state = 'strike'; e.t = 0;
          const hb = { x: e.facing > 0 ? e.x : e.x - range, y: e.y - e.h, w: range, h: e.h };
          if (rectsOverlap(hb, playerBox())) hurtPlayer(e);
          addShake(2);
        }
      } else if (e.state === 'strike') {
        if (e.t > 0.15) { e.state = 'idle'; e.cd = BOT[e.type].cd; }
      }
    } else if (e.type === 'sniper') {
      const dist = Math.abs(dx);
      if (e.state === 'aim') {
        e.vx = 0;
        if (e.t > 0.5) {
          const sx = e.x + e.facing * 18, sy = e.y - 30;
          const a = Math.atan2((player.y - 26) - sy, player.x - sx);
          projectiles.push({ x: sx, y: sy, vx: Math.cos(a) * 320, vy: Math.sin(a) * 320,
            r: 3, life: 3, col: '#8ef4ff', own: 'enemy' });
          e.state = 'idle'; e.cd = BOT.sniper.cd; sfx('shoot');
        }
      } else {
        if (dist < 150) { e.vx = -Math.sign(dx) * e.spd; e.state = 'walk'; }
        else if (dist > 260) { e.vx = Math.sign(dx) * e.spd; e.state = 'walk'; }
        else { e.state = 'idle'; e.vx = 0; }
        if (e.cd <= 0 && dist < 320) { e.state = 'aim'; e.t = 0; }
      }
    } else if (e.type === 'drone') {
      // 固定高度悬停 + 只在离得远时靠近玩家（永不后退、不躲）
      e.bob += dt * 2;
      if (e.baseY === undefined) e.baseY = e.y;
      e.y = e.baseY + Math.sin(e.bob) * 12;
      const targetX = Math.max(150, Math.min(WORLD_W - 150, player.x));
      const gap = targetX - e.x;
      if (Math.abs(gap) > 70) e.x += Math.sign(gap) * Math.min(Math.abs(gap) - 70, 55 * dt);
      e.vx = 0;
      if (e.cd <= 0) {
        // 一次只发一发，直射玩家
        const a = Math.atan2((player.y - 24) - e.y, player.x - e.x);
        projectiles.push({ x: e.x, y: e.y + 6, vx: Math.cos(a) * 220,
          vy: Math.sin(a) * 220, r: 3, life: 3, col: '#ff86c8', own: 'enemy' });
        e.cd = BOT.drone.cd; sfx('shoot');
      }
    }
    if (e.state !== 'windup' && e.state !== 'strike') { e.x += e.vx * dt; e.vx *= Math.pow(0.02, dt); }
    e.x = Math.max(24, Math.min(WORLD_W - 24, e.x));
    if (e.type !== 'drone') e.y = GROUND;
  }
  for (let i = enemies.length - 1; i >= 0; i--) if (enemies[i].dead && enemies[i].deathT <= 0) enemies.splice(i, 1);
}

function updateProjectiles(dt) {
  for (let i = projectiles.length - 1; i >= 0; i--) {
    const p = projectiles[i];
    p.x += p.vx * dt; p.y += p.vy * dt; p.life -= dt;
    if (p.own === 'player') {
      const box = { x: p.x - p.r, y: p.y - p.r, w: p.r * 2, h: p.r * 2 };
      let hitAny = false;
      for (const e of enemies) {
        if (e.dead) continue;
        if (rectsOverlap(box, e.box())) { hitEnemy(e, 1, Math.sign(p.vx) || 1); hitAny = true; }
      }
      if (boss.alive && !boss.dead && rectsOverlap(box, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
        hitBoss(Math.sign(p.vx) || 1); hitAny = true;
      }
      if (hitAny && !p.ultWave) projectiles.splice(i, 1);
    } else if (rectsOverlap({ x: p.x - p.r, y: p.y - p.r, w: p.r * 2, h: p.r * 2 }, playerBox())) {
      hurtPlayer({ x: p.x }); projectiles.splice(i, 1); continue;
    }
    if (p.life <= 0 || p.x < camX - 80 || p.x > camX + W + 80 || p.y > H) projectiles.splice(i, 1);
  }
}

/* ------------------------------------------------------------------ waves */
const WAVES = [
  { name: '第一波 · 巡逻队', list: [['reaper', 520], ['reaper', 580]] },
  { name: '第二波 · 火力压制', list: [['sniper', 590], ['reaper', 470], ['drone', 540]] },
  { name: '第三波 · 镇压者', list: [['brute', 570], ['sniper', 600], ['drone', 470], ['drone', 600]] }
];
let waveIndex = -1, waveTimer = 0, gameState = 'title', winT = 0;

function startGame() {
  enemies.length = 0; projectiles.length = 0; particles.length = 0; ghosts.length = 0;
  slashes.length = 0; rings.length = 0; charms.length = 0; words.length = 0; bagua.length = 0;
  player.x = 96; player.y = GROUND; player.vx = player.vy = 0;
  player.hp = player.maxHp; player.dead = false; player.state = 'idle';
  player.iframes = 0.8; player.blink = false; player.attackT = 0;
  player.jumps = 2; player.squash = 1; player.lean = 0;
  player.landT = 0; player.tuckT = 0; player.airTrailT = 0;
  camX = 0;
  boss.alive = false; boss.dead = false; boss.hp = boss.maxHp; boss.summonedTotal = 0; gateX = 0;
  arenaLeft = 0; boss.vx = 0; boss.vy = 0; boss.y = GROUND; boss.state = 'idle';
  pendingSpawns.length = 0; auras.length = 0; deathT = 0;
  clearedGroups = 0; pack = null; packSpawned = false; dialogT = -1; killCount = 0; ultReady = false; ult.active = false; ult.hp = 0;
  for (const sp of SPAWNS) sp.done = false;
  waveIndex = -1; waveTimer = 0.8; winT = 0; gameState = 'play';
  ts.active = false; ts.t = 4; ts.cd = 0;
  hitstop = 0; flash = 0;
}

function updateCamera(dt) {
  const target = Math.max(0, Math.min(WORLD_W - W, player.x - W * 0.42));
  camX += (target - camX) * Math.min(1, dt * 6.5);
}

const SPAWNS = [
  { x: 620, list: [['reaper', 760]] },
  { x: 900, list: [['reaper', 1040], ['drone', 980]] },
  { x: 1250, list: [['sniper', 1420], ['reaper', 1360]] },
  { x: 1600, list: [['brute', 1760], ['reaper', 1700]] },
  { x: 1950, list: [['drone', 2080], ['sniper', 2140], ['reaper', 2060]] },
  { x: 2300, list: [['brute', 2480], ['brute', 2540]] },
  { x: 2650, list: [['sniper', 2800], ['drone', 2760], ['reaper', 2840]] },
  { x: 2980, list: [['brute', 3120], ['reaper', 3080], ['sniper', 3180]] },
  { x: 3300, list: [['drone', 3420], ['reaper', 3460]] },
];

const BOSS_X = 3620;
const boss = { alive: false, dead: false, x: BOSS_X, y: GROUND, vx: 0, vy: 0,
               w: 52, h: 96, hp: 26, maxHp: 26, facing: -1, t: 0, cd: 1.6,
               state: 'idle', hitT: 0, deadT: 0, enraged: false, phase: 0 };

function spawnBoss() {
  boss.alive = true; boss.dead = false;
  boss.x = BOSS_X; boss.y = GROUND; boss.hp = boss.maxHp;
  arenaLeft = Math.max(0, boss.x - 520);
  boss.t = 0; boss.cd = 1.4; boss.state = 'idle'; boss.actT = 0; boss.y = GROUND; boss.vy = 0; boss.summoned = false; bossQueue.length = 0; boss.chargeCd = 6; boss.enraged = false; boss.phase = 0;
  addShake(9); flash = 0.55;
  ring(boss.x, boss.y - 50, 20, 300, '#ff5a6e', 0.7, 4);
  sfx('banish');
}

let bossActIdx = 0;
function updateBoss(dt) {
  if (!boss.alive || boss.dead || gameState !== 'play') return;
  boss.t += dt; boss.hitT = Math.max(0, boss.hitT - dt);
  const dx = player.x - boss.x;
  const dist = Math.abs(dx);
  boss.facing = dx >= 0 ? 1 : -1;
  boss.state = boss.state || 'idle';
  boss.actT = (boss.actT || 0) - dt;
  boss.chargeCd = (boss.chargeCd === undefined ? 4 : boss.chargeCd) - dt;

  // ---- 贴身伤害
  if (!player.dead && player.iframes <= 0) {
    const pb = { x: player.x - 11, y: player.y - 46, w: 22, h: 46 };
    if (rectsOverlap(pb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
      hurtPlayer(boss.x);
    }
  }

  // ---- 状态机
  if (boss.state === 'idle') {
    boss.cd = Math.max(0, boss.cd - dt);
    const spd = boss.enraged ? 72 : 46;
    if (dist > 96 && dist < 380) boss.x += Math.sign(dx) * spd * dt;
    else if (dist < 60) boss.x -= Math.sign(dx) * spd * 0.6 * dt;
    if (boss.cd <= 0) {
      // 按距离与阶段挑选招式
      // 远距离一定冲锋；贴身时也会周期性冲锋（chargeCd 归零就强制）
      // 冲锋只在冷却归零时出现（一次冷却一次冲），其余时间用弹幕/砸地
      let pool;
      if (boss.chargeCd <= 0) pool = ['charge'];
      else if (dist > 200) pool = ['shoot', 'shoot', 'slam'];
      else pool = ['shoot', 'shoot', 'slam'];
      if (boss.enraged) pool.push('summon');
      const pick = pool[(bossActIdx++) % pool.length];
      boss.state = pick === 'charge' ? 'chargeWind' : pick;
      boss.actT = pick === 'charge' ? 0.60 : (pick === 'summon' ? 0.9 : (pick === 'slam' ? 0.55 : 0.25));
      if (pick === 'charge') { boss.vx = 0; addShake(3); ring(boss.x, boss.y - 50, 8, 70, '#ff5a6e', 0.5, 3); }
      if (pick === 'shoot') { boss.state = 'idle'; boss.cd = boss.enraged ? 1.05 : 1.7; bossShoot(); }
      else if (pick === 'summon') { addShake(4); ring(boss.x, boss.y - 60, 10, 90, '#ff5a6e', 0.5, 3); }
      else if (pick === 'slam') { boss.vy = -430; addShake(5); ring(boss.x, GROUND, 8, 120, '#ffd27a', 0.5, 3); }
    }
  } else if (boss.state === 'chargeWind') {
    boss.cd = 0.05;
    if (boss.actT <= 0) { boss.state = 'charging'; boss.actT = 0.78; boss.vx = boss.facing * 620; sfx('slash'); addShake(5); }
  } else if (boss.state === 'charging') {
    boss.x += boss.vx * dt;
    boss.x = Math.max(arenaLeft + 60, Math.min(WORLD_W - 60, boss.x));
    puff(boss.x - boss.facing * 14, boss.y - 20, 2, '#ffb0a0', 90, 0.35);
    if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.7 : 1.1; boss.vx = 0; boss.chargeCd = boss.enraged ? 10.0 : 12.0; }
  } else if (boss.state === 'summon') {
    if (boss.actT <= 0.45 && !boss.summoned) {
      boss.summoned = true;
      for (const side of [-1, 1]) {
        const sx = Math.max(3400, Math.min(WORLD_W - 80, boss.x + side * 70));
        spawnEnemy(boss.enraged ? 'brute' : 'reaper', sx);
        ring(sx, GROUND - 26, 6, 44, '#ff5a6e', 0.4, 2);
      }
      addShake(4);
    }
    if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.9 : 1.4; boss.summoned = false; }
  } else if (boss.state === 'slam') {
    boss.vy += 1400 * dt;
    boss.y += boss.vy * dt;
    if (boss.y >= GROUND && boss.vy > 0) {
      boss.y = GROUND; boss.vy = 0;
      boss.state = 'idle'; boss.cd = boss.enraged ? 0.8 : 1.2;
      // 落地符阵：两圈冲击波
      addShake(12); flash = Math.max(flash, 0.35);
      ring(boss.x, GROUND, 10, 150, '#ffd27a', 0.55, 4);
      ring(boss.x, GROUND, 6, 100, '#ff7a86', 0.4, 3);
      if (!player.dead && player.iframes <= 0 && Math.abs(player.x - boss.x) < 110) hurtPlayer(boss.x);
      sfx('hit');
    }
  }

  // 延迟弹幕
  for (let i = bossQueue.length - 1; i >= 0; i--) {
    bossQueue[i].t -= dt;
    if (bossQueue[i].t <= 0) {
      bossVolley(bossQueue[i].kind);
      bossQueue.splice(i, 1);
    }
  }

  boss.x = Math.max(arenaLeft + 60, Math.min(WORLD_W - 60, boss.x));
  if (boss.y > GROUND) boss.y = GROUND;
}

const bossQueue = [];            // 延迟招式队列
let arenaLeft = 0;
let clearedGroups = 0;            // 已清场次数
let pack = null;                  // 血包
let packSpawned = false;
let dialogT = -1;                 // >=0 表示弹窗中（游戏暂停）               // Boss 战左边界（玩家不能退出战场）

function bossVolley(kind) {
  // kind: 'red' 可弹反 / 'black' 不可弹反
  const black = kind === 'black';
  const n = black ? 4 : (boss.enraged ? 5 : 4);
  const base = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x);
  for (let i = 0; i < n; i++) {
    const a = base + (i - (n - 1) / 2) * (black ? 0.13 : 0.15);
    projectiles.push({
      x: boss.x + boss.facing * 18, y: boss.y - 58 + (black ? 6 : 0),
      vx: Math.cos(a) * (black ? 250 : 230), vy: Math.sin(a) * (black ? 250 : 230),
      r: black ? 5 : 4,
      own: 'enemy',
      col: black ? '#120a18' : '#ff7a86',
      noParry: black,
      life: 3.2
    });
  }
  ring(boss.x, boss.y - 58, 6, 50, black ? '#ff2e7a' : '#ff7a86', 0.3, 2);
  sfx('shoot');
}

function bossShoot() {
  bossVolley('red');                       // 先来一波可弹反的
  if (boss.enraged) bossQueue.push({ t: 1.0, kind: 'black' });   // 1 秒后再来黑弹
}

function updateWaves(dt) {
  if (gameState !== 'play' || player.dead) return;
  if (!boss.alive && !boss.dead && player.x > BOSS_X - 300) spawnBoss();

  if (gateX === 0) {
    for (const sp of SPAWNS) {
      if (sp.done || player.x < sp.x - 260) continue;
      sp.done = true;
      gateX = Math.min(WORLD_W - 40, player.x + 560);
      // 在画面外生成，逐个走进来（错开 0.32s）
      const sx = Math.min(gateX - 60, player.x + 430);
      let d = 0;
      for (const [t] of sp.list) {
        pendingSpawns.push({ t, x: sx + Math.random() * 24, delay: d });
        d += 0.32;
      }
      addShake(1.5);
      sfx('banish');
      break;
    }
  }

  // 待生成队列（画面外走进来）
  for (let i = pendingSpawns.length - 1; i >= 0; i--) {
    const q = pendingSpawns[i];
    q.delay -= dt;
    if (q.delay <= 0) {
      spawnEnemy(q.t, q.x);
      ring(q.x, GROUND - 30, 5, 34, '#ff8aa0', 0.3, 2);
      pendingSpawns.splice(i, 1);
    }
  }

  // 清场即解除封锁（没有活着的敌人，且队列已空）
  if (gateX > 0 && pendingSpawns.length === 0 && !enemies.some(e => !e.dead)) {
    gateX = 0;
    clearedGroups++;
    if (clearedGroups >= 3 && !packSpawned) {
      packSpawned = true;
      // 找一栋中景建筑，把血包放在它屋顶上
      let host = null;
      for (const b of MID_BUILDINGS) {
        if (b.x + b.w > player.x + 40 && b.x < player.x + 520) { host = b; break; }
      }
      if (host) {
        pack = { x: host.x + host.w / 2, y: GROUND - host.h + host.roof, t: 0 };
      } else {
        pack = { x: player.x + 180, y: GROUND - 60, t: 0 };
      }
    }
  }

  // 战斗中：把所有敌人夹在封锁线以内，防止狙击手站在墙外
  if (gateX > 0) {
    const lo = player.x - 300, hi = gateX - 30;
    for (const e of enemies) {
      if (e.dead) continue;
      if (e.x > hi) e.x = hi;
      else if (e.x < lo) e.x = lo + 20;
    }
  }
}

/* ------------------------------------------------------------------ timestop */
function tryUlt() {
  if (ult.active || !ultReady || player.dead) return;
  ult.active = true; ult.hp = ult.maxHp; ult.t = 0; ult.swordT = 0;
  ultReady = false; killCount = 0;
  ring(player.x, player.y - 30, 20, 220, '#ffd27a', 0.8, 5);
  addShake(8); flash = 0.5;
  sfx('banish');
}

function updateUlt(dt) {
  if (!ult.active) return;
  ult.t += dt;
  ult.swordT = Math.max(0, ult.swordT - dt);
  if (pressed('attack') && ult.cd <= 0) {
    // 巨剑挥砍：释放剑气冲击波
    ult.cd = 0.55; ult.swordT = 0.3;
    // 只做挥砍动作，不再发射剑气冲击波
    addShake(6);
    sfx('slash');
  }
  ult.cd = Math.max(0, ult.cd - dt);
  if (ult.hp <= 0) {
    ult.active = false;
    for (let i = 0; i < 20; i++) puff(player.x, player.y - 40, 1, '#ffd27a', 160, 0.6);
    addShake(10);
  }
}

function updateTimeStop(dt) {
  const cap = tsCap();
  if (ts.t > cap) ts.t = cap;                 // 法天象地结束：上限回落到 4 秒
  if (ts.active) {
    ts.ring += dt;
    ts.t -= dt;                               // 时停中：充能条持续消耗
    if (ts.t <= 0) { ts.t = 0; ts.active = false; }
  } else if (ts.t < cap) {
    ts.t = Math.min(cap, ts.t + dt);          // 未开启：每秒回复 1 秒，从剩余值接着涨
  }
  // 开关：有充能就能开启，时停中再按一次随时结束（剩余时间保留）
  const canStart = !ts.active && ts.t >= 0.5 && !player.dead && gameState === 'play';
  const canStop = ts.active && ts.ring > 0.12 && !player.dead;
  if (pressed('stop')) {
    if (canStart) {
      ts.active = true; ts.ring = 0;
      ring(player.x, player.y - 26, 6, 120, '#cfe6ff', 0.55, 3);
      addShake(3); sfx('stop');
    } else if (canStop) {
      ts.active = false;                      // 不重置充能，保留剩余秒数
      ring(player.x, player.y - 26, 5, 80, '#bfe9ff', 0.35, 2);
      puff(player.x, player.y - 30, 8, '#cfe6ff', 110, 0.35);
      addShake(2);
      flash = Math.max(flash, 0.12);
    }
  }
}

/* ------------------------------------------------------------------ render */
function drawSprite(key, x, y, flip, flashOn, extraRot = 0, scaleY = 1) {
  const im = spr(key);
  if (!im || !im.complete) return;
  ctx.save();
  ctx.translate(Math.round(x), Math.round(y));
  if (extraRot) ctx.rotate(extraRot);
  if (flip) ctx.scale(-1, 1);
  if (scaleY !== 1) ctx.scale(1, scaleY);
  if (flashOn) ctx.filter = 'brightness(2.6) saturate(0.4)';
  ctx.drawImage(im, -im.width / 2, -im.height);
  ctx.restore();
}

function shadow(x, y, w) {
  ctx.save(); ctx.globalAlpha = 0.35; ctx.fillStyle = '#000';
  ctx.beginPath(); ctx.ellipse(x, y - 1, w * 0.55, 3.2, 0, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function heroFrame() {
  const p = player;
  if (p.dead) return 'hero_jump_3';        // 死亡沿用下落帧（展臂后仰）
  if (p.state === 'attack') return `hero_attack_${Math.min(4, Math.floor((1 - p.attackT / 0.30) * 5))}`;
  if (p.state === 'block') return `hero_block_${Math.floor(p.animT * 8) % 3}`;
  if (p.state === 'roll') return `hero_run_${Math.floor(p.animT * 16) % 6}`;
  // 落地缓冲：重落地 0.20s / 轻落地 0.11s，前段半蹲缓冲、后段轻起身
  if (p.onGround && p.landT > 0) return p.landT > 0.07 ? 'hero_jump_4' : 'hero_jump_5';
  if (!p.onGround) {
    if (p.tuckT > 0) return 'hero_jump_2';   // 二段跳瞬间团身蓄势
    if (p.vy < -300) return 'hero_jump_0';   // 蹬地/刚离地
    if (p.vy < -70) return 'hero_jump_1';    // 上升收腿
    if (p.vy <= 70) return 'hero_jump_2';    // 顶点抱膝
    return 'hero_jump_3';                    // 下落展臂
  }
  if (Math.abs(p.vx) > 14) return `hero_run_${Math.floor(p.runPhase) % 6}`;
  return `hero_idle_${Math.floor(p.animT * 5) % 4}`;
}

function botFrame(e) {
  const t = e.type;
  if (e.dead) return e.hitT > 0 ? `enemy_${t}_guard_0` : `enemy_${t}_jump_2`;
  if (e.state === 'windup' || e.state === 'aim') return `enemy_${t}_attack_0`;
  if (e.state === 'strike') return `enemy_${t}_attack_1`;
  if (t === 'drone') return `enemy_${t}_idle_${Math.floor(e.t * 7) % 4}`;
  if (Math.abs(e.vx) > 6) return `enemy_${t}_walk_${Math.floor(e.t * 10) % 4}`;
  return `enemy_${t}_idle_${Math.floor(e.t * 6) % 4}`;
}

function drawLevelBg() {
  const sky = spr('fx_sky');
  if (sky && sky.complete) ctx.drawImage(sky, 0, 0);
  const pick = i => LEVEL_BG[((i % LEVEL_BG.length) + LEVEL_BG.length) % LEVEL_BG.length];

  // 远景建筑：0.55 视差，只画地面以上
  const offFar = camX * 0.55;
  const f0 = Math.floor(offFar / W) - 1;
  for (let i = f0; i <= f0 + 3; i++) {
    const px = Math.round(i * W - offFar);
    const im = spr(pick(i));
    if (!im || !im.complete) continue;
    ctx.drawImage(im, 0, 0, W, GROUND, px, 0, W, GROUND);
    drawSeamPillar(px);
  }

  // 近景街面：1:1 跟随世界，和主角脚下完全同步
  const n0 = Math.floor(camX / W) - 1;
  for (let i = n0; i <= n0 + 3; i++) {
    const px = Math.round(i * W - camX);
    const im = spr(pick(i));
    if (!im || !im.complete) continue;
    ctx.drawImage(im, 0, GROUND, W, H - GROUND, px, GROUND, W, H - GROUND);
  }

  // 中景建筑（0.92 视差，立在主角走的这条街上）
  ctx.save();
  ctx.translate(-Math.round(camX), 0);
  for (const b of MID_BUILDINGS) {
    if (b.x > camX + W + 260 || b.x + b.w < camX - 40) continue;
    const im = spr(b.key);
    if (im && im.complete) ctx.drawImage(im, Math.round(b.x), GROUND - b.h);
  }
  ctx.restore();


  // 灯光跟着远景移动
  ctx.save();
  const l0 = Math.floor(offFar / W) - 1;
  for (let i = l0; i <= l0 + 3; i++) {
    ctx.save();
    ctx.translate(Math.round(i * W - offFar), 0);
    drawLights();
    ctx.restore();
  }
  ctx.restore();
}

function drawSeamPillar(px) {
  // 背景板接缝处立一根电线杆 + 墙面，把拼接痕迹变成「场景分隔」
  const x = px;
  if (x < -40 || x > W + 40) return;
  ctx.save();
  const g = ctx.createLinearGradient(x - 26, 0, x + 26, 0);
  g.addColorStop(0, 'rgba(6,5,12,0)');
  g.addColorStop(0.5, 'rgba(6,5,12,0.92)');
  g.addColorStop(1, 'rgba(6,5,12,0)');
  ctx.fillStyle = g;
  ctx.fillRect(x - 26, 0, 52, GROUND);
  // 杆身
  ctx.fillStyle = '#14121c';
  ctx.fillRect(x - 3, 40, 6, GROUND - 40);
  ctx.fillStyle = '#241f30';
  ctx.fillRect(x - 2, 40, 2, GROUND - 40);
  // 横担 + 线
  ctx.strokeStyle = 'rgba(40,36,52,0.9)'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(x - 12, 58); ctx.lineTo(x + 12, 58);
  ctx.moveTo(x - 9, 70); ctx.lineTo(x + 9, 70); ctx.stroke();
  // 青色小灯
  ctx.fillStyle = 'rgba(64,222,238,0.75)';
  ctx.fillRect(x - 1, 84, 2, 2);
  ctx.restore();
}

function drawGate() {
  if (gateX <= 0) return;
  const x = gateX + 14;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  const g = ctx.createLinearGradient(x - 22, 0, x + 22, 0);
  g.addColorStop(0, 'rgba(255,90,110,0)');
  g.addColorStop(0.5, 'rgba(255,90,110,0.22)');
  g.addColorStop(1, 'rgba(255,90,110,0)');
  ctx.fillStyle = g;
  ctx.fillRect(x - 22, 90, 44, GROUND - 90);
  ctx.strokeStyle = 'rgba(255,140,160,0.55)';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x, 100);
  ctx.lineTo(x, GROUND);
  ctx.stroke();
  ctx.restore();
}

function ultFrame() {
  return 'ult_idle';   // 只用静止形象
}

function drawUlt() {
  const t = ult.t;
  const im = spr(ultFrame());
  if (!im || !im.complete) return;
  const pulse = 0.86 + 0.14 * Math.sin(t * 4);
  // 呼吸感：上下浮动 + 轻微缩放
  const breath = Math.sin(t * 1.9);
  const bobY = breath * 3.0;
  const breathSc = 1 + breath * 0.012;
  const sc = 0.82 * breathSc;            // 高度约 138px，明显大于 Boss
  const w = im.width * sc, h = im.height * sc;
  const x = player.x, y = player.y + 4;

  ctx.save();
  ctx.globalCompositeOperation = 'source-over';
  // 光晕
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  const g = ctx.createRadialGradient(x, y - h * 0.55, 8, x, y - h * 0.55, h * 0.85);
  g.addColorStop(0, `rgba(255,206,110,${0.22 * pulse})`);
  g.addColorStop(1, 'rgba(255,170,60,0)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y - h * 0.55, h * 0.85 * (1 + breath * 0.02), 0, Math.PI * 2); ctx.fill();
  ctx.restore();
  // 巨像本体（沿玩家朝向镜像）
  ctx.globalAlpha = 0.82 * pulse;
  ctx.translate(x, y);
  if (player.facing > 0) ctx.scale(-1, 1);   // 贴图朝左，向右时镜像
  ctx.drawImage(im, -w / 2, -h, w, h);
  ctx.restore();
}

function drawBoss() {
  if (!boss.alive && !boss.dead) return;
  const t = boss.t;
  const bob = Math.sin(t * 2.2) * 1.4;
  const x = boss.x, y = boss.y + bob;
  const enraged = boss.enraged;

  if (boss.dead) {
    const k = Math.max(0, boss.deadT / 1.1);
    ctx.save();
    ctx.globalAlpha = k;
    ctx.translate(x, y);
    ctx.scale(1 + (1 - k) * 0.4, 1 + (1 - k) * 0.4);
    drawSprite('enemy_brute_idle_0', 0, 0, false, true, 0, 1);
    ctx.restore();
    return;
  }

  // 影子 / 光环
  ctx.save();
  const g = ctx.createRadialGradient(x, y - 50, 6, x, y - 50, 74);
  g.addColorStop(0, enraged ? 'rgba(255,70,110,0.30)' : 'rgba(180,60,90,0.22)');
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y - 50, 74, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // 本体：放大版的精英机器人 + 头冠符文
  ctx.save();
  ctx.translate(x, y);
  if (boss.facing < 0) ctx.scale(-1, 1);
  const im = spr('enemy_brute_idle_0');
  if (im && im.complete) {
    const sc = 2;   // 整数倍缩放，保持像素锐利
    ctx.save();
    if (boss.hitT > 0) ctx.filter = 'brightness(2.4) saturate(0.5)';
    ctx.drawImage(im, -im.width * sc / 2, -im.height * sc, im.width * sc, im.height * sc);
    ctx.restore();
  }
  // 背上悬浮的符阵
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = 0.5 + 0.2 * Math.sin(t * 6);
  ctx.strokeStyle = enraged ? '#ff8095' : '#ffd08a';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(0, -74, 15 + Math.sin(t * 3) * 2, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, -74, 9, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}

function drawPlatforms() {
  // 平台是建筑屋顶/雨棚的一部分，视觉由建筑贴图提供，这里不再单独绘制
}

function drawForeground() {
  // 贴着画面最底部，放大 + 剪影，不挡角色
  const y0 = H - 20;
  for (const f of FOREGROUND) {
    if (f.x > camX + W + 40 || f.x + 140 < camX - 40) continue;
    const im = spr('fg_' + f.kind);
    if (!im || !im.complete) continue;
    ctx.globalAlpha = 1;
    ctx.drawImage(im, Math.round(f.x), H - im.height + 4);
  }
}

function drawLights() {
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  for (const L of LIGHTS) {
    let k = 0.75 + 0.25 * Math.sin(clock * L.sp + L.ph);
    if (Math.sin(clock * 0.9 + L.ph * 3) > 0.985) k *= 0.35;
    const r = L.r * (0.92 + 0.08 * Math.sin(clock * L.sp * 1.7 + L.ph));
    const g = ctx.createRadialGradient(L.x, L.y, 2, L.x, L.y, r);
    g.addColorStop(0, `rgba(${L.col[0]},${L.col[1]},${L.col[2]},${(0.22 * k * L.amp * 4).toFixed(3)})`);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(L.x, L.y, r, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
}

function updateRain(dt) {
  if (dt <= 0) return;
  // 时停：雨变慢；法天象地 + 时停：雨完全静止
  const s = ts.active ? (ult.active ? 0 : 0.22) : 1;
  if (s <= 0) return;
  const rdt = dt * s;
  const TARGET = 160, RATE = 220;
  rainAccum += rdt * RATE;
  while (rainAccum >= 1) {
    rainAccum -= 1;
    if (rain.length < TARGET) rain.push(newDrop(false, camX));
  }
  for (let i = rain.length - 1; i >= 0; i--) {
    const d = rain[i];
    d.x += d.vx * rdt; d.y += d.vy * rdt;
    if (d.y > H + 12 || d.x < camX - 160 || d.x > camX + W + 160) rain.splice(i, 1);
  }
}

function drawRain(dt) {
  ctx.save(); ctx.strokeStyle = '#bcd9ff'; ctx.lineWidth = 1;
  for (const d of rain) {
    const x = d.x - camX;
    ctx.globalAlpha = d.a;
    ctx.beginPath(); ctx.moveTo(x, d.y); ctx.lineTo(x + d.vx * 0.02, d.y + d.len); ctx.stroke();
  }
  ctx.restore();
}

function drawSteam(dt) {
  ctx.save();
  for (let i = steam.length - 1; i >= 0; i--) {
    const s = steam[i];
    s.x += s.vx * dt; s.y += s.vy * dt; s.life -= dt; s.r += dt * 6;
    if (s.life <= 0) { steam.splice(i, 1); continue; }
    ctx.globalAlpha = Math.max(0, s.life / s.max) * 0.16;
    ctx.fillStyle = '#c9c2d6';
    ctx.beginPath(); ctx.arc(s.x - camX, s.y, s.r, 0, Math.PI * 2); ctx.fill();
  }
  ctx.restore();
  if (Math.random() < 0.35) {
    steam.push({ x: 596 + (Math.random() - 0.5) * 8, y: GROUND - 6, vx: 6 + Math.random() * 8,
      vy: -16 - Math.random() * 10, r: 2 + Math.random() * 2, life: 1.6, max: 1.6 });
  }
}

function drawMotes(dt) {
  ctx.save();
  for (const m of motes) {
    m.y += m.vy * dt; m.x += m.vx * dt + Math.sin(clock + m.y * 0.05) * 0.2;
    if (m.y < -4) { m.y = GROUND - 10; m.x = Math.random() * W; }
    ctx.globalAlpha = m.a * (0.6 + 0.4 * Math.sin(clock * 2 + m.x));
    ctx.fillStyle = '#ffd9a0';
    ctx.fillRect(m.x, m.y, m.r, m.r);
  }
  ctx.restore();
}

function drawCharms() {
  for (const c of charms) {
    const k = c.life / c.max;
    ctx.save();
    ctx.translate(c.x, c.y);
    ctx.rotate(c.rot);
    ctx.globalAlpha = Math.min(1, k * 1.6);
    ctx.fillStyle = '#efe6cc';
    ctx.fillRect(-c.w / 2, -c.h / 2, c.w, c.h);
    ctx.fillStyle = '#b02030';
    ctx.fillRect(-1, -c.h / 2 + 1, 2, c.h - 2);
    ctx.fillRect(-c.w / 2 + 1, -1, c.w - 2, 1);
    ctx.restore();
  }
  ctx.globalAlpha = 1;
}

function makeTalisman() {
  // hollow (镂空) talisman: no paper fill, only ink strokes + a rough wavy border
  const TW = 56, TH = 108;
  const c = document.createElement('canvas');
  c.width = TW; c.height = TH;
  const g = c.getContext('2d');
  g.clearRect(0, 0, TW, TH);

  // rough, hand-drawn border (not a straight rectangle)
  g.strokeStyle = 'rgba(150,26,38,0.95)';
  g.lineWidth = 2.2;
  g.lineCap = 'round';
  g.beginPath();
  const wob = (i) => Math.sin(i * 1.7) * 1.4;
  g.moveTo(3 + wob(0), 4);
  for (let x = 3; x <= TW - 3; x += 6) g.lineTo(x + wob(x), 4 + wob(x * 0.3));
  for (let y = 4; y <= TH - 4; y += 6) g.lineTo(TW - 3 + wob(y), y + wob(y * 0.3));
  for (let x = TW - 3; x >= 3; x -= 6) g.lineTo(x + wob(x), TH - 4 + wob(x * 0.4));
  for (let y = TH - 4; y >= 4; y -= 6) g.lineTo(3 + wob(y), y + wob(y * 0.5));
  g.closePath();
  g.stroke();

  // wild brush characters: each glyph leans differently, ink bleeds asymmetrically
  const draw = (ch, x, y, rot, sc) => {
    g.save();
    g.translate(x, y);
    g.rotate(rot);
    g.scale(sc, sc * 1.06);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.font = '600 42px "STXingkai","KaiTi","楷体",serif';
    g.fillStyle = 'rgba(138,18,30,0.96)';
    g.fillText(ch, 0, 0);
    // bleed: offset copies at low alpha thicken the stroke unevenly
    g.globalAlpha = 0.4;
    g.fillText(ch, 1.2, 0.8);
    g.globalAlpha = 0.25;
    g.fillText(ch, -1.1, 1.1);
    g.restore();
  };
  draw('退', 27, 32, -0.13, 1.0);
  draw('散', 28, 76, -0.05, 1.02);

  // one long sweeping stroke tying the two glyphs together (大笔一挥)
  g.strokeStyle = 'rgba(140,18,30,0.55)';
  g.lineCap = 'round';
  const seg = [[8, 14, 46, 26, 2.6], [38, 24, 12, 60, 1.9], [14, 58, 50, 96, 1.3]];
  for (const [x0, y0, x1, y1, w] of seg) {
    g.lineWidth = w;
    g.beginPath();
    g.moveTo(x0, y0);
    g.quadraticCurveTo((x0 + x1) / 2 + 6, (y0 + y1) / 2 - 4, x1, y1);
    g.stroke();
  }
  // ink splatter
  for (let i = 0; i < 16; i++) {
    g.fillStyle = 'rgba(130,16,28,' + (0.25 + Math.random() * 0.5).toFixed(2) + ')';
    g.beginPath();
    g.arc(2 + Math.random() * (TW - 4), 2 + Math.random() * (TH - 4), Math.random() * 1.4, 0, 7);
    g.fill();
  }
  return c;
}

function drawWords() {
  const tex = IMG.talisman;
  if (!tex || !tex.complete) return;
  const TW = tex.width, TH = tex.height;    // 88 x 132
  const BASE = 0.50;                        // 回到上一版尺寸：约 44 x 66 世界像素
  const SLICES = 12;                    // 132 / 12 = 11，整除，避免行重复采样

  for (const w of words) {
    const k = w.t / w.life;
    // 30% 起开始自下而上燃烧；用 clip 直接裁掉烧过的部分（不依赖像素擦除，绝无残留）
    const burn = k < 0.435 ? 0 : (k - 0.435) / 0.565;
    let front = TH;
    if (burn > 0) {
      front = TH * (1 - burn);
      if (!w.nz) w.nz = Array.from({ length: TW }, () => Math.random() * 6 - 3);
    }

    const sc = BASE;
    const floatY = w.y - 26 * k + Math.sin(w.t * 6) * 2;
    const sway = Math.sin(w.t * 3.4) * 0.05;

    ctx.save();
    ctx.globalAlpha = Math.min(1, k * 18) * (k > 0.94 ? (1 - (k - 0.94) / 0.06) : 1);
    ctx.translate(w.x, floatY);
    ctx.rotate(sway);
    ctx.scale(sc, sc);
    const sh = Math.floor(TH / SLICES);
    const avgCut = front;
    // 整张符纸统一裁剪到火线以上：任何像素都不可能画到火线下方
    if (avgCut < TH) {
      ctx.beginPath();
      ctx.rect(-TW / 2 - 24, -TH - 8, TW + 48, avgCut + TH + 8);
      ctx.clip();
    }
    for (let i = 0; i < SLICES; i++) {
      const sy = i * sh;
      const shh = (i === SLICES - 1) ? (TH - sy) : sh;
      if (sy >= avgCut) break;                       // 整片已烧掉
      const off = Math.sin(w.t * 11 - i * 0.7) * (0.5 + i * 0.05);
      // 每片按该片的火线裁切（含同一套噪声，边缘才自然）
      const col = Math.max(0, Math.min(TW - 1, Math.round(TW / 2)));
      const cut = avgCut + (w.nz ? (w.nz[col] || 0) : 0);
      const hh2 = Math.max(0, Math.min(shh, cut - sy));
      if (hh2 <= 0) continue;
      ctx.drawImage(tex, 0, sy, TW, hh2, -TW / 2 + off, -TH / 2 + sy, TW, hh2);
      // 火线处的焦边
      if (sy + shh > cut - 2) {
        ctx.fillStyle = 'rgba(30,14,8,0.85)';
        ctx.fillRect(-TW / 2 + off, -TH / 2 + cut - 2, TW, 2);
      }
    }
    ctx.restore();

    // —— 火焰：三层（外焰/内焰/白芯）+ 跳动 + 火星
    if (burn > 0 && burn < 1) {
      const fy = floatY + (front - TH / 2) * sc;
      const halfW = (TW * sc) / 2;
      const fade = 1 - burn * 0.55;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const n = 7;
      for (let i = 0; i < n; i++) {
        const t = i / (n - 1);
        const fx = w.x - halfW + t * halfW * 2;
        // 火焰贴在该列真实的焦边位置（与擦除同步）
        const col = Math.max(0, Math.min(TW - 1, Math.round(t * (TW - 1))));
        const fyc = floatY + (front + w.nz[col] - TH / 2) * sc;
        const flick = 0.6 + 0.4 * Math.sin(w.t * 26 + i * 2.1);
        const hh = (7 + Math.random() * 9) * fade * flick;
        const ww = (2.4 + Math.random() * 1.8) * fade;
        // 外焰（暗橙）
        ctx.fillStyle = 'rgba(255,110,20,' + (0.40 * fade).toFixed(2) + ')';
        ctx.beginPath();
        ctx.ellipse(fx, fyc - hh * 0.45, ww * 1.5, hh, 0, 0, Math.PI * 2);
        ctx.fill();
        // 内焰（亮橙）
        ctx.fillStyle = 'rgba(255,178,60,' + (0.55 * fade).toFixed(2) + ')';
        ctx.beginPath();
        ctx.ellipse(fx, fyc - hh * 0.35, ww * 0.9, hh * 0.7, 0, 0, Math.PI * 2);
        ctx.fill();
        // 白芯（只在火头最旺时）
        if (flick > 0.75) {
          ctx.fillStyle = 'rgba(255,248,214,' + (0.7 * fade).toFixed(2) + ')';
          ctx.beginPath();
          ctx.ellipse(fx, fyc - hh * 0.18, ww * 0.42, hh * 0.34, 0, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      // 火焰底部的橙色辉光
      const glow = ctx.createRadialGradient(w.x, fy, 1, w.x, fy, halfW + 12);
      glow.addColorStop(0, 'rgba(255,150,50,' + (0.32 * fade).toFixed(2) + ')');
      glow.addColorStop(1, 'rgba(255,80,0,0)');
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.ellipse(w.x, fy, halfW + 12, 10 * fade, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // 火星：向上飘并熄灭
      for (let i = 0; i < 2; i++) {
        if (Math.random() > 0.55) continue;
        particles.push({
          x: w.x + (Math.random() - 0.5) * TW * sc, y: fy,
          vx: (Math.random() - 0.5) * 34, vy: -46 - Math.random() * 80,
          life: 0.35 + Math.random() * 0.3, max: 0.65,
          col: Math.random() < 0.5 ? '#ffb347' : '#ffe3a0',
          r: 0.7 + Math.random() * 1.3, g: -30
        });
      }
    }
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}
const BAGUA_BARS = [[1,1,1],[0,1,1],[1,0,1],[0,0,1],[1,1,0],[0,1,0],[1,0,0],[0,0,0]];
function drawAura(au) {
  // 太极八卦环：外圈卦象 + 环心太极，绕身旋转
  const k = au.t / au.life;
  if (k >= 1) return;
  const a = Math.sin(Math.min(1, k * 1.2) * Math.PI) * 0.95;
  const CX = player.x, CY = player.y - 30;
  const R = 40;
  const spin = au.t * 3.0 * au.spin;

  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = a;

  // 光晕
  const gl = ctx.createRadialGradient(CX, CY, 4, CX, CY, R + 12);
  gl.addColorStop(0, 'rgba(120,235,255,0.20)');
  gl.addColorStop(1, 'rgba(120,235,255,0)');
  ctx.fillStyle = gl;
  ctx.beginPath(); ctx.arc(CX, CY, R + 12, 0, Math.PI * 2); ctx.fill();

  ctx.translate(CX, CY);
  ctx.rotate(spin);

  // 外圈
  ctx.strokeStyle = 'rgba(140,240,255,0.92)';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(0, 0, R, 0, Math.PI * 2); ctx.stroke();

  // 八个卦象（三爻，沿圆周切向排布）
  for (let i = 0; i < 8; i++) {
    const ang = -Math.PI / 2 + i * Math.PI / 4;
    const bars = BAGUA_BARS[i];
    ctx.save();
    ctx.rotate(ang + Math.PI / 2);
    ctx.translate(0, -(R - 11));
    for (let q = 0; q < 3; q++) {
      const yy = (q - 1) * 4.2;
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = 'rgba(160,245,255,0.85)';
      ctx.beginPath();
      if (bars[q] || q === 2) {
        ctx.moveTo(-6, yy); ctx.lineTo(6, yy);
      } else {
        ctx.moveTo(-6, yy); ctx.lineTo(-1.6, yy);
        ctx.moveTo(1.6, yy); ctx.lineTo(6, yy);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  // 环心太极（半透明，不遮挡角色）
  const rr = 11;
  ctx.globalAlpha = a * 0.55;
  ctx.fillStyle = 'rgba(240,236,226,0.95)';
  ctx.beginPath(); ctx.arc(0, 0, rr, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(26,22,30,0.95)';
  ctx.beginPath(); ctx.arc(0, 0, rr, -Math.PI / 2, Math.PI / 2); ctx.fill();
  ctx.beginPath(); ctx.arc(0, -rr / 2, rr / 2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(240,236,226,0.95)';
  ctx.beginPath(); ctx.arc(0, rr / 2, rr / 2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(26,22,30,0.95)';
  ctx.beginPath(); ctx.arc(0, -rr / 2, 2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(240,236,226,0.95)';
  ctx.beginPath(); ctx.arc(0, rr / 2, 2, 0, Math.PI * 2); ctx.fill();

  ctx.restore();
}

function drawBagua(b) {
  const k = b.t / b.life;
  if (k >= 1) return;
  const s = 0.62 + k * 1.05;
  const a = Math.sin(Math.min(1, k * 1.25) * Math.PI) * 0.95;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.translate(b.x, b.y);
  ctx.scale(1, 0.42);          // lying flat on the ground -> elliptical
  ctx.rotate(b.spin * k * 2.6);
  ctx.globalAlpha = a * 0.5;
  // 柔光底
  const gl = ctx.createRadialGradient(0, 0, 4, 0, 0, 44 * s);
  gl.addColorStop(0, 'rgba(120,235,255,0.35)');
  gl.addColorStop(1, 'rgba(120,235,255,0)');
  ctx.fillStyle = gl;
  ctx.beginPath(); ctx.arc(0, 0, 44 * s, 0, Math.PI * 2); ctx.fill();
  ctx.globalAlpha = a;
  // 外圈刻度（16 道，长短交替）
  ctx.strokeStyle = 'rgba(150,240,255,0.85)';
  for (let i = 0; i < 16; i++) {
    const ang = i * Math.PI / 8;
    const len = i % 2 ? 4 : 7;
    ctx.lineWidth = i % 2 ? 1 : 1.8;
    ctx.beginPath();
    ctx.moveTo(Math.cos(ang) * (42 * s - len), Math.sin(ang) * (42 * s - len));
    ctx.lineTo(Math.cos(ang) * 42 * s, Math.sin(ang) * 42 * s);
    ctx.stroke();
  }
  // 虚线内圈
  ctx.strokeStyle = 'rgba(150,240,255,0.55)';
  ctx.lineWidth = 1;
  ctx.setLineDash([4, 5]);
  ctx.beginPath(); ctx.arc(0, 0, 33 * s, 0, Math.PI * 2); ctx.stroke();
  ctx.setLineDash([]);
  ctx.strokeStyle = 'rgba(120,235,255,0.95)';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(0, 0, 36 * s, 0, Math.PI * 2); ctx.stroke();
  ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(0, 0, 27 * s, 0, Math.PI * 2); ctx.stroke();
  for (let i = 0; i < 8; i++) {
    ctx.save();
    ctx.rotate(i * Math.PI / 4);
    const bars = BAGUA_BARS[i];
    for (let q = 0; q < 3; q++) {
      const rr = (27 + q * 2.6) * s;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      if (bars[q]) { ctx.moveTo(-4.5, -rr); ctx.lineTo(4.5, -rr); }
      else {
        ctx.moveTo(-4.5, -rr); ctx.lineTo(-1.4, -rr);
        ctx.moveTo(1.4, -rr); ctx.lineTo(4.5, -rr);
      }
      ctx.stroke();
    }
    ctx.restore();
  }
  // taiji core
  ctx.fillStyle = 'rgba(205,250,255,0.95)';
  ctx.beginPath(); ctx.arc(0, 0, 7.5 * s, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(8,18,38,0.92)';
  ctx.beginPath(); ctx.arc(0, 0, 7.5 * s, 0, Math.PI); ctx.fill();
  ctx.beginPath(); ctx.arc(-3.7 * s, 0, 3.7 * s, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(205,250,255,0.95)';
  ctx.beginPath(); ctx.arc(3.7 * s, 0, 3.7 * s, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

function drawPlayer() {
  const im = spr(heroFrame());
  if (!im || !im.complete) return;
  const blink = player.blink && player.iframes > 0 && Math.floor(player.iframes * 20) % 2 === 0;
  if (player.iframes <= 0) player.blink = false;
  if (blink) return;
  const bob = (player.onGround && Math.abs(player.vx) > 40)
    ? Math.sin(player.runPhase * Math.PI) * 1.6 : 0;
  ctx.save();
  ctx.translate(Math.round(player.x), Math.round(player.y + bob));
  ctx.rotate(player.lean);
  ctx.scale(2 - player.squash, player.squash);
  if (player.facing < 0) ctx.scale(-1, 1);
  ctx.drawImage(im, -im.width / 2, -im.height);
  ctx.restore();
}

function drawHUD() {
  document.body.classList.toggle('ult-ready', ultReady && !ult.active);
  // 大招：金色巨像血条（左上角，小尺寸）
  if (ult.active) {
    const w = 150, hh = 7, x = 16, y = 52;
    ctx.save();
    ctx.fillStyle = 'rgba(10,6,16,0.72)';
    ctx.fillRect(x - 2, y - 2, w + 4, hh + 4);
    ctx.fillStyle = 'rgba(255,200,110,0.20)';
    ctx.fillRect(x, y, w, hh);
    const k = Math.max(0, ult.hp / ult.maxHp);
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, '#ffd27a');
    grad.addColorStop(1, '#fff2c8');
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w * k, hh);
    ctx.fillStyle = '#ffe9b8';
    ctx.font = 'bold 7px monospace';
    ctx.fillText('法天象地', x, y - 5);
    ctx.restore();
  } else if (ultReady && !IS_TOUCH) {   // 手机端有按钮，不再显示文字提示
    ctx.save();
    ctx.fillStyle = 'rgba(255,214,130,0.9)';
    ctx.font = 'bold 10px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('法天象地 · 就绪（U）', W / 2, 24 + Math.sin(clock * 5) * 1.5);
    ctx.textAlign = 'left';
    ctx.restore();
  }
  if (boss.alive && !boss.dead) {
    const w = 240, x = (W - w) / 2, y = 40;
    ctx.save();
    ctx.fillStyle = 'rgba(10,6,16,0.8)';
    ctx.fillRect(x - 3, y - 3, w + 6, 16);
    ctx.fillStyle = 'rgba(255,90,110,0.25)';
    ctx.fillRect(x, y, w, 10);
    const k = Math.max(0, boss.hp / boss.maxHp);
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, '#ff5a6e');
    grad.addColorStop(1, boss.enraged ? '#ffd27a' : '#ff9aa6');
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w * k, 10);
    ctx.fillStyle = '#f2eee6';
    ctx.font = 'bold 9px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('关 底 · 镇 守 者', W / 2, y - 8);
    ctx.textAlign = 'left';
    ctx.restore();
  }
  if (gameState === 'title') return;
  const hx = 12, hy = 12;
  ctx.fillStyle = player.hp > 0 ? '#ff4a6a' : '#3a3242';
  ctx.beginPath();
  ctx.moveTo(hx + 7, hy + 14);
  ctx.bezierCurveTo(hx - 3, hy + 6, hx + 2, hy - 2, hx + 7, hy + 4);
  ctx.bezierCurveTo(hx + 12, hy - 2, hx + 17, hy + 6, hx + 7, hy + 14);
  ctx.fill();
  ctx.font = '9px monospace';
  ctx.fillStyle = '#8f8a9c';

  const bx = 12, by = 34, bw = 90, bh = 6;
  ctx.fillStyle = '#221c2e'; ctx.fillRect(bx, by, bw, bh);
  const tsMax = tsCap();
  const ratio = Math.max(0, Math.min(1, ts.t / tsMax));
  ctx.fillStyle = ts.active ? '#bfe9ff' : (ts.cd > 0 ? '#4a4460' : '#8ef4ff');
  ctx.fillRect(bx, by, bw * Math.max(0, Math.min(1, ratio)), bh);
  ctx.strokeStyle = '#4a4460'; ctx.strokeRect(bx + 0.5, by + 0.5, bw - 1, bh - 1);
  ctx.fillStyle = ts.active ? '#bfe9ff' : '#6f6880';
  ctx.fillText(ts.active ? (IS_TOUCH ? '时停中' : '时停中 · 再按结束')
      : (ts.t < tsMax - 0.05 ? '充能…' : (IS_TOUCH ? '' : '时停 空格')), bx + bw + 6, by + 6);

  ctx.textAlign = 'right';
  ctx.fillStyle = '#ffd9a0';
  const alive = enemies.filter(e => !e.dead).length;
  ctx.fillText(waveIndex >= 0 ? WAVES[waveIndex].name : '', W - 12, 20);
  ctx.fillStyle = '#8fe9ff';
  ctx.fillText(alive ? `剩余 ${alive}` : '', W - 12, 34);
  ctx.textAlign = 'left';
}

function drawOverlay() {
  if (IS_TOUCH) {
    const hide = gameState === 'win';
    const t = document.getElementById('touch');
    const u = document.getElementById('btn-ult');
    if (t) t.style.display = hide ? 'none' : '';
    if (u) u.style.display = hide ? 'none' : '';
  }
  if (gameState === 'title') {
    ctx.fillStyle = 'rgba(8,6,14,0.74)'; ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#f2eee6'; ctx.font = 'bold 26px monospace';
    ctx.fillText('道 士 - 零', W / 2, 108);
    ctx.font = '11px monospace'; ctx.fillStyle = '#8fe9ff';
    if (IS_TOUCH) {
      ctx.fillText('左下摇杆 移动          右下「跳」跳跃（可二段跳）', W / 2, 154);
      ctx.fillText('「斩」攻击（可弹反）   「移」移形换影   「停」时停   「法」大招', W / 2, 172);
    } else {
      ctx.fillText('移动 ← → / A D      跳跃 K（二段跳）', W / 2, 154);
      ctx.fillText('攻击 J（可弹反子弹）      移形换影 L      时停 空格', W / 2, 172);
    }
    ctx.fillStyle = '#ffd9a0';
    ctx.font = '10px monospace';
    ctx.fillText('（退散 10 个敌人试试）', W / 2, 196);
    ctx.fillStyle = '#6f6880';
    ctx.fillText(IS_TOUCH ? '点击画面开始' : '按 Enter 或 点击画面开始', W / 2, 224);
    ctx.textAlign = 'left';
  } else if (gameState === 'win') {
    ctx.fillStyle = 'rgba(8,6,14,0.74)'; ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center';
    const tv = spr('txt_victory');
    if (tv && tv.complete) {
      const tw = 600, th = tv.height * tw / tv.width;
      ctx.drawImage(tv, W / 2 - tw / 2, 70, tw, th);
    }
    ctx.font = '12px monospace'; ctx.fillStyle = '#f2eee6';
    ctx.fillText('giao！', W / 2, 300);
    ctx.fillStyle = '#ffd9a0';
    ctx.fillText(IS_TOUCH ? '点击画面 / 重来按钮' : '按 R 再来一局', W / 2, 326);
    ctx.textAlign = 'left';
  } else if (dialogT >= 0) {
    const a = Math.min(1, dialogT * 6);
    ctx.fillStyle = `rgba(6,5,10,${0.62 * a})`;
    ctx.fillRect(0, 0, W, H);
    const bw = 300, bh = 78, bx = (W - bw) / 2, by = H / 2 - bh / 2;
    ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(20,16,24,0.96)';
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = '#ffd27a'; ctx.lineWidth = 2;
    ctx.strokeRect(bx + 1, by + 1, bw - 2, bh - 2);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffe9b8'; ctx.font = 'bold 13px monospace';
    ctx.fillText('传说级｜回满所有血量的药包', W / 2, by + 30);
    ctx.fillStyle = '#b9b2c8'; ctx.font = '11px monospace';
    ctx.fillText('但因为你只有一滴血所以并没有什么用', W / 2, by + 52);
    // 缓慢闪烁的继续提示
    ctx.globalAlpha = a * (0.35 + 0.45 * (0.5 + 0.5 * Math.sin(dialogT * 3.2)));
    ctx.fillStyle = '#cfc6dc'; ctx.font = '10px monospace';
    ctx.fillText(IS_TOUCH ? '点击继续' : '按任意键继续', W / 2, by + bh + 18);
    ctx.globalAlpha = a;
    ctx.globalAlpha = 1;
    ctx.textAlign = 'left';
  } else if (player.dead) {
    ctx.fillStyle = 'rgba(40,4,12,0.62)'; ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center';
    const td = spr('txt_death');
    if (td && td.complete) {
      const dw = 380, dh = td.height * dw / td.width;
      ctx.drawImage(td, W / 2 - dw / 2, 168 - dh / 2, dw, dh);
    }
    ctx.fillStyle = '#f2eee6'; ctx.font = '10px monospace';
    ctx.fillText(IS_TOUCH ? '点击画面重来' : '按 R 或 Enter 重来', W / 2, 238);
    ctx.textAlign = 'left';
  }
}

function render(dt) {
  ctx.filter = 'none';                    // 防御：上帧若异常残留滤镜会拖垮整屏
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = '#07050c'; ctx.fillRect(0, 0, W, H);

  const sx = shake.t > 0 ? (Math.random() - 0.5) * shake.mag * 2 : 0;
  const sy = shake.t > 0 ? (Math.random() - 0.5) * shake.mag * 2 : 0;
  const z = 1 + zoomPunch + (ts.active ? 0.012 : 0);

  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.scale(z, z);
  ctx.translate(-W / 2 + sx, -H / 2 + sy);

  ctx.restore();      // 背景在屏幕空间做视差，不跟随世界位移
  drawLevelBg();
  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.scale(z, z);
  ctx.translate(-W / 2 + sx, -H / 2 + sy);
  ctx.translate(-Math.round(camX), 0);
  drawPlatforms();
  drawGate();
  if (pack) {
    const pu = 0.75 + 0.25 * Math.sin(pack.t * 5);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    const gy = pack.y - 8;
    const g = ctx.createRadialGradient(pack.x, gy, 2, pack.x, gy, 34);
    g.addColorStop(0, `rgba(255,120,140,${0.45 * pu})`);
    g.addColorStop(1, 'rgba(255,80,110,0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(pack.x, gy, 34, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    ctx.save();
    ctx.translate(pack.x, pack.y);        // 底边正好落在屋面上
    ctx.fillStyle = '#f4ece0';
    ctx.fillRect(-9, -16, 18, 16);
    ctx.fillStyle = '#d81e2c';
    ctx.fillRect(-2.5, -14, 5, 12);
    ctx.fillRect(-6, -10, 12, 5);
    ctx.restore();
  }
  drawBoss();

  const sorted = [...enemies].sort((a, b) => a.y - b.y);
  for (const e of sorted) {
    if (!e.dead) continue;
    const k = Math.max(0, e.deathT / 0.62);
    if (e.hitT > 0) {
      // frozen hit frame: white flash + recoil tilt
      ctx.globalAlpha = 1;
      drawSprite(botFrame(e), e.x, e.y, e.facing < 0, true, e.vx > 0 ? -0.35 : 0.35);
    } else {
      ctx.globalAlpha = k * 0.9;
      drawSprite(botFrame(e), e.x, e.y, e.facing < 0, false, 0, 0.85 + 0.15 * k);
    }
    ctx.globalAlpha = 1;
  }
  for (const e of sorted) {
    if (e.dead) continue;
    shadow(e.x, e.y, e.w + 10);
    drawSprite(botFrame(e), e.x, e.y, e.facing < 0, false);
    if (e.state === 'windup' || e.state === 'aim') {
      ctx.strokeStyle = 'rgba(255,90,110,0.75)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(e.x, e.y - e.h / 2, 24, 0, Math.PI * 2); ctx.stroke();
    }
  }

  for (const b of bagua) drawBagua(b);
  for (const au of auras) drawAura(au);
  // —— 拖尾：平时彩色残影；时停时发光金色（时停时改到滤镜层之上绘制）
  const frameKey = heroFrame();
  for (const g of ghosts) {
    if (ts.active) continue;
    const k = 1 - g.t / g.life;
    if (g.ts) {
      const gold = ghostSprite(frameKey, 0, true);
      if (!gold) continue;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);
      // 外发光：放大一圈的低透明度金影
      ctx.save();
      ctx.globalAlpha = 0.16 * k;
      ctx.scale(1.22, 1.22);
      ctx.drawImage(gold, -gold.width / 2, -gold.height);
      ctx.restore();
      // 本体
      ctx.globalAlpha = 0.34 * k;
      ctx.drawImage(gold, -gold.width / 2, -gold.height);
      ctx.restore();
    } else {
      const im = ghostSprite(frameKey, g.hue, false);
      if (!im) continue;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.34 * k;
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);
      ctx.drawImage(im, -im.width / 2, -im.height);
      ctx.restore();
    }
  }
  if (ult.active) drawUlt();
  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }


  for (const s of slashes) {
    if (s.delay > 0) continue;
    const f = Math.min(2, Math.floor((s.t / s.dur) * 3));
    const im = spr(`fx_slash_${f}`);
    if (im && im.complete) {
      ctx.save();
      ctx.globalAlpha = 0.95 * (1 - s.t / s.dur) + 0.05;
      ctx.translate(s.x, s.y);
      if (s.flip) ctx.scale(-1, 1);
      ctx.scale(s.scale, s.scale);
      ctx.rotate((s.flip ? -1 : 1) * (s.t / s.dur) * 0.5);
      ctx.drawImage(im, -im.width / 2, -im.height / 2);
      ctx.restore();
    }
  }

  for (const p of projectiles) {
    if (p.noParry) {
      // 黑弹：外圈品红光环 + 黑色实心，和红弹明显区分
      ctx.save();
      ctx.globalAlpha = 0.55;
      ctx.strokeStyle = '#ff2e7a'; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r + 3 + Math.sin(clock * 18) * 1.2, 0, Math.PI * 2); ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.fillStyle = '#0a0610';
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = 'rgba(255,46,122,0.55)';
      ctx.beginPath(); ctx.arc(p.x, p.y, 1.4, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      continue;
    }
    ctx.save();
    ctx.fillStyle = p.col; ctx.globalAlpha = 0.35;
    ctx.beginPath(); ctx.arc(p.x, p.y, p.r * 3, 0, Math.PI * 2); ctx.fill();
    ctx.globalAlpha = 1;
    ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
    if (p.own === 'player') {
      ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(p.x - p.vx * 0.02, p.y - p.vy * 0.02);
      ctx.lineTo(p.x, p.y); ctx.stroke();
    }
    ctx.restore();
  }

  for (const p of particles) {
    ctx.globalAlpha = Math.max(0, p.life / p.max);
    ctx.fillStyle = p.col;
    ctx.fillRect(p.x - p.r, p.y - p.r, p.r * 2, p.r * 2);
  }
  ctx.globalAlpha = 1;

  for (const r of rings) {
    const k = 1 - r.life / r.max;
    ctx.globalAlpha = (1 - k) * 0.8;
    ctx.strokeStyle = r.col; ctx.lineWidth = r.w;
    ctx.beginPath(); ctx.arc(r.x, r.y, r.r0 + (r.r1 - r.r0) * k, 0, Math.PI * 2); ctx.stroke();
  }
  ctx.globalAlpha = 1;

  drawCharms();


  // 前景栏杆已移除

  ctx.restore();

  if (ts.active) {
    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    ctx.fillStyle = 'rgba(120,175,255,0.72)';
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
    ctx.save();
    ctx.globalAlpha = 0.10; ctx.fillStyle = '#000';
    for (let y = 0; y < H; y += 3) ctx.fillRect(0, y, W, 1);
    ctx.restore();
    const k = Math.min(1, ts.ring / 0.55);
    if (k < 1) {
      ctx.save();
      ctx.globalAlpha = (1 - k) * 0.9; ctx.strokeStyle = '#dff0ff'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(player.x, player.y - 26, 10 + 260 * k, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }
    // 时停时：金色拖尾与主角都画在滤镜层之上，保持原本亮度
    ctx.save();
    ctx.translate(W / 2, H / 2);
    ctx.scale(z, z);
    ctx.translate(-W / 2 + sx, -H / 2 + sy);
    ctx.translate(-Math.round(camX), 0);
    for (const g of ghosts) {
      const k2 = 1 - g.t / g.life;
      if (!g.ts) continue;
      const gold = ghostSprite(heroFrame(), 0, true);
      if (!gold) continue;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.34 * k2;
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);
      ctx.drawImage(gold, -gold.width / 2, -gold.height);
      ctx.restore();
    }
    ctx.restore();
    if (!player.dead) {
      ctx.save();
      ctx.translate(W / 2, H / 2);
      ctx.scale(z, z);
      ctx.translate(-W / 2 + sx, -H / 2 + sy);
      ctx.translate(-Math.round(camX), 0);
      drawPlayer();
      ctx.restore();
    }
    ctx.save();
    ctx.globalAlpha = 0.85; ctx.fillStyle = '#dff0ff'; ctx.font = 'bold 12px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('时 停', W / 2, 60 + Math.sin(clock * 6) * 2);
    ctx.textAlign = 'left';
    ctx.restore();
  }

  const g = ctx.createRadialGradient(W / 2, H / 2, 140, W / 2, H / 2, 380);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, 'rgba(0,0,0,0.58)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

  if (flash > 0) {
    ctx.globalAlpha = flash * 0.5; ctx.fillStyle = '#ffd9e0';
    ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
  }
  ctx.save();
  ctx.translate(-Math.round(camX), 0);
  drawForeground();
  ctx.restore();
  // 天气用屏幕坐标绘制：整屏都在下雨，不随镜头移动
  drawSteam(ts.active ? 0 : dt);
  drawMotes(ts.active ? 0 : dt);
  drawRain(ts.active ? 0 : dt);

  ctx.save();
  ctx.translate(-Math.round(camX), 0);   // 符咒用世界坐标
  drawWords();                            // 画在闪白之上，出现即可见
  ctx.restore();
  drawHUD();
  drawOverlay();

}

/* ------------------------------------------------------------------ loop */
let acc = 0, last = performance.now();

function update(dt) {
  clock += dt;
  if (gameState === 'title') {
    if (pressed('start') || pressed('attack') || pressed('jump')) startGame();
    return;
  }
  if (pressed('restart') || (player.dead && pressed('start'))) { startGame(); return; }
  if (gameState === 'win') {
    winT += dt;
    // 胜利后：震屏/闪白/镜头推镜正常衰减，否则会一直抖
    flash = Math.max(0, flash - dt * 3);
    zoomPunch *= Math.pow(0.02, dt);
    if (shake.t > 0) { shake.t -= dt; shake.mag *= Math.pow(0.02, dt); }
    if (shake.t <= 0) shake.mag = 0;
    // 残余敌人正常退散（不冻结画面，特效继续播放）
    for (let i = enemies.length - 1; i >= 0; i--) {
      const e = enemies[i];
      if (!e.dead) {
        e.dead = true; e.deathT = 0.62; e.hitT = 0.14;
        banishWord(e.x, e.y - e.h / 2);
        puff(e.x, e.y - e.h / 2, 14, '#ffd9a0', 220, 0.5);
        charm(e.x, e.y - e.h / 2, 3, 90, 130);
        ring(e.x, e.y - e.h / 2, 4, 40, '#ffe0b0', 0.35, 2);
      }
      e.deathT -= dt; e.hitT = Math.max(0, e.hitT - dt);
      if (e.hitT <= 0) { e.x += e.vx * dt; e.vx *= Math.pow(0.02, dt); }
      if (e.deathT <= 0) enemies.splice(i, 1);
    }
    // 粒子 / 符纸 / 光环 / 刀光 / 残影 继续演算
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i];
      p.life -= dt; p.vy += p.g * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.life <= 0) particles.splice(i, 1);
    }
    for (let i = charms.length - 1; i >= 0; i--) {
      const c = charms[i];
      c.life -= dt; c.vy += 260 * dt; c.x += c.vx * dt; c.y += c.vy * dt; c.rot += c.vr * dt;
      if (c.life <= 0) charms.splice(i, 1);
    }
    for (let i = words.length - 1; i >= 0; i--) {
      words[i].t += dt;
      if (words[i].t >= words[i].life) words.splice(i, 1);
    }
    for (let i = rings.length - 1; i >= 0; i--) {
      rings[i].life -= dt;
      if (rings[i].life <= 0) rings.splice(i, 1);
    }
    for (let i = slashes.length - 1; i >= 0; i--) {
      const sl = slashes[i];
      if (sl.delay > 0) { sl.delay -= dt; continue; }
      sl.t += dt;
      if (sl.t >= sl.dur) slashes.splice(i, 1);
    }
    for (let i = ghosts.length - 1; i >= 0; i--) {
      ghosts[i].t += dt;
      if (ghosts[i].t >= ghosts[i].life) ghosts.splice(i, 1);
    }
    for (let i = bagua.length - 1; i >= 0; i--) {
      bagua[i].t += dt;
      if (bagua[i].t >= bagua[i].life) bagua.splice(i, 1);
    }
    for (let i = auras.length - 1; i >= 0; i--) {
      auras[i].t += dt;
      if (auras[i].t >= auras[i].life) auras.splice(i, 1);
    }
    updateCamera(dt);
    updateRain(dt);
    return;
  }
  if (hitstop > 0) { hitstop -= dt; return; }

  flash = Math.max(0, flash - dt * 3);
  if (player.dead) deathT += dt;
  zoomPunch *= Math.pow(0.02, dt);
  if (shake.t > 0) { shake.t -= dt; shake.mag *= Math.pow(0.02, dt); }

  if (dialogT >= 0) {
    dialogT += dt;
    if (dialogT > 0.35 && (pressed('attack') || pressed('jump') || pressed('start') || pressed('restart'))) {
      dialogT = -1;
    }
    return;
  }

  if (pack) {
    pack.t += dt;
    if (!player.dead && Math.abs(player.x - pack.x) < 30 && Math.abs((player.y - 30) - pack.y) < 64) {
      pack = null;
      dialogT = 0;                 // 触发弹窗并暂停
      flash = Math.max(flash, 0.4);
      for (let i = 0; i < 16; i++) puff(player.x, player.y - 30, 1, '#ff8fa0', 160, 0.6);
    }
  }

  updateRain(dt);
  updateTimeStop(dt);
  const worldDt = dt * (ts.active ? (ult.active ? 0 : 0.22) : 1);

  updatePlayer(dt);
  updateUlt(dt);
  if (pressed('ult')) tryUlt();
  updateCamera(dt);
  updateEnemies(worldDt);
  updateBoss(worldDt);
  updateProjectiles(worldDt);
  updateWaves(dt);

  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i];
    const s = ts.active ? 0.3 : 1;
    p.life -= dt * s;
    p.vy += p.g * dt * s;
    p.x += p.vx * dt * s; p.y += p.vy * dt * s;
    if (p.life <= 0) particles.splice(i, 1);
  }
  for (let i = charms.length - 1; i >= 0; i--) {
    const c = charms[i];
    c.life -= dt;
    c.vy += 260 * dt;
    c.x += c.vx * dt; c.y += c.vy * dt; c.rot += c.vr * dt;
    if (c.life <= 0) charms.splice(i, 1);
  }
  for (let i = words.length - 1; i >= 0; i--) {
    words[i].t += dt;
    if (words[i].t >= words[i].life) words.splice(i, 1);
  }
  for (let i = bagua.length - 1; i >= 0; i--) {
    bagua[i].t += dt;
    if (bagua[i].t >= bagua[i].life) bagua.splice(i, 1);
  }
  for (let i = auras.length - 1; i >= 0; i--) {
    auras[i].t += dt;
    if (auras[i].t >= auras[i].life) auras.splice(i, 1);
  }
  for (let i = slashes.length - 1; i >= 0; i--) {
    const s = slashes[i];
    if (s.delay > 0) { s.delay -= dt; continue; }
    s.t += dt * (ts.active ? 0.4 : 1);
    if (s.t >= s.dur) slashes.splice(i, 1);
  }
  for (let i = ghosts.length - 1; i >= 0; i--) {
    const g = ghosts[i];
    g.t += dt * (ts.active ? 0.35 : 1);
    if (g.t >= g.life) ghosts.splice(i, 1);
  }
  for (let i = rings.length - 1; i >= 0; i--) {
    rings[i].life -= dt * (ts.active ? 0.5 : 1);
    if (rings[i].life <= 0) rings.splice(i, 1);
  }
}

function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  // 任何单帧异常都不允许打断动画循环（否则整局会永久冻结）
  try {
    acc += dt;
    let guard = 0;
    while (acc >= 1 / 60 && guard < 4) { update(1 / 60); acc -= 1 / 60; guard++; }
    if (acc > 0.5) acc = 0;
    render(dt);
  } catch (e) {
    DBG.errors.push('frame: ' + (e && e.message ? e.message : String(e)));
    if (DBG.errors.length > 20) DBG.errors.shift();
    ctx.filter = 'none';
    try { ctx.restore(); } catch (e2) { }
  }
  requestAnimationFrame(frame);
}

/* ------------------------------------------------------------------ debug */
const DBG = {
  errors: [],
  ready: () => loaded >= toLoad && toLoad > 0,
  start: () => startGame(),
  key: (name, down) => { keys[name] = down; if (down) keys[name + 'Pressed'] = true; },
  state: () => ({
    gameState, wave: waveIndex, hp: player.hp, x: Math.round(player.x), y: Math.round(player.y),
    jumps: player.jumps, onGround: player.onGround, tsActive: ts.active, tsT: +ts.t.toFixed(2),
    landT: +player.landT.toFixed(3), tuckT: +player.tuckT.toFixed(3),
    enemies: enemies.filter(e => !e.dead).length, pstate: player.state,
    proj: projectiles.length, projPlayer: projectiles.filter(p => p.own === 'player').length,
    words: words.length, charms: charms.length, loaded, toLoad
  }),
  hurt: () => hurtPlayer({ x: player.x + 10 }),
  killAll: () => { for (const e of enemies) if (!e.dead) hitEnemy(e, 1, 1); },
  spawn: (t, x) => spawnEnemy(t, x),
  shootAt: (x, y, vx, vy) => projectiles.push({ x, y, vx, vy, r: 3, life: 3, col: '#8ef4ff', own: 'enemy' }),
  attackNow: () => { if (!player.dead) startAttack(); },
  jumpNow: () => tryJump(),
  heroFrame: () => heroFrame(),
  stopNow: () => { if (ts.t < 0.5) ts.t = tsCap(); ts.active = true; ts.cd = 0; ts.ring = 0; },
  step: (sec) => { const dt = 1 / 60; for (let i = 0; i < Math.round(sec * 60); i++) update(dt); render(1 / 60); }
};
window.DBG = DBG;
window.onerror = (m, s, l, c) => { DBG.errors.push(String(m) + ' @' + l + ':' + c); };

/* ---------------- touch controls ---------------- */
let IS_TOUCH = false;
function initTouch() {
  // 混合本（Windows 触屏笔记本）也会报 maxTouchPoints，需配合移动 UA 才判定为触屏，避免桌面误出按键
  const ua = navigator.userAgent;
  const maxTouch = navigator.maxTouchPoints || 0;
  const isTouch = ('ontouchstart' in window) ||
    (maxTouch > 0 && /Android|iPhone|iPad|iPod|Mobile/i.test(ua)) ||
    (maxTouch > 1 && /Macintosh/.test(ua));
  IS_TOUCH = isTouch;
  if (!isTouch) return;
  document.body.classList.add('touch');
  for (const el of document.querySelectorAll('#touch [data-k]')) {
    const k = el.dataset.k;
    const down = e => {
      e.preventDefault();
      if (!keys[k]) keys[k + 'Pressed'] = true;
      keys[k] = true;
      el.classList.add('on');
      audioInit();
      if (gameState === 'title') startGame();
    };
    const up = e => {
      e.preventDefault();
      keys[k] = false;
      el.classList.remove('on');
    };
    el.addEventListener('pointerdown', down);
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('pointerleave', up);
    el.addEventListener('contextmenu', e => e.preventDefault());
  }

  // ---- 虚拟摇杆 ----
  const stick = document.getElementById('stick');
  const knob = document.getElementById('knob');
  let stickId = null;
  const DEAD = 0.30;
  const setStick = (e) => {
    const r = stick.getBoundingClientRect();
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    let dx = e.clientX - cx, dy = e.clientY - cy;
    const max = r.width * 0.34;
    const len = Math.hypot(dx, dy) || 1;
    const k = Math.min(1, len / max);
    knob.style.transform = `translate(${(dx / len) * max * k}px, ${(dy / len) * max * k}px)`;
    const nx = dx / max;
    if (nx < -DEAD && !keys.left) { keys.left = true; keys.leftPressed = true; }
    else if (nx >= -DEAD) keys.left = false;
    if (nx > DEAD && !keys.right) { keys.right = true; keys.rightPressed = true; }
    else if (nx <= DEAD) keys.right = false;
  };
  const releaseStick = () => {
    stickId = null;
    knob.style.transform = 'translate(0px, 0px)';
    keys.left = false; keys.right = false;
  };
  stick.addEventListener('pointerdown', e => {
    e.preventDefault(); stickId = e.pointerId;
    stick.setPointerCapture(e.pointerId);
    audioInit();
    if (gameState === 'title') startGame();
    setStick(e);
  });
  stick.addEventListener('pointermove', e => {
    if (stickId === e.pointerId) { e.preventDefault(); setStick(e); }
  });
  for (const ev of ['pointerup', 'pointercancel']) {
    stick.addEventListener(ev, e => { if (stickId === e.pointerId) { e.preventDefault(); releaseStick(); } });
  }
  stick.addEventListener('contextmenu', e => e.preventDefault());
}

layoutStage();
fitCanvas();
initTouch();
canvas.setAttribute('tabindex', '0');
canvas.addEventListener('click', () => {
  canvas.focus(); audioInit();
  if (gameState === 'title' || player.dead || gameState === 'win') startGame();
});
window.addEventListener('load', () => { layoutStage(); fitCanvas(); canvas.focus(); });
requestAnimationFrame(frame);

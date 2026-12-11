# -*- coding: utf-8 -*-
"""v4: gold ghost without ctx.filter, iOS hides fullscreen btn, robust toggle, bigger controls."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
HTML = os.path.join(ROOT, "game", "index.html")

s = io.open(JS, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    if old not in s:
        sys.exit("anchor missing: " + tag)
    s = s.replace(old, new, 1)
    print("ok:", tag)


# ---------------- 1) 用像素着色替代 ctx.filter（iOS Safari 不支持） ----------------
rep("""  const g2 = c.getContext('2d');
  g2.filter = gold
    ? 'sepia(1) saturate(2.8) brightness(1.5) hue-rotate(-8deg)'      // 金色
    : `hue-rotate(${bucket * (360 / GHOST_BUCKETS)}deg) saturate(1.9) brightness(1.25)`;
  g2.drawImage(src, 0, 0);
  ghostCache.set(ck, c);
  return c;""",
    """  const g2 = c.getContext('2d');
  g2.drawImage(src, 0, 0);
  // iOS Safari 不支持 ctx.filter，改为逐像素着色（各平台一致）
  tintPixels(g2, c.width, c.height, gold ? null : bucket * (360 / GHOST_BUCKETS));
  ghostCache.set(ck, c);
  return c;""",
    "ghostSprite no filter")

rep("function ghostSprite(key, hue, gold) {",
    """function tintPixels(g2, w, h, hueDeg) {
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

function ghostSprite(key, hue, gold) {""",
    "tintPixels")

# ---------------- 2) 全屏键：iOS 隐藏；切换更可靠 ----------------
rep("""function isFullscreen() {
  return !!(document.fullscreenElement || document.webkitFullscreenElement);
}""",
    """let fsWanted = false;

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
  b.style.display = supportsFullscreen() ? '' : 'none';
}""",
    "fullscreen support detect")

rep("""function toggleFullscreen() {
  if (isFullscreen()) {""",
    """function toggleFullscreen() {
  if (isFullscreen() || fsWanted) {""",
    "toggle condition")

rep("""    const exit = document.exitFullscreen || document.webkitExitFullscreen;
    try { if (exit) exit.call(document); } catch (e) {}
    setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 250);
    return;""",
    """    fsWanted = false;
    const exit = document.exitFullscreen || document.webkitExitFullscreen;
    try { if (exit) exit.call(document).catch(() => {}); } catch (e) {}
    setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 250);
    setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 700);
    return;""",
    "exit handling")

rep("""  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  try { if (req) req.call(el, { navigationUI: 'hide' }); } catch (e) {}""",
    """  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  try {
    const pr = req.call(el, { navigationUI: 'hide' });
    if (pr && pr.catch) pr.catch(() => { fsWanted = false; });
    else fsWanted = true;
  } catch (e) { fsWanted = false; }""",
    "enter handling")

rep("""document.addEventListener('fullscreenchange', () => {
  layoutStage(); fitCanvas(); syncFullscreenBtn();
});""",
    """document.addEventListener('fullscreenchange', () => {
  fsWanted = isFullscreen();
  layoutStage(); fitCanvas(); syncFullscreenBtn();
});""",
    "fullscreenchange sync")

# 启动时同步按钮可见性
rep("""setTimeout(() => { try { applyPlatformClasses(); layoutStage(); fitCanvas(); } catch (e) {} }, 0);""",
    """setTimeout(() => { try { applyPlatformClasses(); syncFullscreenVisible(); syncFullscreenBtn(); layoutStage(); fitCanvas(); } catch (e) {} }, 0);""",
    "startup sync")

# ---------------- 3) 按键大小跟随画布缩放 ----------------
rep("""  canvas.style.width = (W * s) + 'px';
  canvas.style.height = (H * s) + 'px';
}""",
    """  canvas.style.width = (W * s) + 'px';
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
}""",
    "control scale follows canvas")

# 旧的按视口缩放的逻辑改成只做 reparent
rep("""    const vh = window.innerHeight || 360;
    const k = Math.min(1, (vh * 0.56) / 206);
    const padEl = document.getElementById('pad-right');
    const stickEl = document.getElementById('stick');
    if (padEl) {
      padEl.style.transform = 'scale(' + k.toFixed(3) + ')';
      padEl.style.transformOrigin = 'bottom right';
    }
    if (stickEl) {
      stickEl.style.transform = 'scale(' + k.toFixed(3) + ')';
      stickEl.style.transformOrigin = 'bottom left';
    }""",
    """    // 具体缩放由 applyControlScale() 按画布比例统一处理""",
    "drop viewport-based scale")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

# -*- coding: utf-8 -*-
"""Android v2: reliable measurement, proportional controls, fullscreen button."""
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


# ---------- 1) 更可靠的测量：Android 优先布局视口，其次 visualViewport ----------
rep("""    if (IS_ANDROID) {
      const vv = window.visualViewport;
      const w = vv ? vv.width : window.innerWidth;
      const h = vv ? vv.height : window.innerHeight;
      return { vw: Math.floor(w) || window.innerWidth, vh: Math.floor(h) || window.innerHeight };
    }""",
    """    if (IS_ANDROID) {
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
    }""",
    "android measure v2")

# ---------- 2) 提示条：用宽高比判断，不依赖 pointer:coarse ----------
rep("""  const showHint = Platform.isWeChat && !Platform.isIOS && rotatedMQ.matches;""",
    """  const portraitNow = window.innerHeight > window.innerWidth;
  const showHint = Platform.isWeChat && !Platform.isIOS && portraitNow;""",
    "hint condition")

# ---------- 3) 按键整体等比缩放（右pad + 摇杆） ----------
rep("""  document.body.classList.toggle('wxhint', showHint);""",
    """  document.body.classList.toggle('wxhint', showHint);

  // Android 小屏：把按键区整体等比缩小，子按钮不会错位重叠
  if (Platform.compactUI()) {
    const vh = window.innerHeight || 360;
    const k = Math.min(1, (vh * 0.46) / 206);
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
    "proportional controls")

# ---------- 4) 启动时应用一次（之前只在 resize 时跑） ----------
rep("""function refitSoon() {
  applyPlatformClasses();""",
    """// 启动即应用（不要等 resize），否则微信提示/按键缩放不生效
setTimeout(() => { try { applyPlatformClasses(); layoutStage(); fitCanvas(); } catch (e) {} }, 0);

function refitSoon() {
  applyPlatformClasses();""",
    "apply at startup")

# ---------- 5) 全屏按钮逻辑 ----------
rep("function refitSoon() {",
    """function enterFullscreen() {
  const el = document.documentElement;
  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  try { if (req) req.call(el, { navigationUI: 'hide' }); } catch (e) {}
  // 安卓 Chrome 支持锁定方向；微信/部分内核会忽略，忽略也不报错
  try {
    const so = (screen.orientation || {});
    if (so.lock) so.lock('landscape').catch(() => {});
  } catch (e) {}
  setTimeout(() => { layoutStage(); fitCanvas(); }, 300);
  setTimeout(() => { layoutStage(); fitCanvas(); }, 900);
}

function refitSoon() {""",
    "fullscreen fn")

io.open(JS, "w", encoding="utf-8").write(s)

# ---------- HTML ----------
h = io.open(HTML, encoding="utf-8").read()

# 全屏按钮（手机端显示）
if 'id="btn-fs"' not in h:
    anchor = '<div id="wxhint"'
    if anchor not in h:
        anchor = '<div id="stage">'
    h = h.replace(anchor, '<button id="btn-fs" aria-label="全屏">⛶</button>\n' + anchor, 1)
    print("ok: fullscreen button markup")

if 'body.touch:not(.android) #btn-fs' not in h:
    css = """  /* ---------------- 全屏按钮（手机） ---------------- */
  #btn-fs { display: none; }
  body.touch #btn-fs {
    display: grid; place-items: center;
    position: fixed; left: 12px; top: max(10px, env(safe-area-inset-top));
    width: 40px; height: 40px; z-index: 12;
    font: 18px/1 sans-serif; color: #cfe9ff;
    background: rgba(16, 12, 24, .72);
    border: 1px solid rgba(120, 220, 250, .55); border-radius: 10px;
    touch-action: none;
  }
  body.touch #btn-fs:active { background: rgba(60, 40, 80, .9); }

"""
    anchor2 = "  /* ---------------- 微信提示 ---------------- */"
    if anchor2 not in h:
        sys.exit("anchor missing: wx hint css")
    h = h.replace(anchor2, css + anchor2, 1)
    print("ok: fullscreen button css")

io.open(HTML, "w", encoding="utf-8").write(h)
print("done")

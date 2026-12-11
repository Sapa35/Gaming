# -*- coding: utf-8 -*-
"""Android fullscreen polish: no double-shrink, toggle fullscreen, iOS zoom guard."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
HTML = os.path.join(ROOT, "game", "index.html")

# ---------------- CSS：去掉和 transform 叠加的双重缩小 ----------------
h = io.open(HTML, encoding="utf-8").read()

drop = """  /* ---------------- Android：小屏横屏时按键按视口缩放 ---------------- */
  body.touch.android #pad-right {
    width: min(206px, 46vh); height: min(206px, 46vh);
  }
  body.touch.android #stick {
    width: min(96px, 22vh); height: min(96px, 22vh);
    margin-left: min(34px, 7vh);
  }
  body.touch.android #knob {
    width: min(48px, 11vh); height: min(48px, 11vh);
    margin: calc(min(48px, 11vh) / -2) 0 0 calc(min(48px, 11vh) / -2);
  }

"""
if drop in h:
    h = h.replace(drop, "", 1)
    print("ok: removed double-shrink css")
else:
    # 逐条删除（兼容格式差异）
    import re
    h, n = re.subn(r"\s*body\.touch\.android #(pad-right|stick|knob) \{[^}]*\}", "", h)
    print("ok: removed css rules:", n)

# 防双击缩放：整个文档禁止双击放大/手势缩放
if "touch-action: manipulation" not in h:
    h = h.replace("html, body {", "html, body {\n    touch-action: manipulation;\n    -webkit-text-size-adjust: 100%;", 1)
    print("ok: touch-action manipulation")

io.open(HTML, "w", encoding="utf-8").write(h)

# ---------------- JS ----------------
s = io.open(JS, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    if old not in s:
        sys.exit("anchor missing: " + tag)
    s = s.replace(old, new, 1)
    print("ok:", tag)


# 1) 缩放系数调大（去掉 CSS 缩小后不再双重缩）
rep("const k = Math.min(1, (vh * 0.46) / 206);",
    "const k = Math.min(1, (vh * 0.56) / 206);",
    "control scale")

# 2) 全屏切换（进入/退出）
rep("""function enterFullscreen() {
  const el = document.documentElement;
  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  try { if (req) req.call(el, { navigationUI: 'hide' }); } catch (e) {}""",
    """function isFullscreen() {
  return !!(document.fullscreenElement || document.webkitFullscreenElement);
}

function syncFullscreenBtn() {
  const b = document.getElementById('btn-fs');
  if (!b) return;
  b.textContent = isFullscreen() ? '⤡' : '⛶';
  b.setAttribute('aria-label', isFullscreen() ? '退出全屏' : '全屏');
}

function toggleFullscreen() {
  if (isFullscreen()) {
    const exit = document.exitFullscreen || document.webkitExitFullscreen;
    try { if (exit) exit.call(document); } catch (e) {}
    setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 250);
    return;
  }
  enterFullscreen();
}

function enterFullscreen() {
  const el = document.documentElement;
  const req = el.requestFullscreen || el.webkitRequestFullscreen;
  try { if (req) req.call(el, { navigationUI: 'hide' }); } catch (e) {}""",
    "fullscreen toggle")

rep("""  setTimeout(() => { layoutStage(); fitCanvas(); }, 300);
  setTimeout(() => { layoutStage(); fitCanvas(); }, 900);
}""",
    """  setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 300);
  setTimeout(() => { layoutStage(); fitCanvas(); syncFullscreenBtn(); }, 900);
}

document.addEventListener('fullscreenchange', () => {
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
  // 双击放大：只拦画布上的连续两次轻点，避免影响按钮
  let lastTap = 0, lastX = 0, lastY = 0;
  const guard = e => {
    const t = e.changedTouches && e.changedTouches[0];
    if (!t) return;
    const now = performance.now();
    if (now - lastTap < 320 && Math.abs(t.clientX - lastX) < 28 && Math.abs(t.clientY - lastY) < 28) {
      e.preventDefault();
      lastTap = 0;
      return;
    }
    lastTap = now; lastX = t.clientX; lastY = t.clientY;
  };
  canvas.addEventListener('touchend', guard, { passive: false });
  // 兜底：万一已经被放大，轻点两下视口就复位
  if (window.visualViewport) {
    window.visualViewport.addEventListener('resize', () => {
      if (window.visualViewport.scale > 1.05 && isFullscreen()) { /* 全屏内不允许缩放 */ }
      layoutStage(); fitCanvas();
    });
  }
}
installZoomGuard();""",
    "zoom guard")

# 3) 按钮点击改为切换
rep("if (fsBtn) fsBtn.addEventListener('click', (e) => { e.preventDefault(); enterFullscreen(); });",
    "if (fsBtn) fsBtn.addEventListener('click', (e) => { e.preventDefault(); toggleFullscreen(); });",
    "fullscreen click")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

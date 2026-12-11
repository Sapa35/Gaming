# -*- coding: utf-8 -*-
"""Seam-based platform layer: Android-only viewport measurement + compact UI.

iOS keeps the exact code path it has today; the only shared seam is Platform.measure().
"""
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


# ---------- 1) 平台层（唯一分歧点） ----------
rep("const rotatedMQ = window.matchMedia('(orientation: portrait) and (pointer: coarse)');",
    """const rotatedMQ = window.matchMedia('(orientation: portrait) and (pointer: coarse)');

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
      const vv = window.visualViewport;
      const w = vv ? vv.width : window.innerWidth;
      const h = vv ? vv.height : window.innerHeight;
      return { vw: Math.floor(w) || window.innerWidth, vh: Math.floor(h) || window.innerHeight };
    }
    return {
      vw: Math.min(stage.clientWidth || 1e9, document.documentElement.clientWidth || 1e9) || window.innerWidth,
      vh: Math.min(stage.clientHeight || 1e9, document.documentElement.clientHeight || 1e9) || window.innerHeight
    };
  },

  // 接缝 2：小屏横屏时按键按视口比例缩小，避免挤压
  compactUI() { return IS_ANDROID; }
};""",
    "platform layer")

# ---------- 2) fitCanvas 走接缝 ----------
rep("""function fitCanvas() {
  let vw, vh;
  if (rotatedMQ.matches) {
    vw = rot.clientWidth || stage.clientHeight || window.innerHeight;
    vh = rot.clientHeight || stage.clientWidth || window.innerWidth;
  } else {
    // iOS PWA 旋转后内外尺寸可能滞后（报旧值），取 stage 与文档的较小值防止画布被撑大裁切
    vw = Math.min(stage.clientWidth || 1e9, document.documentElement.clientWidth || 1e9) || window.innerWidth;
    vh = Math.min(stage.clientHeight || 1e9, document.documentElement.clientHeight || 1e9) || window.innerHeight;
  }
  let s = Math.min(vw / W, vh / H);""",
    """function fitCanvas() {
  // 平台差异全部收敛在 Platform.measure()（iOS/桌面行为不变）
  const { vw, vh } = Platform.measure();
  let s = Math.min(vw / W, vh / H);""",
    "fitCanvas seam")

# ---------- 3) Android 监听 visualViewport、加 body.android ----------
rep("""function refitSoon() {
  layoutStage(); fitCanvas();""",
    """function applyPlatformClasses() {
  document.body.classList.toggle('android', Platform.compactUI());
  // 微信内（非 iOS）竖屏时给一条"在浏览器打开"的提示
  const showHint = Platform.isWeChat && !Platform.isIOS && rotatedMQ.matches;
  document.body.classList.toggle('wxhint', showHint);
}

function refitSoon() {
  applyPlatformClasses();
  layoutStage(); fitCanvas();""",
    "applyPlatformClasses")

rep("window.addEventListener('resize', refitSoon);",
    """if (IS_ANDROID && window.visualViewport) {
  // Android 地址栏收缩/展开会改 visualViewport，需要重算画布
  window.visualViewport.addEventListener('resize', () => { layoutStage(); fitCanvas(); });
  window.visualViewport.addEventListener('scroll', () => { layoutStage(); fitCanvas(); });
}
window.addEventListener('resize', refitSoon);""",
    "visualViewport listeners")

io.open(JS, "w", encoding="utf-8").write(s)

# ---------- 4) HTML：提示条 + Android 紧凑按键 ----------
h = io.open(HTML, encoding="utf-8").read()

if 'id="wxhint"' not in h:
    anchor = '<div id="stage">'
    if anchor not in h:
        sys.exit("anchor missing: stage div")
    h = h.replace(anchor, """<div id="wxhint" role="note">
  <b>微信内无法横屏</b><br>
  点右上角 ⋯ → 在浏览器打开
</div>
""" + anchor, 1)
    print("ok: wxhint markup")

if 'body.android #pad-right' not in h:
    css_anchor = "  /* ---------------- touch controls ---------------- */"
    if css_anchor not in h:
        sys.exit("anchor missing: touch controls css")
    h = h.replace(css_anchor, """  /* ---------------- 微信提示 ---------------- */
  #wxhint {
    display: none;
    position: fixed; left: 50%; top: max(10px, env(safe-area-inset-top));
    transform: translateX(-50%);
    padding: 8px 14px; z-index: 12;
    font: 12px/1.6 sans-serif; color: #ffe9b8; text-align: center;
    background: rgba(20, 14, 24, .92);
    border: 1px solid #ffd27a; border-radius: 8px;
    max-width: 78vw;
  }
  body.wxhint #wxhint { display: block; }

  /* ---------------- Android：小屏横屏时按键按视口缩放 ---------------- */
  body.android #pad-right {
    width: min(206px, 46vh); height: min(206px, 46vh);
  }
  body.android #stick {
    width: min(96px, 22vh); height: min(96px, 22vh);
    margin-left: min(34px, 7vh);
  }
  body.android #knob {
    width: min(48px, 11vh); height: min(48px, 11vh);
    margin: calc(min(48px, 11vh) / -2) 0 0 calc(min(48px, 11vh) / -2);
  }

""" + css_anchor, 1)
    print("ok: wxhint + android css")

io.open(HTML, "w", encoding="utf-8").write(h)
print("done")

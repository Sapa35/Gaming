# -*- coding: utf-8 -*-
"""Android double-tap zoom guard (document level, buttons excluded)."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
HTML = os.path.join(ROOT, "game", "index.html")

# ---------------- CSS ----------------
h = io.open(HTML, encoding="utf-8").read()
if "/* 防双击缩放 */" not in h:
    anchor = "  #stage { position: fixed; inset: 0; }"
    if anchor not in h:
        sys.exit("anchor missing: stage css")
    h = h.replace(anchor, anchor + """
  /* 防双击缩放：整个舞台不再响应双击放大 */
  #stage, #rot, #touch { touch-action: manipulation; }
  body.touch .btn, body.touch #stick, body.touch #btn-ult, body.touch #btn-fs {
    touch-action: none;
  }""", 1)
    print("ok: css touch-action")
io.open(HTML, "w", encoding="utf-8").write(h)

# ---------------- JS ----------------
s = io.open(JS, encoding="utf-8").read()

old_guard = """  // 双击放大：只拦画布上的连续两次轻点，避免影响按钮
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
  canvas.addEventListener('touchend', guard, { passive: false });"""

new_guard = """  // 双击放大：整页拦截（按钮区域除外，避免影响点击）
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
  }, { passive: false });"""

if old_guard in s:
    s = s.replace(old_guard, new_guard, 1)
    print("ok: document-level zoom guard")
else:
    sys.exit("anchor missing: zoom guard")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

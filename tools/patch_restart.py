# -*- coding: utf-8 -*-
"""Wire the mobile restart button + touch-aware overlay texts."""
import io

P = "game/game.js"
s = io.open(P, encoding="utf-8").read()
orig = s

def rep(old, new, must=True):
    global s
    if old not in s:
        if must:
            raise SystemExit("anchor missing: " + old[:60])
        return
    s = s.replace(old, new)

rep(
    "function initTouch() {\n  const isTouch = ('ontouchstart' in window) || (navigator.maxTouchPoints || 0) > 0;\n  if (!isTouch) return;",
    "let IS_TOUCH = false;\nfunction initTouch() {\n  const isTouch = ('ontouchstart' in window) || (navigator.maxTouchPoints || 0) > 0;\n  IS_TOUCH = isTouch;\n  if (!isTouch) return;",
)

rep(
    "canvas.addEventListener('click', () => {\n  canvas.focus(); audioInit();\n  if (gameState === 'title') startGame();\n});",
    "canvas.addEventListener('click', () => {\n  canvas.focus(); audioInit();\n  if (gameState === 'title' || player.dead || gameState === 'win') startGame();\n});",
)

rep(
    "  drawHUD();\n  drawOverlay();\n}",
    "  drawHUD();\n  drawOverlay();\n  document.body.classList.toggle('can-restart',\n    IS_TOUCH && gameState !== 'title' && (player.dead || gameState === 'win'));\n}",
)

rep(
    "ctx.fillText('按 R 再来一局', W / 2, 210);",
    "ctx.fillText(IS_TOUCH ? '点击画面 / 重来按钮' : '按 R 再来一局', W / 2, 210);",
)

rep(
    "ctx.fillText('按 R 或 Enter 重来', W / 2, 190);",
    "ctx.fillText(IS_TOUCH ? '点击画面或红色按钮重来' : '按 R 或 Enter 重来', W / 2, 190);",
)

rep(
    "ctx.fillText('按 Enter 或 点击画面开始', W / 2, 224);",
    "ctx.fillText(IS_TOUCH ? '点击画面开始' : '按 Enter 或 点击画面开始', W / 2, 224);",
)

assert s != orig, "nothing changed"
io.open(P, "w", encoding="utf-8").write(s)
print("game.js patched OK")

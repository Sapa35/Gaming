# -*- coding: utf-8 -*-
"""Background panels with parallax + platform rendering."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    if old not in s:
        sys.exit("anchor missing: " + tag)
    s = s.replace(old, new, 1)
    print("ok:", tag)


rep("function drawLights() {",
    """function drawLevelBg() {
  // 三块 640 宽背景板循环平铺，做 0.45 倍视差
  const off = camX * 0.45;
  const first = Math.floor(off / W) - 1;
  for (let i = first; i <= first + 3; i++) {
    const px = Math.round(i * W - off);
    if (px > W || px < -W) continue;
    const key = LEVEL_BG[((i % LEVEL_BG.length) + LEVEL_BG.length) % LEVEL_BG.length];
    const im = spr(key);
    if (im && im.complete) ctx.drawImage(im, px, 0);
    ctx.save();
    ctx.translate(px, 0);
    drawLights();
    ctx.restore();
  }
}

function drawPlatforms() {
  for (const p of PLATFORMS) {
    const im = spr('platform_' + p.w);
    if (!im || !im.complete) continue;
    // 贴图里站立面在 y=8
    ctx.drawImage(im, Math.round(p.x), Math.round(p.y - 8));
  }
}

function drawLights() {""",
    "drawLevelBg")

rep("  ctx.translate(-Math.round(camX), 0);",
    "  ctx.translate(-Math.round(camX), 0);\n  drawPlatforms();",
    "draw platforms")

io.open(JS, "w", encoding="utf-8").write(s)
print("step 3 done")

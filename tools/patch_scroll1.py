# -*- coding: utf-8 -*-
"""Turn the arena into a side-scrolling stage with platforms."""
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


# ---------------------------------------------------------------- constants
rep("const W = 640, H = 360, GROUND = 300;",
    """const W = 640, H = 360, GROUND = 300;
const WORLD_W = 3840;                 // 关卡总宽（6 屏）
let camX = 0;                         // 摄像机左边界
const LEVEL_BG = ['bg_a', 'bg_b', 'bg_c'];   // 640 宽背景板，循环平铺""",
    "world width")

# ---------------------------------------------------------------- solids span the level
rep("const SOLIDS = [{ x: -60, y: GROUND, w: W + 120, h: H - GROUND }];",
    """const SOLIDS = [{ x: -60, y: GROUND, w: WORLD_W + 120, h: H - GROUND }];

// 可站的屋顶/屋檐：y 为站立面，w 决定用哪张平台贴图
const PLATFORMS = [
  { x: 430, y: 252, w: 160 }, { x: 660, y: 210, w: 128 }, { x: 880, y: 252, w: 160 },
  { x: 1120, y: 250, w: 192 }, { x: 1390, y: 206, w: 128 }, { x: 1580, y: 252, w: 160 },
  { x: 1820, y: 246, w: 128 }, { x: 2020, y: 200, w: 160 }, { x: 2260, y: 252, w: 192 },
  { x: 2520, y: 214, w: 128 }, { x: 2720, y: 250, w: 160 }, { x: 2960, y: 206, w: 192 },
  { x: 3210, y: 248, w: 128 }, { x: 3400, y: 208, w: 160 },
];""",
    "platforms")

# ---------------------------------------------------------------- moveBody: one-way platforms
rep("""function moveBody(b, dt) {
  b.x += b.vx * dt;""",
    """function moveBody(b, dt) {
  const prevBottom = b.y;
  b.x += b.vx * dt;""",
    "moveBody prevBottom")

rep("""  b.y += b.vy * dt;
  b.onGround = false;
  box = { x: b.x - b.w / 2, y: b.y - b.h, w: b.w, h: b.h };""",
    """  b.y += b.vy * dt;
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
  box = { x: b.x - b.w / 2, y: b.y - b.h, w: b.w, h: b.h };""",
    "one-way platforms")

rep("  b.x = Math.max(24, Math.min(W - 24, b.x));",
    "  b.x = Math.max(24, Math.min(WORLD_W - 24, b.x));",
    "clamp to level")

io.open(JS, "w", encoding="utf-8").write(s)
print("step 1 done")

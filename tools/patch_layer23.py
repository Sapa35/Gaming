# -*- coding: utf-8 -*-
"""Midground props as platforms + foreground decorations that never cover actors."""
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


# ---- platforms now reference midground prop sprites
start = s.index("const PLATFORMS = [")
end = s.index("];", start) + 2
new_plats = """const PLATFORMS = [
  { x: 420, y: 250, w: 88, kind: 'awning' },
  { x: 640, y: 208, w: 52, kind: 'ac' },
  { x: 760, y: 250, w: 104, kind: 'billboard' },
  { x: 980, y: 246, w: 62, kind: 'tank' },
  { x: 1140, y: 204, w: 88, kind: 'awning' },
  { x: 1320, y: 250, w: 52, kind: 'ac' },
  { x: 1460, y: 210, w: 104, kind: 'billboard' },
  { x: 1680, y: 246, w: 62, kind: 'tank' },
  { x: 1840, y: 252, w: 88, kind: 'awning' },
  { x: 2020, y: 202, w: 104, kind: 'billboard' },
  { x: 2200, y: 250, w: 52, kind: 'ac' },
  { x: 2380, y: 244, w: 62, kind: 'tank' },
  { x: 2540, y: 208, w: 88, kind: 'awning' },
  { x: 2760, y: 250, w: 104, kind: 'billboard' },
  { x: 2980, y: 246, w: 52, kind: 'ac' },
  { x: 3160, y: 206, w: 88, kind: 'awning' },
  { x: 3400, y: 250, w: 62, kind: 'tank' },
];

// 前景装饰：只在画面底部一带出现，绝不遮挡角色
const FOREGROUND = [
  { x: 300, kind: 'rail' }, { x: 900, kind: 'debris' }, { x: 1300, kind: 'rail' },
  { x: 1750, kind: 'debris' }, { x: 2150, kind: 'rail' }, { x: 2600, kind: 'debris' },
  { x: 3050, kind: 'rail' }, { x: 3450, kind: 'debris' },
];"""
s = s[:start] + new_plats + s[end:]
print("ok: platforms redefined")

# ---- platform drawing uses prop sprites (top surface at y=6, awning y=4)
old_draw = s[s.index("function drawPlatforms() {"):s.index("function drawLights() {")]
new_draw = """function drawPlatforms() {
  for (const p of PLATFORMS) {
    const im = spr('prop_' + p.kind);
    if (!im || !im.complete) continue;
    const top = p.kind === 'awning' ? 4 : 6;
    ctx.drawImage(im, Math.round(p.x), Math.round(p.y - top));
  }
}

function drawForeground() {
  // 只画在站立面以下（y >= GROUND + 4），不会挡住任何角色
  const y0 = GROUND + 4;
  for (const f of FOREGROUND) {
    if (f.x > camX + W + 40 || f.x + 140 < camX - 40) continue;
    const im = spr('fg_' + f.kind);
    if (!im || !im.complete) continue;
    ctx.globalAlpha = 0.92;
    ctx.drawImage(im, Math.round(f.x), y0);
    ctx.globalAlpha = 1;
  }
}

"""
s = s.replace(old_draw, new_draw, 1)
print("ok: platform + foreground draw")

# ---- call foreground after the world, before HUD
rep("""  ctx.save();
  ctx.translate(-Math.round(camX), 0);   // 符咒用世界坐标""",
    """  ctx.save();
  ctx.translate(-Math.round(camX), 0);
  drawForeground();
  ctx.restore();

  ctx.save();
  ctx.translate(-Math.round(camX), 0);   // 符咒用世界坐标""",
    "foreground call")

# ---- preload new sprites
rep("for (const w of [96, 128, 160, 192]) loadImg('platform_' + w, 'assets/sprites/platform_' + w + '.png');",
    """for (const k of ['ac', 'billboard', 'awning', 'tank']) loadImg('prop_' + k, 'assets/sprites/prop_' + k + '.png');
for (const k of ['rail', 'debris']) loadImg('fg_' + k, 'assets/sprites/fg_' + k + '.png');""",
    "preload props")

io.open(JS, "w", encoding="utf-8").write(s)
print("step done")

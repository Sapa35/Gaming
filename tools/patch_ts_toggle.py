# -*- coding: utf-8 -*-
"""Time-stop becomes a toggle: press again to end early."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()

old = """function updateTimeStop(dt) {
  if (pressed('stop') && !ts.active && ts.cd <= 0 && !player.dead && gameState === 'play') {
    ts.active = true; ts.t = ts.max * (ult.active ? 4 / 3 : 1); ts.ring = 0;
    ring(player.x, player.y - 26, 6, 120, '#cfe6ff', 0.55, 3);
    addShake(3); sfx('stop');
  }
  if (ts.active) {
    ts.t -= dt; ts.ring += dt;
    if (ts.t <= 0) { ts.active = false; ts.cd = ts.cdMax; }
  } else if (ts.cd > 0) ts.cd = Math.max(0, ts.cd - dt);
}"""

new = """function updateTimeStop(dt) {
  if (ts.active) ts.ring += dt;
  // 时停可随时关闭：已开启时再按一次即提前结束
  const canStart = !ts.active && ts.cd <= 0 && !player.dead && gameState === 'play';
  const canStop = ts.active && ts.ring > 0.12 && !player.dead;
  if (pressed('stop')) {
    if (canStart) {
      ts.active = true; ts.t = ts.max * (ult.active ? 4 / 3 : 1); ts.ring = 0;
      ring(player.x, player.y - 26, 6, 120, '#cfe6ff', 0.55, 3);
      addShake(3); sfx('stop');
    } else if (canStop) {
      // 提前结束时停：进入冷却，并给一个小范围的解除特效
      ts.active = false; ts.t = 0; ts.cd = ts.cdMax;
      ring(player.x, player.y - 26, 5, 80, '#bfe9ff', 0.35, 2);
      puff(player.x, player.y - 30, 8, '#cfe6ff', 110, 0.35);
      addShake(2);
      flash = Math.max(flash, 0.12);
    }
  }
  if (ts.active) {
    ts.t -= dt;
    if (ts.t <= 0) { ts.active = false; ts.cd = ts.cdMax; }
  } else if (ts.cd > 0) ts.cd = Math.max(0, ts.cd - dt);
}"""

if old not in s:
    sys.exit("anchor missing: updateTimeStop")
s = s.replace(old, new, 1)
print("ok: toggle time-stop")

# HUD 文案提示可再按结束
old_txt = "ctx.fillText(ts.active ? '时停中' : (ts.cd > 0 ? '充能…' : (IS_TOUCH ? '' : '时停 空格')), bx + bw + 6, by + 6);"
new_txt = "ctx.fillText(ts.active ? (IS_TOUCH ? '时停中' : '时停中 · 再按结束') : (ts.cd > 0 ? '充能…' : (IS_TOUCH ? '' : '时停 空格')), bx + bw + 6, by + 6);"
if old_txt in s:
    s = s.replace(old_txt, new_txt, 1)
    print("ok: hud hint")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

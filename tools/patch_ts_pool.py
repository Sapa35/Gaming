# -*- coding: utf-8 -*-
"""Time-stop becomes a charge pool: cancel keeps remaining time, recharge 1s/s.
Cap: 4s normal / 5s during ult."""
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


rep("const ts = { active: false, t: 0, cd: 0, max: 5.0, cdMax: 0, ring: 0, tStart: 5.0 };",
    """const ts = { active: false, t: 4, cd: 0, max: 4.0, cdMax: 0, ring: 0, tStart: 4.0 };
// 时停充能上限：平时 4 秒，法天象地期间 5 秒
function tsCap() { return ult.active ? 5 : 4; }""",
    "ts decl + cap")

old_upd = """function updateTimeStop(dt) {
  if (ts.active) ts.ring += dt;
  // 时停可随时关闭：已开启时再按一次即提前结束
  const canStart = !ts.active && ts.cd <= 0 && !player.dead && gameState === 'play';
  const canStop = ts.active && ts.ring > 0.12 && !player.dead;
  if (pressed('stop')) {
    if (canStart) {
      ts.active = true; ts.t = ult.active ? 7 : 5; ts.tStart = ts.t; ts.ring = 0;
      ring(player.x, player.y - 26, 6, 120, '#cfe6ff', 0.55, 3);
      addShake(3); sfx('stop');
    } else if (canStop) {
      // 提前结束时停：进入冷却，并给一个小范围的解除特效
      ts.active = false; ts.t = 0; ts.cd = 0;
      ring(player.x, player.y - 26, 5, 80, '#bfe9ff', 0.35, 2);
      puff(player.x, player.y - 30, 8, '#cfe6ff', 110, 0.35);
      addShake(2);
      flash = Math.max(flash, 0.12);
    }
  }
  if (ts.active) {
    ts.t -= dt;
    if (ts.t <= 0) { ts.active = false; ts.cd = 0; }
  } else if (ts.cd > 0) ts.cd = Math.max(0, ts.cd - dt);
}"""

new_upd = """function updateTimeStop(dt) {
  const cap = tsCap();
  if (ts.t > cap) ts.t = cap;                 // 法天象地结束：上限回落到 4 秒
  if (ts.active) {
    ts.ring += dt;
    ts.t -= dt;                               // 时停中：充能条持续消耗
    if (ts.t <= 0) { ts.t = 0; ts.active = false; }
  } else if (ts.t < cap) {
    ts.t = Math.min(cap, ts.t + dt);          // 未开启：每秒回复 1 秒，从剩余值接着涨
  }
  // 开关：有充能就能开启，时停中再按一次随时结束（剩余时间保留）
  const canStart = !ts.active && ts.t >= 0.5 && !player.dead && gameState === 'play';
  const canStop = ts.active && ts.ring > 0.12 && !player.dead;
  if (pressed('stop')) {
    if (canStart) {
      ts.active = true; ts.ring = 0;
      ring(player.x, player.y - 26, 6, 120, '#cfe6ff', 0.55, 3);
      addShake(3); sfx('stop');
    } else if (canStop) {
      ts.active = false;                      // 不重置充能，保留剩余秒数
      ring(player.x, player.y - 26, 5, 80, '#bfe9ff', 0.35, 2);
      puff(player.x, player.y - 30, 8, '#cfe6ff', 110, 0.35);
      addShake(2);
      flash = Math.max(flash, 0.12);
    }
  }
}"""
rep(old_upd, new_upd, "updateTimeStop charge pool")

# HUD：进度条按充能/上限显示
rep("  const ratio = ts.active ? Math.min(1, ts.t / (ts.tStart || ts.max)) : 1;",
    "  const tsMax = tsCap();\n  const ratio = Math.max(0, Math.min(1, ts.t / tsMax));",
    "hud ratio")

rep("ctx.fillText(ts.active ? (IS_TOUCH ? '时停中' : '时停中 · 再按结束') : (ts.cd > 0 ? '充能…' : (IS_TOUCH ? '' : '时停 空格')), bx + bw + 6, by + 6);",
    "ctx.fillText(ts.active ? (IS_TOUCH ? '时停中' : '时停中 · 再按结束')\n      : (ts.t < tsMax - 0.05 ? '充能…' : (IS_TOUCH ? '' : '时停 空格')), bx + bw + 6, by + 6);",
    "hud text")

# 重开：充满
rep("  ts.active = false; ts.t = 0; ts.cd = 0;",
    "  ts.active = false; ts.t = 4; ts.cd = 0;",
    "reset full")

# 调试辅助：从当前充能开启（不满则先补满，便于测试）
rep("stopNow: () => { ts.active = true; ts.t = ult.active ? 7 : 5; ts.tStart = ts.t; ts.cd = 0; ts.ring = 0; },",
    "stopNow: () => { if (ts.t < 0.5) ts.t = tsCap(); ts.active = true; ts.cd = 0; ts.ring = 0; },",
    "debug helper")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

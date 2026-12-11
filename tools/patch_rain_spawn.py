# -*- coding: utf-8 -*-
"""Rain: continuously spawned, always-new drops; no initial downpour."""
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


# 1) 开局不再一次性灌满
rep("for (let i = 0; i < 150; i++) rain.push(newDrop(true));",
    "let rainAccum = 0;            // 雨滴生成累积器（开局从 0 逐渐加密）",
    "initial rain")

# 2) newDrop 支持指定世界坐标
rep("""function newDrop(init) {
  return {
    x: Math.random() * (W + 120) - 60,
    y: init ? Math.random() * H : -10 - Math.random() * 40,
    vy: 520 + Math.random() * 260, vx: -70 - Math.random() * 60,
    len: 6 + Math.random() * 9, a: 0.18 + Math.random() * 0.4
  };
}""",
    """function newDrop(init, cx) {
  const cam = cx === undefined ? 0 : cx;
  return {
    x: cam + Math.random() * (W + 140) - 70,
    y: -12 - Math.random() * 60,
    vy: 480 + Math.random() * 340, vx: -60 - Math.random() * 90,
    len: 5 + Math.random() * 11, a: 0.14 + Math.random() * 0.45
  };
}""",
    "newDrop")

# 3) 绘制：持续生成新雨滴 + 出界即销毁（每滴都是新的）
i = s.index("function drawRain(dt) {")
j = s.index("function drawSteam(dt) {")
new = """function drawRain(dt) {
  const TARGET = 115;                 // 稳定时的雨量
  const RATE = 90;                    // 每秒生成雨滴数（0.5 秒内达到满密度）
  rainAccum += dt * RATE;
  while (rainAccum >= 1) {
    rainAccum -= 1;
    if (rain.length < TARGET) rain.push(newDrop(false, camX));
  }

  ctx.save(); ctx.strokeStyle = '#bcd9ff'; ctx.lineWidth = 1;
  for (let i = rain.length - 1; i >= 0; i--) {
    const d = rain[i];
    d.x += d.vx * dt; d.y += d.vy * dt;
    // 落到地面以下、或跑出镜头范围 → 直接销毁（不再复用，下次是全新的一滴）
    if (d.y > H + 12 || d.x < camX - 140 || d.x > camX + W + 140) {
      rain.splice(i, 1);
      continue;
    }
    const x = d.x - camX;
    ctx.globalAlpha = d.a;
    ctx.beginPath(); ctx.moveTo(x, d.y); ctx.lineTo(x + d.vx * 0.02, d.y + d.len); ctx.stroke();
  }
  ctx.restore();
}

"""
s = s[:i] + new + s[j:]
print("ok: rain spawner")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

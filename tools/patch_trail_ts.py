# -*- coding: utf-8 -*-
"""Make the cyber trail far more spectacular while time-stop is active."""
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


# ---- denser + longer-lived ghosts during time stop
rep("""  player.trailT = (player.trailT || 0) - dt;
  if (Math.abs(player.vx) > 70 && player.trailT <= 0) {
    player.trailT = 0.035;
    ghosts.push({
      x: player.x, y: player.y, facing: player.facing,
      t: 0, life: 0.30,
      hue: (clock * 300 + Math.random() * 40) % 360
    });
    if (ghosts.length > 24) ghosts.shift();
  }""",
    """  player.trailT = (player.trailT || 0) - dt;
  if (Math.abs(player.vx) > 70 && player.trailT <= 0) {
    // 时停时：更密、更长寿、色相变化更快
    const tsOn = ts.active;
    player.trailT = tsOn ? 0.018 : 0.035;
    ghosts.push({
      x: player.x, y: player.y, facing: player.facing,
      t: 0, life: tsOn ? 0.62 : 0.30,
      hue: (clock * (tsOn ? 620 : 300) + Math.random() * 40) % 360,
      ts: tsOn
    });
    if (ghosts.length > (tsOn ? 46 : 24)) ghosts.shift();
  }""",
    "ghost spawn")

# ---- richer ghost rendering
rep("""  // —— 赛博拖尾：色相流动的残影
  for (const g of ghosts) {
    const k = 1 - g.t / g.life;
    const im = spr(heroFrame());
    if (!im || !im.complete) continue;
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = 0.34 * k;
    ctx.filter = `hue-rotate(${g.hue.toFixed(0)}deg) saturate(1.9) brightness(1.25)`;
    ctx.translate(g.x, g.y);
    if (g.facing < 0) ctx.scale(-1, 1);
    ctx.drawImage(im, -im.width / 2, -im.height);
    ctx.restore();
  }""",
    """  // —— 赛博拖尾：色相流动的残影（时停时叠加色散与光束）
  const ghostIm = spr(heroFrame());
  if (ghostIm && ghostIm.complete) {
    for (const g of ghosts) {
      const k = 1 - g.t / g.life;
      const hot = g.ts;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);

      if (hot) {
        // 色散：红/青双向偏移
        for (const [off, hue, al] of [[-2, g.hue, 0.30], [2, g.hue + 180, 0.30]]) {
          ctx.save();
          ctx.globalAlpha = al * k;
          ctx.filter = `hue-rotate(${hue.toFixed(0)}deg) saturate(2.4) brightness(1.5)`;
          ctx.drawImage(ghostIm, -ghostIm.width / 2 + off, -ghostIm.height);
          ctx.restore();
        }
        // 主残影（更亮）
        ctx.save();
        ctx.globalAlpha = 0.52 * k;
        ctx.filter = `hue-rotate(${g.hue.toFixed(0)}deg) saturate(2.2) brightness(1.6)`;
        ctx.drawImage(ghostIm, -ghostIm.width / 2, -ghostIm.height);
        ctx.restore();
        // 底部光束拉丝
        ctx.save();
        ctx.globalAlpha = 0.30 * k;
        ctx.strokeStyle = `hsl(${g.hue.toFixed(0)}, 100%, 70%)`;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(-g.facing * 10, -6);
        ctx.lineTo(-g.facing * (26 + 34 * k), -6);
        ctx.stroke();
        ctx.restore();
      } else {
        ctx.globalAlpha = 0.34 * k;
        ctx.filter = `hue-rotate(${g.hue.toFixed(0)}deg) saturate(1.9) brightness(1.25)`;
        ctx.drawImage(ghostIm, -ghostIm.width / 2, -ghostIm.height);
      }
      ctx.restore();
    }
    ctx.filter = 'none';
  }""",
    "ghost render")

# ---- extra sparks while time-stop + moving
rep("""  for (let i = ghosts.length - 1; i >= 0; i--) {""",
    """  if (ts.active && Math.abs(player.vx) > 60 && Math.random() < 0.55) {
    particles.push({
      x: player.x - player.facing * (10 + Math.random() * 18),
      y: player.y - 6 - Math.random() * 40,
      vx: -player.facing * (30 + Math.random() * 70),
      vy: (Math.random() - 0.5) * 40,
      life: 0.25 + Math.random() * 0.3, max: 0.55,
      col: `hsl(${(clock * 620 + Math.random() * 120) % 360}, 100%, 72%)`,
      r: 1 + Math.random() * 1.6, g: 0
    });
  }
  for (let i = ghosts.length - 1; i >= 0; i--) {""",
    "time-stop sparks")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

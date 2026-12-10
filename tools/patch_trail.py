# -*- coding: utf-8 -*-
"""Remove the blood burst; add a hue-shifting cyber trail while the hero moves."""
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


# ---------------------------------------------------------------- remove blood
rep("  bloodBurst(e.x, e.y - e.h / 2, dir);\n", "", "drop blood call")

start = s.index("function bloodBurst(")
end = s.index("function hitEnemy(")
s = s[:start] + s[end:]
print("ok: drop bloodBurst()")

# ---------------------------------------------------------------- trail arrays
rep("const particles = [], slashes = [], rings = [], charms = [], words = [], bagua = [];",
    "const particles = [], slashes = [], rings = [], charms = [], words = [], bagua = [];\n"
    "const ghosts = [];            // 赛博拖尾残影",
    "ghosts array")

# ---------------------------------------------------------------- spawn ghosts
rep("""  if (player.onGround && Math.abs(player.vx) > 90) {""",
    """  // 赛博拖尾：移动时每 35ms 留一道变色残影
  player.trailT = (player.trailT || 0) - dt;
  if (Math.abs(player.vx) > 70 && player.trailT <= 0) {
    player.trailT = 0.035;
    ghosts.push({
      x: player.x, y: player.y, facing: player.facing,
      t: 0, life: 0.30,
      hue: (clock * 300 + Math.random() * 40) % 360
    });
    if (ghosts.length > 24) ghosts.shift();
  }

  if (player.onGround && Math.abs(player.vx) > 90) {""",
    "spawn ghosts")

# ---------------------------------------------------------------- update ghosts
rep("""  for (let i = rings.length - 1; i >= 0; i--) {""",
    """  for (let i = ghosts.length - 1; i >= 0; i--) {
    const g = ghosts[i];
    g.t += dt * (ts.active ? 0.35 : 1);
    if (g.t >= g.life) ghosts.splice(i, 1);
  }
  for (let i = rings.length - 1; i >= 0; i--) {""",
    "update ghosts")

# ---------------------------------------------------------------- draw ghosts
rep("""  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }""",
    """  // —— 赛博拖尾：色相流动的残影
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
  }
  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }""",
    "draw ghosts")

# ---------------------------------------------------------------- reset on start
rep("  enemies.length = 0; projectiles.length = 0; particles.length = 0;",
    "  enemies.length = 0; projectiles.length = 0; particles.length = 0; ghosts.length = 0;",
    "reset ghosts")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

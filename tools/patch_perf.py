# -*- coding: utf-8 -*-
"""Perf: bake tinted ghost sprites instead of runtime ctx.filter, and cap pools."""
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


# ---- baked ghost sprites (hue buckets), no per-frame filter
rep("""const ghosts = [];            // 赛博拖尾残影""",
    """const ghosts = [];            // 赛博拖尾残影
const GHOST_BUCKETS = 12;     // 色相分档，预烘焙避免每帧 filter
const ghostCache = new Map();

function ghostSprite(key, hue) {
  const b = Math.floor(((hue % 360) + 360) % 360 / (360 / GHOST_BUCKETS)) % GHOST_BUCKETS;
  const ck = key + '|' + b;
  let c = ghostCache.get(ck);
  if (c) return c;
  const src = spr(key);
  if (!src || !src.complete) return null;
  c = document.createElement('canvas');
  c.width = src.width; c.height = src.height;
  const g2 = c.getContext('2d');
  g2.filter = `hue-rotate(${b * (360 / GHOST_BUCKETS)}deg) saturate(2.0) brightness(1.35)`;
  g2.drawImage(src, 0, 0);
  ghostCache.set(ck, c);
  return c;
}""",
    "ghost sprite cache")

# ---- use cached sprites in the draw loop
old_draw_start = s.index("  // —— 赛博拖尾：色相流动的残影（时停时叠加色散与光束）")
old_draw_end = s.index("  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }")
new_draw = """  // —— 赛博拖尾：色相流动的残影（时停时叠加色散与光束）
  const frameKey = heroFrame();
  for (const g of ghosts) {
    const k = 1 - g.t / g.life;
    const hot = g.ts;
    const main = ghostSprite(frameKey, g.hue);
    if (!main) continue;
    ctx.save();
    ctx.globalCompositeOperation = hot ? 'screen' : 'lighter';
    ctx.translate(g.x, g.y);
    if (g.facing < 0) ctx.scale(-1, 1);
    if (hot) {
      // 色散：两张不同色相的偏移副本
      const left = ghostSprite(frameKey, g.hue);
      const right = ghostSprite(frameKey, g.hue + 180);
      ctx.globalAlpha = 0.12 * k;
      if (left) ctx.drawImage(left, -main.width / 2 - 2, -main.height);
      if (right) ctx.drawImage(right, -main.width / 2 + 2, -main.height);
      ctx.globalAlpha = 0.26 * k;
      ctx.drawImage(main, -main.width / 2, -main.height);
      // 尾部霓虹拉丝
      ctx.globalAlpha = 0.30 * k;
      ctx.strokeStyle = `hsl(${g.hue.toFixed(0)}, 100%, 70%)`;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(-g.facing * 10, -6);
      ctx.lineTo(-g.facing * (26 + 34 * k), -6);
      ctx.stroke();
    } else {
      ctx.globalAlpha = 0.34 * k;
      ctx.drawImage(main, -main.width / 2, -main.height);
    }
    ctx.restore();
  }
"""
s = s[:old_draw_start] + new_draw + s[old_draw_end:]
print("ok: ghost draw uses cache")

# ---- hard caps on pools
rep("""    if (ghosts.length > (tsOn ? 16 : 24)) ghosts.shift();""",
    """    if (ghosts.length > (tsOn ? 16 : 24)) ghosts.shift();
    if (ghostCache.size > 400) ghostCache.clear();""",
    "ghost caps")

rep("""function puff(x, y, n, col, spd = 120, life = 0.45, grav = 420) {
  for (let i = 0; i < n; i++) {""",
    """const MAX_PARTICLES = 700;
function puff(x, y, n, col, spd = 120, life = 0.45, grav = 420) {
  if (particles.length > MAX_PARTICLES) return;
  for (let i = 0; i < n; i++) {""",
    "particle cap")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

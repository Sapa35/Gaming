# -*- coding: utf-8 -*-
"""Two trail modes: normal hue-cycling afterimages, glowing gold during time-stop."""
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


# ---- sprite cache: normal (hue buckets) + gold variant
rep("""function ghostSprite(key) {
  let c = ghostCache.get(key);
  if (c) return c;
  const src = spr(key);
  if (!src || !src.complete) return null;
  c = document.createElement('canvas');
  c.width = src.width; c.height = src.height;
  const g2 = c.getContext('2d');
  // 烘成金色：去色 → 提饱和 → 微暖色相
  g2.filter = 'sepia(1) saturate(2.8) brightness(1.45) hue-rotate(-8deg)';
  g2.drawImage(src, 0, 0);
  ghostCache.set(key, c);
  return c;
}""",
    """const GHOST_BUCKETS = 12;

function ghostSprite(key, hue, gold) {
  const bucket = gold ? -1 : Math.floor((((hue % 360) + 360) % 360) / (360 / GHOST_BUCKETS));
  const ck = key + '|' + bucket;
  let c = ghostCache.get(ck);
  if (c) return c;
  const src = spr(key);
  if (!src || !src.complete) return null;
  c = document.createElement('canvas');
  c.width = src.width; c.height = src.height;
  const g2 = c.getContext('2d');
  g2.filter = gold
    ? 'sepia(1) saturate(2.8) brightness(1.5) hue-rotate(-8deg)'      // 金色
    : `hue-rotate(${bucket * (360 / GHOST_BUCKETS)}deg) saturate(1.9) brightness(1.25)`;
  g2.drawImage(src, 0, 0);
  ghostCache.set(ck, c);
  return c;
}""",
    "sprite cache two modes")

# ---- draw: normal = hue trail, ts = glowing gold
old_start = s.index("  // —— 金色拖尾（时停时更亮、带柔光叠影）")
old_end = s.index("  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }")
new_draw = """  // —— 拖尾：平时彩色残影；时停时发光金色
  const frameKey = heroFrame();
  for (const g of ghosts) {
    const k = 1 - g.t / g.life;
    if (g.ts) {
      const gold = ghostSprite(frameKey, 0, true);
      if (!gold) continue;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);
      // 外发光：放大一圈的低透明度金影
      ctx.save();
      ctx.globalAlpha = 0.16 * k;
      ctx.scale(1.22, 1.22);
      ctx.drawImage(gold, -gold.width / 2, -gold.height);
      ctx.restore();
      // 本体
      ctx.globalAlpha = 0.34 * k;
      ctx.drawImage(gold, -gold.width / 2, -gold.height);
      // 金色拉丝
      ctx.globalAlpha = 0.34 * k;
      ctx.strokeStyle = 'rgba(255, 214, 130, 0.95)';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(-g.facing * 10, -6);
      ctx.lineTo(-g.facing * (26 + 36 * k), -6);
      ctx.stroke();
      ctx.restore();
    } else {
      const im = ghostSprite(frameKey, g.hue, false);
      if (!im) continue;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.34 * k;
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);
      ctx.drawImage(im, -im.width / 2, -im.height);
      ctx.restore();
    }
  }
"""
s = s[:old_start] + new_draw + s[old_end:]
print("ok: two-mode draw")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

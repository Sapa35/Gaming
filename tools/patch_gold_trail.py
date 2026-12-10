# -*- coding: utf-8 -*-
"""Golden trail, no square spark particles."""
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


# ---- 1) remove the time-stop spark particles
start = s.index("  if (ts.active && Math.abs(player.vx) > 60 && Math.random() < 0.55) {")
end = s.index("  for (let i = ghosts.length - 1; i >= 0; i--) {", start)
s = s[:start] + s[end:]
print("ok: removed ts sparks")

# ---- 2) golden baked sprite (no hue buckets)
rep("""function ghostSprite(key, hue) {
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
    """function ghostSprite(key) {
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
    "gold sprite bake")

# ---- 3) golden draw loop
old_start = s.index("  // —— 赛博拖尾：色相流动的残影（时停时叠加色散与光束）")
old_end = s.index("  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }")
new_draw = """  // —— 金色拖尾（时停时更亮、带柔光叠影）
  const frameKey = heroFrame();
  for (const g of ghosts) {
    const k = 1 - g.t / g.life;
    const hot = g.ts;
    const main = ghostSprite(frameKey);
    if (!main) continue;
    ctx.save();
    ctx.globalCompositeOperation = hot ? 'screen' : 'lighter';
    ctx.translate(g.x, g.y);
    if (g.facing < 0) ctx.scale(-1, 1);
    if (hot) {
      // 柔光叠影：两层错位金影
      ctx.globalAlpha = 0.10 * k;
      ctx.drawImage(main, -main.width / 2 - 2, -main.height);
      ctx.drawImage(main, -main.width / 2 + 2, -main.height);
      ctx.globalAlpha = 0.30 * k;
      ctx.drawImage(main, -main.width / 2, -main.height);
      // 尾部金色拉丝
      ctx.globalAlpha = 0.32 * k;
      ctx.strokeStyle = 'rgba(255, 214, 130, 0.9)';
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(-g.facing * 10, -6);
      ctx.lineTo(-g.facing * (26 + 34 * k), -6);
      ctx.stroke();
    } else {
      ctx.globalAlpha = 0.36 * k;
      ctx.drawImage(main, -main.width / 2, -main.height);
    }
    ctx.restore();
  }
"""
s = s[:old_start] + new_draw + s[old_end:]
print("ok: golden draw")

# ---- 4) drop the unused bucket constant
s = s.replace("const GHOST_BUCKETS = 12;     // 色相分档，预烘焙避免每帧 filter\n", "")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

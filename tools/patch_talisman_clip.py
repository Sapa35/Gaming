# -*- coding: utf-8 -*-
"""Talisman: clip instead of erase (no residue). Trail/hero: redraw above the ts tint."""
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


# ---------- 1) talisman: draw the original texture clipped at the burn line
rep("""    // 复用同一块离屏画布：避免每次击杀都新建 canvas（移动端会耗尽 canvas 配额）
    if (!drawWords.scratch) {
      drawWords.scratch = document.createElement('canvas');
      drawWords.scratch.width = TW; drawWords.scratch.height = TH;
    }
    const scratch = drawWords.scratch;
    const g = scratch.getContext('2d');
    g.clearRect(0, 0, TW, TH);
    g.drawImage(tex, 0, 0);

    // 30% 起开始自下而上燃烧
    const burn = k < 0.45 ? 0 : (k - 0.45) / 0.55;
    let front = TH;
    if (burn > 0) {
      front = TH * (1 - burn);
      g.globalCompositeOperation = 'destination-out';
      if (!w.nz) w.nz = Array.from({ length: TW }, () => Math.random() * 6 - 3);
      for (let x = 0; x < TW; x++) {
        const yy = front + w.nz[x] - 4;
        if (yy >= TH) continue;
        g.fillRect(x, Math.max(0, yy), 1, TH - Math.max(0, yy));
      }
      g.globalCompositeOperation = 'source-over';
      // 焦边：不规则的黑褐色带 + 一圈暗红余烬
      for (let x = 0; x < TW; x++) {
        const yy = Math.max(0, front + w.nz[x]);
        g.fillStyle = 'rgba(30,14,8,0.92)';
        g.fillRect(x, yy - 3, 1, 3);
        g.fillStyle = 'rgba(120,36,12,0.55)';
        g.fillRect(x, yy - 5, 1, 2);
      }
    }""",
    """    // 30% 起开始自下而上燃烧；用 clip 直接裁掉烧过的部分（不依赖像素擦除，绝无残留）
    const burn = k < 0.45 ? 0 : (k - 0.45) / 0.55;
    let front = TH;
    if (burn > 0) {
      front = TH * (1 - burn);
      if (!w.nz) w.nz = Array.from({ length: TW }, () => Math.random() * 6 - 3);
    }""",
    "talisman clip prep")

rep("""    const sh = Math.floor(TH / SLICES);
    for (let i = 0; i < SLICES; i++) {
      const sy = i * sh;
      const hh2 = (i === SLICES - 1) ? (TH - sy) : sh;
      const off = Math.sin(w.t * 11 - i * 0.7) * (0.5 + i * 0.05);
      ctx.drawImage(scratch, 0, sy, TW, hh2, -TW / 2 + off, -TH / 2 + sy, TW, hh2);
    }""",
    """    const sh = Math.floor(TH / SLICES);
    const avgCut = front;
    for (let i = 0; i < SLICES; i++) {
      const sy = i * sh;
      const shh = (i === SLICES - 1) ? (TH - sy) : sh;
      if (sy >= avgCut) break;                       // 整片已烧掉
      const off = Math.sin(w.t * 11 - i * 0.7) * (0.5 + i * 0.05);
      // 每片按该片的火线裁切（含同一套噪声，边缘才自然）
      const col = Math.max(0, Math.min(TW - 1, Math.round(TW / 2)));
      const cut = avgCut + (w.nz[col] || 0);
      const hh2 = Math.max(0, Math.min(shh, cut - sy));
      if (hh2 <= 0) continue;
      ctx.drawImage(tex, 0, sy, TW, hh2, -TW / 2 + off, -TH / 2 + sy, TW, hh2);
      // 火线处的焦边
      if (sy + shh > cut - 2) {
        ctx.fillStyle = 'rgba(30,14,8,0.85)';
        ctx.fillRect(-TW / 2 + off, -TH / 2 + cut - 2, TW, 2);
      }
    }""",
    "talisman clipped draw")

# ---------- 2) ghosts: draw above the tint when time-stop
old_ghost_head = "  // —— 拖尾：平时彩色残影；时停时发光金色\n  const frameKey = heroFrame();\n  for (const g of ghosts) {"
rep(old_ghost_head,
    "  // —— 拖尾：平时彩色残影；时停时发光金色（时停时改到滤镜层之上绘制）\n  const frameKey = heroFrame();\n  for (const g of ghosts) {\n    if (ts.active) continue;",
    "skip ghosts in world when ts")

rep("""    // 主角不受时停滤镜影响：在色调层之上重绘一次
    if (!player.dead) {""",
    """    // 时停时：金色拖尾与主角都画在滤镜层之上，保持原本亮度
    ctx.save();
    ctx.translate(W / 2, H / 2);
    ctx.scale(z, z);
    ctx.translate(-W / 2 + sx, -H / 2 + sy);
    for (const g of ghosts) {
      const k2 = 1 - g.t / g.life;
      if (!g.ts) continue;
      const gold = ghostSprite(heroFrame(), 0, true);
      if (!gold) continue;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.globalAlpha = 0.34 * k2;
      ctx.translate(g.x, g.y);
      if (g.facing < 0) ctx.scale(-1, 1);
      ctx.drawImage(gold, -gold.width / 2, -gold.height);
      ctx.globalAlpha = 0.34 * k2;
      ctx.strokeStyle = 'rgba(255, 214, 130, 0.95)';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(-g.facing * 10, -6);
      ctx.lineTo(-g.facing * (26 + 36 * k2), -6);
      ctx.stroke();
      ctx.restore();
    }
    ctx.restore();
    if (!player.dead) {""",
    "redraw gold ghosts above tint")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

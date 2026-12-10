# -*- coding: utf-8 -*-
"""Revert talisman to the long-standing version; drop the trail streak; draw words above flash."""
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


# ---- 1) remove the tail streak (both places)
rep("""      ctx.globalAlpha = 0.34 * k2;
      ctx.strokeStyle = 'rgba(255, 214, 130, 0.95)';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(-g.facing * 10, -6);
      ctx.lineTo(-g.facing * (26 + 36 * k2), -6);
      ctx.stroke();
      ctx.restore();""",
    """      ctx.restore();""",
    "streak (ts redraw)")

rep("""      ctx.globalAlpha = 0.34 * k;
      ctx.strokeStyle = 'rgba(255, 214, 130, 0.95)';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(-g.facing * 10, -6);
      ctx.lineTo(-g.facing * (26 + 34 * k), -6);
      ctx.stroke();
      ctx.restore();""",
    """      ctx.restore();""",
    "streak (world)")

# ---- 2) talisman back to the old timing/size (no stamp pop)
rep("words.push({ x, y, t: 0, life: 1.05 });", "words.push({ x, y, t: 0, life: 1.15 });", "life 1.15")
rep("const burn = k < 0.45 ? 0 : (k - 0.45) / 0.55;", "const burn = k < 0.40 ? 0 : (k - 0.40) / 0.60;", "burn 40%")

rep("""    // —— 盖符：从大迅速缩小 + 轻微倾斜，像把符纸拍上去
    const STAMP = 0.09 / w.life;            // 前 ~65ms 完成
    const st = Math.min(1, k / STAMP);
    const ease = 1 - Math.pow(1 - st, 3);
    const popScale = (2.6 - 1.6 * ease);    // 2.6x -> 1.0x
    const sc = BASE * (k < STAMP ? popScale : 1);
    const floatY = w.y - 10 * Math.min(1, k * 2.2) + Math.sin(w.t * 9) * 1.2;
    const sway = (1 - ease) * 0.35 + Math.sin(w.t * 5) * 0.02;""",
    """    const sc = BASE;
    const floatY = w.y - 26 * k + Math.sin(w.t * 6) * 2;
    const sway = Math.sin(w.t * 3.4) * 0.05;""",
    "no stamp pop")

rep("ctx.globalAlpha = Math.min(1, k * 14) * (k > 0.9 ? (1 - (k - 0.9) / 0.1) : 1);",
    "ctx.globalAlpha = Math.min(1, k * 8) * (k > 0.92 ? (1 - (k - 0.92) / 0.08) : 1);",
    "alpha ramp")

# ---- 3) draw words after flash so they are never washed out
rep("""  drawRain(ts.active ? 0 : dt);
  ctx.restore();

  drawWords();
""",
    """  drawRain(ts.active ? 0 : dt);
  ctx.restore();
""",
    "remove early drawWords")

rep("""  if (flash > 0) {
    ctx.globalAlpha = flash * 0.5; ctx.fillStyle = '#ffd9e0';
    ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
  }
  drawHUD();""",
    """  if (flash > 0) {
    ctx.globalAlpha = flash * 0.5; ctx.fillStyle = '#ffd9e0';
    ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1;
  }
  drawWords();          // 画在闪白之上，出现即可见
  drawHUD();""",
    "drawWords after flash")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

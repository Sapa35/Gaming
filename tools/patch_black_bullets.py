# -*- coding: utf-8 -*-
"""Enraged boss: red bullets (parryable) + black bullets (unparryable)."""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    if old not in s:
        print("MISS:", tag)
        return
    s = s.replace(old, new, 1)
    print("ok:", tag)


# 1) 狂暴第二波改成黑色不可弹反
rep("""      projectiles.push({
        x: boss.x + boss.facing * 18, y: boss.y - 58 - w * 10,
        vx: Math.cos(a) * (230 + w * 30), vy: Math.sin(a) * (230 + w * 30), r: 4,
        own: 'enemy', col: w ? '#ffb07a' : '#ff7a86', life: 3.2
      });""",
    """      projectiles.push({
        x: boss.x + boss.facing * 18, y: boss.y - 58 - w * 10,
        vx: Math.cos(a) * (230 + w * 30), vy: Math.sin(a) * (230 + w * 30), r: w ? 5 : 4,
        own: 'enemy',
        col: w ? '#120a18' : '#ff7a86',
        noParry: !!w,          // 黑弹：不可弹反
        life: 3.2
      });""",
    "black bullets")

# 2) 弹反逻辑跳过黑弹
rep("""      const p = projectiles[i];
      if (p.own !== 'enemy') continue;""",
    """      const p = projectiles[i];
      if (p.own !== 'enemy' || p.noParry) continue;   // 黑弹弹不掉""",
    "skip parry")

# 3) 黑弹外观：暗紫核 + 品红外圈
rep("""  for (const p of projectiles) {
    ctx.save();
    ctx.fillStyle = p.col; ctx.globalAlpha = 0.35;""",
    """  for (const p of projectiles) {
    if (p.noParry) {
      // 黑弹：外圈品红光环 + 黑色实心，和红弹明显区分
      ctx.save();
      ctx.globalAlpha = 0.55;
      ctx.strokeStyle = '#ff2e7a'; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r + 3 + Math.sin(clock * 18) * 1.2, 0, Math.PI * 2); ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.fillStyle = '#0a0610';
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = 'rgba(255,46,122,0.55)';
      ctx.beginPath(); ctx.arc(p.x, p.y, 1.4, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      continue;
    }
    ctx.save();
    ctx.fillStyle = p.col; ctx.globalAlpha = 0.35;""",
    "black bullet look")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

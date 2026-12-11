# -*- coding: utf-8 -*-
"""Blink -> three rotating arrays around the body; richer jump bagua."""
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


# 1) 瞬移不再踩地阵，改成身上三圈
rep("  bagua.push({ x: toX, y: fromY - 2, t: 0, life: 0.55, spin: dir });",
    "  auras.push({ t: 0, life: 0.55, spin: dir });", "blink aura")

# 2) 声明 + 更新
rep("const ghosts = [];            // 赛博拖尾残影",
    "const ghosts = [];            // 赛博拖尾残影\nconst auras = [];             // 移形换影：环绕法阵", "aura array")

rep("""  for (const b of bagua) drawBagua(b);""",
    """  for (const b of bagua) drawBagua(b);
  for (const au of auras) drawAura(au);""", "aura draw call")

rep("""  for (let i = bagua.length - 1; i >= 0; i--) {
    bagua[i].t += dt;
    if (bagua[i].t >= bagua[i].life) bagua.splice(i, 1);
  }""",
    """  for (let i = bagua.length - 1; i >= 0; i--) {
    bagua[i].t += dt;
    if (bagua[i].t >= bagua[i].life) bagua.splice(i, 1);
  }
  for (let i = auras.length - 1; i >= 0; i--) {
    auras[i].t += dt;
    if (auras[i].t >= auras[i].life) auras.splice(i, 1);
  }""", "aura update")

rep("  pendingSpawns.length = 0; deathT = 0;",
    "  pendingSpawns.length = 0; auras.length = 0; deathT = 0;", "aura reset")

# 3) 绘制：三圈竖立的法阵环绕身体
rep("function drawBagua(b) {",
    """function drawAura(au) {
  // 移形换影：三圈竖立法阵绕身旋转（与跳跃的地面阵明显不同）
  const k = au.t / au.life;
  if (k >= 1) return;
  const a = Math.sin(Math.min(1, k * 1.2) * Math.PI) * 0.95;
  const cx = player.x, cy = player.y - 30;
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = a;
  for (let n = 0; n < 3; n++) {
    const rr = 22 + n * 9;
    const rot = au.t * (5 + n * 1.6) * au.spin;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot);
    ctx.scale(1, 0.92 - n * 0.06);
    // 外环 + 刻度
    ctx.strokeStyle = n === 1 ? 'rgba(200,170,255,0.95)' : 'rgba(150,235,255,0.9)';
    ctx.lineWidth = 2 - n * 0.4;
    ctx.beginPath(); ctx.arc(0, 0, rr, 0, Math.PI * 2); ctx.stroke();
    for (let i = 0; i < 12; i++) {
      const ang = i * Math.PI / 6;
      const len = i % 3 === 0 ? 5 : 2.5;
      ctx.beginPath();
      ctx.moveTo(Math.cos(ang) * (rr - len), Math.sin(ang) * (rr - len));
      ctx.lineTo(Math.cos(ang) * rr, Math.sin(ang) * rr);
      ctx.stroke();
    }
    // 三爻短线
    if (n === 2) {
      for (let i = 0; i < 8; i++) {
        const ang = i * Math.PI / 4;
        const bars = BAGUA_BARS[i];
        for (let q = 0; q < 3; q++) {
          const r0 = rr + 3 + q * 3;
          ctx.lineWidth = 1.4;
          ctx.beginPath();
          if (bars[q]) {
            ctx.moveTo(Math.cos(ang) * r0 - 3, Math.sin(ang) * r0);
            ctx.lineTo(Math.cos(ang) * r0 + 3, Math.sin(ang) * r0);
          } else {
            ctx.moveTo(Math.cos(ang) * r0 - 4, Math.sin(ang) * r0);
            ctx.lineTo(Math.cos(ang) * r0 - 1.4, Math.sin(ang) * r0);
            ctx.moveTo(Math.cos(ang) * r0 + 1.4, Math.sin(ang) * r0);
            ctx.lineTo(Math.cos(ang) * r0 + 4, Math.sin(ang) * r0);
          }
          ctx.stroke();
        }
      }
    }
    ctx.restore();
  }
  ctx.restore();
}

function drawBagua(b) {""", "drawAura")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

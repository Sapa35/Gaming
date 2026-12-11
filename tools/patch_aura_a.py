# -*- coding: utf-8 -*-
"""Aura = 太极八卦环 (option A)."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()

start = s.index("function drawAura(au) {")
end = s.index("function drawBagua(b) {")
new = """function drawAura(au) {
  // 太极八卦环：外圈卦象 + 环心太极，绕身旋转
  const k = au.t / au.life;
  if (k >= 1) return;
  const a = Math.sin(Math.min(1, k * 1.2) * Math.PI) * 0.95;
  const CX = player.x, CY = player.y - 30;
  const R = 34;
  const spin = au.t * 3.4 * au.spin;

  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = a;

  // 光晕
  const gl = ctx.createRadialGradient(CX, CY, 4, CX, CY, R + 12);
  gl.addColorStop(0, 'rgba(120,235,255,0.20)');
  gl.addColorStop(1, 'rgba(120,235,255,0)');
  ctx.fillStyle = gl;
  ctx.beginPath(); ctx.arc(CX, CY, R + 12, 0, Math.PI * 2); ctx.fill();

  ctx.translate(CX, CY);
  ctx.rotate(spin);

  // 外圈
  ctx.strokeStyle = 'rgba(140,240,255,0.92)';
  ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(0, 0, R, 0, Math.PI * 2); ctx.stroke();

  // 八个卦象（三爻，沿圆周切向排布）
  for (let i = 0; i < 8; i++) {
    const ang = -Math.PI / 2 + i * Math.PI / 4;
    const bars = BAGUA_BARS[i];
    ctx.save();
    ctx.rotate(ang + Math.PI / 2);
    ctx.translate(0, -(R - 11));
    for (let q = 0; q < 3; q++) {
      const yy = (q - 1) * 4.2;
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = 'rgba(160,245,255,0.85)';
      ctx.beginPath();
      if (bars[q] || q === 2) {
        ctx.moveTo(-6, yy); ctx.lineTo(6, yy);
      } else {
        ctx.moveTo(-6, yy); ctx.lineTo(-1.6, yy);
        ctx.moveTo(1.6, yy); ctx.lineTo(6, yy);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  // 环心太极（半透明，不遮挡角色）
  const rr = 11;
  ctx.globalAlpha = a * 0.55;
  ctx.fillStyle = 'rgba(240,236,226,0.95)';
  ctx.beginPath(); ctx.arc(0, 0, rr, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(26,22,30,0.95)';
  ctx.beginPath(); ctx.arc(0, 0, rr, -Math.PI / 2, Math.PI / 2); ctx.fill();
  ctx.beginPath(); ctx.arc(0, -rr / 2, rr / 2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(240,236,226,0.95)';
  ctx.beginPath(); ctx.arc(0, rr / 2, rr / 2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(26,22,30,0.95)';
  ctx.beginPath(); ctx.arc(0, -rr / 2, 2, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(240,236,226,0.95)';
  ctx.beginPath(); ctx.arc(0, rr / 2, 2, 0, Math.PI * 2); ctx.fill();

  ctx.restore();
}

"""
s = s[:start] + new + s[end:]
io.open(JS, "w", encoding="utf-8").write(s)
print("aura = taiji + bagua")

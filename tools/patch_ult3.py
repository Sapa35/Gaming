# -*- coding: utf-8 -*-
"""Draw the Zhong Kui avatar (golden translucent giant) + its HUD bar."""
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


# ---- draw after the hero so the avatar wraps around him
rep("  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }",
    """  if (ult.active) drawUlt();
  if (!player.dead) { shadow(player.x, player.y, 30); drawPlayer(); }
  if (ult.active) drawUltSword();""",
    "draw ult")

rep("function drawBoss() {",
    """function drawUlt() {
  // 法天象地：金色半透明钟馗巨像笼罩主角，尺寸接近 Boss（2 倍主角高）
  const t = ult.t;
  const x = player.x, y = player.y;
  const H2 = 96;                       // 巨像高度（与 boss 同量级）
  const pulse = 0.9 + 0.1 * Math.sin(t * 4);
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';

  // 外层光晕
  const g = ctx.createRadialGradient(x, y - H2 * 0.55, 8, x, y - H2 * 0.55, H2 * 0.95);
  g.addColorStop(0, `rgba(255,210,120,${0.20 * pulse})`);
  g.addColorStop(1, 'rgba(255,170,60,0)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y - H2 * 0.55, H2 * 0.95, 0, Math.PI * 2); ctx.fill();

  // 巨像身体（半透明金）
  ctx.fillStyle = 'rgba(255,198,96,0.26)';
  ctx.beginPath();
  ctx.moveTo(x - 26, y);
  ctx.lineTo(x - 20, y - H2 * 0.62);
  ctx.lineTo(x - 13, y - H2 * 0.78);
  ctx.lineTo(x + 13, y - H2 * 0.78);
  ctx.lineTo(x + 20, y - H2 * 0.62);
  ctx.lineTo(x + 26, y);
  ctx.closePath(); ctx.fill();

  // 头 + 冠冕
  ctx.beginPath(); ctx.arc(x, y - H2 * 0.86, 12, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(255,224,150,0.55)';
  ctx.fillRect(x - 14, y - H2 * 0.86 - 14, 28, 4);
  ctx.fillRect(x - 9, y - H2 * 0.86 - 20, 18, 6);

  // 双目
  ctx.fillStyle = 'rgba(255,120,80,0.85)';
  ctx.fillRect(x - 7, y - H2 * 0.87, 3, 2);
  ctx.fillRect(x + 4, y - H2 * 0.87, 3, 2);

  // 轮廓光
  ctx.strokeStyle = `rgba(255,220,140,${0.55 * pulse})`;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(x - 26, y); ctx.lineTo(x - 20, y - H2 * 0.62);
  ctx.lineTo(x - 13, y - H2 * 0.78);
  ctx.stroke();
  ctx.restore();
}

function drawUltSword() {
  // 斩妖剑：长度约为主角身高 2 倍
  const sw = ult.swordT > 0 ? ult.swordT / 0.3 : 0;
  const ang = -0.5 + (1 - sw) * 1.5;          // 挥砍弧线
  const len = 116;
  const x = player.x + player.facing * 8;
  const y = player.y - 30;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(player.facing, 1);
  ctx.rotate(ang);
  ctx.globalCompositeOperation = 'lighter';
  // 剑身
  const g = ctx.createLinearGradient(0, 0, len, 0);
  g.addColorStop(0, 'rgba(255,236,180,0.85)');
  g.addColorStop(1, 'rgba(255,190,90,0.15)');
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(0, -3); ctx.lineTo(len - 16, -2); ctx.lineTo(len, 0);
  ctx.lineTo(len - 16, 2); ctx.lineTo(0, 3);
  ctx.closePath(); ctx.fill();
  // 护手
  ctx.fillStyle = 'rgba(255,214,130,0.9)';
  ctx.fillRect(-2, -7, 5, 14);
  ctx.restore();
}

function drawBoss() {""",
    "draw ult funcs")

# ---- HUD: ultimate charge + avatar hp bar
rep("function drawHUD() {",
    """function drawHUD() {
  // 大招：金色巨像血条（与 Boss 血条同款）
  if (ult.active) {
    const w = 240, x = (W - w) / 2, y = 30;
    ctx.save();
    ctx.fillStyle = 'rgba(10,6,16,0.8)';
    ctx.fillRect(x - 3, y - 3, w + 6, 16);
    ctx.fillStyle = 'rgba(255,200,110,0.22)';
    ctx.fillRect(x, y, w, 10);
    const k = Math.max(0, ult.hp / ult.maxHp);
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, '#ffd27a');
    grad.addColorStop(1, '#fff2c8');
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w * k, 10);
    ctx.fillStyle = '#ffe9b8';
    ctx.font = 'bold 9px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('法 天 象 地 · 钟 馗 真 身', W / 2, y - 8);
    ctx.textAlign = 'left';
    ctx.restore();
  } else if (ultReady) {
    ctx.save();
    ctx.fillStyle = 'rgba(255,214,130,0.9)';
    ctx.font = 'bold 10px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('法天象地 · 就绪（U）', W / 2, 24 + Math.sin(clock * 5) * 1.5);
    ctx.textAlign = 'left';
    ctx.restore();
  }""",
    "ult hud")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

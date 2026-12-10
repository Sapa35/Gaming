# -*- coding: utf-8 -*-
"""Boss: attack interaction, contact damage, drawing + HUD bar."""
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


# ---- player sword hits the boss
rep("""    for (const e of enemies) {
      if (e.dead || player.hitSet.has(e)) continue;
      if (rectsOverlap(hb, e.box())) { player.hitSet.add(e); hitEnemy(e, 1, player.facing); }
    }""",
    """    for (const e of enemies) {
      if (e.dead || player.hitSet.has(e)) continue;
      if (rectsOverlap(hb, e.box())) { player.hitSet.add(e); hitEnemy(e, 1, player.facing); }
    }
    if (boss.alive && !boss.dead && !player.hitSet.has(boss)) {
      if (rectsOverlap(hb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
        player.hitSet.add(boss);
        hitBoss(player.facing);
      }
    }""",
    "sword hits boss")

# ---- boss contact damage (inside updateBoss)
rep("""  if (boss.cd <= 0) {
    boss.cd = boss.enraged ? 1.05 : 1.7;""",
    """  // 贴身伤害
  if (!player.dead && player.iframes <= 0) {
    const pb = { x: player.x - 11, y: player.y - 46, w: 22, h: 46 };
    if (rectsOverlap(pb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
      hurtPlayer(boss.x);
    }
  }

  if (boss.cd <= 0) {
    boss.cd = boss.enraged ? 1.05 : 1.7;""",
    "boss contact damage")

# ---- draw the boss (called in the world layer)
rep("function drawPlatforms() {",
    """function drawBoss() {
  if (!boss.alive && !boss.dead) return;
  const t = boss.t;
  const bob = Math.sin(t * 2.2) * 1.4;
  const x = boss.x, y = boss.y + bob;
  const enraged = boss.enraged;

  if (boss.dead) {
    const k = Math.max(0, boss.deadT / 1.1);
    ctx.save();
    ctx.globalAlpha = k;
    ctx.translate(x, y);
    ctx.scale(1 + (1 - k) * 0.4, 1 + (1 - k) * 0.4);
    drawSprite('enemy_brute_idle_0', 0, 0, false, true, 0, 1);
    ctx.restore();
    return;
  }

  // 影子 / 光环
  ctx.save();
  const g = ctx.createRadialGradient(x, y - 50, 6, x, y - 50, 74);
  g.addColorStop(0, enraged ? 'rgba(255,70,110,0.30)' : 'rgba(180,60,90,0.22)');
  g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y - 50, 74, 0, Math.PI * 2); ctx.fill();
  ctx.restore();

  // 本体：放大版的精英机器人 + 头冠符文
  ctx.save();
  ctx.translate(x, y);
  if (boss.facing < 0) ctx.scale(-1, 1);
  const im = spr('enemy_brute_idle_0');
  if (im && im.complete) {
    const sc = 1.75;
    ctx.save();
    if (boss.hitT > 0) ctx.filter = 'brightness(2.4) saturate(0.5)';
    ctx.drawImage(im, -im.width * sc / 2, -im.height * sc, im.width * sc, im.height * sc);
    ctx.restore();
  }
  // 背上悬浮的符阵
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = 0.5 + 0.2 * Math.sin(t * 6);
  ctx.strokeStyle = enraged ? '#ff8095' : '#ffd08a';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(0, -74, 15 + Math.sin(t * 3) * 2, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, -74, 9, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}

function drawPlatforms() {""",
    "drawBoss")

rep("  ctx.translate(-Math.round(camX), 0);\n  drawPlatforms();",
    "  ctx.translate(-Math.round(camX), 0);\n  drawPlatforms();\n  drawBoss();",
    "draw boss hook")

# ---- boss HP bar in the HUD
rep("function drawHUD() {",
    """function drawHUD() {
  if (boss.alive && !boss.dead) {
    const w = 260, x = (W - w) / 2, y = 30;
    ctx.save();
    ctx.fillStyle = 'rgba(10,6,16,0.8)';
    ctx.fillRect(x - 3, y - 3, w + 6, 16);
    ctx.fillStyle = 'rgba(255,90,110,0.25)';
    ctx.fillRect(x, y, w, 10);
    const k = Math.max(0, boss.hp / boss.maxHp);
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, '#ff5a6e');
    grad.addColorStop(1, boss.enraged ? '#ffd27a' : '#ff9aa6');
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w * k, 10);
    ctx.fillStyle = '#f2eee6';
    ctx.font = 'bold 9px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('关 底 · 镇 守 者', W / 2, y - 8);
    ctx.textAlign = 'left';
    ctx.restore();
  }""",
    "boss hp bar")

io.open(JS, "w", encoding="utf-8").write(s)
print("step 5 done")

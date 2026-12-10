# -*- coding: utf-8 -*-
"""Seam pillars between background panels + a stage boss."""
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


# ---------------------------------------------------------------- seam pillars
rep("""    const im = spr(pick(i));
    if (!im || !im.complete) continue;
    ctx.drawImage(im, 0, 0, W, GROUND, px, 0, W, GROUND);
  }""",
    """    const im = spr(pick(i));
    if (!im || !im.complete) continue;
    ctx.drawImage(im, 0, 0, W, GROUND, px, 0, W, GROUND);
    drawSeamPillar(px);
  }""",
    "seam pillar call")

rep("function drawPlatforms() {",
    """function drawSeamPillar(px) {
  // 背景板接缝处立一根电线杆 + 墙面，把拼接痕迹变成「场景分隔」
  const x = px;
  if (x < -40 || x > W + 40) return;
  ctx.save();
  const g = ctx.createLinearGradient(x - 26, 0, x + 26, 0);
  g.addColorStop(0, 'rgba(6,5,12,0)');
  g.addColorStop(0.5, 'rgba(6,5,12,0.92)');
  g.addColorStop(1, 'rgba(6,5,12,0)');
  ctx.fillStyle = g;
  ctx.fillRect(x - 26, 0, 52, GROUND);
  // 杆身
  ctx.fillStyle = '#14121c';
  ctx.fillRect(x - 3, 40, 6, GROUND - 40);
  ctx.fillStyle = '#241f30';
  ctx.fillRect(x - 2, 40, 2, GROUND - 40);
  // 横担 + 线
  ctx.strokeStyle = 'rgba(40,36,52,0.9)'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(x - 12, 58); ctx.lineTo(x + 12, 58);
  ctx.moveTo(x - 9, 70); ctx.lineTo(x + 9, 70); ctx.stroke();
  // 青色小灯
  ctx.fillStyle = 'rgba(64,222,238,0.75)';
  ctx.fillRect(x - 1, 84, 2, 2);
  ctx.restore();
}

function drawPlatforms() {""",
    "drawSeamPillar")

# ---------------------------------------------------------------- boss
rep("""  { x: 3300, list: [['drone', 3420], ['reaper', 3460]] },
];""",
    """  { x: 3300, list: [['drone', 3420], ['reaper', 3460]] },
];

const BOSS_X = 3620;
const boss = { alive: false, dead: false, x: BOSS_X, y: GROUND, vx: 0, vy: 0,
               w: 52, h: 96, hp: 26, maxHp: 26, facing: -1, t: 0, cd: 1.6,
               state: 'idle', hitT: 0, deadT: 0, enraged: false, phase: 0 };

function spawnBoss() {
  boss.alive = true; boss.dead = false;
  boss.x = BOSS_X; boss.y = GROUND; boss.hp = boss.maxHp;
  boss.t = 0; boss.cd = 1.4; boss.state = 'idle'; boss.enraged = false; boss.phase = 0;
  addShake(9); flash = 0.55;
  ring(boss.x, boss.y - 50, 20, 300, '#ff5a6e', 0.7, 4);
  sfx('banish');
}""",
    "boss state")

rep("""function hitEnemy(e, dmg, dir) {
  if (e.dead) return;""",
    """function hitBoss(dir) {
  if (boss.dead) return;
  boss.hp -= 1;
  boss.hitT = 0.16;
  addShake(7); flash = Math.max(flash, 0.25); hitstop = Math.max(hitstop, 0.06);
  puff(boss.x + dir * 10, boss.y - boss.h * 0.6, 14, '#ffd9a0', 220, 0.4);
  ring(boss.x, boss.y - boss.h * 0.6, 4, 40, '#ffe0b0', 0.3, 2);
  sfx('hit');
  if (boss.hp <= 0) {
    boss.dead = true; boss.deadT = 1.1; boss.alive = false;
    addShake(14); flash = 1; hitstop = Math.max(hitstop, 0.2);
    ring(boss.x, boss.y - 50, 20, 340, '#ffd0a0', 0.9, 5);
    for (let i = 0; i < 4; i++) charm(boss.x + (Math.random() - 0.5) * 40, boss.y - 40 - i * 14, 3, 120, 160);
    banishWord(boss.x, boss.y - 60);
    gameState = 'win'; winT = 0;
  } else if (boss.hp <= boss.maxHp * 0.5) {
    boss.enraged = true;
  }
}

function hitEnemy(e, dmg, dir) {
  if (e.dead) return;""",
    "hitBoss")

rep("""function updateWaves(dt) {
  if (gameState !== 'play' || player.dead) return;""",
    """function updateBoss(dt) {
  if (!boss.alive || boss.dead || gameState !== 'play') return;
  boss.t += dt; boss.cd = Math.max(0, boss.cd - dt);
  boss.hitT = Math.max(0, boss.hitT - dt);
  const dx = player.x - boss.x;
  boss.facing = dx >= 0 ? 1 : -1;
  const spd = boss.enraged ? 92 : 58;
  if (Math.abs(dx) > 90) boss.x += Math.sign(dx) * spd * dt;
  boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));

  if (boss.cd <= 0) {
    boss.cd = boss.enraged ? 1.05 : 1.7;
    const n = boss.enraged ? 5 : 3;
    for (let i = 0; i < n; i++) {
      const a = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x) + (i - (n - 1) / 2) * 0.16;
      projectiles.push({ x: boss.x + boss.facing * 18, y: boss.y - 58,
        vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, r: 4, hostile: true, life: 3.2 });
    }
    ring(boss.x, boss.y - 58, 6, 44, '#ff7a86', 0.3, 2);
    sfx('shoot');
  }
}

function updateWaves(dt) {
  if (gameState !== 'play' || player.dead) return;
  if (!boss.alive && !boss.dead && player.x > BOSS_X - 300) spawnBoss();""",
    "updateBoss")

rep("""  updateEnemies(worldDt);
  updateProjectiles(worldDt);""",
    """  updateEnemies(worldDt);
  updateBoss(worldDt);
  updateProjectiles(worldDt);""",
    "boss tick")

rep("""  camX = 0;
  for (const sp of SPAWNS) sp.done = false;""",
    """  camX = 0;
  boss.alive = false; boss.dead = false; boss.hp = boss.maxHp;
  for (const sp of SPAWNS) sp.done = false;""",
    "boss reset")

io.open(JS, "w", encoding="utf-8").write(s)
print("step 4 done")

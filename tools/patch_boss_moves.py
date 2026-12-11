# -*- coding: utf-8 -*-
"""Boss moveset: bullet spread, charge, summon, ground slam."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()

start = s.index("function updateBoss(dt) {")
end = s.index("function updateWaves(dt)")
new = """let bossActIdx = 0;
function updateBoss(dt) {
  if (!boss.alive || boss.dead || gameState !== 'play') return;
  boss.t += dt; boss.hitT = Math.max(0, boss.hitT - dt);
  const dx = player.x - boss.x;
  const dist = Math.abs(dx);
  boss.facing = dx >= 0 ? 1 : -1;
  boss.state = boss.state || 'idle';
  boss.actT = (boss.actT || 0) - dt;

  // ---- 贴身伤害
  if (!player.dead && player.iframes <= 0) {
    const pb = { x: player.x - 11, y: player.y - 46, w: 22, h: 46 };
    if (rectsOverlap(pb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
      hurtPlayer(boss.x);
    }
  }

  // ---- 状态机
  if (boss.state === 'idle') {
    boss.cd = Math.max(0, boss.cd - dt);
    const spd = boss.enraged ? 92 : 58;
    if (dist > 96) boss.x += Math.sign(dx) * spd * dt;
    else if (dist < 60) boss.x -= Math.sign(dx) * spd * 0.6 * dt;
    if (boss.cd <= 0) {
      // 按距离与阶段挑选招式
      const pool = ['shoot'];
      if (dist > 130) pool.push('charge', 'charge');
      if (dist < 260) pool.push('slam');
      if (boss.enraged) pool.push('summon', 'charge', 'slam');
      const pick = pool[(bossActIdx++) % pool.length];
      boss.state = pick === 'charge' ? 'chargeWind' : pick;
      boss.actT = pick === 'charge' ? 0.55 : (pick === 'summon' ? 0.9 : (pick === 'slam' ? 0.75 : 0.25));
      if (pick === 'shoot') { boss.state = 'idle'; boss.cd = boss.enraged ? 1.05 : 1.7; bossShoot(); }
      else if (pick === 'summon') { addShake(4); ring(boss.x, boss.y - 60, 10, 90, '#ff5a6e', 0.5, 3); }
      else if (pick === 'slam') { boss.vy = -260; addShake(3); }
    }
  } else if (boss.state === 'chargeWind') {
    boss.cd = 0.05;
    if (boss.actT <= 0) { boss.state = 'charging'; boss.actT = 0.5; boss.vx = boss.facing * 560; sfx('slash'); addShake(5); }
  } else if (boss.state === 'charging') {
    boss.x += boss.vx * dt;
    boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));
    puff(boss.x - boss.facing * 14, boss.y - 20, 2, '#ffb0a0', 90, 0.35);
    if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.7 : 1.1; boss.vx = 0; }
  } else if (boss.state === 'summon') {
    if (boss.actT <= 0.45 && !boss.summoned) {
      boss.summoned = true;
      for (const side of [-1, 1]) {
        const sx = Math.max(3400, Math.min(WORLD_W - 80, boss.x + side * 70));
        spawnEnemy(boss.enraged ? 'brute' : 'reaper', sx);
        ring(sx, GROUND - 26, 6, 44, '#ff5a6e', 0.4, 2);
      }
      addShake(4);
    }
    if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.9 : 1.4; boss.summoned = false; }
  } else if (boss.state === 'slam') {
    boss.vy += 1400 * dt;
    boss.y += boss.vy * dt;
    if (boss.y >= GROUND && boss.vy > 0) {
      boss.y = GROUND; boss.vy = 0;
      boss.state = 'idle'; boss.cd = boss.enraged ? 0.8 : 1.2;
      // 落地符阵：两圈冲击波
      addShake(12); flash = Math.max(flash, 0.35);
      ring(boss.x, GROUND, 10, 150, '#ffd27a', 0.55, 4);
      ring(boss.x, GROUND, 6, 100, '#ff7a86', 0.4, 3);
      if (!player.dead && player.iframes <= 0 && Math.abs(player.x - boss.x) < 110) hurtPlayer(boss.x);
      sfx('hit');
    }
  }

  boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));
  if (boss.y > GROUND) boss.y = GROUND;
}

function bossShoot() {
  const n = boss.enraged ? 5 : 3;
  for (let i = 0; i < n; i++) {
    const a = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x) + (i - (n - 1) / 2) * 0.16;
    projectiles.push({ x: boss.x + boss.facing * 18, y: boss.y - 58,
      vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, r: 4,
      own: 'enemy', col: '#ff7a86', life: 3.2 });
  }
  ring(boss.x, boss.y - 58, 6, 44, '#ff7a86', 0.3, 2);
  sfx('shoot');
}

"""
s = s[:start] + new + s[end:]

# 重置时清状态
s = s.replace("boss.t = 0; boss.cd = 1.4; boss.state = 'idle';",
              "boss.t = 0; boss.cd = 1.4; boss.state = 'idle'; boss.actT = 0; boss.y = GROUND; boss.vy = 0; boss.summoned = false;")

io.open(JS, "w", encoding="utf-8").write(s)
print("boss moveset installed")

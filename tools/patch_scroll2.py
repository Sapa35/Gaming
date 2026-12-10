# -*- coding: utf-8 -*-
"""Camera + parallax background + level spawns."""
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


# ------------------------------------------------ camera update, called from update()
rep("""  updatePlayer(dt);
  updateEnemies(worldDt);""",
    """  updatePlayer(dt);
  updateCamera(dt);
  updateEnemies(worldDt);""",
    "camera hook")

rep("""function updateWave""", """function updateCamera(dt) {
  const target = Math.max(0, Math.min(WORLD_W - W, player.x - W * 0.42));
  camX += (target - camX) * Math.min(1, dt * 6.5);
}

function updateWave""",
    "updateCamera")

# ------------------------------------------------ spawns along the level
rep("""function updateWaves(dt) {
  if (gameState !== 'play' || player.dead) return;
  if (waveIndex >= 0 && enemies.some(e => !e.dead)) return;
  if (waveIndex >= WAVES.length - 1) { gameState = 'win'; winT = 0; sfx('win'); return; }
  waveTimer -= dt;
  if (waveTimer <= 0) {
    waveIndex++;
    for (const [t, x] of WAVES[waveIndex].list) spawnEnemy(t, x);
    waveTimer = 1.0; addShake(2);
  }
}""",
    """const SPAWNS = [
  { x: 620, list: [['reaper', 760]] },
  { x: 900, list: [['reaper', 1040], ['drone', 980]] },
  { x: 1250, list: [['sniper', 1420], ['reaper', 1360]] },
  { x: 1600, list: [['brute', 1760], ['reaper', 1700]] },
  { x: 1950, list: [['drone', 2080], ['sniper', 2140], ['reaper', 2060]] },
  { x: 2300, list: [['brute', 2480], ['brute', 2540]] },
  { x: 2650, list: [['sniper', 2800], ['drone', 2760], ['reaper', 2840]] },
  { x: 2980, list: [['brute', 3120], ['reaper', 3080], ['sniper', 3180]] },
  { x: 3300, list: [['drone', 3420], ['reaper', 3460]] },
];

function updateWaves(dt) {
  if (gameState !== 'play' || player.dead) return;
  for (const sp of SPAWNS) {
    if (!sp.done && player.x > sp.x - 40) {
      sp.done = true;
      for (const [t, x] of sp.list) spawnEnemy(t, x);
      addShake(1.5);
    }
  }
}""",
    "level spawns")

# ------------------------------------------------ startGame resets
rep("""  waveIndex = -1; waveTimer = 0.8; winT = 0; gameState = 'play';""",
    """  camX = 0;
  for (const sp of SPAWNS) sp.done = false;
  waveIndex = -1; waveTimer = 0.8; winT = 0; gameState = 'play';""",
    "reset spawns")

rep("  player.x = 120; player.y = GROUND; player.vx = player.vy = 0;",
    "  player.x = 96; player.y = GROUND; player.vx = player.vy = 0;",
    "start pos")

# ------------------------------------------------ render: themed bg + world scroll
rep("""  const camX = (player.x - W / 2) * 0.10;
  const drift = Math.sin(clock * 0.45) * 1.2;
  const bg = spr('bg');
  if (bg && bg.complete) ctx.drawImage(bg, -camX * 0.3 + drift, -Math.abs(camX) * 0.05 + Math.sin(clock * 0.31) * 0.8);
  drawLights();""",
    """  ctx.restore();      // 背景在屏幕空间做视差，不跟随世界位移
  drawLevelBg();
  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.scale(z, z);
  ctx.translate(-W / 2 + sx, -H / 2 + sy);
  ctx.translate(-Math.round(camX), 0);""",
    "parallax split")

io.open(JS, "w", encoding="utf-8").write(s)
print("step 2 done")

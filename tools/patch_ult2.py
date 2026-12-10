# -*- coding: utf-8 -*-
import io
import os
import sys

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


rep("""function hurtPlayer(from) {
  if (player.iframes > 0 || player.dead) return;""",
    """function hurtPlayer(from) {
  if (player.iframes > 0 || player.dead) return;
  if (ult.active) {                       // 法天象地：伤害打在钟馗巨像上
    ult.hp -= 1;
    player.iframes = 0.55;
    addShake(5); flash = Math.max(flash, 0.25);
    puff(player.x, player.y - 40, 14, '#ffd27a', 200, 0.5);
    ring(player.x, player.y - 40, 8, 60, '#ffd27a', 0.4, 3);
    sfx('block');
    return;
  }""", "hurt to avatar")

rep("  Space: 'stop',", "  Space: 'stop',\n  KeyU: 'ult',                        // U = 法天象地", "key U")

rep("  updatePlayer(dt);\n  updateCamera(dt);",
    "  updatePlayer(dt);\n  updateUlt(dt);\n  if (pressed('ult')) tryUlt();\n  updateCamera(dt);",
    "ult tick")

rep("  pendingSpawns.length = 0;",
    "  pendingSpawns.length = 0; killCount = 0; ultReady = false; ult.active = false; ult.hp = 0;",
    "ult reset")

# 剑气：命中敌人 + 命中 boss，穿透（不立即消失）
rep("""    if (p.own === 'player') {
      for (const e of enemies) {
        if (e.dead) continue;
        if (rectsOverlap({ x: p.x - p.r, y: p.y - p.r, w: p.r * 2, h: p.r * 2 }, e.box())) {
          hitEnemy(e, 1, Math.sign(p.vx) || 1);
          projectiles.splice(i, 1);
          break;
        }
      }
    }""",
    """    if (p.own === 'player') {
      const box = { x: p.x - p.r, y: p.y - p.r, w: p.r * 2, h: p.r * 2 };
      let hitAny = false;
      for (const e of enemies) {
        if (e.dead) continue;
        if (rectsOverlap(box, e.box())) { hitEnemy(e, 1, Math.sign(p.vx) || 1); hitAny = true; }
      }
      if (boss.alive && !boss.dead && rectsOverlap(box, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
        hitBoss(Math.sign(p.vx) || 1); hitAny = true;
      }
      if (hitAny && !p.ultWave) projectiles.splice(i, 1);
    }""", "ult wave hits")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

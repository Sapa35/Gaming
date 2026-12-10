# -*- coding: utf-8 -*-
"""Boss bullets deflectable + ultimate '法天象地'."""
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


# ---------------------------------------------------------------- boss bullets deflectable
rep("""      projectiles.push({ x: boss.x + boss.facing * 18, y: boss.y - 58,
        vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, r: 4, hostile: true, life: 3.2 });""",
    """      projectiles.push({ x: boss.x + boss.facing * 18, y: boss.y - 58,
        vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, r: 4,
        own: 'enemy', col: '#ff7a86', life: 3.2 });""",
    "boss bullets owned by enemy")

# ---------------------------------------------------------------- ultimate state
rep("let gateX = 0;",
    """let gateX = 0;
const ULT_NEED = 10;                 // 击杀数达标才能放大招
let killCount = 0, ultReady = false;
const ult = { active: false, hp: 0, maxHp: 8, t: 0, swordT: 0, cd: 0 };""",
    "ult state")

# count kills
rep("""  sfx('hit'); sfx('banish');
}""",
    """  sfx('hit'); sfx('banish');
  killCount++;
  if (killCount >= ULT_NEED) ultReady = true;
}""",
    "kill counter")

# ---------------------------------------------------------------- activation + update
rep("""function updateTimeStop(dt) {""",
    """function tryUlt() {
  if (ult.active || !ultReady || player.dead) return;
  ult.active = true; ult.hp = ult.maxHp; ult.t = 0; ult.swordT = 0;
  ultReady = false; killCount = 0;
  ring(player.x, player.y - 30, 20, 220, '#ffd27a', 0.8, 5);
  addShake(8); flash = 0.5;
  sfx('banish');
}

function updateUlt(dt) {
  if (!ult.active) return;
  ult.t += dt;
  ult.swordT = Math.max(0, ult.swordT - dt);
  if (pressed('attack') && ult.cd <= 0) {
    // 巨剑挥砍：释放剑气冲击波
    ult.cd = 0.55; ult.swordT = 0.3;
    const dir = player.facing;
    projectiles.push({
      x: player.x + dir * 40, y: player.y - 40, vx: dir * 430, vy: 0,
      r: 16, own: 'player', col: '#ffd27a', life: 1.1, ultWave: true, dmg: 3
    });
    addShake(6);
    sfx('slash');
  }
  ult.cd = Math.max(0, ult.cd - dt);
  if (ult.hp <= 0) {
    ult.active = false;
    for (let i = 0; i < 20; i++) puff(player.x, player.y - 40, 1, '#ffd27a', 160, 0.6);
    addShake(10);
  }
}

function updateTimeStop(dt) {""",
    "ult logic")

# route player damage into the avatar
rep("function hurtPlayer(", """function hurtPlayer(""", "hurtPlayer exists")
i = s.index("function hurtPlayer(")
j = s.index("\n}", i)
body = s[i:j]
if "ult.active" not in body:
    s = s[:i] + body.replace("function hurtPlayer(", "function hurtPlayer(", 1) + s[j:]

io.open(JS, "w", encoding="utf-8").write(s)
print("part 1 done")

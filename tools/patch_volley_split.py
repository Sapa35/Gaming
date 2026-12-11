# -*- coding: utf-8 -*-
"""Red volley then (delayed) black volley, so the player has room to react."""
import io
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    if old not in s:
        sys.exit("anchor missing: " + tag)
    s = s.replace(old, new, 1)
    print("ok:", tag)


# 1) 弹幕分成两段：红色立即、黑色延迟 0.6s
rep("""function bossShoot() {
  // 两波连射，每波更密集
  const waves = boss.enraged ? 2 : 1;
  const n = boss.enraged ? 9 : 6;
  const base = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x);
  for (let w = 0; w < waves; w++) {
    for (let i = 0; i < n; i++) {
      const a = base + (i - (n - 1) / 2) * 0.15 + (w ? 0.075 : 0);
      projectiles.push({
        x: boss.x + boss.facing * 18, y: boss.y - 58 - w * 10,
        vx: Math.cos(a) * (230 + w * 30), vy: Math.sin(a) * (230 + w * 30), r: w ? 5 : 4,
        own: 'enemy',
        col: w ? '#120a18' : '#ff7a86',
        noParry: !!w,          // 黑弹：不可弹反
        life: 3.2
      });
    }
  }
  ring(boss.x, boss.y - 58, 6, 50, '#ff7a86', 0.3, 2);
  sfx('shoot');
}""",
    """const bossQueue = [];            // 延迟招式队列

function bossVolley(kind) {
  // kind: 'red' 可弹反 / 'black' 不可弹反
  const black = kind === 'black';
  const n = black ? 7 : (boss.enraged ? 9 : 6);
  const base = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x);
  for (let i = 0; i < n; i++) {
    const a = base + (i - (n - 1) / 2) * (black ? 0.13 : 0.15);
    projectiles.push({
      x: boss.x + boss.facing * 18, y: boss.y - 58 + (black ? 6 : 0),
      vx: Math.cos(a) * (black ? 250 : 230), vy: Math.sin(a) * (black ? 250 : 230),
      r: black ? 5 : 4,
      own: 'enemy',
      col: black ? '#120a18' : '#ff7a86',
      noParry: black,
      life: 3.2
    });
  }
  ring(boss.x, boss.y - 58, 6, 50, black ? '#ff2e7a' : '#ff7a86', 0.3, 2);
  sfx('shoot');
}

function bossShoot() {
  bossVolley('red');                       // 先来一波可弹反的
  if (boss.enraged) bossQueue.push({ t: 1.0, kind: 'black' });   // 1 秒后再来黑弹
}""",
    "two-phase volley")

# 2) 每帧处理延迟队列
rep("""  boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));
  if (boss.y > GROUND) boss.y = GROUND;""",
    """  // 延迟弹幕
  for (let i = bossQueue.length - 1; i >= 0; i--) {
    bossQueue[i].t -= dt;
    if (bossQueue[i].t <= 0) {
      bossVolley(bossQueue[i].kind);
      bossQueue.splice(i, 1);
    }
  }

  boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));
  if (boss.y > GROUND) boss.y = GROUND;""",
    "queue tick")

# 3) 重开时清空队列
rep("boss.summoned = false;", "boss.summoned = false; bossQueue.length = 0;", "reset queue")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

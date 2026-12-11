# -*- coding: utf-8 -*-
import io
import os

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


# 更多弹幕：数量加倍、速度略提、扇面更宽
rep("""function bossShoot() {
  const n = boss.enraged ? 5 : 3;
  for (let i = 0; i < n; i++) {
    const a = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x) + (i - (n - 1) / 2) * 0.16;
    projectiles.push({ x: boss.x + boss.facing * 18, y: boss.y - 58,
      vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, r: 4,
      own: 'enemy', col: '#ff7a86', life: 3.2 });
  }
  ring(boss.x, boss.y - 58, 6, 44, '#ff7a86', 0.3, 2);
  sfx('shoot');
}""",
    """function bossShoot() {
  // 两波连射，每波更密集
  const waves = boss.enraged ? 2 : 1;
  const n = boss.enraged ? 9 : 6;
  const base = Math.atan2((player.y - 30) - (boss.y - 56), player.x - boss.x);
  for (let w = 0; w < waves; w++) {
    for (let i = 0; i < n; i++) {
      const a = base + (i - (n - 1) / 2) * 0.15 + (w ? 0.075 : 0);
      projectiles.push({
        x: boss.x + boss.facing * 18, y: boss.y - 58 - w * 10,
        vx: Math.cos(a) * (230 + w * 30), vy: Math.sin(a) * (230 + w * 30), r: 4,
        own: 'enemy', col: w ? '#ffb07a' : '#ff7a86', life: 3.2
      });
    }
  }
  ring(boss.x, boss.y - 58, 6, 50, '#ff7a86', 0.3, 2);
  sfx('shoot');
}""",
    "more bullets")

# 弹幕出现得更频繁一些
rep("      const pool = ['shoot', 'charge'];",
    "      const pool = ['shoot', 'shoot', 'charge'];",
    "pool bias")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

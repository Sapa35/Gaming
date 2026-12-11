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


rep("""      const pool = ['shoot'];
      if (dist > 130) pool.push('charge', 'charge');
      if (dist < 260) pool.push('slam');
      if (boss.enraged) pool.push('summon', 'charge', 'slam');""",
    """      // 冲锋不再按距离排除：先僵直蓄力再冲
      const pool = ['shoot', 'charge'];
      if (dist < 220) pool.push('slam');
      if (boss.enraged) pool.push('summon', 'charge', 'slam');""",
    "pool")

rep("""      boss.state = pick === 'charge' ? 'chargeWind' : pick;
      boss.actT = pick === 'charge' ? 0.55 : (pick === 'summon' ? 0.9 : (pick === 'slam' ? 0.75 : 0.25));""",
    """      boss.state = pick === 'charge' ? 'chargeWind' : pick;
      boss.actT = pick === 'charge' ? 0.60 : (pick === 'summon' ? 0.9 : (pick === 'slam' ? 0.55 : 0.25));
      if (pick === 'charge') { boss.vx = 0; addShake(3); ring(boss.x, boss.y - 50, 8, 70, '#ff5a6e', 0.5, 3); }""",
    "charge windup")

rep("      else if (pick === 'slam') { boss.vy = -260; addShake(3); }",
    "      else if (pick === 'slam') { boss.vy = -430; addShake(5); ring(boss.x, GROUND, 8, 120, '#ffd27a', 0.5, 3); }",
    "slam jump")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

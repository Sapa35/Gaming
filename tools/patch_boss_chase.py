# -*- coding: utf-8 -*-
"""Boss must close distance: charge when far, and walk further left."""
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


# 1) 走位范围放宽：能追到更左边
rep("boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));",
    "boss.x = Math.max(3300, Math.min(WORLD_W - 60, boss.x));", "wider bounds")
rep("boss.x = Math.max(3380, Math.min(WORLD_W - 60, boss.x));",
    "boss.x = Math.max(3300, Math.min(WORLD_W - 60, boss.x));", "wider bounds (charging)")

# 2) 按距离决定招式：远距离必定冲锋
rep("""      // 冲锋不再按距离排除：先僵直蓄力再冲
      const pool = ['shoot', 'shoot', 'charge'];
      if (dist < 220) pool.push('slam');
      if (boss.enraged) pool.push('summon', 'charge', 'slam');""",
    """      // 远距离一定冲锋（把距离拉回来），近距离用弹幕/砸地
      let pool;
      if (dist > 200) pool = ['charge', 'charge', 'shoot'];
      else if (dist > 96) pool = ['charge', 'shoot', 'slam'];
      else pool = ['shoot', 'shoot', 'slam'];
      if (boss.enraged) pool.push('summon');""",
    "distance pool")

# 3) 太远时不再慢慢挪，直接留在原地等冲锋（避免贴墙打转）
rep("""    const spd = boss.enraged ? 92 : 58;
    if (dist > 96) boss.x += Math.sign(dx) * spd * dt;
    else if (dist < 60) boss.x -= Math.sign(dx) * spd * 0.6 * dt;""",
    """    const spd = boss.enraged ? 92 : 58;
    if (dist > 96 && dist < 260) boss.x += Math.sign(dx) * spd * dt;
    else if (dist < 60) boss.x -= Math.sign(dx) * spd * 0.6 * dt;""",
    "hold at range")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

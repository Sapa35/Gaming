# -*- coding: utf-8 -*-
"""Guarantee periodic charges regardless of distance."""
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


# 冲锋冷却：即使贴身，每隔几秒也会冲一次
rep("""      // 远距离一定冲锋（把距离拉回来），近距离用弹幕/砸地
      let pool;
      if (dist > 260) pool = ['charge', 'charge', 'shoot'];
      else if (dist > 96) pool = ['charge', 'shoot', 'slam'];
      else pool = ['shoot', 'shoot', 'slam'];""",
    """      // 远距离一定冲锋；贴身时也会周期性冲锋（chargeCd 归零就强制）
      let pool;
      if (boss.chargeCd <= 0) pool = ['charge'];
      else if (dist > 260) pool = ['charge', 'charge', 'shoot'];
      else if (dist > 96) pool = ['charge', 'shoot', 'slam'];
      else pool = ['shoot', 'shoot', 'slam'];""",
    "charge cooldown pool")

# 起手预留一个小冷却，避免一开场就贴脸冲
rep("  boss.actT = (boss.actT || 0) - dt;",
    "  boss.actT = (boss.actT || 0) - dt;\n  boss.chargeCd = (boss.chargeCd === undefined ? 4 : boss.chargeCd) - dt;",
    "chargeCd tick")

# 冲锋结束后重置冷却
rep("if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.7 : 1.1; boss.vx = 0; }",
    "if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.7 : 1.1; boss.vx = 0; boss.chargeCd = boss.enraged ? 3.2 : 5.0; }",
    "reset chargeCd")

# 重开时清零
rep("boss.summoned = false; bossQueue.length = 0;",
    "boss.summoned = false; bossQueue.length = 0; boss.chargeCd = 4;",
    "reset on start")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

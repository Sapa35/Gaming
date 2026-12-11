# -*- coding: utf-8 -*-
"""Ease the enraged phase: fewer stacked threats, more breathing room."""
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


# 1) 狂暴冲锋间隔 6.5 -> 9
rep("boss.chargeCd = boss.enraged ? 6.5 : 10.0;",
    "boss.chargeCd = boss.enraged ? 9.0 : 10.0;", "charge cd")

# 2) 红黑弹幕间隔 1.0 -> 1.5 秒
rep("if (boss.enraged) bossQueue.push({ t: 1.0, kind: 'black' });",
    "if (boss.enraged) bossQueue.push({ t: 1.5, kind: 'black' });", "volley gap")

# 3) 黑弹数量与速度下调
rep("const n = black ? 7 : (boss.enraged ? 9 : 6);",
    "const n = black ? 5 : (boss.enraged ? 8 : 6);", "black count")
rep("vx: Math.cos(a) * (black ? 250 : 230), vy: Math.sin(a) * (black ? 250 : 230),",
    "vx: Math.cos(a) * (black ? 210 : 230), vy: Math.sin(a) * (black ? 210 : 230),", "black speed")

# 4) 狂暴弹幕节奏放慢
rep("boss.cd = boss.enraged ? 1.05 : 1.7;",
    "boss.cd = boss.enraged ? 1.45 : 1.7;", "shoot cd")

# 5) 召唤每场最多 2 次，且召唤后额外冷却
rep("""    if (boss.actT <= 0) { boss.state = 'idle'; boss.cd = boss.enraged ? 0.9 : 1.4; boss.summoned = false; }""",
    """    if (boss.actT <= 0) {
      boss.state = 'idle'; boss.cd = boss.enraged ? 1.8 : 2.2; boss.summoned = false;
      boss.summonedTotal = (boss.summonedTotal || 0) + 1;
    }""",
    "summon cooldown")

rep("if (boss.enraged) pool.push('summon');",
    "if (boss.enraged && (boss.summonedTotal || 0) < 2) pool.push('summon');",
    "summon cap")

# 6) 重开清计数
rep("boss.summoned = false; bossQueue.length = 0; boss.chargeCd = 4;",
    "boss.summoned = false; boss.summonedTotal = 0; bossQueue.length = 0; boss.chargeCd = 6;",
    "reset summon count")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

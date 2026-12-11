# -*- coding: utf-8 -*-
"""Boss arena: left wall for the player so the boss can always reach them."""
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


rep("const bossQueue = [];            // 延迟招式队列",
    "const bossQueue = [];            // 延迟招式队列\nlet arenaLeft = 0;               // Boss 战左边界（玩家不能退出战场）",
    "arena var")

# 开战时划定战场左边
rep("  boss.t = 0; boss.cd = 1.4; boss.state = 'idle';",
    "  arenaLeft = Math.max(0, boss.x - 520);\n  boss.t = 0; boss.cd = 1.4; boss.state = 'idle';",
    "arena on spawn")

# Boss 可以在整个战场内移动
rep("boss.x = Math.max(3300, Math.min(WORLD_W - 60, boss.x));",
    "boss.x = Math.max(arenaLeft + 60, Math.min(WORLD_W - 60, boss.x));", "bounds 1")
rep("boss.x = Math.max(3300, Math.min(WORLD_W - 60, boss.x));",
    "boss.x = Math.max(arenaLeft + 60, Math.min(WORLD_W - 60, boss.x));", "bounds 2")

# 玩家不能退出战场（左墙）
rep("""  player.vy += GRAV * dt;
  player.vy = Math.min(player.vy, MAXFALL);""",
    """  player.vy += GRAV * dt;
  player.vy = Math.min(player.vy, MAXFALL);
  if (arenaLeft > 0 && player.x < arenaLeft) { player.x = arenaLeft; player.vx = Math.max(player.vx, 0); }""",
    "player left wall")

# 重开清零
rep("boss.summoned = false; bossQueue.length = 0; boss.chargeCd = 4;",
    "boss.summoned = false; bossQueue.length = 0; boss.chargeCd = 4; arenaLeft = 0;",
    "reset arena")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

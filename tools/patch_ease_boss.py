# -*- coding: utf-8 -*-
"""Overall difficulty pass: lower HP, fewer bullets, no passive contact damage."""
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


# 1) 血量 26 -> 16
rep("w: 52, h: 96, hp: 26, maxHp: 26,", "w: 52, h: 96, hp: 16, maxHp: 16,", "boss hp")

# 2) 贴身伤害只在冲锋时生效（站着砍不会被撞死）
rep("""  // ---- 贴身伤害
  if (!player.dead && player.iframes <= 0) {
    const pb = { x: player.x - 11, y: player.y - 46, w: 22, h: 46 };
    if (rectsOverlap(pb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
      hurtPlayer(boss.x);
    }
  }""",
    """  // ---- 贴身伤害：只有冲锋撞到才判定（平时可以贴身输出）
  if (boss.state === 'charging' && !player.dead && player.iframes <= 0) {
    const pb = { x: player.x - 11, y: player.y - 46, w: 22, h: 46 };
    if (rectsOverlap(pb, { x: boss.x - boss.w / 2, y: boss.y - boss.h, w: boss.w, h: boss.h })) {
      hurtPlayer(boss.x);
    }
  }""",
    "contact only on charge")

# 3) 弹幕变少
rep("const n = black ? 5 : (boss.enraged ? 8 : 6);",
    "const n = black ? 4 : (boss.enraged ? 5 : 4);", "bullet count")

# 4) 移动更慢
rep("const spd = boss.enraged ? 92 : 58;", "const spd = boss.enraged ? 72 : 46;", "boss speed")

# 5) 冲锋间隔再拉长
rep("boss.chargeCd = boss.enraged ? 9.0 : 10.0;",
    "boss.chargeCd = boss.enraged ? 10.0 : 12.0;", "charge cd")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

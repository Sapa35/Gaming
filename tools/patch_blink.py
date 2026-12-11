# -*- coding: utf-8 -*-
"""Roll -> 移形换影 (blink forward 3 body widths with effects)."""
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


# ---- 用瞬移替换翻滚
start = s.index("function tryRoll() {")
end = s.index("function tryJump() {")
new_fn = """function tryRoll() {
  // 移形换影：瞬移到前方约三个身位
  if (player.dead || player.blinkCd > 0) return;
  if (player.state === 'attack') return;
  const dist = 108;
  const fromX = player.x, fromY = player.y;
  const dir = player.facing;
  const toX = Math.max(24, Math.min(WORLD_W - 24, fromX + dir * dist));

  // 起点：残影炸开
  for (let i = 0; i < 6; i++) {
    ghosts.push({
      x: fromX - dir * i * 4, y: fromY, facing: dir,
      t: 0, life: 0.28 + i * 0.02, hue: 190 + i * 12, ts: false
    });
  }
  puff(fromX, fromY - 26, 10, '#9ef0ff', 130, 0.45);
  ring(fromX, fromY - 28, 4, 34, '#9ef0ff', 0.32, 2);

  // 瞬移
  player.x = toX;
  player.iframes = Math.max(player.iframes, 0.22);
  player.blinkCd = 0.75;
  player.squash = 1.06;

  // 终点：符阵 + 残影
  for (let i = 1; i <= 5; i++) {
    ghosts.push({
      x: toX - dir * i * 3, y: fromY, facing: dir,
      t: 0, life: 0.22 + i * 0.01, hue: 280 - i * 10, ts: false
    });
  }
  bagua.push({ x: toX, y: fromY - 2, t: 0, life: 0.55, spin: dir });
  ring(toX, fromY - 30, 6, 52, '#c9a6ff', 0.4, 3);
  puff(toX, fromY - 24, 12, '#c9a6ff', 150, 0.5);
  addShake(3);
  sfx('jump');
}

"""
s = s[:start] + new_fn + s[end:]
print("ok: blink function")

# ---- 冷却字段初始化
rep("player.rollCd = Math.max(0, player.rollCd - dt);",
    "player.rollCd = Math.max(0, player.rollCd - dt);\n  player.blinkCd = Math.max(0, (player.blinkCd || 0) - dt);",
    "blink cd tick")

# ---- 去掉翻滚状态分支（不再有 roll 状态）
rep("""  if (player.state === 'roll') {
    player.rollT -= dt;
    player.vx *= Math.pow(0.06, dt);
    if (player.rollT <= 0) { player.state = player.onGround ? 'idle' : 'air'; }
  } else if (player.state === 'attack') {""",
    """  if (player.state === 'attack') {""",
    "drop roll state")

# ---- 文案
rep("ctx.fillText('攻击 J（可弹反子弹）      翻滚 L      时停 空格', W / 2, 172);",
    "ctx.fillText('攻击 J（可弹反子弹）      移形换影 L      时停 空格', W / 2, 172);",
    "desktop text")
rep("ctx.fillText('「斩」攻击（可弹反）   「翻」翻滚   「停」时停   「法」大招', W / 2, 172);",
    "ctx.fillText('「斩」攻击（可弹反）   「移」移形换影   「停」时停   「法」大招', W / 2, 172);",
    "mobile text")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

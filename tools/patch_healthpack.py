# -*- coding: utf-8 -*-
"""Health pack after 3 waves, with a paused "useless" dialog."""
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


# ---- 状态
rep("let arenaLeft = 0;",
    """let arenaLeft = 0;
let clearedGroups = 0;            // 已清场次数
let pack = null;                  // 血包
let packSpawned = false;
let dialogT = -1;                 // >=0 表示弹窗中（游戏暂停）""",
    "state")

# ---- 清场计数 + 刷血包
rep("""  // 清场即解除封锁（没有活着的敌人，且队列已空）
  if (gateX > 0 && pendingSpawns.length === 0 && !enemies.some(e => !e.dead)) gateX = 0;""",
    """  // 清场即解除封锁（没有活着的敌人，且队列已空）
  if (gateX > 0 && pendingSpawns.length === 0 && !enemies.some(e => !e.dead)) {
    gateX = 0;
    clearedGroups++;
    if (clearedGroups >= 3 && !packSpawned) {
      packSpawned = true;
      // 找一栋中景建筑，把血包放在它屋顶上
      let host = null;
      for (const b of MID_BUILDINGS) {
        if (b.x + b.w > player.x + 40 && b.x < player.x + 520) { host = b; break; }
      }
      if (host) {
        pack = { x: host.x + host.w / 2, y: GROUND - host.h + host.roof - 12, t: 0 };
      } else {
        pack = { x: player.x + 180, y: GROUND - 120, t: 0 };
      }
    }
  }""",
    "spawn pack")

# ---- 拾取 + 弹窗暂停
rep("""  updateTimeStop(dt);""",
    """  if (dialogT >= 0) {
    dialogT += dt;
    if (dialogT > 0.35 && (pressed('attack') || pressed('jump') || pressed('start') || pressed('restart'))) {
      dialogT = -1;
    }
    return;
  }

  if (pack) {
    pack.t += dt;
    if (!player.dead && Math.abs(player.x - pack.x) < 30 && Math.abs((player.y - 30) - pack.y) < 64) {
      pack = null;
      dialogT = 0;                 // 触发弹窗并暂停
      flash = Math.max(flash, 0.4);
      for (let i = 0; i < 16; i++) puff(player.x, player.y - 30, 1, '#ff8fa0', 160, 0.6);
    }
  }

  updateTimeStop(dt);""",
    "pickup + pause")

# ---- 重置
rep("  pendingSpawns.length = 0; auras.length = 0; deathT = 0;",
    "  pendingSpawns.length = 0; auras.length = 0; deathT = 0;\n  clearedGroups = 0; pack = null; packSpawned = false; dialogT = -1;",
    "reset")

# ---- 绘制血包（世界层）
rep("  drawGate();",
    """  drawGate();
  if (pack) {
    const pu = 0.75 + 0.25 * Math.sin(pack.t * 5);
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    const g = ctx.createRadialGradient(pack.x, pack.y, 2, pack.x, pack.y, 34);
    g.addColorStop(0, `rgba(255,120,140,${0.45 * pu})`);
    g.addColorStop(1, 'rgba(255,80,110,0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(pack.x, pack.y, 34, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    ctx.save();
    ctx.translate(pack.x, pack.y + Math.sin(pack.t * 3) * 2);
    ctx.fillStyle = '#f4ece0';
    ctx.fillRect(-9, -7, 18, 14);
    ctx.fillStyle = '#d81e2c';
    ctx.fillRect(-2.5, -5, 5, 10);
    ctx.fillRect(-6, -1.5, 12, 5);
    ctx.restore();
  }""",
    "draw pack")

# ---- 弹窗（屏幕层）
rep("  } else if (player.dead) {",
    """  } else if (dialogT >= 0) {
    const a = Math.min(1, dialogT * 6);
    ctx.fillStyle = `rgba(6,5,10,${0.62 * a})`;
    ctx.fillRect(0, 0, W, H);
    const bw = 300, bh = 78, bx = (W - bw) / 2, by = H / 2 - bh / 2;
    ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(20,16,24,0.96)';
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = '#ffd27a'; ctx.lineWidth = 2;
    ctx.strokeRect(bx + 1, by + 1, bw - 2, bh - 2);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffe9b8'; ctx.font = 'bold 13px monospace';
    ctx.fillText('能回满血的药包', W / 2, by + 30);
    ctx.fillStyle = '#b9b2c8'; ctx.font = '11px monospace';
    ctx.fillText('但因为你只有一滴血所以并没有什么用', W / 2, by + 52);
    ctx.fillStyle = '#6f6880'; ctx.font = '9px monospace';
    ctx.fillText(IS_TOUCH ? '点击继续' : '按任意键继续', W / 2, by + 68);
    ctx.globalAlpha = 1;
    ctx.textAlign = 'left';
  } else if (player.dead) {""",
    "dialog draw")

# ---- 点击继续
rep("canvas.addEventListener('pointerdown', () => {   // 手机：点击画面重来",
    "canvas.addEventListener('pointerdown', () => {   // 手机：点击画面重来\n  if (dialogT > 0.35) { dialogT = -1; return; }",
    "tap dismiss")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

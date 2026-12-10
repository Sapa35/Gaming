# -*- coding: utf-8 -*-
"""Use the Zhong Kui sprites for the ultimate; move its HP bar to the top-left."""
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


# ---- replace the polygon avatar with the sprite
i = s.index("function drawUlt() {")
j = s.index("function drawUltSword() {")
new_ult = """function drawUlt() {
  const t = ult.t;
  const im = spr('ult_avatar');
  if (!im || !im.complete) return;
  const pulse = 0.86 + 0.14 * Math.sin(t * 4);
  const sc = 0.78;                       // 高度约 117px，与 Boss 同量级
  const w = im.width * sc, h = im.height * sc;
  const x = player.x, y = player.y + 4;

  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  // 光晕
  const g = ctx.createRadialGradient(x, y - h * 0.55, 8, x, y - h * 0.55, h * 0.85);
  g.addColorStop(0, `rgba(255,206,110,${0.22 * pulse})`);
  g.addColorStop(1, 'rgba(255,170,60,0)');
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(x, y - h * 0.55, h * 0.85, 0, Math.PI * 2); ctx.fill();
  // 巨像本体（沿玩家朝向镜像）
  ctx.globalAlpha = 0.82 * pulse;
  ctx.translate(x, y);
  if (player.facing < 0) ctx.scale(-1, 1);
  ctx.drawImage(im, -w / 2, -h, w, h);
  ctx.restore();
}

"""
s = s[:i] + new_ult + s[j:]
print("ok: avatar sprite")

# ---- sword sprite
i2 = s.index("function drawUltSword() {")
j2 = s.index("function drawBoss() {")
new_sword = """function drawUltSword() {
  const im = spr('ult_sword');
  if (!im || !im.complete) return;
  const sw = ult.swordT > 0 ? ult.swordT / 0.3 : 0;
  const ang = -0.75 + (1 - sw) * 1.7;      // 挥砍弧线
  ctx.save();
  ctx.translate(player.x + player.facing * 10, player.y - 46);
  ctx.scale(player.facing, 1);
  ctx.rotate(ang);
  ctx.globalCompositeOperation = 'lighter';
  ctx.globalAlpha = 0.92;
  ctx.drawImage(im, -10, -im.height / 2);
  ctx.restore();
}

"""
s = s[:i2] + new_sword + s[j2:]
print("ok: sword sprite")

# ---- HP bar to top-left, smaller
i3 = s.index("  // 大招：金色巨像血条（与 Boss 血条同款）")
j3 = s.index("  } else if (ultReady) {")
new_bar = """  // 大招：金色巨像血条（左上角，小尺寸）
  if (ult.active) {
    const w = 150, hh = 7, x = 16, y = 52;
    ctx.save();
    ctx.fillStyle = 'rgba(10,6,16,0.72)';
    ctx.fillRect(x - 2, y - 2, w + 4, hh + 4);
    ctx.fillStyle = 'rgba(255,200,110,0.20)';
    ctx.fillRect(x, y, w, hh);
    const k = Math.max(0, ult.hp / ult.maxHp);
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, '#ffd27a');
    grad.addColorStop(1, '#fff2c8');
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w * k, hh);
    ctx.fillStyle = '#ffe9b8';
    ctx.font = 'bold 7px monospace';
    ctx.fillText('法天象地', x, y - 5);
    ctx.restore();
"""
s = s[:i3] + new_bar + s[j3:]
print("ok: hp bar moved")

# ---- preload sprites
rep("loadImg('fx_sky', 'assets/sprites/fx_sky.png');",
    "loadImg('fx_sky', 'assets/sprites/fx_sky.png');\nloadImg('ult_avatar', 'assets/sprites/ult_avatar.png');\nloadImg('ult_sword', 'assets/sprites/ult_sword.png');",
    "preload")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

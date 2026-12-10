# -*- coding: utf-8 -*-
"""Air roll, shake only on hit, blood on hit, smaller/faster talisman with better fire."""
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


# ---------------------------------------------------------------- 1) air roll
rep("""function tryRoll() {
  if (player.dead || player.rollCd > 0 || !player.onGround) return;
  if (player.state === 'attack' || player.state === 'roll') return;""",
    """function tryRoll() {
  if (player.dead || player.rollCd > 0) return;          // 空中也可翻滚
  if (player.state === 'attack' || player.state === 'roll') return;""",
    "air roll")

# ---------------------------------------------------------------- 2) no shake on whiff
rep("""  charm(player.x + player.facing * 16, player.y - 40, 3, 70, 90);
  addShake(1.6);
  zoomPunch = Math.max(zoomPunch, 0.012);
  sfx('slash');""",
    """  charm(player.x + player.facing * 16, player.y - 40, 3, 70, 90);
  // 挥空不抖屏：抖动只在命中时触发（见 hitEnemy）
  sfx('slash');""",
    "no whiff shake")

# ---------------------------------------------------------------- 3) blood on hit
rep("""  puff(e.x, e.y - e.h / 2, 16, '#ffd9a0', 230, 0.45);
  puff(e.x, e.y - e.h / 2, 10, '#7ef0ff', 200, 0.55);
  ring(e.x, e.y - e.h / 2, 4, 46, '#ffe0b0', 0.35, 2);""",
    """  puff(e.x, e.y - e.h / 2, 16, '#ffd9a0', 230, 0.45);
  puff(e.x, e.y - e.h / 2, 10, '#7ef0ff', 200, 0.55);
  bloodBurst(e.x, e.y - e.h / 2, dir);
  ring(e.x, e.y - e.h / 2, 4, 46, '#ffe0b0', 0.35, 2);""",
    "blood on hit")

# blood helper next to hitEnemy
rep("function hitEnemy(e, dmg, dir) {",
    """function bloodBurst(x, y, dir) {
  // 三层：飞溅大滴 + 细雾 + 落地血点
  for (let i = 0; i < 14; i++) {
    const a = Math.random() * Math.PI * 2;
    const sp = 90 + Math.random() * 210;
    particles.push({
      x, y, vx: Math.cos(a) * sp + dir * 70, vy: Math.sin(a) * sp - 60,
      life: 0.35 + Math.random() * 0.35, max: 0.7,
      col: Math.random() < 0.55 ? '#d81e2c' : '#8c0f1c',
      r: 1.6 + Math.random() * 2.4, g: 900, blood: true
    });
  }
  for (let i = 0; i < 8; i++) {
    const a = Math.random() * Math.PI * 2;
    particles.push({
      x, y, vx: Math.cos(a) * 40 + dir * 30, vy: Math.sin(a) * 40 - 20,
      life: 0.18 + Math.random() * 0.18, max: 0.36,
      col: '#ff5b63', r: 0.9 + Math.random() * 1.2, g: 420, blood: true
    });
  }
}

function hitEnemy(e, dmg, dir) {""",
    "bloodBurst helper")

# ---------------------------------------------------------------- 4) talisman
rep("""function banishWord(x, y) {
  words.push({ x, y, t: 0, life: 1.15 });
}""",
    """function banishWord(x, y) {
  words.push({ x, y, t: 0, life: 0.72 });
}""",
    "talisman lifetime")

# rewrite the per-word body: stamp-in scale + faster burn + realistic fire
old_start = s.index("function drawWords() {")
old_end = s.index("const BAGUA_BARS =")
new_draw = r'''function drawWords() {
  const tex = IMG.talisman;
  if (!tex || !tex.complete) return;
  const TW = tex.width, TH = tex.height;    // 88 x 132
  const BASE = 0.34;                        // 成品约 30 x 45 世界像素（比之前小）
  const SLICES = 10;

  for (const w of words) {
    const k = w.t / w.life;
    if (!w.tmp) {
      w.tmp = document.createElement('canvas');
      w.tmp.width = TW; w.tmp.height = TH;
    }
    const g = w.tmp.getContext('2d');
    g.clearRect(0, 0, TW, TH);
    g.drawImage(tex, 0, 0);

    // 30% 起开始自下而上燃烧
    const burn = k < 0.30 ? 0 : (k - 0.30) / 0.70;
    let front = TH;
    if (burn > 0) {
      front = TH * (1 - burn);
      g.globalCompositeOperation = 'destination-out';
      if (!w.nz) w.nz = Array.from({ length: TW }, () => Math.random() * 14 - 7);
      for (let x = 0; x < TW; x++) {
        const yy = front + w.nz[x];
        if (yy >= TH) continue;
        g.fillRect(x, Math.max(0, yy), 1, TH - Math.max(0, yy));
      }
      g.globalCompositeOperation = 'source-over';
      // 焦边：不规则的黑褐色带 + 一圈暗红余烬
      for (let x = 0; x < TW; x++) {
        const yy = Math.max(0, front + w.nz[x]);
        g.fillStyle = 'rgba(30,14,8,0.92)';
        g.fillRect(x, yy - 3, 1, 3);
        g.fillStyle = 'rgba(120,36,12,0.55)';
        g.fillRect(x, yy - 5, 1, 2);
      }
    }

    // —— 盖符：从大迅速缩小 + 轻微倾斜，像把符纸拍上去
    const STAMP = 0.09 / w.life;            // 前 ~65ms 完成
    const st = Math.min(1, k / STAMP);
    const ease = 1 - Math.pow(1 - st, 3);
    const popScale = (2.6 - 1.6 * ease);    // 2.6x -> 1.0x
    const sc = BASE * (k < STAMP ? popScale : 1);
    const floatY = w.y - 10 * Math.min(1, k * 2.2) + Math.sin(w.t * 9) * 1.2;
    const sway = (1 - ease) * 0.35 + Math.sin(w.t * 5) * 0.02;

    ctx.save();
    ctx.globalAlpha = Math.min(1, k * 14) * (k > 0.9 ? (1 - (k - 0.9) / 0.1) : 1);
    ctx.translate(w.x, floatY);
    ctx.rotate(sway);
    ctx.scale(sc, sc);
    const sh = TH / SLICES;
    for (let i = 0; i < SLICES; i++) {
      const off = Math.sin(w.t * 11 - i * 0.7) * (1.2 + i * 0.16);
      ctx.drawImage(w.tmp, 0, i * sh, TW, sh, -TW / 2 + off, -TH / 2 + i * sh, TW, sh);
    }
    ctx.restore();

    // —— 火焰：三层（外焰/内焰/白芯）+ 跳动 + 火星
    if (burn > 0 && burn < 1) {
      const fy = floatY + (front - TH / 2) * sc;
      const halfW = (TW * sc) / 2;
      const fade = 1 - burn * 0.55;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const n = 7;
      for (let i = 0; i < n; i++) {
        const t = i / (n - 1);
        const fx = w.x - halfW + t * halfW * 2;
        const flick = 0.6 + 0.4 * Math.sin(w.t * 26 + i * 2.1);
        const hh = (7 + Math.random() * 9) * fade * flick;
        const ww = (2.4 + Math.random() * 1.8) * fade;
        // 外焰（暗橙）
        ctx.fillStyle = 'rgba(255,110,20,' + (0.40 * fade).toFixed(2) + ')';
        ctx.beginPath();
        ctx.ellipse(fx, fy - hh * 0.45, ww * 1.5, hh, 0, 0, Math.PI * 2);
        ctx.fill();
        // 内焰（亮橙）
        ctx.fillStyle = 'rgba(255,178,60,' + (0.55 * fade).toFixed(2) + ')';
        ctx.beginPath();
        ctx.ellipse(fx, fy - hh * 0.35, ww * 0.9, hh * 0.7, 0, 0, Math.PI * 2);
        ctx.fill();
        // 白芯（只在火头最旺时）
        if (flick > 0.75) {
          ctx.fillStyle = 'rgba(255,248,214,' + (0.7 * fade).toFixed(2) + ')';
          ctx.beginPath();
          ctx.ellipse(fx, fy - hh * 0.18, ww * 0.42, hh * 0.34, 0, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      // 火焰底部的橙色辉光
      const glow = ctx.createRadialGradient(w.x, fy, 1, w.x, fy, halfW + 12);
      glow.addColorStop(0, 'rgba(255,150,50,' + (0.32 * fade).toFixed(2) + ')');
      glow.addColorStop(1, 'rgba(255,80,0,0)');
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.ellipse(w.x, fy, halfW + 12, 10 * fade, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // 火星：向上飘并熄灭
      for (let i = 0; i < 2; i++) {
        if (Math.random() > 0.55) continue;
        particles.push({
          x: w.x + (Math.random() - 0.5) * TW * sc, y: fy,
          vx: (Math.random() - 0.5) * 34, vy: -46 - Math.random() * 80,
          life: 0.35 + Math.random() * 0.3, max: 0.65,
          col: Math.random() < 0.5 ? '#ffb347' : '#ffe3a0',
          r: 0.7 + Math.random() * 1.3, g: -30
        });
      }
    }
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}
'''
s = s[:old_start] + new_draw + s[old_end:]
print("ok: talisman redraw")

io.open(JS, "w", encoding="utf-8").write(s)
print("game.js updated")

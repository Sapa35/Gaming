# -*- coding: utf-8 -*-
"""Place midground buildings along the street and derive platforms from their roofs/awnings."""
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


# ---- replace the old floating-prop platform list with buildings + derived platforms
start = s.index("// 可站的屋顶/屋檐：y 为站立面，w 决定用哪张平台贴图")
end = s.index("];", s.index("const PLATFORMS = [")) + 2
new_block = """// 中景建筑：沿街摆放，底边贴地面线
const MID_META = {
  mid_b1: { w: 168, h: 132, roof: 6, awning: 67 },
  mid_b2: { w: 148, h: 108, roof: 4, awning: 57 },
  mid_b3: { w: 196, h: 156, roof: 6, awning: 92 },
  mid_b4: { w: 212, h: 118, roof: 6, awning: 59 },
  mid_b5: { w: 160, h: 150, roof: 4, awning: 86 },
  mid_b6: { w: 176, h: 124, roof: 6, awning: 72 },
};
const MID_KEYS = ['mid_b1', 'mid_b3', 'mid_b2', 'mid_b4', 'mid_b6', 'mid_b5'];
const MID_BUILDINGS = [];
(() => {
  const gaps = [0, 26, 18, 34, 22, 30];
  let x = 120;
  for (let i = 0; i < 26; i++) {
    const key = MID_KEYS[i % MID_KEYS.length];
    const m = MID_META[key];
    if (x + m.w > WORLD_W - 60) break;
    MID_BUILDINGS.push({ x, key, ...m });
    x += m.w + gaps[i % gaps.length] + Math.round(Math.sin(i * 1.7) * 10 + 10);
  }
})();

// 平台 = 建筑的屋顶 / 雨棚（不再有漂浮物）
const PLATFORMS = [];
for (const b of MID_BUILDINGS) {
  PLATFORMS.push({ x: b.x + 6, y: GROUND - b.h + b.roof, w: b.w - 12, kind: 'roof' });
  PLATFORMS.push({ x: b.x + 10, y: GROUND - b.h + b.awning, w: b.w - 20, kind: 'awning' });
}"""
s = s[:start] + new_block + s[end:]
print("ok: buildings + platforms")

# ---- draw buildings in a near-parallax layer, drop separate platform sprites
old_draw = s[s.index("function drawPlatforms() {"):s.index("function drawForeground() {")]
new_draw = """function drawPlatforms() {
  // 平台是建筑屋顶/雨棚的一部分，视觉由建筑贴图提供，这里不再单独绘制
}

"""
s = s.replace(old_draw, new_draw, 1)
print("ok: drawPlatforms no-op")

rep("""  // 地标（0.85 视差，站在场景里）""",
    """  // 中景建筑（0.92 视差，立在主角走的这条街上）
  ctx.save();
  ctx.translate(-Math.round(camX * 0.92), 0);
  for (const b of MID_BUILDINGS) {
    if (b.x > camX * 0.92 + W + 260 || b.x + b.w < camX * 0.92 - 40) continue;
    const im = spr(b.key);
    if (im && im.complete) ctx.drawImage(im, Math.round(b.x), GROUND - b.h);
  }
  ctx.restore();

  // 地标（0.85 视差，站在场景里）""",
    "draw buildings")

# ---- preload building sprites
rep("for (const k of ['torii', 'paifang', 'bridge', 'ruins']) loadImg('lm_' + k, 'assets/sprites/lm_' + k + '.png');",
    """for (const k of ['torii', 'paifang', 'bridge', 'ruins']) loadImg('lm_' + k, 'assets/sprites/lm_' + k + '.png');
for (const k of Object.keys(MID_META)) loadImg(k, 'assets/sprites/' + k + '.png');""",
    "preload buildings")

io.open(JS, "w", encoding="utf-8").write(s)
print("integration done")

# -*- coding: utf-8 -*-
"""Regenerate the six hero jump frames for <赛博道士·清场> (task T-HERO-JUMP-01).

Design rules
------------
* 64x64 RGBA, feet baseline y=62 (lowest opaque row = 61), body centred on x=32.
* The red-mask head is copied 1:1 (geometry) from hero_idle_00.png and re-mapped
  onto the same 26-colour palette, so the head width can never drift from idle.
* Everything else (robe, sleeves, legs, sword, hat wings) is drawn with
  hard-edged polygons on the fixed palette; alpha stays binary.
* Six poses: takeoff / rise / apex / fall / land / recover.  The loop reads as
  compress -> stretch -> tuck -> spread -> squash -> settle.

Usage
-----
    python art/gen_hero_jump.py            # rebuild frames + preview package
    python art/gen_hero_jump.py --only 2   # draft one frame to art/out
"""
import json
import math
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPR = os.path.join(ROOT, "game", "assets", "sprites")
PREV = os.path.join(HERE, "out", "jump_preview")

W = H = 64
BASELINE = 62          # 脚底线；最低不透明像素在 y=61
CX = 32

PAL = {
    "ink":      (14, 12, 22),
    "ink2":     (34, 28, 40),
    "hat":      (24, 21, 32),
    "hat_hi":   (62, 58, 74),
    "mask":     (150, 28, 44),
    "mask_dk":  (96, 18, 32),
    "mask_hi":  (178, 54, 62),
    "beard":    (20, 17, 28),
    "robe":     (238, 228, 218),
    "robe_hi":  (252, 247, 242),
    "robe_sh":  (190, 180, 170),
    "robe_dk":  (132, 124, 122),
    "red":      (170, 36, 54),
    "red_dk":   (110, 22, 38),
    "gold":     (214, 170, 96),
    "gold_hi":  (246, 216, 150),
    "skin":     (226, 185, 150),
    "skin_sh":  (188, 145, 118),
    "cyan":     (112, 186, 202),
    "cyan_hi":  (196, 240, 248),
    "blade":    (120, 164, 184),
    "blade_hi": (210, 240, 250),
    "boot":     (22, 20, 30),
    "boot_hi":  (78, 74, 90),
    "grip":     (92, 56, 44),
    "dust":     (150, 146, 148),
}

HEAD_BOX = (18, 3, 39, 22)     # hero_idle_00 的头部（乌纱帽/面具/黑髯）
HEAD_W = HEAD_BOX[2] - HEAD_BOX[0]


# ----------------------------------------------------------------- pixel kit
def new_canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def mask_of(polys, clip=None):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for pts in polys:
        d.polygon([(int(round(x)), int(round(y))) for x, y in pts], fill=255)
    if clip is not None:
        m = ImageChops.multiply(m, clip)
    return m


def fill(c, polys, color, clip=None):
    m = mask_of(polys, clip)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(color + (255,), (0, 0), m)
    c.alpha_composite(lay)
    return m


def part(c, polys, base, shades=(), lights=(), outline=True, clip=None, ow=1):
    """Filled part with 1px ink outline + optional shade/light polys."""
    m = mask_of(polys, clip)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.paste(base + (255,), (0, 0), m)
    for sp, sc in shades:
        sm = ImageChops.multiply(mask_of([sp]), m)
        l2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        l2.paste(sc + (255,), (0, 0), sm)
        lay.alpha_composite(l2)
    for lp, lc in lights:
        lm = ImageChops.multiply(mask_of([lp]), m)
        l2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        l2.paste(lc + (255,), (0, 0), lm)
        lay.alpha_composite(l2)
    if outline:
        dil = m.filter(ImageFilter.MaxFilter(2 * ow + 1))
        ol = ImageChops.subtract(dil, m)
        o = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        o.paste(PAL["ink"] + (255,), (0, 0), ol)
        c.alpha_composite(o)
    c.alpha_composite(lay)
    return m


def dot(c, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        c.putpixel((int(x), int(y)), color + (255,))


def px_line(c, p0, p1, color, w=1):
    d = ImageDraw.Draw(c)
    d.line([(int(round(p0[0])), int(round(p0[1]))), (int(round(p1[0])), int(round(p1[1])))],
           fill=color + (255,), width=w)


def band(p0, p1, w):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    return [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]


def trim_edge(c, pts, m, red_w=4, cyan=True, red=PAL["red"]):
    """沿一条折线铺红色包边 + 青色最外线，裁剪在 mask 内。"""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    line = [(int(round(x)), int(round(y))) for x, y in pts]
    d.line(line, fill=red + (255,), width=red_w, joint="curve")
    clipped = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    clipped.paste(lay, (0, 0), m)
    c.alpha_composite(clipped)
    if cyan:
        lay2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(lay2)
        d2.line(line, fill=PAL["cyan"] + (255,), width=1, joint="curve")
        clipped2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        clipped2.paste(lay2, (0, 0), m)
        c.alpha_composite(clipped2)


# ----------------------------------------------------------------- head
_HEAD_CACHE = {}


def clean_head():
    if "im" in _HEAD_CACHE:
        return _HEAD_CACHE["im"]
    idle = Image.open(os.path.join(SPR, "hero_idle_00.png")).convert("RGBA")
    a = np.array(idle.crop(HEAD_BOX)).astype(int)
    keys = ["ink", "ink2", "hat", "hat_hi", "mask", "mask_dk", "mask_hi",
            "beard", "robe", "robe_hi", "robe_sh", "robe_dk", "gold", "gold_hi", "skin", "skin_sh"]
    cols = np.array([PAL[k] for k in keys])
    rgb = a[..., :3]
    dist = ((rgb[..., None, :] - cols[None, None, :, :]) ** 2).sum(-1)
    idx = dist.argmin(-1)
    drop = {keys.index(k) for k in ("robe", "robe_hi", "robe_sh", "robe_dk")}
    opaque = a[..., 3] > 90
    for i in drop:
        opaque &= idx != i
    out = np.zeros_like(a, dtype=np.uint8)
    out[..., :3] = cols[idx]
    out[..., 3] = np.where(opaque, 255, 0)
    # 填掉头部内部被围住的透明像素（领口剔除残留 / 面具边缘 1px 缺口）
    m = out[..., 3] > 0
    h, w = m.shape
    outside = np.zeros_like(m, bool)
    dq = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not m[y, x] and not outside[y, x]:
                outside[y, x] = True
                dq.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not m[y, x] and not outside[y, x]:
                outside[y, x] = True
                dq.append((y, x))
    while dq:
        y, x = dq.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not m[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True
                dq.append((ny, nx))
    from collections import Counter
    for y, x in zip(*np.where(~m & ~outside)):
        near = Counter()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and out[ny, nx, 3] > 0:
                near[tuple(out[ny, nx, :3])] += 1
        if near:
            out[y, x, :3] = near.most_common(1)[0][0]
            out[y, x, 3] = 255
    # 底部被袍领「托住」的缺口 / 帽檐与面具间的 1-2px 凹口：填成相邻色
    changed = True
    while changed:
        changed = False
        for y in range(h):
            for x in range(w):
                if out[y, x, 3]:
                    continue
                left = any(out[y, xx, 3] for xx in range(x))
                right = any(out[y, xx, 3] for xx in range(x + 1, w))
                up = y > 0 and out[y - 1, x, 3] > 0
                down = y < h - 1 and out[y + 1, x, 3] > 0
                if (left and right) or (left and up and down) or (right and up and down):
                    near = Counter()
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < h and 0 <= nx < w and out[ny, nx, 3] > 0:
                            near[tuple(out[ny, nx, :3])] += 1
                    if near:
                        out[y, x, :3] = near.most_common(1)[0][0]
                        out[y, x, 3] = 255
                        changed = True
    im = Image.fromarray(out, "RGBA")
    _HEAD_CACHE["im"] = im
    return im


def draw_head(c, hx, hy, wing_tilt=0, wing_len=(11, 9), eyes=True):
    """乌纱双翅（头后）+ 同源清理头部 + 金色眼芒。"""
    face_cx = hx + 9
    wy = hy + 9
    for side, ln in ((-1, wing_len[0]), (1, wing_len[1])):
        x0 = hx + (1 if side < 0 else 17)
        x1 = x0 + side * ln
        y1 = wy - wing_tilt
        px_line(c, (x0, wy), (x1, y1), PAL["ink"], 1)
        # 翅根加粗 + 端头小折
        dot(c, x0 + side, wy, PAL["ink"])
        dot(c, x1, y1, PAL["hat"])
        dot(c, x1 - side, y1 + 1, PAL["hat"])
        px_line(c, (x1, y1 + 1), (x1 - side * 2, y1 + 2), PAL["ink"], 1)
    c.alpha_composite(clean_head(), (hx, hy))
    if eyes:
        for dx in (6, 12):
            r, g, b, al = c.getpixel((hx + dx, hy + 10))
            if al:
                dot(c, hx + dx, hy + 10, PAL["gold_hi"])


def head_mask_box(hx, hy):
    x0, y0, x1, y1 = HEAD_BOX
    return (hx, hy, hx + (x1 - x0), hy + (y1 - y0))


# ----------------------------------------------------------------- body parts
def shade_bottom(c, m, color, depth=2):
    """按列给 mask 底部铺 1-2px 阴影，模拟布料厚度。"""
    a = np.array(m) > 0
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for x in range(W):
        ys = np.where(a[:, x])[0]
        if len(ys) == 0:
            continue
        yb = ys.max()
        for k in range(1, depth + 1):
            if yb - k >= 0 and a[yb - k, x]:
                lay.putpixel((x, yb - k), color + (255,))
    c.alpha_composite(lay)


def draw_robe(c, poly, hem_pts, left_edge, split_y=None):
    m = part(c, [poly], PAL["robe"])
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(int(x), int(y)) for x, y in left_edge[1:]], fill=PAL["robe_sh"] + (255,), width=3, joint="curve")
    cl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cl.paste(lay, (0, 0), m)
    c.alpha_composite(cl)
    shade_bottom(c, m, PAL["robe_sh"], 2)
    if split_y is not None:
        y0, y1 = split_y
        px_line(c, (CX, y0), (CX, y1), PAL["robe_dk"])
        px_line(c, (CX + 1, y0 + 1), (CX + 1, y1 - 1), PAL["robe_sh"])
    trim_edge(c, hem_pts, m)
    return m


def belt(c, y, hw):
    part(c, [[(CX - hw, y), (CX + hw, y), (CX + hw, y + 4), (CX - hw, y + 4)]],
         PAL["red_dk"], outline=False)
    px_line(c, (CX - hw, y), (CX + hw, y), PAL["ink"])
    px_line(c, (CX - hw, y + 4), (CX + hw, y + 4), PAL["ink"])
    part(c, [[(CX - 3, y - 1), (CX + 3, y - 1), (CX + 3, y + 3), (CX - 3, y + 3)]],
         PAL["gold"], outline=False)
    px_line(c, (CX - 2, y), (CX + 2, y), PAL["gold_hi"])
    dot(c, CX, y + 1, PAL["red_dk"])


def collar(c, sh_y, belt_y):
    # 交领：两片窄红边 + 内衬
    part(c, [[(CX - 7, sh_y), (CX - 6, sh_y), (CX, sh_y + 7), (CX - 1, sh_y + 7)]],
         PAL["red"], outline=False)
    part(c, [[(CX + 7, sh_y), (CX + 6, sh_y), (CX, sh_y + 7), (CX + 1, sh_y + 7)]],
         PAL["red"], outline=False)
    px_line(c, (CX - 7, sh_y + 1), (CX - 1, sh_y + 7), PAL["red_dk"])
    px_line(c, (CX + 7, sh_y + 1), (CX + 1, sh_y + 7), PAL["red_dk"])
    part(c, [[(CX - 1, sh_y + 7), (CX + 1, sh_y + 7), (CX + 1, belt_y), (CX - 1, belt_y)]],
         PAL["red_dk"], outline=False)


def medallion(c, x, y):
    part(c, [[(x - 1, y - 2), (x + 1, y - 2), (x + 2, y - 1), (x + 2, y + 1),
              (x + 1, y + 2), (x - 1, y + 2), (x - 2, y + 1), (x - 2, y - 1)]],
         PAL["gold"], outline=False)
    dot(c, x - 1, y - 1, PAL["gold_hi"])
    dot(c, x + 1, y + 1, PAL["red_dk"])
    px_line(c, (x, y - 4), (x - 4, y - 1), PAL["red_dk"])


def draw_sleeve(c, poly, cuff, shade_edge=None):
    m = part(c, [poly], PAL["robe"])
    if shade_edge:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.line([(int(x), int(y)) for x, y in shade_edge], fill=PAL["robe_sh"] + (255,), width=2, joint="curve")
        cl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cl.paste(lay, (0, 0), m)
        c.alpha_composite(cl)
    shade_bottom(c, m, PAL["robe_sh"], 2)
    trim_edge(c, cuff, m)
    return m


def hand(c, x, y):
    part(c, [[(x - 1, y - 2), (x + 1, y - 2), (x + 1, y + 1), (x - 1, y + 1)]],
         PAL["skin"], outline=True)


def leg(c, hip, knee, foot, w=4):
    """裤腿 + 云靴（含青色鞋底）。foot=(x, y_bottom)。"""
    part(c, [band(hip, knee, w)], PAL["ink2"], outline=True)
    fx, fy = foot
    part(c, [[(fx - 4, fy - 4), (fx + 3, fy - 4), (fx + 4, fy - 2), (fx + 4, fy),
              (fx - 4, fy), (fx - 4, fy - 2)]],
         PAL["boot"], outline=True,
         lights=[([(fx - 3, fy - 3), (fx + 1, fy - 3), (fx + 1, fy - 2), (fx - 3, fy - 2)], PAL["boot_hi"])])
    px_line(c, (fx - 4, fy), (fx + 4, fy), PAL["cyan"])
    return fy


def boot_tilt(c, x, ground, side, lift=2):
    """蹬地靴：脚尖压地、脚跟抬起；ground 为填充底线（描边落 ground+1）。"""
    toe = (x + side * 4, ground)
    heel = (x - side * 3, ground - lift)
    part(c, [[(toe[0], toe[1] - 4), toe, heel, (heel[0], heel[1] - 3)]],
         PAL["boot"], outline=True)
    px_line(c, (toe[0] - side, toe[1] - 3), (heel[0] + side, heel[1] - 2), PAL["boot_hi"])
    px_line(c, toe, heel, PAL["cyan"])


def sword(c, grip, tip, hand_pt=None):
    """细剑：蓝钢剑身 + 青白剑锋 + 金格 + 短柄红缨。"""
    gx, gy = grip
    tx, ty = tip
    dx, dy = tx - gx, ty - gy
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    b0 = (gx + ux * 3, gy + uy * 3)
    part(c, [band(b0, (tx, ty), 2)], PAL["blade"], outline=True)
    px_line(c, (b0[0] + nx * 0.7, b0[1] + ny * 0.7), (tx, ty), PAL["blade_hi"])
    part(c, [band((gx + ux + nx * 2.5, gy + uy + ny * 2.5),
                  (gx + ux - nx * 2.5, gy + uy - ny * 2.5), 1)], PAL["gold"], outline=False)
    part(c, [band((gx - ux * 3.5, gy - uy * 3.5), (gx - ux * 0.5, gy - uy * 0.5), 2)],
         PAL["grip"], outline=True)
    dot(c, int(gx - ux * 4.5), int(gy - uy * 4.5), PAL["red"])
    if hand_pt:
        hand(c, int(hand_pt[0]), int(hand_pt[1]))


# ----------------------------------------------------------------- six poses
def frame_00(c):
    """起跳蹬地：前倾下压、双臂后下摆、脚尖蹬地、袍摆上掀。"""
    hx, hy = 24, 9
    # 腿：深蹲、脚跟离地、脚尖抠地
    for hip, knee, fx, side in (((27, 45), (20, 54), 19, -1), ((37, 45), (44, 54), 45, 1)):
        part(c, [band(hip, knee, 5)], PAL["ink2"], outline=True)
        heel = (fx - side * 3, 57)
        part(c, [band(knee, (heel[0], heel[1] - 1), 4)], PAL["ink2"], outline=True)
        boot_tilt(c, fx, 60, side)
    poly = [(27, 26), (37, 26), (42, 27), (45, 35), (42, 45), (46, 50), (40, 53),
            (35, 49), (32, 52), (27, 49), (22, 53), (16, 50), (22, 45), (19, 35), (21, 26)]
    hem = [(16, 50), (22, 53), (27, 49), (32, 52), (35, 49), (40, 53), (46, 50)]
    draw_robe(c, poly, hem, [(21, 26), (19, 35), (22, 45), (16, 50)], split_y=(45, 51))
    belt(c, 45, 11)
    collar(c, 26, 45)
    medallion(c, 24, 31)
    draw_head(c, hx, hy, wing_tilt=2)
    # 双臂向后下方摆
    draw_sleeve(c, [(27, 26), (20, 29), (14, 33), (10, 37), (11, 42), (16, 41), (19, 35), (25, 29)],
                [(10, 37), (11, 42)], None)
    hand(c, 10, 40)
    draw_sleeve(c, [(37, 26), (44, 29), (50, 33), (54, 37), (53, 42), (48, 41), (45, 35), (39, 29)],
                [(54, 37), (53, 42)], None)
    sword(c, (54, 41), (58, 54), hand_pt=(54, 41))
    # 袍摆上掀小折
    part(c, [[(21, 48), (14, 43), (18, 50)]], PAL["robe"],
         shades=[([(18, 47), (15, 44), (18, 49)], PAL["robe_sh"])])
    px_line(c, (14, 43), (18, 50), PAL["red"])
    # 尘土 / 青芒
    for x, y in ((13, 60), (16, 61), (49, 61), (52, 60), (10, 58), (55, 58)):
        dot(c, x, y, PAL["dust"])
    dot(c, 18, 59, PAL["cyan"])
    dot(c, 46, 59, PAL["cyan"])
def frame_01(c):
    """上升：身体拉伸，双腿收拢，袍尾下拖，帽翅后掠。"""
    hx, hy = 21, 4
    leg(c, (28, 39), (23, 45), (26, 50), w=4)
    leg(c, (37, 39), (42, 47), (43, 53), w=4)
    poly = [(27, 23), (37, 23), (42, 24), (44, 30), (41, 39), (46, 45), (42, 50),
            (36, 47), (32, 50), (27, 47), (21, 50), (17, 45), (23, 39), (20, 30), (22, 24)]
    hem = [(17, 45), (21, 50), (27, 47), (32, 50), (36, 47), (42, 50), (46, 45)]
    draw_robe(c, poly, hem, [(22, 24), (20, 30), (23, 39), (17, 45)], split_y=(39, 48))
    belt(c, 39, 9)
    collar(c, 23, 39)
    medallion(c, 24, 27)
    draw_head(c, hx, hy, wing_tilt=-2)
    draw_sleeve(c, [(23, 23), (17, 27), (13, 31), (10, 34), (14, 37), (20, 34), (21, 29), (26, 25)],
                [(10, 34), (14, 37)], None)
    hand(c, 10, 36)
    draw_sleeve(c, [(41, 23), (47, 27), (51, 31), (54, 34), (50, 37), (44, 34), (43, 29), (38, 25)],
                [(54, 34), (50, 37)], None)
    sword(c, (50, 33), (58, 16), hand_pt=(50, 33))
    # 袍尾下拖
    part(c, [[(19, 46), (14, 50), (12, 54), (15, 54), (18, 50), (22, 48)]], PAL["robe"],
         shades=[([(17, 49), (14, 52), (16, 53)], PAL["robe_sh"])])
    px_line(c, (12, 54), (15, 54), PAL["cyan"])
    dot(c, 59, 14, PAL["cyan_hi"])
    dot(c, 60, 16, PAL["cyan"])
def frame_02(c):
    """顶点：团身抱膝，双膝上收、靴贴臀，剑横抱蓄势；二段跳共用。"""
    hx, hy = 22, 5
    poly = [(28, 24), (36, 24), (41, 24), (43, 29), (40, 36), (45, 39), (40, 42),
            (35, 40), (32, 42), (28, 40), (23, 42), (18, 39), (23, 36), (20, 29), (22, 24)]
    hem = [(18, 39), (23, 42), (28, 40), (32, 42), (35, 40), (40, 42), (45, 39)]
    draw_robe(c, poly, hem, [(22, 24), (20, 29), (23, 36), (18, 39)], split_y=None)
    belt(c, 36, 9)
    collar(c, 24, 36)
    medallion(c, 24, 28)
    # 团身：膝盖顶到袍前、靴子收到臀下
    leg(c, (28, 36), (23, 39), (27, 44), w=3)
    leg(c, (36, 36), (41, 39), (37, 44), w=3)
    draw_head(c, hx, hy, wing_tilt=3)
    # 左手抱住膝盖
    draw_sleeve(c, [(23, 24), (18, 27), (16, 31), (17, 35), (20, 38), (24, 39),
                    (25, 35), (23, 30), (26, 25)],
                [(20, 38), (24, 39)], None)
    hand(c, 23, 40)
    # 右手横剑于胸前
    draw_sleeve(c, [(41, 24), (47, 27), (48, 31), (44, 34), (40, 32), (39, 28)],
                [(44, 34), (40, 32)], None)
    sword(c, (43, 32), (54, 27), hand_pt=(43, 32))
    dot(c, 55, 26, PAL["cyan_hi"])
    dot(c, 14, 38, PAL["cyan"])
    dot(c, 51, 38, PAL["cyan"])
def frame_03(c):
    """下落：袍摆上翻、双臂展开、上身后仰。"""
    hx, hy = 21, 3
    leg(c, (28, 41), (26, 50), (25, 58), w=4)
    leg(c, (37, 41), (41, 45), (42, 49), w=4)
    poly = [(27, 19), (37, 19), (42, 19), (44, 26), (41, 38), (49, 42), (44, 46),
            (38, 42), (32, 46), (26, 42), (20, 46), (15, 42), (23, 38), (20, 26), (22, 19)]
    hem = [(15, 42), (20, 46), (26, 42), (32, 46), (38, 42), (44, 46), (49, 42)]
    draw_robe(c, poly, hem, [(22, 19), (20, 26), (23, 38), (15, 42)], split_y=None)
    belt(c, 38, 9)
    collar(c, 19, 38)
    medallion(c, 24, 23)
    draw_head(c, hx, hy, wing_tilt=2)
    # 上翻的袍摆（腰侧三角翻片）
    part(c, [[(21, 37), (15, 34), (18, 40)]], PAL["robe"],
         shades=[([(19, 36), (16, 35), (18, 39)], PAL["robe_sh"])])
    px_line(c, (18, 40), (15, 35), PAL["red"])
    part(c, [[(43, 37), (49, 34), (46, 40)]], PAL["robe"],
         shades=[([(45, 36), (48, 35), (46, 39)], PAL["robe_sh"])])
    px_line(c, (46, 40), (49, 35), PAL["red"])
    draw_sleeve(c, [(23, 19), (17, 18), (11, 20), (8, 23), (11, 27), (17, 26), (20, 23), (26, 21)],
                [(8, 23), (11, 27)], None)
    draw_sleeve(c, [(41, 19), (47, 22), (52, 26), (55, 29), (51, 32), (45, 30), (43, 25), (38, 22)],
                [(55, 29), (51, 32)], None)
    hand(c, 9, 25)
    sword(c, (52, 30), (59, 44), hand_pt=(52, 30))
    dot(c, 29, 59, PAL["cyan_hi"])
    dot(c, 31, 60, PAL["cyan"])


def frame_04(c):
    """落地缓冲：深蹲、袍摆外扩压地、左手触地、尘土与青芒。"""
    hx, hy = 21, 12
    poly = [(27, 31), (37, 31), (42, 31), (44, 38), (41, 47), (52, 54), (47, 59),
            (40, 55), (32, 59), (24, 55), (17, 59), (12, 54), (22, 47), (20, 38), (22, 31)]
    hem = [(12, 54), (17, 59), (24, 55), (32, 59), (40, 55), (47, 59), (52, 54)]
    draw_robe(c, poly, hem, [(22, 31), (20, 38), (23, 47), (12, 54)], split_y=(47, 57))
    belt(c, 47, 11)
    collar(c, 31, 47)
    medallion(c, 24, 36)
    leg(c, (27, 47), (17, 56), (19, 60), w=3)
    leg(c, (37, 47), (47, 56), (45, 60), w=3)
    draw_head(c, hx, hy, wing_tilt=-3)
    # 左臂探出袍外、下压触地
    draw_sleeve(c, [(23, 31), (16, 37), (12, 43), (8, 48), (7, 53), (10, 56), (14, 50), (17, 44), (26, 34)],
                [(7, 53), (10, 56)], None)
    hand(c, 9, 57)
    # 右臂护剑下压
    draw_sleeve(c, [(41, 31), (47, 36), (52, 41), (54, 46), (50, 49), (45, 43), (43, 36), (38, 33)],
                [(54, 46), (50, 49)], None)
    sword(c, (52, 47), (58, 57), hand_pt=(52, 47))
    for x, y in ((13, 61), (16, 60), (49, 61), (52, 60), (9, 58), (55, 59)):
        dot(c, x, y, PAL["dust"])
    dot(c, 18, 60, PAL["cyan"])
    dot(c, 46, 60, PAL["cyan"])
    dot(c, 32, 59, PAL["cyan"])
def frame_05(c):
    """落地恢复：轻起身，自然衔接 idle。"""
    hx, hy = 21, 4
    leg(c, (27, 43), (26, 52), (25, 60), w=4)
    leg(c, (37, 43), (38, 52), (39, 60), w=4)
    poly = [(27, 20), (37, 20), (42, 21), (44, 27), (41, 40), (46, 48), (43, 54),
            (37, 51), (32, 54), (27, 51), (21, 54), (18, 48), (23, 40), (20, 27), (22, 21)]
    hem = [(18, 48), (21, 54), (27, 51), (32, 54), (37, 51), (43, 54), (46, 48)]
    draw_robe(c, poly, hem, [(22, 21), (20, 27), (23, 40), (18, 48)], split_y=(42, 52))
    belt(c, 40, 10)
    collar(c, 20, 40)
    medallion(c, 24, 26)
    draw_head(c, hx, hy, wing_tilt=0)
    draw_sleeve(c, [(23, 21), (16, 24), (12, 28), (10, 38), (15, 41), (21, 38), (20, 28), (26, 22)],
                [(10, 38), (15, 41), (21, 38)], None)
    draw_sleeve(c, [(41, 21), (48, 24), (52, 28), (54, 38), (49, 41), (43, 38), (44, 28), (38, 22)],
                [(54, 38), (49, 41), (43, 38)], None)
    sword(c, (49, 38), (56, 21), hand_pt=(49, 38))


FRAMES = [
    (frame_00, "起跳蹬地", 90),
    (frame_01, "上升展身", 80),
    (frame_02, "顶点抱膝", 150),
    (frame_03, "下落展臂", 100),
    (frame_04, "落地缓冲", 110),
    (frame_05, "落地恢复", 140),
]
HEAD_POS = [(23, 9), (21, 4), (22, 5), (21, 3), (21, 12), (21, 4)]


# ----------------------------------------------------------------- checks
def red_mask_width(im, top_ratio=0.36):
    a = np.array(im.convert("RGBA"))
    al = a[..., 3] > 120
    if not al.any():
        return 0
    ys = np.where(al)[0]
    y0, y1 = ys.min(), ys.max()
    cut = y0 + max(8, int((y1 - y0) * top_ratio))
    sub = a[y0:cut]
    m = sub[..., 3] > 120
    r, g, b = sub[..., 0].astype(int), sub[..., 1].astype(int), sub[..., 2].astype(int)
    red = m & (r > 110) & (g < 95) & (b < 105)
    if red.sum() < 10:
        return 0
    from collections import deque
    hh, ww = red.shape
    seen = np.zeros_like(red, bool)
    best = (0, 0, 0)
    for sy in range(hh):
        for sx in range(ww):
            if red[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)])
                seen[sy, sx] = True
                xs = []
                while q:
                    y, x = q.popleft()
                    xs.append(x)
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < hh and 0 <= nx < ww and red[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                if len(xs) > best[0]:
                    best = (len(xs), min(xs), max(xs))
    return best[2] - best[1] + 1 if best[0] else 0


def check_frame(im, i):
    a = np.array(im)
    alpha = a[..., 3]
    colors = {tuple(c) for c in a[alpha > 0][:, :4]}
    ys, xs = np.where(alpha > 0)
    return {
        "size": list(im.size),
        "mode": im.mode,
        "alpha_binary": bool(np.all((alpha == 0) | (alpha == 255))),
        "colors": len(colors),
        "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        "center_x": round((xs.min() + xs.max()) / 2, 1),
        "bottom_gap": int(63 - ys.max()),
        "head_width": red_mask_width(im),
    }


def head_holes(im, hx, hy):
    sub = np.array(im.crop(head_mask_box(hx, hy)))[..., 3]
    m = sub > 0
    h, w = m.shape
    outside = np.zeros_like(m, bool)
    from collections import deque
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if not m[y, x] and not outside[y, x]:
                outside[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not m[y, x] and not outside[y, x]:
                outside[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not m[ny, nx] and not outside[ny, nx]:
                outside[ny, nx] = True
                q.append((ny, nx))
    return int((~m & ~outside).sum())


def face_dark_px(im, hx, hy):
    """面部下沿（眼线以下→髯尾）黑色像素量：RGB 和 < 140。"""
    a = np.array(im.convert("RGBA")).astype(int)
    reg = a[hy + 11:hy + 19, hx + 2:hx + 18]
    s = reg[..., :3].sum(-1)
    return int(((s < 140) & (reg[..., 3] > 0)).sum())


# ----------------------------------------------------------------- preview
def _font(size):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def contact_sheet(imgs):
    pad = 16
    cell = 64 * 4
    label_h = 44
    cols = 6
    sheet_w = pad + cols * (cell + pad)
    sheet_h = label_h + pad * 2 + cell + 64 + 70
    sh = Image.new("RGBA", (sheet_w, sheet_h), (24, 22, 32, 255))
    d = ImageDraw.Draw(sh)
    f = _font(16)
    fb = _font(20)
    d.text((pad, 10), "T-HERO-JUMP-01 / 钟馗 六帧跳跃精灵（64×64，上：4× 最近邻；下：1:1）",
           font=fb, fill=(236, 232, 224, 255))
    for i, (im, (fn, sem, dur)) in enumerate(zip(imgs, FRAMES)):
        x = pad + i * (cell + pad)
        y = label_h + pad
        bg = Image.new("RGBA", (cell, cell), (52, 62, 80, 255))
        bg.alpha_composite(im.resize((cell, cell), Image.NEAREST))
        sh.paste(bg, (x, y))
        d.rectangle([x, y, x + cell, y + cell], outline=(90, 100, 120, 255))
        d.text((x + 4, y + 4), f"{i:02d}", font=f, fill=(255, 214, 90, 255))
        d.text((x, y + cell + 6), sem, font=f, fill=(240, 236, 228, 255))
        d.text((x, y + cell + 26), f"hero_jump_{i:02d}.png · {dur}ms", font=_font(13),
               fill=(150, 200, 210, 255))
    y = label_h + pad * 2 + cell + 44
    d.text((pad, y), "1:1 实际像素（游戏内尺寸，深底）", font=f, fill=(180, 190, 205, 255))
    y += 24
    for i, im in enumerate(imgs):
        x = pad + i * (64 + 22)
        bg = Image.new("RGBA", (64, 64), (52, 62, 80, 255))
        bg.alpha_composite(im)
        sh.paste(bg, (x, y))
        d.text((x + 24, y + 66), f"{i}", font=f, fill=(255, 214, 90, 255))
    return sh


def gif_assets(imgs):
    durations = [f[2] for f in FRAMES]
    for name, bgc in (("jump_dark.gif", (20, 18, 28)), ("jump_light.gif", (232, 228, 220))):
        frames = []
        for im in imgs:
            bg = Image.new("RGBA", (W, H), bgc + (255,))
            bg.alpha_composite(im)
            frames.append(bg.convert("RGB").resize((W * 4, H * 4), Image.NEAREST))
        frames[0].save(os.path.join(PREV, name), save_all=True, append_images=frames[1:],
                       duration=durations, loop=0, disposal=2, optimize=False)


def in_game_mock(imgs):
    bg = Image.open(os.path.join(SPR, "bg_a.png")).convert("RGBA")
    mock = bg.copy()
    d = ImageDraw.Draw(mock)
    ground = 300
    spots = [(150, ground, 0), (250, ground - 62, 2), (352, ground, 4)]
    for t in range(0, 21):
        u = t / 20
        x = 150 + (352 - 150) * u
        y = ground - 4 * 62 * u * (1 - u)
        d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(120, 220, 240, 120))
    for x, y, idx in spots:
        d.ellipse([x - 14, y - 3, x + 14, y + 4], fill=(0, 0, 0, 90))
        mock.alpha_composite(imgs[idx], (x - 32, y - 64))
    d.text((16, 10), "in-game mock · bg_a.png · GROUND=300 · 64px 1:1", font=_font(14),
           fill=(230, 240, 250, 255))
    mock.save(os.path.join(PREV, "in_game_mock.png"))


# ----------------------------------------------------------------- main
def render_frames():
    idle = Image.open(os.path.join(SPR, "hero_idle_00.png")).convert("RGBA")
    ref_head = red_mask_width(idle)
    idle_beard = face_dark_px(idle, 18, 3)
    imgs, reports = [], []
    for i, (fn, sem, dur) in enumerate(FRAMES):
        c = new_canvas()
        fn(c)
        a = np.array(c)
        a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
        c = Image.fromarray(a, "RGBA")
        imgs.append(c)
        info = check_frame(c, i)
        hx, hy = HEAD_POS[i]
        info["holes_in_head"] = head_holes(c, hx, hy)
        info["head_ref"] = ref_head
        info["height_px"] = info["bbox"][3] - info["bbox"][1] + 1
        info["top_y"] = info["bbox"][1]
        info["beard_px"] = face_dark_px(c, hx, hy)
        info["beard_ref"] = idle_beard
        reports.append(info)
    return imgs, reports, ref_head


def main():
    only = None
    if "--only" in sys.argv:
        only = int(sys.argv[sys.argv.index("--only") + 1])
    os.makedirs(PREV, exist_ok=True)
    if only is not None:
        c = new_canvas()
        FRAMES[only][0](c)
        c.resize((W * 8, H * 8), Image.NEAREST).save(os.path.join(PREV, f"_draft_{only:02d}.png"))
        print("draft ->", os.path.join(PREV, f"_draft_{only:02d}.png"))
        return

    imgs, reports, ref_head = render_frames()
    for i, im in enumerate(imgs):
        im.save(os.path.join(SPR, f"hero_jump_{i:02d}.png"))
    print("saved 6 frames; head width idle =", ref_head)
    for i, r in enumerate(reports):
        print(i, r)

    contact_sheet(imgs).save(os.path.join(PREV, "contact_sheet.png"))
    gif_assets(imgs)
    in_game_mock(imgs)

    manifest = {
        "task": "T-HERO-JUMP-01",
        "character": "钟馗（赛博道士·清场男主）",
        "canvas": {"w": W, "h": H, "mode": "RGBA", "alpha": "0/255"},
        "anchor": {"x": CX, "body_center_x": CX, "baseline_y": BASELINE,
                   "note": "drawImage(im,-32,-64)：脚底比 player.y 高 2px，沿用现有约定；"
                           "x=32 指身体中线（不含剑/袖口），包围盒中心因斩妖剑外伸右移 1.5–3px"},
        "scale_ref": {"head_width_idle_px": int(ref_head), "method": "红面具最大连通块宽度（顶部36%）"},
        "palette": {k: "#%02x%02x%02x" % v for k, v in PAL.items()},
        "frames": [],
        "loop": "00→01→02→03→04→05→00",
        "notes": [
            "00/04/05 脚底贴 y=62 基线；01/02/03 为空中收腿帧，靴底高于基线属预期",
            "头部几何从 hero_idle_00.png 原像素拷贝并映射回同族调色板，红面具宽度逐帧一致",
            "青色仅用于剑锋、袖口/下摆最外线、靴底与 2-3 个灵光点",
            "全部为硬边多边形绘制，无重采样、无半透明边",
            "GIF 时长按 00..05 = 90/80/150/100/110/140ms 循环（≈12fps），仅供预览；游戏内时长由代码阶段接管",
            "v2 返工：头部改为含黑髯的同源移植（21×19，含 idle 原像素髯部；领口剔除处按相邻髯色补齐），"
            "面部黑色像素量与 idle 同量级（69 → 73–79）",
            "v2 返工：00 改为蹬地发力（双臂后下摆、剑拖后、脚尖压地/脚跟抬起、袍摆上掀）；"
            "01 收腿至最低 y=55、袍尾下拖；02 团身抱膝（总高 40px、靴底 y=45），剑横抱；"
            "04 深蹲（头顶 y=13，比 idle 低 9px），左手触地、袍摆外扩",
        ],
    }
    for i, (fn, sem, dur) in enumerate(FRAMES):
        r = reports[i]
        manifest["frames"].append({
            "id": f"hero_jump_{i:02d}",
            "file": f"game/assets/sprites/hero_jump_{i:02d}.png",
            "semantic": sem,
            "duration_ms": dur,
            "head_width_px": r["head_width"],
            "bbox": r["bbox"],
            "center_x": r["center_x"],
            "bottom_gap_px": r["bottom_gap"],
            "colors": r["colors"],
            "alpha_binary": r["alpha_binary"],
            "holes_in_head": r["holes_in_head"],
            "height_px": r["height_px"],
            "top_y": r["top_y"],
            "beard_dark_px": r["beard_px"],
            "self_check": "PASS" if (r["colors"] <= 32 and r["alpha_binary"] and
                                     r["holes_in_head"] == 0 and r["head_width"] == ref_head) else "FAIL",
        })
    manifest["self_check_summary"] = {
        "frames": len(FRAMES),
        "passed": sum(1 for f in manifest["frames"] if f["self_check"] == "PASS"),
        "max_colors_per_frame": max(r["colors"] for r in reports),
        "alpha_binary_all": all(r["alpha_binary"] for r in reports),
        "head_width_px": [r["head_width"] for r in reports],
        "head_width_idle_px": int(ref_head),
        "beard_dark_px": [r["beard_px"] for r in reports],
        "beard_dark_px_idle": reports[0]["beard_ref"],
        "height_px": [r["height_px"] for r in reports],
        "top_y": [r["top_y"] for r in reports],
        "ground_frames_bottom_row": {f"hero_jump_{i:02d}": r["bbox"][3]
                                      for i, r in enumerate(reports) if i in (0, 4, 5)},
        "foot_baseline_y": BASELINE,
    }
    with open(os.path.join(PREV, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("preview package ->", PREV)
    print("frames with issues:", [i for i, r in enumerate(reports)
                                  if r["colors"] > 32 or not r["alpha_binary"] or r["holes_in_head"]])


if __name__ == "__main__":
    main()

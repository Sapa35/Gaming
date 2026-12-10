# -*- coding: utf-8 -*-
"""Midground buildings at the SAME pixel scale as the background.

Background metrics (gen_world): ground y=300, brick 8x5, apartment window
~16x22 rows every ~38px, cornice 4px. Everything below follows those numbers
so the midground reads as the same world, just closer to camera.
"""
import os
import random
import sys

from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gen_world as gw
from gen_world import (CYAN, CYAN_D, GOLD, GOLD_D, INK, MAG, MAG_D, PAPER,
                       RED, RED_D, RED_L, STEEL, STEEL_D, WARM, WARM_D, WARM_L)

GROUND = gw.GROUND
OUT = os.path.join(HERE, "..", "game", "assets", "sprites")
SURFACES = {}

WIN_W, WIN_H = 18, 22       # 和背景公寓窗一致
FLOOR_H = 38                # 一层楼高（含窗间墙）


def blank(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def wall(im, x0, y0, x1, y1, seed, base=(64, 48, 46)):
    gw.vgrad(im, x0, y0, x1, y1, base, gw.sh(base, 0.66))
    gw.bricks(im, (x0, y0, x1, y1), 8, 5, base, gw.sh(base, 0.58), seed)
    gw.grain(im, (x0, y0, x1, y1), 2, seed + 1)
    gw.stain(im, x0 + 3, y0 + 4, y1 - 3, gw.sh(base, 0.52), seed + 2, wob=2)


def cornice(im, x0, x1, y):
    """檐口：可站立面就在 y。"""
    gw.rect(im, x0, y - 4, x1, y - 3, (96, 92, 106))
    gw.rect(im, x0, y - 3, x1, y - 1, (56, 54, 66))
    gw.rect(im, x0, y - 1, x1, y, (30, 28, 38))
    gw.rect(im, x0, y, x1, y + 2, (18, 16, 24))
    return y


def floor_windows(im, neon, x0, x1, ytop, floors, seed):
    rnd = random.Random(seed)
    n = max(1, (x1 - x0 - 12) // (WIN_W + 12))
    for f in range(floors):
        wy = ytop + 8 + f * FLOOR_H
        for i in range(n):
            wx = x0 + 8 + i * (WIN_W + 12)
            kind = rnd.choice([1, 1, 2, 3])
            gw.apartment_window(im, neon, wx, wy, WIN_W, WIN_H, kind)
        # 层间腰线
        gw.rect(im, x0, wy + WIN_H + 8, x1, wy + WIN_H + 9, gw.sh((64, 48, 46), 0.72))


def ac_row(im, x0, x1, y, seed):
    for i, x in enumerate(range(x0 + 10, x1 - 24, 46)):
        gw.ac_unit(im, x, y, seed + i * 7)


def shop_front(im, neon, x0, x1, ytop, seed, awning=True):
    """底层店面：玻璃 + 灯箱 + 雨棚（雨棚顶可站）。"""
    rnd = random.Random(seed)
    gw.rect(im, x0, ytop, x1, GROUND - 2, (16, 14, 24))
    gw.rect(im, x0 + 2, ytop + 2, x1 - 2, GROUND - 4, (26, 22, 32))
    # 玻璃
    gw.rect(im, x0 + 4, ytop + 6, x1 - 4, GROUND - 8, (34, 44, 52))
    gw.rect(im, x0 + 5, ytop + 7, x1 - 5, GROUND - 9, (78, 122, 128))
    for i in range(x0 + 8, x1 - 8, 14):
        gw.rect(im, i, ytop + 8, i + 1, GROUND - 10, (46, 76, 84))
    # 门
    dx = x0 + (x1 - x0) // 2 - 9
    gw.rect(im, dx, ytop + 18, dx + 18, GROUND - 6, (28, 22, 24))
    gw.rect(im, dx + 2, ytop + 22, dx + 16, GROUND - 8, (150, 108, 62))
    if awning:
        ay = ytop - 6
        for i in range(x0 + 2, x1 - 2, 14):
            col = RED if ((i - x0) // 14) % 2 == 0 else PAPER
            gw.rect(im, i, ay, min(x1 - 2, i + 13), ay + 7, gw.sh(col, 0.95))
        gw.rect(im, x0 + 2, ay + 7, x1 - 2, ay + 9, (44, 40, 50))
        gw.rect(im, x0 + 2, ay - 1, x1 - 2, ay, (112, 106, 98))
        return ay
    return None


def balcony(im, x0, x1, y, seed):
    """阳台：栏杆 + 底板 + 挂晾衣杆"""
    gw.rect(im, x0, y - 2, x1, y, (86, 82, 96))
    gw.rect(im, x0, y, x1, y + 2, (40, 38, 50))
    for x in range(x0 + 2, x1 - 2, 6):
        gw.rect(im, x, y - 8, x + 1, y, (64, 62, 76))
    gw.rect(im, x0, y - 9, x1, y - 8, (78, 76, 90))
    rnd = random.Random(seed)
    if rnd.random() < 0.6:
        gw.rect(im, x0 + 4, y - 16, x1 - 4, y - 15, (72, 68, 80))
        for k in range(rnd.randint(2, 4)):
            cx = x0 + 8 + k * 9
            col = rnd.choice([(150, 140, 150), (110, 130, 150), (160, 120, 120)])
            gw.rect(im, cx, y - 15, cx + 6, y - 6, col)


def pipes(im, x0, x1, ytop, ybot, seed):
    """外露水管 / 电缆"""
    rnd = random.Random(seed)
    for _ in range(rnd.randint(1, 2)):
        px = rnd.randint(x0 + 4, max(x0 + 5, x1 - 6))
        gw.rect(im, px, ytop, px + 1, ybot, (44, 42, 52))
        gw.rect(im, px, ytop, px, ybot, (70, 68, 80))
        for y in range(ytop + 20, ybot - 10, 46):
            gw.rect(im, px - 1, y, px + 2, y + 2, (56, 54, 66))


def roof_clutter(im, x0, x1, y, seed):
    """屋顶：天线 + 水箱 + 通风管"""
    rnd = random.Random(seed)
    ax = rnd.randint(x0 + 10, max(x0 + 11, x1 - 20))
    gw.rect(im, ax, y - 16, ax + 1, y - 2, (60, 58, 70))
    for k in range(3):
        gw.rect(im, ax - 3 + k * 3, y - 16, ax - 2 + k * 3, y - 13, (52, 50, 62))
    if x1 - x0 > 120:
        tx = rnd.randint(x0 + 40, x1 - 50)
        gw.rect(im, tx, y - 14, tx + 16, y - 3, (52, 56, 68))
        gw.rect(im, tx, y - 14, tx + 16, y - 12, (84, 90, 106))
        gw.rect(im, tx + 6, y - 3, tx + 8, y, (36, 38, 50))
        gw.rect(im, tx + 12, y - 3, tx + 14, y, (36, 38, 50))


def var_windows(im, neon, x0, x1, ytop, floors, seed):
    """不规整的窗户：尺寸/状态随机，部分封死、部分带防盗网"""
    rnd = random.Random(seed)
    for f in range(floors):
        wy = ytop + 7 + f * FLOOR_H
        x = x0 + 7
        while x < x1 - 22:
            ww = rnd.choice([16, 18, 18, 20, 24])
            hh = rnd.choice([20, 22, 22, 26])
            if x + ww > x1 - 6:
                break
            roll = rnd.random()
            if roll < 0.10:                      # 封死 / 砖砌
                gw.rect(im, x - 1, wy - 1, x + ww, wy + hh, (44, 34, 34))
                gw.bricks(im, (x, wy, x + ww - 1, wy + hh - 1), 7, 4, (62, 46, 44), (40, 30, 30), seed + f * 5 + x)
            else:
                gw.apartment_window(im, neon, x, wy, ww, hh, rnd.choice([1, 1, 2, 3, 4]))
                if roll > 0.78:                  # 防盗网
                    for gx in range(x + 2, x + ww - 1, 4):
                        gw.rect(im, gx, wy + 1, gx + 1, wy + hh - 1, (54, 52, 64))
                if rnd.random() < 0.30:          # 窗外小机箱
                    gw.rect(im, x + 2, wy + hh, x + 12, wy + hh + 5, (58, 62, 76))
                    gw.rect(im, x + 3, wy + hh + 1, x + 11, wy + hh + 4, (40, 44, 56))
            x += ww + rnd.choice([8, 10, 12, 16])
        gw.rect(im, x0, wy + 28, x1, wy + 29, gw.sh((64, 48, 46), 0.7))


def shop_detail(im, x0, x1, ytop, ybot, seed):
    """店面细节：货架 + 价目标 + 堆货 + 挂帘"""
    rnd = random.Random(seed)
    # 货架
    for row in range(ytop + 8, ybot - 6, 9):
        gw.rect(im, x0 + 5, row, x1 - 6, row + 1, (58, 54, 50))
        for k in range(x0 + 7, x1 - 8, 6):
            if rnd.random() < 0.55:
                col = rnd.choice([(180, 120, 60), (150, 60, 60), (90, 140, 90), (170, 160, 120)])
                gw.rect(im, k, row - 4, k + 4, row, col)
    # 价目标
    for k in range(2):
        px = rnd.randint(x0 + 8, max(x0 + 9, x1 - 16))
        gw.rect(im, px, ytop + 4, px + 9, ytop + 11, (232, 226, 206))
        gw.rect(im, px + 1, ytop + 6, px + 8, ytop + 7, (140, 40, 40))
    # 门口堆货
    for k in range(2):
        bx = x1 - 8 - k * 12
        gw.rect(im, bx, ybot - 12, bx + 9, ybot - 3, (110, 88, 60))
        gw.rect(im, bx, ybot - 12, bx + 9, ybot - 10, (140, 112, 76))
    # 挂帘
    if rnd.random() < 0.6:
        cy = ytop - 2
        for gx in range(x0 + 6, x1 - 6, 5):
            gw.rect(im, gx, cy, gx + 3, cy + 7, (72, 40, 44))


def shop(seed=11, w=168, h=132, name="mid_shop"):
    """两层商店楼：底层店面 + 一层住宅窗 + 空调外机。"""
    im, neon = blank(w, h), blank(w, h)
    top = h - 210  # 顶面在模块内 0
    wall(im, 1, 6, w - 2, h - 1, seed)
    roof_y = cornice(im, 0, w - 1, 6)

    gf = min(70, max(44, int(h * 0.45)))
    floors = max(1, (h - gf - 22) // FLOOR_H)
    var_windows(im, neon, 4, w - 6, 8, floors, seed + 5)
    balcony(im, 16, 108, 8 + WIN_H + 12, seed + 21)
    balcony(im, 150, w - 24, 8 + FLOOR_H + WIN_H + 12, seed + 22)
    pipes(im, 4, w - 6, 10, h - 100, seed + 23)
    roof_clutter(im, 6, w - 8, 6, seed + 24)
    if h - gf - 22 > 42:
        gw.sign_vertical(im, neon, w - 20, 16, h - gf - 8, RED_D, [3, 6, 9], seed + 9, 12)
    ay = shop_front(im, neon, 6, w - 8, h - gf, seed + 11)
    shop_detail(im, 6, w - 8, h - gf, GROUND - 4, seed + 31)
    ac_row(im, 8, w - 20, 40, seed + 3)
    gw.pot_plant(im, 14, GROUND - 4, seed + 7)

    im.alpha_composite(neon.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(neon)
    SURFACES[name] = {"roof": roof_y, "awning": ay, "w": w, "h": h}
    return im


def fruit(seed=22, w=148, h=108, name="mid_fruit"):
    """水果摊：矮楼 + 摊棚 + 木箱。"""
    im, neon = blank(w, h), blank(w, h)
    wall(im, 1, 4, w - 2, h - 1, seed, base=(58, 46, 38))
    roof_y = cornice(im, 0, w - 1, 4)
    var_windows(im, neon, 4, w - 6, 6, max(1, (h - 80) // FLOOR_H), seed + 4)

    sy = h - min(58, max(40, int(h * 0.42)))
    gw.rect(im, 4, sy - 6, w - 5, sy - 2, (56, 50, 42))
    gw.rect(im, 4, sy - 6, w - 5, sy - 5, (104, 94, 78))
    for x in range(6, w - 6, 20):
        gw.rect(im, x, sy, x + 1, h - 24, (48, 42, 36))
    for i, col in enumerate(((196, 120, 40), (176, 52, 44), (120, 150, 60))):
        bx = 10 + i * 62
        gw.rect(im, bx, sy + 2, bx + 54, sy + 16, (84, 60, 38))
        gw.rect(im, bx, sy + 2, bx + 54, sy + 4, (118, 90, 58))
        rr = random.Random(seed + i)
        for k in range(14):
            cx = bx + 3 + (k % 7) * 7
            cy = sy + 6 + (k // 7) * 5
            gw.rect(im, cx, cy, cx + 3, cy + 3, col)
    gw.lantern(im, neon, 22, sy - 12, 8, 11, 0)
    gw.lantern(im, neon, w - 26, sy - 12, 8, 11, 1)
    im.alpha_composite(neon.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(neon)
    SURFACES[name] = {"roof": roof_y, "awning": sy - 6, "w": w, "h": h}
    return im


def arcade(seed=33, w=196, h=156, name="mid_arcade"):
    """游戏机房 / 酒店：霓虹灯箱 + 门厅 + 外挂楼梯。"""
    im, neon = blank(w, h), blank(w, h)
    wall(im, 1, 6, w - 2, h - 1, seed, base=(50, 44, 62))
    roof_y = cornice(im, 0, w - 1, 6)
    floor_windows(im, neon, 4, w - 6, 8, max(1, (h - min(64, max(46, int(h * 0.42))) - 18) // FLOOR_H), seed + 4)

    # 霓虹灯箱（细长，贴近背景招牌比例）
    bx0, bx1, by = 14, w - 16, 16
    gw.rect(im, bx0, by, bx1, by + 26, (14, 12, 22))
    gw.rect(im, bx0 + 1, by + 1, bx1 - 1, by + 25, (26, 18, 38))
    gw.rect(im, bx0 + 1, by + 1, bx1 - 1, by + 2, CYAN)
    gw.rect(im, bx0 + 1, by + 24, bx1 - 1, by + 25, MAG)
    gw.glass_text(im, bx0 + 8, by + 8, [1, 2, 3], CYAN, 1, 3)

    dy = h - min(64, max(46, int(h * 0.42)))
    # 门厅：窗户 + 窄门 + 两侧灯箱
    gw.rect(im, 14, dy, w - 15, GROUND - 3, (14, 12, 22))
    for gx in range(18, w - 22, 16):
        gw.rect(im, gx, dy + 5, gx + 13, GROUND - 9, (40, 52, 60))
        gw.rect(im, gx + 1, dy + 6, gx + 12, GROUND - 10, (74, 120, 128))
        gw.rect(im, gx + 6, dy + 6, gx + 7, GROUND - 10, (40, 66, 74))
    dx = w // 2 - 10
    gw.rect(im, dx, dy + 8, dx + 20, GROUND - 4, (24, 18, 20))
    gw.rect(im, dx + 2, dy + 12, dx + 18, GROUND - 6, (162, 116, 66))
    gw.rect(im, dx + 9, dy + 12, dx + 10, GROUND - 6, (104, 70, 40))
    for i in range(7):
        gw.rect(im, w - 34, dy - 4 - i * 8, w - 12, dy - 3 - i * 8, (46, 44, 58))
    gw.rect(im, w - 35, dy - 56, w - 33, dy, (36, 34, 46))
    gw.vending(im, neon, 20, GROUND - 2)

    im.alpha_composite(neon.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.7)))
    im.alpha_composite(neon)
    SURFACES[name] = {"roof": roof_y, "awning": dy, "w": w, "h": h}
    return im


BUILDINGS = [
  # (名称, 类型, 宽, 高)  —— 高矮错落，宽度 140~230
  ("mid_b1", "shop",   168, 132),
  ("mid_b2", "fruit",  148, 108),
  ("mid_b3", "arcade", 196, 156),
  ("mid_b4", "shop",   212, 118),
  ("mid_b5", "fruit",  160, 150),
  ("mid_b6", "arcade", 176, 124),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for idx, (name, kind, w, h) in enumerate(BUILDINGS):
        seed = 40 + idx * 13
        if kind == "shop":
            im = shop(seed, w, h, name)
        elif kind == "fruit":
            im = fruit(seed, w, h, name)
        else:
            im = arcade(seed, w, h, name)
        im = ImageEnhance.Color(im).enhance(0.78)
        im = ImageEnhance.Brightness(im).enhance(0.9)
        im.save(os.path.join(OUT, name + ".png"))
        print(name, kind, im.size, SURFACES.get(name))


if __name__ == "__main__":
    main()

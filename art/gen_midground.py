# -*- coding: utf-8 -*-
"""Midground buildings built from the same helpers as the background, so the
fidelity matches. Each module is a street-level building whose roof / awning /
AC unit doubles as a standable platform."""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gen_world as gw
from gen_world import (CYAN, CYAN_D, GOLD, GOLD_D, INK, MAG, MAG_D, PAPER,
                       RED, RED_D, RED_L, STEEL, STEEL_D, WARM, WARM_D, WARM_L)

W, H, GROUND = gw.W, gw.H, gw.GROUND
OUT = os.path.join(HERE, "..", "game", "assets", "sprites")

# 每个模块的「可站立面」相对模块左上角的 y 偏移（roof / awning / ac 顶部）
SURFACES = {}


def blank(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def facade(im, x0, y0, x1, y1, seed, base=(58, 44, 44), brick=True):
    """砖墙立面 + 污渍 + 颗粒，和背景同源。"""
    rnd = random.Random(seed)
    gw.vgrad(im, x0, y0, x1, y1, base, gw.sh(base, 0.62))
    if brick:
        gw.bricks(im, (x0, y0, x1, y1), 8, 5, base, gw.sh(base, 0.55), seed)
    gw.grain(im, (x0, y0, x1, y1), 3, seed + 1)
    gw.stain(im, x0 + 4, y0 + 6, y1 - 4, gw.sh(base, 0.5), seed + 2, wob=3)
    return rnd


def windows(im, neon, x0, y0, x1, y1, seed, cols, rows, margin=10, gap=8):
    rnd = random.Random(seed)
    cw = (x1 - x0 - margin * 2 - gap * (cols - 1)) / cols
    ch = (y1 - y0 - margin * 2 - gap * (rows - 1)) / rows
    for r in range(rows):
        for c in range(cols):
            wx = int(x0 + margin + c * (cw + gap))
            wy = int(y0 + margin + r * (ch + gap))
            kind = rnd.choice([1, 1, 2, 3])   # 1=暖光 2=电视蓝 3=暗窗帘
            gw.apartment_window(im, neon, wx, wy, int(cw), int(ch), kind)


def rooftop(im, x0, x1, ytop, seed):
    """女儿墙 + 瓦檐：既是屋顶造型，也是可站立面。"""
    gw.rect(im, x0, ytop - 10, x1, ytop - 6, (40, 36, 46))
    gw.rect(im, x0, ytop - 10, x1, ytop - 9, (86, 84, 100))
    # 瓦片
    rnd = random.Random(seed)
    for i in range(x0, x1, 7):
        gw.rect(im, i, ytop - 6, i + 5, ytop, (30, 28, 38))
        gw.rect(im, i, ytop - 6, i + 5, ytop - 5, (52, 50, 64))
    gw.rect(im, x0, ytop, x1, ytop + 3, (22, 20, 28))
    return ytop - 10


def shop_row(w=300, h=300, seed=101):
    """商店楼：底层店面 + 雨棚 + 空调外机 + 招牌。"""
    im = blank(w, h)
    neon = blank(w, h)
    rnd = facade(im, 2, 10, w - 3, h - 1, seed)

    roof_y = rooftop(im, 0, w - 1, 10, seed)
    windows(im, neon, 6, 16, w - 7, h - 110, seed + 5, 4, 2)

    # 竖招牌
    gw.sign_vertical(im, neon, w - 26, 30, h - 120, RED_D, [3, 6, 9], seed + 9, 16)
    # 空调外机（挂在墙上）
    gw.ac_unit(im, 14, h - 150, seed + 3)
    gw.ac_unit(im, 52, h - 150, seed + 4)

    # 雨棚
    ay = h - 104
    for i in range(0, w - 2, 16):
        col = RED if (i // 16) % 2 == 0 else PAPER
        gw.rect(im, 2 + i, ay, min(w - 3, 2 + i + 15), ay + 9, gw.sh(col, 0.95))
    gw.rect(im, 2, ay + 9, w - 3, ay + 12, (44, 40, 50))
    gw.rect(im, 2, ay - 1, w - 3, ay, (110, 104, 96))

    # 店面玻璃 + 灯光
    gw.shop(im, neon, blank(w, h), 6, ay + 14, w - 8, h - 4)
    im.alpha_composite(neon.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.55)))
    im.alpha_composite(neon)

    # 门口物件
    gw.pot_plant(im, 18, h - 6, seed + 7)
    gw.pot_plant(im, w - 24, h - 6, seed + 8)
    SURFACES["mid_shop"] = {"roof": roof_y, "awning": ay, "w": w, "h": h}
    return im


def fruit_stand(w=220, h=280, seed=202):
    """水果摊：低矮棚子 + 木箱水果 + 挂灯。"""
    im = blank(w, h)
    neon = blank(w, h)
    rnd = facade(im, 2, 60, w - 3, h - 1, seed, base=(62, 50, 40))

    roof_y = rooftop(im, 0, w - 1, 12, seed)
    windows(im, neon, 8, 20, w - 9, 120, seed + 5, 3, 1)

    # 摊棚顶（可站）
    sy = h - 120
    gw.rect(im, 4, sy - 8, w - 5, sy - 2, (58, 52, 44))
    gw.rect(im, 4, sy - 8, w - 5, sy - 7, (108, 98, 80))
    for i in range(6, w - 6, 22):
        gw.rect(im, i, sy - 2, i + 2, h - 40, (52, 46, 40))

    # 木箱 + 水果
    for i, col in enumerate(((196, 120, 40), (176, 52, 44), (120, 150, 60), (200, 170, 60))):
        bx = 12 + i * 50
        gw.rect(im, bx, sy + 6, bx + 42, sy + 30, (86, 62, 40))
        gw.rect(im, bx, sy + 6, bx + 42, sy + 8, (120, 92, 60))
        rr = random.Random(seed + i)
        for k in range(9):
            cx = bx + 6 + (k % 5) * 7 + rr.randint(-1, 1)
            cy = sy + 14 + (k // 5) * 7
            gw.rect(im, cx, cy, cx + 4, cy + 4, col)

    # 挂灯
    gw.lantern(im, neon, 26, sy - 18, 9, 12, 0)
    gw.lantern(im, neon, w - 30, sy - 18, 9, 12, 1)
    im.alpha_composite(neon.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(neon)
    SURFACES["mid_fruit"] = {"roof": roof_y, "awning": sy - 8, "w": w, "h": h}
    return im


def arcade(w=240, h=310, seed=303):
    """游戏机房 / 酒店：霓虹招牌 + 门厅 + 外挂楼梯。"""
    im = blank(w, h)
    neon = blank(w, h)
    facade(im, 2, 10, w - 3, h - 1, seed, base=(48, 42, 60))

    roof_y = rooftop(im, 0, w - 1, 10, seed)
    windows(im, neon, 10, 18, w - 11, 120, seed + 5, 3, 2)

    # 大霓虹招牌
    sx, sy = 24, 26
    gw.rect(im, sx, sy, w - 26, sy + 40, (14, 12, 22))
    gw.rect(im, sx + 2, sy + 2, w - 28, sy + 38, (28, 18, 40))
    gw.rect(im, sx + 2, sy + 2, w - 28, sy + 4, CYAN)
    gw.rect(im, sx + 2, sy + 36, w - 28, sy + 38, MAG)
    gw.glass_text(im, sx + 12, sy + 14, [1, 2, 3], CYAN, 2, 4)

    # 门厅
    dy = h - 96
    gw.rect(im, 18, dy, w - 19, h - 3, (16, 14, 24))
    gw.rect(im, 22, dy + 4, w - 23, h - 6, (86, 60, 40))
    gw.rect(im, 26, dy + 8, w - 27, h - 10, (170, 120, 68))
    # 外挂楼梯
    for i in range(6):
        gw.rect(im, w - 40, dy - 6 - i * 9, w - 10, dy - 4 - i * 9, (44, 42, 56))
    gw.rect(im, w - 41, dy - 60, w - 39, dy, (36, 34, 46))

    gw.vending(im, neon, 26, h - 8)
    im.alpha_composite(neon.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.7)))
    im.alpha_composite(neon)
    SURFACES["mid_arcade"] = {"roof": roof_y, "awning": dy, "w": w, "h": h}
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("mid_shop", shop_row), ("mid_fruit", fruit_stand), ("mid_arcade", arcade)):
        im = fn()
        im.save(os.path.join(OUT, name + ".png"))
        print(name, im.size, SURFACES[name])
    print("surfaces", SURFACES)


if __name__ == "__main__":
    main()

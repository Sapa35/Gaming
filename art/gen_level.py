# -*- coding: utf-8 -*-
"""Level assets for the side-scrolling stage:
   - background panels (640x360) in the same style, seeded per panel
   - roof / eave platforms the player can stand on
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gen_world as gw
from gen_world import (CYAN, CYAN_D, CYAN_L, GOLD, GOLD_D, GOLD_L, INK, MAG,
                       MAG_D, PAPER, RED, RED_D, STEEL, STEEL_D, WARM, WARM_D)

W, H, GROUND = gw.W, gw.H, gw.GROUND
OUT_BG = os.path.join(HERE, "out", "maps", "level")
OUT_SPR = os.path.join(HERE, "..", "game", "assets", "sprites")


def wrap_layer(layer, dx):
    """把一层图沿 X 循环平移 dx，保证左右无缝。"""
    w, h = layer.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = int(dx) % w
    out.alpha_composite(layer, (-d, 0))
    out.alpha_composite(layer, (w - d, 0))
    return out


def panel(seed, focal="temple"):
    random.seed(seed)
    np.random.seed(seed & 0xFFFF)
    base = gw.sky(moon=False)   # 月亮由游戏单独绘制，平铺时不会重复
    base.alpha_composite(gw.far_city())

    apt = gw.apartments()
    if focal == "temple":
        base.alpha_composite(apt)
        base.alpha_composite(gw.cables())
        base.alpha_composite(gw.temple())
    elif focal == "shop":
        mir0 = apt.transpose(Image.FLIP_LEFT_RIGHT)
        base.alpha_composite(apt, (0, 0))
        base.alpha_composite(mir0, (0, 0))
        base.alpha_composite(gw.cables())
        img, neon, soft = gw.new(W, H), gw.new(W, H), gw.new(W, H)
        gw.side_hall(img, neon, soft)
        gw.props(img, neon, soft, random.Random(seed + 1))
        base.alpha_composite(img)
    else:  # alley：镜像 + 平移，构图和 A/B 明显不同
        mir = apt.transpose(Image.FLIP_LEFT_RIGHT)
        base.alpha_composite(mir, (0, 0))
        base.alpha_composite(apt, (0, 0))
        base.alpha_composite(gw.cables())
        img, neon, soft = gw.new(W, H), gw.new(W, H), gw.new(W, H)
        gw.alley(img, neon, soft)
        gw.props(img, neon, soft, random.Random(seed + 2))
        base.alpha_composite(img)

    base.alpha_composite(gw.street())
    base.alpha_composite(gw.light_spill())
    # 不加 rain/foreground：雨和暗角由游戏运行时绘制，平铺时会露出边框
    return gw.post(base)


def roof_platform(width, seed=7, tall=48):
    """A tiled roof ledge whose standable surface is at y = 8."""
    rnd = random.Random(seed)
    w, h = width, tall
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    TOP = 8

    # 屋脊高光
    d.rectangle([0, TOP - 4, w - 1, TOP - 2], fill=(92, 100, 120, 255))
    d.rectangle([0, TOP - 2, w - 1, TOP], fill=(64, 70, 88, 255))

    # 瓦面
    for row in range(TOP + 1, TOP + 15):
        shade = 30 + (row - TOP) * 2
        d.rectangle([0, row, w - 1, row], fill=(shade, shade + 4, shade + 13, 255))

    step = 10
    for i in range(-1, w // step + 2):
        x0 = i * step + rnd.uniform(-0.7, 0.7)
        for y in range(TOP + 1, TOP + 15):
            t = (y - TOP) / 14.0
            x = x0 + t * 3
            c = 56 + int(20 * (1 - t))
            d.line([(x, y), (x + 1.2, y)], fill=(c, c + 6, c + 18, 215))
        d.rectangle([x0, TOP + 1, x0 + 1, TOP + 3], fill=(104, 112, 132, 190))

    # 檐口
    d.rectangle([0, TOP + 15, w - 1, TOP + 19], fill=(48, 52, 68, 255))
    d.rectangle([0, TOP + 15, w - 1, TOP + 16], fill=(96, 104, 126, 255))
    d.rectangle([0, TOP + 20, w - 1, h - 1], fill=(12, 10, 18, 175))

    # 檐下金线装饰 + 悬着的符纸
    d.rectangle([0, TOP + 20, w - 1, TOP + 21], fill=GOLD_D + (120,))
    for i in range(1, max(1, w // 88)):
        cx = i * 88 - 20 + rnd.randint(-5, 5)
        if 12 < cx < w - 12:
            d.rectangle([cx - 4, TOP + 23, cx + 4, TOP + 31], fill=(26, 14, 12, 235))
            d.rectangle([cx - 3, TOP + 24, cx + 3, TOP + 30], fill=RED + (235,))
            d.rectangle([cx - 3, TOP + 25, cx + 3, TOP + 26], fill=MAG + (200,))
            d.line([(cx, TOP + 20), (cx, TOP + 23)], fill=GOLD + (200,))

    # 顶部投影
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([0, TOP + 22, w - 1, TOP + 32], fill=(0, 0, 0, 95))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2.4)))
    return im


def main():
    os.makedirs(OUT_BG, exist_ok=True)
    os.makedirs(OUT_SPR, exist_ok=True)
    for name, seed, focal in (("bg_a", 11, "temple"), ("bg_b", 27, "shop"), ("bg_c", 43, "alley")):
        im = panel(seed, focal)
        im.convert("RGB").save(os.path.join(OUT_BG, name + ".png"))
        print(name, im.size)
    for w in (96, 128, 160, 192):
        p = roof_platform(w, seed=w + 3)
        p.save(os.path.join(OUT_SPR, "platform_%d.png" % w))
        print("platform_%d" % w, p.size)


if __name__ == "__main__":
    main()

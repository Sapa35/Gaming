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


# ---------------------------------------------------------------- 中景可跳物件
def prop_ac(w=52, h=40, seed=1):
    """空调外机：可站立，顶面在 y=6。"""
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 6, w - 1, h - 1], fill=(58, 62, 78, 255))
    d.rectangle([0, 6, w - 1, 8], fill=(96, 104, 126, 255))
    d.rectangle([1, 9, w - 2, h - 8], fill=(44, 48, 62, 255))
    # 风扇格栅
    cx, cy, r = w // 2, h // 2 + 2, min(w, h) // 2 - 6
    for k in range(3):
        d.ellipse([cx - r + k * 2, cy - r + k * 2, cx + r - k * 2, cy + r - k * 2],
                  outline=(74, 80, 98, 220))
    d.line([(cx - r, cy), (cx + r, cy)], fill=(86, 92, 112, 200))
    d.line([(cx, cy - r), (cx, cy + r)], fill=(86, 92, 112, 200))
    # 支架
    d.rectangle([4, h - 6, w - 5, h - 2], fill=(28, 30, 40, 255))
    d.rectangle([2, h - 3, w - 3, h - 1], fill=(18, 18, 26, 255))
    return im


def prop_billboard(w=104, h=62, seed=2):
    """霓虹广告牌：可站立，顶面在 y=6。"""
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 6, w - 1, h - 12], fill=(16, 13, 24, 255))
    d.rectangle([2, 8, w - 3, h - 14], fill=(26, 18, 32, 255))
    # 霓虹条
    d.rectangle([2, 8, w - 3, 9], fill=CYAN + (220,))
    d.rectangle([2, h - 16, w - 3, h - 15], fill=MAG + (200,))
    for i in range(3):
        y = 16 + i * 11
        d.rectangle([8, y, w - 9, y + 5], fill=(40, 30, 52, 255))
        d.rectangle([10, y + 1, 10 + rnd.randint(24, w - 26), y + 4],
                    fill=(CYAN if i % 2 == 0 else MAG) + (150,))
    # 立柱
    d.rectangle([6, h - 13, 9, h - 1], fill=(30, 30, 42, 255))
    d.rectangle([w - 10, h - 13, w - 7, h - 1], fill=(30, 30, 42, 255))
    return im


def prop_awning(w=88, h=30, seed=3):
    """店铺雨棚：可站立，顶面在 y=4。"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    stripes = 8
    for i in range(stripes):
        x0 = i * w // stripes
        x1 = (i + 1) * w // stripes
        col = (150, 34, 42, 255) if i % 2 == 0 else (216, 206, 186, 255)
        d.polygon([(x0, 4), (x1, 4), (x1 + 2, 14), (x0 + 2, 14)], fill=col)
    d.rectangle([0, 4, w - 1, 5], fill=(120, 118, 130, 255))
    d.rectangle([0, 14, w - 1, 17], fill=(60, 56, 66, 255))
    # 支撑
    for x in (6, w - 8):
        d.line([(x, 17), (x + 3, h - 1)], fill=(40, 36, 46, 255), width=2)
    return im


def prop_tank(w=62, h=54, seed=4):
    """屋顶水箱：可站立，顶面在 y=6。"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([2, 6, w - 3, h - 12], fill=(70, 76, 92, 255))
    d.rectangle([2, 6, w - 3, 8], fill=(104, 112, 132, 255))
    d.rectangle([3, 9, w - 4, h - 13], fill=(56, 62, 76, 255))
    for i in range(3):
        y = 14 + i * 11
        d.rectangle([4, y, w - 5, y + 2], fill=(78, 84, 102, 255))
    # 底座
    d.rectangle([6, h - 12, w - 7, h - 6], fill=(40, 40, 52, 255))
    for x in (8, w // 2, w - 9):
        d.rectangle([x - 1, h - 7, x + 1, h - 1], fill=(30, 30, 42, 255))
    return im


# ---------------------------------------------------------------- 前景装饰
def fg_rail(w=128, h=26, seed=5):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 4, w - 1, 6], fill=(24, 22, 32, 255))
    d.rectangle([0, 12, w - 1, 14], fill=(20, 18, 28, 255))
    for x in range(4, w - 4, 18):
        d.rectangle([x, 0, x + 2, h - 1], fill=(26, 24, 34, 255))
        d.rectangle([x, 0, x, h - 1], fill=(44, 42, 56, 255))
    return im


def fg_debris(w=46, h=30, seed=6):
    rnd = random.Random(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([2, h - 8, w - 3, h - 2], fill=(18, 16, 24, 255))
    for i in range(5):
        x = rnd.randint(3, w - 10); y = rnd.randint(h - 16, h - 6)
        c = (58, 62, 78) if rnd.random() < 0.6 else (96, 40, 48)
        d.rectangle([x, y, x + rnd.randint(3, 8), y + rnd.randint(2, 5)], fill=c + (255,))
    # 断臂 / 线缆
    d.line([(6, h - 14), (14, h - 20), (22, h - 12)], fill=(44, 48, 62, 255), width=2)
    d.line([(w - 16, h - 10), (w - 6, h - 16)], fill=(70, 30, 40, 255), width=1)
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
    props = {"prop_ac": prop_ac(52, 40), "prop_billboard": prop_billboard(104, 62),
             "prop_awning": prop_awning(88, 30), "prop_tank": prop_tank(62, 54),
             "fg_rail": fg_rail(128, 26), "fg_debris": fg_debris(46, 30)}
    for nm, im in props.items():
        im.save(os.path.join(OUT_SPR, nm + ".png"))
        print(nm, im.size)


if __name__ == "__main__":
    main()

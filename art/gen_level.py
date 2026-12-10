# -*- coding: utf-8 -*-
"""Level assets for the side-scrolling stage:
   - background panels (640x360) in the same style, seeded per panel
   - roof / eave platforms the player can stand on
"""
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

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
    base = gw.new(W, H)         # 透明底：天空与月亮单独一层，好让建筑遮住月亮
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
    return base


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


# ---------------------------------------------------------------- 场景地标
def lm_torii(w=230, h=250):
    """巨型鸟居：两柱 + 双层横梁 + 注连绳。"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    V = (172, 38, 44, 255); VD = (108, 20, 28, 255); VL = (206, 66, 62, 255)
    INKC = (26, 20, 28, 255)
    # 柱
    for x in (int(w * 0.20), int(w * 0.74)):
        d.rectangle([x - 9, 54, x + 9, h - 1], fill=VD)
        d.rectangle([x - 7, 54, x + 7, h - 1], fill=V)
        d.rectangle([x - 6, 54, x - 4, h - 1], fill=VL)
        d.rectangle([x - 13, h - 16, x + 13, h - 1], fill=INKC)
    # 上梁（笠木）：两端上翘
    d.polygon([(4, 34), (w - 5, 34), (w - 14, 46), (14, 46)], fill=VD)
    d.polygon([(6, 30), (w - 7, 30), (w - 16, 40), (16, 40)], fill=V)
    d.rectangle([6, 24, w - 7, 31], fill=INKC)
    d.rectangle([8, 25, w - 9, 27], fill=(56, 44, 52, 255))
    # 次梁（贯）
    d.rectangle([int(w * 0.14), 74, int(w * 0.86), 88], fill=VD)
    d.rectangle([int(w * 0.14), 74, int(w * 0.86), 80], fill=V)
    # 额束
    d.rectangle([w // 2 - 11, 46, w // 2 + 11, 76], fill=VD)
    d.rectangle([w // 2 - 8, 50, w // 2 + 8, 72], fill=(30, 22, 30, 255))
    d.rectangle([w // 2 - 6, 54, w // 2 + 6, 68], fill=(198, 160, 80, 255))
    # 注连绳 + 纸垂
    d.line([(int(w * 0.16), 92), (int(w * 0.84), 100)], fill=(206, 190, 150, 235), width=3)
    for i in range(5):
        x = int(w * 0.22) + i * int(w * 0.14)
        d.rectangle([x, 94 + i, x + 3, 110 + i], fill=(232, 226, 208, 240))
    return im


def lm_paifang(w=250, h=270):
    """牌坊：石柱 + 三重瓦顶。"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ST = (86, 88, 104, 255); STD = (54, 56, 70, 255); STL = (120, 124, 142, 255)
    for x in (int(w * 0.18), int(w * 0.76)):
        d.rectangle([x - 10, 96, x + 10, h - 1], fill=STD)
        d.rectangle([x - 8, 96, x + 8, h - 1], fill=ST)
        d.rectangle([x - 7, 96, x - 5, h - 1], fill=STL)
    # 主顶
    d.polygon([(6, 30), (w - 7, 30), (w - 20, 64), (20, 64)], fill=(38, 40, 54, 255))
    for i in range(6):
        y = 34 + i * 5
        d.line([(14 + i * 2, y), (w - 15 - i * 2, y)], fill=(62, 66, 84, 220))
    d.rectangle([0, 26, w - 1, 33], fill=(24, 26, 36, 255))
    d.rectangle([8, 22, w - 9, 27], fill=(140, 118, 70, 255))
    # 副顶
    d.polygon([(int(w * 0.06), 66), (int(w * 0.40), 66), (int(w * 0.34), 90), (int(w * 0.10), 90)], fill=(40, 42, 58, 255))
    d.polygon([(int(w * 0.60), 66), (int(w * 0.94), 66), (int(w * 0.90), 90), (int(w * 0.66), 90)], fill=(40, 42, 58, 255))
    # 匾额
    d.rectangle([w // 2 - 26, 68, w // 2 + 26, 96], fill=(26, 22, 30, 255))
    d.rectangle([w // 2 - 23, 71, w // 2 + 23, 93], fill=(120, 34, 40, 255))
    d.rectangle([w // 2 - 20, 75, w // 2 + 20, 89], fill=(198, 160, 80, 255))
    return im


def lm_bridge(w=340, h=170):
    """人行天桥：横跨街道的钢桥 + 栏杆 + 灯笼。"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    D = (34, 34, 46, 255); DL = (58, 58, 76, 255)
    deck = 54
    d.rectangle([0, deck, w - 1, deck + 14], fill=D)
    d.rectangle([0, deck, w - 1, deck + 1], fill=DL)
    # 栏杆
    d.rectangle([0, deck - 16, w - 1, deck - 14], fill=DL)
    for x in range(6, w - 4, 20):
        d.rectangle([x, deck - 16, x + 1, deck], fill=D)
    d.line([(0, deck - 2), (w - 1, deck - 16)], fill=(44, 44, 58, 255), width=1)
    # 桥墩
    for x in (int(w * 0.12), int(w * 0.82)):
        d.rectangle([x - 6, deck + 14, x + 6, h - 1], fill=D)
        d.rectangle([x - 9, h - 14, x + 9, h - 1], fill=(24, 24, 34, 255))
    # 悬挂灯笼
    for i in range(4):
        cx = int(w * 0.18) + i * int(w * 0.20)
        d.line([(cx, deck + 14), (cx, deck + 20)], fill=(60, 56, 66, 255))
        d.ellipse([cx - 5, deck + 20, cx + 5, deck + 32], fill=(196, 74, 62, 255))
        d.rectangle([cx - 2, deck + 19, cx + 2, deck + 21], fill=(40, 34, 40, 255))
    return im


def lm_ruins(w=220, h=240):
    """废墟：断裂的墙 + 钢筋 + 破幡。"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    B = (48, 44, 56, 255); BL = (72, 68, 82, 255)
    top = [(0, 96), (40, 72), (78, 104), (120, 66), (158, 96), (196, 80), (w - 1, 100)]
    d.polygon(top + [(w - 1, h - 1), (0, h - 1)], fill=B)
    d.line(top, fill=BL, width=2)
    # 砖缝
    for y in range(110, h - 4, 12):
        d.line([(4, y), (w - 5, y)], fill=(38, 36, 48, 160))
    # 破窗
    d.rectangle([28, 126, 66, 168], fill=(14, 12, 20, 255))
    d.rectangle([100, 120, 132, 156], fill=(14, 12, 20, 255))
    d.line([(28, 126), (66, 168)], fill=(30, 26, 34, 255))
    # 钢筋
    for (x0, y0) in ((52, 74), (130, 68), (176, 82)):
        d.line([(x0, y0), (x0 + 4, y0 - 18)], fill=(96, 86, 78, 235), width=1)
    # 破幡
    d.polygon([(150, 100), (196, 104), (192, 150), (176, 138), (160, 152)], fill=(96, 30, 36, 235))
    d.line([(150, 100), (196, 104)], fill=(180, 156, 96, 200), width=2)
    return im


def moon_sprite(size=120):
    """带柔光的月亮（烘焙，运行时直接贴）"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size // 2
    for r in range(int(size * 0.42), int(size * 0.10), -2):
        a = int(10 * (1 - r / (size * 0.42)) ** 1.6)
        d.ellipse([c - r, c - r, c + r, c + r], fill=(200, 192, 232, a))
    im = im.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(im)
    rr = int(size * 0.085)
    d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=(206, 202, 226, 255))
    d.ellipse([c - rr + 1, c - rr - 1, c + rr - 1, c + rr - 1], fill=(224, 220, 240, 255))
    for (dx, dy, dr) in ((-3, -1, 2), (2, 3, 3), (4, -3, 2)):
        d.ellipse([c + dx - dr, c + dy - dr, c + dx + dr, c + dy + dr], fill=(190, 184, 214, 255))
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    return im


def fg_bar(w=260, h=18):
    """前景粗栏杆：硬剪影"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 2, w - 1, 7], fill=(7, 5, 12, 255))
    d.rectangle([0, 11, w - 1, h - 1], fill=(7, 5, 12, 255))
    for x in range(2, w - 2, 16):
        d.rectangle([x, 0, x + 3, h - 1], fill=(7, 5, 12, 255))
    return im


def fg_spikes(w=70, h=40):
    """破碎机械零件堆成的剑山：一排尖刺剪影"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(11)
    n = 6
    for i in range(n):
        bx = 4 + i * (w - 10) / n
        tw = rnd.uniform(9, 16)
        ty = rnd.uniform(2, 14)
        d.polygon([(bx, h), (bx + tw / 2, ty), (bx + tw, h)], fill=(7, 5, 12, 255))
    d.rectangle([0, h - 6, w - 1, h - 1], fill=(7, 5, 12, 255))
    return im


def sky_layer():
    """天空渐变 + 左侧月亮（建筑会盖住它，形成遮挡）"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    top = (16, 12, 36); mid = (38, 22, 62); hor = (104, 52, 82)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.52:
            k = (t / 0.52) ** 0.85; c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = ((t - 0.52) / 0.48) ** 1.7; c = tuple(int(mid[i] + (hor[i] - mid[i]) * k) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    m = moon_sprite(150)
    mx, my = int(W * 0.28), 52
    im.alpha_composite(m, (mx - m.width // 2, my - m.height // 2))
    return im


def fg_rail_broken(w=320, h=54, seed=7):
    """破败围栏：粗、高、不规则断口"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    dark = (7, 5, 12, 255)
    # 上下两道横杆（断口随机）
    d.rectangle([0, 6, w - 1, 13], fill=dark)
    d.rectangle([0, 34, w - 1, 41], fill=dark)
    for _ in range(rnd.randint(2, 4)):
        cx = rnd.randint(20, w - 40)
        d.rectangle([cx, 0, cx + rnd.randint(14, 30), h], fill=(0, 0, 0, 0))
    # 立柱，高度不齐
    x = 0
    while x < w - 6:
        vw = rnd.randint(7, 11)
        vh = rnd.choice([h, h - rnd.randint(4, 16), h - rnd.randint(12, 26)])
        d.rectangle([x, h - vh, x + vw, h], fill=dark)
        x += vw + rnd.randint(14, 26)
    return im


def fg_rail_broken2(w=340, h=78, seed=9):
    """破败围栏：高、粗、带斜向弯曲与断口"""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    dark = (7, 5, 12, 255)
    # 上下横杆，按折线画（带斜度）
    for (y0, th) in ((10, 8), (40, 9), (h - 26, 8)):
        pts = [(0, y0 + rnd.randint(-3, 3))]
        x = 0
        while x < w:
            x += rnd.randint(40, 90)
            pts.append((min(w, x), y0 + rnd.randint(-6, 8)))
        for i in range(len(pts) - 1):
            d.line([pts[i], pts[i + 1]], fill=dark, width=th)
    # 立柱：倾斜、高低不一
    x = 0
    while x < w - 8:
        vw = rnd.randint(8, 13)
        lean = rnd.uniform(-0.28, 0.28)
        top = rnd.choice([0, rnd.randint(0, 18), rnd.randint(10, 34)])
        d.polygon([(x, h), (x + vw, h), (x + vw + lean * h, top), (x + lean * h, top)], fill=dark)
        x += vw + rnd.randint(16, 34)
    # 两处大断口（挖空）
    for _ in range(2):
        cx = rnd.randint(30, w - 70)
        cw = rnd.randint(18, 34)
        d.polygon([(cx, 0), (cx + cw, 0), (cx + cw + rnd.randint(-14, 14), h), (cx + rnd.randint(-14, 14), h)], fill=(0, 0, 0, 0))
    return im


def main():
    os.makedirs(OUT_BG, exist_ok=True)
    os.makedirs(OUT_SPR, exist_ok=True)
    for name, seed, focal in (("bg_a", 11, "temple"), ("bg_b", 27, "shop"), ("bg_c", 43, "alley")):
        im = panel(seed, focal)
        # 背景：轻度虚化 + 压暗，和清晰的中景拉开层次
        a = im.split()[3]
        rgb = im.convert("RGB").filter(ImageFilter.GaussianBlur(0.85))
        rgb = ImageEnhance.Brightness(rgb).enhance(0.76)
        rgb = ImageEnhance.Color(rgb).enhance(0.9)
        im = rgb.convert("RGBA")
        im.putalpha(a.point(lambda v: v))
        im.save(os.path.join(OUT_BG, name + ".png"))
        print(name, im.size)
    for w in (96, 128, 160, 192):
        p = roof_platform(w, seed=w + 3)
        p.save(os.path.join(OUT_SPR, "platform_%d.png" % w))
        print("platform_%d" % w, p.size)
    sky_layer().save(os.path.join(OUT_BG, "fx_sky.png"))
    fg_rail_broken2(340, 78).save(os.path.join(OUT_SPR, "fg_rail.png"))

    print("moon + fg ok")
    props = {"prop_ac": prop_ac(52, 40), "prop_billboard": prop_billboard(104, 62),
             "prop_awning": prop_awning(88, 30), "prop_tank": prop_tank(62, 54)}
    lms = {"lm_torii": lm_torii(), "lm_paifang": lm_paifang(),
           "lm_bridge": lm_bridge(), "lm_ruins": lm_ruins()}
    for nm, im in lms.items():
        im.save(os.path.join(OUT_SPR, nm + ".png"))
        print(nm, im.size)
    for nm, im in props.items():
        im.save(os.path.join(OUT_SPR, nm + ".png"))
        print(nm, im.size)


if __name__ == "__main__":
    main()

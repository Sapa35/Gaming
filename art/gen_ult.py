# -*- coding: utf-8 -*-
"""Zhong Kui avatar + demon-slaying sword, baked as golden translucent sprites."""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "game", "assets", "sprites")

GOLD = (255, 206, 108)
GOLD_D = (176, 128, 46)
GOLD_L = (255, 238, 186)
INK = (22, 16, 12)


def to_gold(im, alpha=0.62, keep=0.35):
    """把彩色图压成金色半透明：亮度保留一部分，色相统一成金。"""
    px = im.load()
    w, h = im.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            k = 0.22 + 1.5 * (lum ** 1.25)          # 拉开明暗层次
            cr = GOLD[0] * k
            cg = GOLD[1] * k
            cb = GOLD[2] * (k * 0.78)               # 暗部偏琥珀
            op[x, y] = (
                int(min(255, cr)),
                int(min(255, cg)),
                int(min(255, cb)),
                int(a * alpha),
            )
    return out


def avatar(w=104, h=150):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w // 2

    # 袍身（白袍 + 红边）
    d.polygon([(cx - 30, h - 8), (cx - 24, 54), (cx - 12, 40),
               (cx + 12, 40), (cx + 24, 54), (cx + 30, h - 8)], fill=(238, 234, 226, 255))
    d.polygon([(cx - 30, h - 8), (cx - 27, 96), (cx - 20, 92), (cx - 22, h - 8)], fill=(198, 60, 56, 255))
    d.polygon([(cx + 30, h - 8), (cx + 27, 96), (cx + 20, 92), (cx + 22, h - 8)], fill=(198, 60, 56, 255))
    # 衣襟
    d.polygon([(cx - 10, 42), (cx + 10, 42), (cx + 2, 96), (cx - 2, 96)], fill=(206, 70, 62, 255))
    # 腰带
    d.rectangle([cx - 25, 86, cx + 25, 96], fill=(214, 176, 96, 255))
    d.rectangle([cx - 5, 84, cx + 5, 98], fill=(240, 208, 130, 255))
    # 云纹
    for (gx, gy) in ((cx - 16, 110), (cx + 14, 118), (cx - 4, 128)):
        d.arc([gx - 8, gy - 6, gx + 8, gy + 6], 200, 340, fill=(220, 196, 140, 255), width=2)

    # 手臂
    d.rectangle([cx - 34, 56, cx - 22, 92], fill=(238, 234, 226, 255))
    d.rectangle([cx + 22, 56, cx + 34, 92], fill=(238, 234, 226, 255))
    d.rectangle([cx - 34, 88, cx - 20, 100], fill=(184, 40, 40, 255))   # 红手
    d.rectangle([cx + 20, 88, cx + 34, 100], fill=(184, 40, 40, 255))

    # 头
    d.rectangle([cx - 13, 18, cx + 13, 42], fill=(176, 34, 34, 255))
    d.rectangle([cx - 11, 20, cx + 11, 40], fill=(206, 52, 46, 255))
    # 髯
    d.polygon([(cx - 11, 34), (cx + 11, 34), (cx + 7, 50), (cx - 7, 50)], fill=(24, 18, 16, 255))
    d.polygon([(cx - 4, 44), (cx + 4, 44), (cx, 54)], fill=(24, 18, 16, 255))
    # 眼
    d.rectangle([cx - 8, 26, cx - 4, 30], fill=(255, 236, 150, 255))
    d.rectangle([cx + 4, 26, cx + 8, 30], fill=(255, 236, 150, 255))
    # 乌纱帽
    d.rectangle([cx - 12, 8, cx + 12, 20], fill=(18, 16, 20, 255))
    d.rectangle([cx - 9, 2, cx + 9, 10], fill=(26, 22, 28, 255))
    d.rectangle([cx - 13, 18, cx + 13, 21], fill=(214, 176, 96, 255))
    # 帽翅
    d.line([(cx - 12, 16), (cx - 30, 10)], fill=(214, 176, 96, 255), width=3)
    d.line([(cx + 12, 16), (cx + 30, 10)], fill=(214, 176, 96, 255), width=3)

    # 外发光
    glow = im.filter(ImageFilter.GaussianBlur(3))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(im)
    return to_gold(out, alpha=0.80)


def sword(w=136, h=44):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cy = h // 2
    # 刃
    d.polygon([(18, cy - 6), (w - 14, cy - 3), (w - 1, cy), (w - 14, cy + 3), (18, cy + 6)],
              fill=(214, 240, 255, 255))
    d.polygon([(20, cy - 3), (w - 16, cy - 1), (w - 4, cy), (w - 16, cy + 1), (20, cy + 3)],
              fill=(240, 252, 255, 255))
    # 血槽
    d.line([(24, cy), (w - 18, cy)], fill=(120, 170, 210, 255), width=1)
    # 护手 / 柄
    d.rectangle([12, cy - 10, 18, cy + 10], fill=(214, 176, 96, 255))
    d.rectangle([2, cy - 4, 12, cy + 4], fill=(120, 86, 40, 255))
    # 火焰
    for i in range(10):
        fx = 26 + i * 11
        fl = 6 + (i % 3) * 4
        d.polygon([(fx, cy - 7), (fx + 5, cy - 7 - fl), (fx + 10, cy - 7)], fill=(255, 208, 110, 220))
        d.polygon([(fx, cy + 7), (fx + 5, cy + 7 + fl), (fx + 10, cy + 7)], fill=(255, 196, 92, 200))
    glow = im.filter(ImageFilter.GaussianBlur(2))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(im)
    return to_gold(out, alpha=0.85)


if __name__ == "__main__":
    avatar(104, 150).save(os.path.join(OUT, "ult_avatar.png"))
    sword(136, 44).save(os.path.join(OUT, "ult_sword.png"))
    print("ult_avatar.png / ult_sword.png written")

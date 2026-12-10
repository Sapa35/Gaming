# -*- coding: utf-8 -*-
"""Generate touch-control artwork: brush-font labels + bagua joystick base/knob."""
import base64
import io
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "game", "assets", "ui")
BRUSH = os.path.join(ROOT, "tools", "fonts", "MaShanZheng-Regular.ttf")

CYAN = (120, 240, 255)
PINK = (255, 120, 170)
GOLD = (255, 200, 120)


def label(text, px=64, color=(255, 255, 255)):
    """毛笔字标签，透明底，仅保留字形 alpha。"""
    font = ImageFont.truetype(BRUSH, px)
    bb = font.getbbox(text)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    pad = 6
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), text, font=font, fill=color + (255,))
    return im


def bagua_base(size=160):
    """八卦环：八条爻刻度 + 双环，透明底。"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    # 外环 + 内环
    for r, col, wd in ((size * 0.46, CYAN + (90,), 2), (size * 0.36, CYAN + (55,), 1)):
        d.ellipse([c - r, c - r, c + r, c + r], outline=col, width=wd)
    # 八个方位的爻（三道短线）
    for i in range(8):
        a = i * math.pi / 4
        for k, (rr, ln) in enumerate(((0.40, 10), (0.43, 7), (0.46, 4))):
            x = c + math.cos(a) * size * rr
            y = c + math.sin(a) * size * rr
            dx = math.cos(a + math.pi / 2) * ln
            dy = math.sin(a + math.pi / 2) * ln
            d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=CYAN + (110,), width=1)
    im = im.filter(ImageFilter.GaussianBlur(0.4))
    return im


def stick_knob(size=72):
    """摇杆头：太极双色盘。"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    r = size * 0.44
    d.ellipse([c - r, c - r, c + r, c + r], fill=(24, 20, 32, 220), outline=CYAN + (170,), width=2)
    # 太极：一半亮一半暗
    d.pieslice([c - r * 0.62, c - r * 0.62, c + r * 0.62, c + r * 0.62], 90, 270, fill=(230, 240, 255, 235))
    d.pieslice([c - r * 0.62, c - r * 0.62, c + r * 0.62, c + r * 0.62], 270, 450, fill=(40, 34, 52, 235))
    d.ellipse([c - r * 0.16, c - r * 0.5, c + r * 0.16, c - r * 0.18], fill=(40, 34, 52, 235))
    d.ellipse([c - r * 0.16, c + r * 0.18, c + r * 0.16, c + r * 0.5], fill=(230, 240, 255, 235))
    return im


def rune_ring(size=240):
    """环形符文带：一圈小字 + 刻度，透明底，用于按键外圈装饰。"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    glyphs = "敕令斩邪退散镇罡煞"
    font = ImageFont.truetype(BRUSH, int(size * 0.085))
    n = len(glyphs)
    r = size * 0.42
    for i, ch in enumerate(glyphs):
        a = -math.pi / 2 + i * 2 * math.pi / n
        x = c + math.cos(a) * r
        y = c + math.sin(a) * r
        tile = Image.new("RGBA", (int(size * 0.13), int(size * 0.13)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        bb = font.getbbox(ch)
        tx = (tile.width - (bb[2] - bb[0])) / 2 - bb[0]
        ty = (tile.height - (bb[3] - bb[1])) / 2 - bb[1]
        col = CYAN if i % 2 == 0 else PINK
        td.text((tx, ty), ch, font=font, fill=col + (150,))
        tile = tile.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        im.alpha_composite(tile, (int(x - tile.width / 2), int(y - tile.height / 2)))
    # 内外细环
    for rr, wd, al in ((size * 0.47, 1, 70), (size * 0.36, 1, 45)):
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(170, 235, 255, al), width=wd)
    return im


def data_uri(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    os.makedirs(OUT, exist_ok=True)
    items = {
        "jump": label("跳", 72, (255, 226, 184)),
        "attack": label("斩", 64, (255, 214, 224)),
        "roll": label("翻", 60, (206, 245, 255)),
        "stop": label("停", 54, (210, 230, 255)),
        "restart": label("重来", 44, (255, 236, 240)),
    }
    for k, im in items.items():
        im.save(os.path.join(OUT, f"ui_{k}.png"))
        print(f"ui_{k}.png", im.size)

    runes = rune_ring(240)
    runes.save(os.path.join(OUT, "ui_rune_ring.png"))
    print("ui_rune_ring.png", runes.size)

    base = bagua_base(176)
    base.save(os.path.join(OUT, "ui_stick_base.png"))
    knob = stick_knob(84)
    knob.save(os.path.join(OUT, "ui_stick_knob.png"))
    print("stick art ok")

    # 输出 CSS 用的 data URI，方便贴进 index.html
    css = []
    for k, im in items.items():
        css.append(f"--lbl-{k}: url({data_uri(im)});")
    css.append(f"--stick-base: url({data_uri(base)});")
    css.append(f"--stick-knob: url({data_uri(knob)});")
    css.append(f"--rune: url({data_uri(runes)});")
    with open(os.path.join(OUT, "ui_vars.css"), "w", encoding="utf-8") as f:
        f.write("\n".join(css))
    print("ui_vars.css written, bytes:", sum(len(c) for c in css))


if __name__ == "__main__":
    main()

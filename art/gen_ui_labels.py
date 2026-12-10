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


TRIGRAMS = [
    [1, 1, 1], [1, 1, 0], [1, 0, 1], [1, 0, 0],
    [0, 1, 1], [0, 1, 0], [0, 0, 1], [0, 0, 0],
]


def _trigram_tile(bars, px, color, lw=2):
    """画一个卦象（三爻）：实爻整条，断爻中间留口。"""
    w = px
    gap = max(2, int(w * 0.22))
    im = Image.new("RGBA", (w, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bar_h = max(2, int(px * 0.10))
    step = px / 3.0
    for i, b in enumerate(reversed(bars)):        # 初爻在下
        y = int(step * i + step / 2 - bar_h / 2)
        if b:
            d.rectangle([0, y, w - 1, y + bar_h - 1], fill=color + (210,))
        else:
            d.rectangle([0, y, (w - gap) // 2, y + bar_h - 1], fill=color + (210,))
            d.rectangle([(w + gap) // 2, y, w - 1, y + bar_h - 1], fill=color + (210,))
    return im


def bagua_ring(size=240, ornate=False):
    """八卦阵环：八个卦象 + 刻度 + 八角框（ornate 为摇杆用的华丽版）。"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    px = int(size * (0.13 if not ornate else 0.15))
    r = size * (0.40 if not ornate else 0.40)
    for i, bars in enumerate(TRIGRAMS):
        a = -math.pi / 2 + i * math.pi / 4
        x = c + math.cos(a) * r
        y = c + math.sin(a) * r
        col = CYAN if i % 2 == 0 else PINK
        tile = _trigram_tile(bars, px, col)
        tile = tile.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        im.alpha_composite(tile, (int(x - tile.width / 2), int(y - tile.height / 2)))

    # 细环
    rings = [(0.47, 80), (0.33, 55)] if not ornate else [(0.49, 110), (0.46, 60), (0.30, 70), (0.27, 40)]
    for rr, al in rings:
        d.ellipse([c - size * rr, c - size * rr, c + size * rr, c + size * rr],
                  outline=(170, 235, 255, al), width=1)

    if ornate:
        # 八角阵框
        oct_pts = []
        for i in range(8):
            a = -math.pi / 2 + i * math.pi / 4
            oct_pts.append((c + math.cos(a) * size * 0.485, c + math.sin(a) * size * 0.485))
        d.line(oct_pts + [oct_pts[0]], fill=GOLD + (90,), width=1)
        # 十六刻度
        for i in range(16):
            a = i * math.pi / 8
            r0, r1 = (0.40, 0.435) if i % 2 == 0 else (0.415, 0.435)
            d.line([(c + math.cos(a) * size * r0, c + math.sin(a) * size * r0),
                    (c + math.cos(a) * size * r1, c + math.sin(a) * size * r1)],
                   fill=CYAN + (90,), width=1)
        # 四方菱形点缀
        for i in range(4):
            a = -math.pi / 2 + i * math.pi / 2
            x = c + math.cos(a) * size * 0.462
            y = c + math.sin(a) * size * 0.462
            k = size * 0.012
            d.polygon([(x, y - k), (x + k, y), (x, y + k), (x - k, y)], fill=GOLD + (170,))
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

    ring_s = bagua_ring(240, ornate=False)
    ring_s.save(os.path.join(OUT, "ui_bagua_ring.png"))
    ring_o = bagua_ring(300, ornate=True)
    ring_o.save(os.path.join(OUT, "ui_bagua_ornate.png"))
    print("bagua rings", ring_s.size, ring_o.size)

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
    css.append(f"--ring-bagua: url({data_uri(ring_s)});")
    css.append(f"--ring-ornate: url({data_uri(ring_o)});")
    with open(os.path.join(OUT, "ui_vars.css"), "w", encoding="utf-8") as f:
        f.write("\n".join(css))
    print("ui_vars.css written, bytes:", sum(len(c) for c in css))


if __name__ == "__main__":
    main()

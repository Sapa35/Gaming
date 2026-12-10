"""App icon: pixel bust of the Zhong Kui-masked Taoist + 道士零 / DAOSHI-ZERO wordmark.

Grid 160x160 (true pixel art) -> upscale xN with NEAREST -> wordmark drawn at full
resolution on a dedicated bottom band so it stays legible at 32 px.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "art", "out", "icon")
BRUSH = os.path.join(ROOT, "tools", "fonts", "MaShanZheng-Regular.ttf")
SANS_B = "C:/Windows/Fonts/arialbd.ttf"

G = 160                 # pixel grid
SIZE = 1024             # export
BAND = 44               # bottom band height (grid units)
random.seed(5)

INK = (8, 6, 12)
BG0 = (9, 7, 16)
BG1 = (30, 17, 44)
CYAN = (78, 228, 248)
PINK = (255, 64, 132)
MAG = (170, 40, 140)
GOLD = (242, 192, 98)
GOLD_D = (146, 100, 40)
ROBE = (238, 232, 220)
ROBE_D = (172, 164, 152)
ROBE_S = (128, 120, 110)
RED = (178, 30, 44)
RED_D = (104, 14, 24)
MASK = (170, 36, 42)
MASK_L = (216, 78, 68)
MASK_D = (104, 14, 24)
EYE = (255, 210, 108)
HAIR = (14, 10, 18)


def lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def backdrop():
    im = Image.new("RGBA", (G, G), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(G):
        d.line([(0, y), (G, y)], fill=lerp(BG0, BG1, (y / G) ** 0.85) + (255,))

    halo = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    cx, cy = 80, 46
    for r in range(66, 0, -2):
        a = int(8 + 40 * (1 - r / 66))
        hd.ellipse([cx - r, cy - r * 0.95, cx + r, cy + r * 0.95],
                   fill=lerp(PINK, CYAN, r / 66) + (a,))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(7)))

    # bagua hint
    bg = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bg)
    for k in range(96):
        ang = k * math.pi * 2 / 96
        bd.point((cx + math.cos(ang) * 58, cy + math.sin(ang) * 58 * 0.4), fill=(30, 150, 180, 90))
    im.alpha_composite(bg.filter(ImageFilter.GaussianBlur(1)))

    rain = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rain)
    for _ in range(110):
        x, y = random.randint(-8, G), random.randint(0, G - BAND)
        for i in range(random.randint(3, 8)):
            rd.point((x + i // 3, y + i), fill=(190, 226, 255, random.randint(16, 44)))
    im.alpha_composite(rain)
    return im


def shoulders(img, d):
    top = 104
    d.polygon([(6, G - BAND), (18, top), (54, 92), (106, 92), (142, top), (154, G - BAND)],
              fill=ROBE)
    # left shadow plane
    d.polygon([(6, G - BAND), (18, top), (28, top + 6), (30, G - BAND)], fill=ROBE_D)
    d.polygon([(8, G - BAND), (19, top + 3), (23, top + 8), (24, G - BAND)], fill=ROBE_S)
    d.line([(40, top + 10), (44, G - BAND)], fill=ROBE_D, width=1)
    # collar
    d.polygon([(54, 92), (80, 110), (106, 92), (100, 90), (80, 102), (60, 90)], fill=RED_D)
    d.polygon([(54, 92), (80, 110), (76, 110), (52, 94)], fill=RED)
    d.polygon([(106, 92), (80, 110), (84, 110), (108, 94)], fill=RED)
    d.line([(56, 93), (80, 109)], fill=GOLD, width=1)
    d.line([(104, 93), (80, 109)], fill=GOLD, width=1)
    # shoulder neon seams
    d.line([(20, top + 1), (54, 93)], fill=CYAN, width=1)
    d.line([(140, top + 1), (106, 93)], fill=CYAN, width=1)
    # taiji on chest
    d.ellipse([72, 118, 88, 134], fill=GOLD_D)
    d.ellipse([73, 119, 87, 133], fill=GOLD)
    d.rectangle([79, 120, 81, 132], fill=INK)
    d.point((79, 122), fill=GOLD)
    d.point((81, 130), fill=INK)


def head(img, d):
    hx, hy = 80, 52
    # neck
    d.rectangle([72, 84, 88, 98], fill=(206, 148, 120))
    d.rectangle([72, 84, 76, 98], fill=(172, 116, 92))
    d.polygon([(74, 84), (88, 84), (86, 92), (74, 92)], fill=(150, 98, 80))

    # ---------- hat
    d.polygon([(60, 30), (62, 16), (72, 13), (88, 13), (98, 16), (100, 30)], fill=(44, 38, 56))
    d.rectangle([58, 14, 102, 15], fill=(74, 66, 90))
    d.rectangle([58, 20, 102, 23], fill=RED)
    d.rectangle([54, 30, 106, 33], fill=(30, 25, 38))
    d.rectangle([54, 30, 57, 33], fill=(56, 48, 70))
    d.rectangle([38, 18, 58, 22], fill=(26, 22, 34))   # trailing wing
    d.rectangle([38, 18, 41, 22], fill=(58, 50, 72))
    d.point((38, 17), fill=GOLD)

    # ---------- mask: tapered shell
    pts = [(64, 33), (96, 33), (100, 40), (100, 62), (96, 76), (86, 86),
           (74, 86), (64, 76), (60, 62), (60, 40)]
    d.polygon(pts, fill=MASK)
    # top / side lighting
    d.polygon([(64, 33), (96, 33), (97, 38), (64, 38)], fill=MASK_L)
    d.polygon([(60, 40), (64, 38), (64, 76), (60, 62)], fill=MASK_L)
    d.polygon([(96, 33), (100, 40), (100, 62), (96, 76)], fill=MASK_D)
    d.polygon([(74, 86), (86, 86), (96, 76), (94, 80), (86, 90), (74, 90)], fill=MASK_D)
    # cheek planes
    d.polygon([(66, 56), (74, 52), (74, 74), (68, 70)], fill=MASK_D)
    d.polygon([(86, 52), (94, 56), (92, 70), (86, 74)], fill=(148, 30, 38))

    # ---------- horns
    d.polygon([(62, 33), (54, 18), (66, 30)], fill=MASK_D)
    d.polygon([(98, 33), (106, 18), (94, 30)], fill=MASK_D)
    d.point((54, 17), fill=(158, 66, 54))
    d.point((106, 17), fill=(158, 66, 54))

    # brow ridge + temple shadow + forehead talisman
    d.polygon([(62, 40), (98, 40), (98, 44), (62, 44)], fill=(140, 26, 34))
    d.polygon([(94, 40), (100, 40), (100, 62), (96, 60)], fill=(120, 18, 26))
    d.rectangle([75, 34, 85, 38], fill=GOLD_D)
    d.rectangle([76, 35, 84, 37], fill=GOLD)
    d.point((80, 36), fill=INK)

    # ---------- brows
    d.polygon([(64, 42), (78, 40), (78, 44), (64, 46)], fill=INK)
    d.polygon([(96, 42), (82, 40), (82, 44), (96, 46)], fill=INK)

    # ---------- glowing eyes
    for ex in (67, 83):
        d.rectangle([ex, 48, ex + 10, 58], fill=INK)
        d.ellipse([ex + 1, 49, ex + 9, 57], fill=EYE)
        d.ellipse([ex + 3, 51, ex + 6, 54], fill=(255, 250, 220))
        d.point((ex + 8, 55), fill=(196, 130, 34))

    # ---------- nose + mouth
    d.polygon([(78, 52), (82, 52), (83, 66), (77, 66)], fill=MASK_D)
    d.polygon([(80, 58), (84, 62), (80, 64), (76, 62)], fill=(140, 26, 34))
    d.rectangle([68, 68, 92, 73], fill=INK)
    for x in (69, 74, 84, 89):
        d.polygon([(x, 68), (x + 3, 68), (x + 1, 72)], fill=(242, 238, 228))

    # ---------- beard: thin separated strands
    for i, x in enumerate((66, 71, 76, 84, 89, 94)):
        ln = 9 + (i % 3) * 5
        lean = (i - 3) * 2
        d.polygon([(x, 75), (x + 3, 75), (x + 2 + lean, 75 + ln), (x + lean, 75 + ln - 2)],
                  fill=HAIR)
    d.polygon([(61, 76), (65, 76), (60, 92)], fill=HAIR)
    d.polygon([(95, 76), (99, 76), (100, 92)], fill=HAIR)
    # chin / jaw stays visible under the mouth
    d.polygon([(76, 73), (84, 73), (82, 78), (78, 78)], fill=(150, 28, 36))


def rim(img):
    a = img.split()[3]
    alpha = a.load()
    op = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if alpha[x, y] < 40:
                continue
            if x > 0 and alpha[x - 1, y] < 40:
                r, g, b, al = op[x, y]
                op[x, y] = (int(r * .5 + CYAN[0] * .5), int(g * .5 + CYAN[1] * .5), int(b * .5 + CYAN[2] * .5), al)
            elif x < w - 1 and alpha[x + 1, y] < 40:
                r, g, b, al = op[x, y]
                op[x, y] = (int(r * .55 + PINK[0] * .45), int(g * .55 + PINK[1] * .45), int(b * .55 + PINK[2] * .45), al)
    return img


def bloom(img, spots, col, radius=10, amt=0.85):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for (x, y, r) in spots:
        gd.ellipse([x - r, y - r, x + r, y + r], fill=col + (200,))
    g = g.filter(ImageFilter.GaussianBlur(radius))
    g.putalpha(g.split()[3].point(lambda v: int(v * amt)))
    base = Image.new("RGBA", img.size, (0, 0, 0, 0))
    base.alpha_composite(g)
    base.alpha_composite(img)
    return base


def art_layer():
    img = backdrop()
    d = ImageDraw.Draw(img)
    shoulders(img, d)
    head(img, d)
    img = rim(img)
    img = bloom(img, [(72, 53, 5), (88, 53, 5)], EYE, 8, 0.95)
    img = bloom(img, [(80, 50, 22)], MAG, 24, 0.30)
    return img


def band(img, with_text=True):
    d = ImageDraw.Draw(img)
    band_px = int(BAND / G * SIZE)
    y0 = SIZE - band_px

    # solid dark band + neon top rule
    d.rectangle([0, y0, SIZE, SIZE], fill=(8, 7, 12, 255))
    grad = Image.new("RGBA", (SIZE, band_px), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for i in range(band_px // 2):
        a = int(120 * (1 - i / (band_px / 2)) ** 1.4)
        gd.line([(0, i), (SIZE, i)], fill=(6, 5, 10, a))
    img.alpha_composite(grad, (0, y0))

    d.line([(0, y0), (SIZE, y0)], fill=(20, 60, 74, 255), width=2)
    d.line([(SIZE * 0.22, y0), (SIZE * 0.78, y0)], fill=CYAN + (235,), width=4)

    if with_text:
        f_cn = ImageFont.truetype(BRUSH, 190)
        text = "道士零"
        bb = d.textbbox((0, 0), text, font=f_cn)
        tw = bb[2] - bb[0]
        x = (SIZE - tw) / 2 - bb[0]
        y = y0 - 26
        # 1) 背后红光
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd2 = ImageDraw.Draw(glow)
        gd2.text((x, y), text, font=f_cn, fill=(200, 24, 54, 255))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
        # 2) 黑描边 + 白字
        for ox, oy in ((-3,-3),(3,-3),(-3,3),(3,3),(0,4),(0,-4),(4,0),(-4,0)):
            d.text((x + ox, y + oy), text, font=f_cn, fill=(6, 5, 9, 255))
        d.text((x, y), text, font=f_cn, fill=(248, 244, 236))

        f_en = ImageFont.truetype(SANS_B, 40)
        en = "D A O S H I - Z E R O"
        bb2 = d.textbbox((0, 0), en, font=f_en)
        d.text(((SIZE - (bb2[2] - bb2[0])) / 2 - bb2[0], y0 + 196), en,
               font=f_en, fill=(150, 232, 250, 240))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    art = art_layer()
    big = art.resize((SIZE, SIZE), Image.NEAREST)

    icon = band(big.copy(), True)
    icon.save(os.path.join(OUT, "icon_1024.png"))
    band(big.copy(), False).save(os.path.join(OUT, "icon_notext_1024.png"))

    for s in (512, 256, 128):
        icon.resize((s, s), Image.LANCZOS).save(os.path.join(OUT, f"icon_{s}.png"))

    # <=64px：去掉文字条，只留半身像，缩小时才不会糊成一团
    compact = art.crop((18, 2, 142, 126)).resize((SIZE, SIZE), Image.NEAREST)
    for s in (64, 32):
        compact.resize((s, s), Image.LANCZOS).save(os.path.join(OUT, f"icon_{s}.png"))
    compact.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "icon_compact_256.png"))

    icon.resize((256, 256), Image.LANCZOS).save(
        os.path.join(OUT, "favicon.ico"), sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("icons ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()

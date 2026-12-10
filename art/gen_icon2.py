"""App icon v2 — 3/4 portrait, 512px pixel grid, poster-style lighting.

Composition: character turned three-quarters to the viewer's left, near shoulder large,
hat wing trailing right, sword hilt over the far shoulder. Background is a radial
energy burst + bagua ring + embers, lit warm from the lower-left with a cyan rim.
"""
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "art", "out", "icon_v2")
BRUSH = os.path.join(ROOT, "tools", "fonts", "MaShanZheng-Regular.ttf")
SANS = "C:/Windows/Fonts/arialbd.ttf"

G = 512
random.seed(23)

INK = (8, 6, 11)
CYAN = (96, 232, 250)
CYAN_D = (30, 120, 150)
PINK = (255, 70, 140)
MAG = (150, 36, 128)
GOLD = (246, 198, 104)
GOLD_D = (150, 100, 40)
GOLD_L = (255, 232, 170)
ROBE = (240, 234, 222)
ROBE_M = (196, 188, 176)
ROBE_D = (138, 130, 120)
ROBE_S = (86, 80, 74)
RED = (186, 32, 46)
RED_D = (108, 14, 24)
RED_L = (232, 90, 96)
MASK = (172, 38, 44)
MASK_L = (216, 78, 68)
MASK_D = (104, 14, 24)
SKIN = (232, 176, 144)
SKIN_D = (176, 118, 92)
SKIN_L = (250, 210, 178)
HAIR = (14, 10, 17)
HAIR_L = (44, 36, 52)


def grad(img, pts, c0, c1, angle=90, steps=None):
    """Fill a polygon with a hard-stepped linear gradient (pixel-art friendly)."""
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    w, h = img.size
    gradim = Image.new("RGB", img.size)
    gd = ImageDraw.Draw(gradim)
    n = steps or 14
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        col = tuple(int(c0[k] + (c1[k] - c0[k]) * (t0 + t1) / 2) for k in range(3))
        if angle == 90:
            gd.rectangle([0, h * t0, w, h * t1], fill=col)
        else:
            gd.rectangle([w * t0, 0, w * t1, h], fill=col)
    img.paste(gradim, (0, 0), mask)


def soft(img, pts, col, blur=18, alpha=200):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).polygon(pts, fill=col + (alpha,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


# ---------------------------------------------------------------- backdrop
def backdrop():
    img = Image.new("RGBA", (G, G), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    for y in range(G):
        t = (y / G) ** 0.9
        d.line([(0, y), (G, y)], fill=(int(8 + 26 * t), int(6 + 12 * t), int(14 + 34 * t), 255))

    # radial burst behind the head
    burst = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    bd = ImageDraw.Draw(burst)
    cx, cy = 250, 190
    for r in range(300, 0, -6):
        a = int(6 + 34 * (1 - r / 300))
        bd.ellipse([cx - r, cy - r * .92, cx + r, cy + r * .92],
                   fill=(int(150 + 60 * (r / 300)), int(40 + 40 * (r / 300)), int(90 + 20 * (r / 300)), a))
    img.alpha_composite(burst.filter(ImageFilter.GaussianBlur(26)))

    # bagua ring, tilted
    ring = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    for k in range(720):
        ang = k * math.pi / 360
        x = 256 + math.cos(ang) * 210
        y = 250 + math.sin(ang) * 210 * 0.34
        rd.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(70, 210, 230, 70))
    img.alpha_composite(ring.filter(ImageFilter.GaussianBlur(2)))

    # embers
    for _ in range(140):
        x, y = random.randint(0, G), random.randint(90, G)
        r = random.choice([1, 1, 2])
        a = random.randint(30, 110)
        col = random.choice([(255, 180, 90), (255, 110, 70), (120, 230, 250)])
        d.ellipse([x, y, x + r, y + r], fill=col + (a,))
    return img


# ---------------------------------------------------------------- body
def far_shoulder(img):
    pts = [(300, 330), (470, 300), (512, 512), (330, 512)]
    grad(img, pts, (52, 48, 58), (26, 22, 30), 90)
    # rim
    ImageDraw.Draw(img).line([(300, 330), (470, 300)], fill=CYAN_D + (200,), width=3)


def near_shoulder(img):
    pts = [(20, 512), (70, 380), (250, 322), (330, 360), (360, 512)]
    grad(img, pts, (250, 244, 232), (168, 160, 150), 90, 18)
    d = ImageDraw.Draw(img)
    # fold shadows
    for (x0, y0, x1, y1) in ((96, 400, 120, 512), (150, 372, 186, 512), (232, 350, 268, 512)):
        d.line([(x0, y0), (x1, y1)], fill=ROBE_M + (255,), width=3)
    # neon seam along the shoulder
    d.line([(70, 380), (250, 322)], fill=CYAN + (230,), width=3)
    soft(img, [(70, 380), (250, 322), (256, 330), (76, 390)], CYAN, 10, 90)


# ---------------------------------------------------------------- head
def hat(img):
    d = ImageDraw.Draw(img)
    # crown, seen at an angle
    crown = [(196, 132), (214, 96), (286, 86), (330, 104), (336, 138), (300, 150), (206, 150)]
    grad(img, crown, (58, 50, 70), (26, 22, 34), 90, 10)
    d.polygon(crown, outline=None)
    d.line([(214, 96), (286, 86), (330, 104)], fill=(96, 86, 116, 255), width=3)
    # red band
    band = [(200, 140), (334, 130), (338, 146), (204, 156)]
    grad(img, band, RED, RED_D, 90, 6)
    # brim sweeping right
    brim = [(186, 152), (348, 140), (392, 158), (200, 168)]
    grad(img, brim, (40, 34, 48), (18, 15, 24), 90, 6)
    # trailing wing to the right
    wing = [(340, 128), (438, 116), (444, 134), (346, 146)]
    grad(img, wing, (34, 28, 42), (20, 17, 26), 90, 4)
    d.line([(438, 116), (444, 134)], fill=(70, 60, 88, 255), width=2)
    d.ellipse([436, 112, 442, 118], fill=GOLD + (255,))


def mask(img):
    d = ImageDraw.Draw(img)
    # silhouette of the mask: 3/4, nose to the left
    face = [(206, 168), (240, 150), (300, 152), (330, 176), (336, 232), (326, 276),
            (300, 306), (262, 316), (228, 304), (206, 276), (196, 232)]
    grad(img, face, MASK_L, MASK_D, 0, 12)

    # carve: forehead plane (lighter), cheek plane (darker), jaw
    soft(img, [(206, 168), (262, 158), (268, 214), (206, 232)], (240, 140, 120), 8, 90)
    soft(img, [(300, 176), (336, 232), (326, 276), (286, 250)], (90, 10, 20), 8, 120)
    soft(img, [(228, 270), (300, 268), (296, 306), (240, 300)], (110, 16, 26), 6, 120)

    # brow ridge
    brow = [(200, 196), (250, 182), (300, 186), (298, 200), (250, 196), (202, 210)]
    grad(img, brow, (150, 26, 36), (108, 14, 24), 90, 5)

    # near eye (large, gold, glowing)
    d.polygon([(208, 206), (250, 198), (252, 232), (210, 238)], fill=(12, 8, 14))
    d.ellipse([216, 206, 248, 232], fill=(255, 208, 96))
    d.ellipse([222, 209, 242, 228], fill=(255, 246, 208))
    d.ellipse([228, 212, 236, 222], fill=(255, 255, 240))
    d.ellipse([232, 214, 240, 224], fill=(150, 90, 20))
    # far eye (narrower, foreshortened)
    d.polygon([(272, 202), (298, 200), (300, 226), (274, 228)], fill=(12, 8, 14))
    d.ellipse([276, 206, 296, 224], fill=(240, 186, 80))
    d.ellipse([280, 209, 292, 221], fill=(255, 240, 190))

    # nose (profile edge)
    d.polygon([(196, 226), (216, 232), (214, 262), (198, 258)], fill=(198, 60, 52))
    d.polygon([(198, 236), (208, 240), (206, 252), (198, 250)], fill=(158, 34, 40))

    # mouth + fangs
    mouth = [(214, 268), (300, 262), (298, 282), (216, 288)]
    grad(img, mouth, (18, 12, 18), (40, 20, 26), 90, 4)
    for (x, w) in ((222, 8), (240, 9), (262, 9), (282, 8)):
        d.polygon([(x, 268), (x + w, 267), (x + w // 2, 280)], fill=(246, 242, 232))

    # gold talisman plate on the forehead
    d.polygon([(232, 168), (272, 162), (274, 186), (234, 192)], fill=GOLD_D + (255,))
    d.polygon([(235, 171), (269, 166), (270, 183), (236, 188)], fill=GOLD + (255,))
    d.line([(244, 172), (244, 184)], fill=(40, 26, 12, 255), width=2)
    d.line([(252, 171), (252, 183)], fill=(40, 26, 12, 255), width=2)

    # engraved cheek marks
    for i in range(3):
        d.arc([214 + i * 10, 240 + i * 4, 250 + i * 10, 262 + i * 4], 200, 340,
              fill=(120, 20, 30, 255), width=2)


def horns(img):
    d = ImageDraw.Draw(img)
    # near horn (left), large
    d.polygon([(206, 160), (176, 96), (214, 132)], fill=(120, 22, 30))
    d.polygon([(206, 158), (182, 104), (208, 134)], fill=(168, 46, 48))
    d.point((180, 100), fill=(210, 120, 110))
    # far horn (right), smaller
    d.polygon([(314, 158), (352, 108), (330, 152)], fill=(96, 16, 24))
    d.polygon([(314, 156), (346, 114), (326, 150)], fill=(140, 34, 40))


def beard(img):
    d = ImageDraw.Draw(img)
    strands = [(224, 300), (238, 306), (252, 310), (268, 308), (282, 302), (294, 294)]
    for i, (x, y) in enumerate(strands):
        ln = 60 + (i % 3) * 26
        sway = (i - 2) * 10
        pts = [(x, y), (x + 16, y - 2),
               (x + 12 + sway, y + ln * .6), (x + 6 + sway, y + ln),
               (x - 2 + sway // 2, y + ln * .55)]
        grad(img, pts, (26, 20, 28), (10, 8, 13), 90, 6)
    # sideburns
    d.polygon([(204, 250), (216, 252), (208, 306), (196, 292)], fill=HAIR)
    d.polygon([(316, 240), (330, 244), (334, 296), (322, 288)], fill=HAIR)


def sword(img):
    """Hilt over the far shoulder — a diagonal accent."""
    d = ImageDraw.Draw(img)
    d.line([(392, 470), (470, 300)], fill=(60, 44, 34, 255), width=14)
    d.line([(392, 470), (470, 300)], fill=(96, 70, 52, 255), width=8)
    d.line([(470, 300), (492, 250)], fill=(140, 160, 190, 255), width=8)
    d.line([(470, 300), (492, 250)], fill=(226, 240, 255, 255), width=3)
    d.ellipse([452, 282, 492, 318], fill=GOLD_D + (255,))
    d.ellipse([458, 288, 486, 312], fill=GOLD + (255,))
    d.ellipse([464, 294, 478, 306], fill=(60, 20, 40, 255))


# ---------------------------------------------------------------- assemble
def art():
    img = backdrop()
    far_shoulder(img)
    sword(img)
    near_shoulder(img)
    hat(img)
    mask(img)
    horns(img)
    beard(img)

    # rim lights
    rim = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.line([(196, 232), (206, 168), (240, 150)], fill=CYAN + (120,), width=3)
    rd.line([(330, 176), (336, 232), (326, 276), (300, 306)], fill=PINK + (110,), width=3)
    img.alpha_composite(rim.filter(ImageFilter.GaussianBlur(2)))

    # glow from the eyes
    gl = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.ellipse([206, 196, 262, 246], fill=(255, 210, 110, 150))
    gd.ellipse([266, 198, 306, 236], fill=(255, 200, 100, 120))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(22)))

    # vignette
    vig = Image.new("RGBA", (G, G), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for i in range(150):
        a = int(120 * (1 - i / 150) ** 1.6)
        vd.rectangle([i, i, G - i, G - i], outline=(0, 0, 0, a), width=1)
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(6)))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    a = art()
    a.resize((1024, 1024), Image.NEAREST).save(os.path.join(OUT, "portrait_1024.png"))
    a.save(os.path.join(OUT, "portrait_512.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()

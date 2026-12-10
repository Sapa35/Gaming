"""Bake the 退散 talisman into a PNG using a real brush font (MaShanZheng, OFL)."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "tools", "fonts", "MaShanZheng-Regular.ttf")
OUT = os.path.join(ROOT, "game", "assets", "talisman.png")

S = 2                      # supersample
W, H = 44 * S, 66 * S      # final world size 44x66 -> enemy is ~22x54
random.seed(7)


def glyph(ch, size):
    f = ImageFont.truetype(FONT, size)
    box = f.getbbox(ch)
    im = Image.new("RGBA", (box[2] - box[0] + 8, box[3] - box[1] + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((4 - box[0], 4 - box[1]), ch, font=f, fill=(150, 20, 34, 255))
    return im


def main():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # ---- rough, hand-drawn border (hollow interior)
    def jit(a):
        return math.sin(a * 1.7) * 1.6 * S
    pts = []
    for x in range(int(4 * S), int(W - 4 * S), 4):
        pts.append((x, 4 * S + jit(x)))
    for y in range(int(4 * S), int(H - 4 * S), 4):
        pts.append((W - 4 * S + jit(y), y))
    for x in range(int(W - 4 * S), int(4 * S), -4):
        pts.append((x, H - 4 * S + jit(x)))
    for y in range(int(H - 4 * S), int(4 * S), -4):
        pts.append((4 * S + jit(y), y))
    d.line(pts + [pts[0]], fill=(150, 26, 40, 255), width=max(2, S), joint="curve")

    # ---- brush characters, each with its own tilt
    g1 = glyph("退", int(30 * S)).rotate(-9, expand=True, resample=Image.BICUBIC)
    g2 = glyph("散", int(32 * S)).rotate(-4, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(g1, (int(6 * S), int(4 * S)))
    img.alpha_composite(g2, (int(5 * S), int(30 * S)))

    # ---- one long sweeping stroke, tapering (three segments)
    for (x0, y0, x1, y1, w) in ((6, 8, 34, 18, 3.0), (30, 17, 8, 44, 2.2), (10, 42, 38, 62, 1.5)):
        n = 24
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            ww = w * (1 - t0) + 0.6
            d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
                    (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)],
                   fill=(140, 22, 36, 210), width=max(1, int(ww * S)))

    # ---- ink splatter
    for _ in range(26):
        x, y = random.uniform(2, W - 2), random.uniform(2, H - 2)
        r = random.uniform(0.6, 1.8) * S
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=(130, 18, 30, random.randint(70, 190)))

    # ---- slight ink bleed so edges are not vector-sharp
    blur = img.filter(ImageFilter.GaussianBlur(0.6))
    img = Image.alpha_composite(blur, img)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)

    # preview on a dark plate, upscaled
    prev = Image.new("RGB", (W * 3, H * 3), (20, 17, 26))
    prev.paste(img.convert("RGB").resize((W * 3, H * 3), Image.LANCZOS), (0, 0))
    prev.save(os.path.join(ROOT, "art", "out", "talisman_preview.png"))
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()

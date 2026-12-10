"""Generate iPhone PWA assets (icons + startup images) for Taoist Zero.

Input : pwa/icon-source.png   (square, >=1024px)
Output: pwa/icons/*, pwa/splash/apple-splash-*.png, pwa/manifest.webmanifest

Mirrors the monster-world PWA layout so deployment stays one pattern:
  icons/apple-touch-icon.png  180x180        (iOS home screen)
  icons/icon-192.png / icon-512.png          (manifest any)
  icons/icon-maskable-512.png                (manifest maskable)
  icons/favicon-64.png
  splash/apple-splash-<W>-<H>.png            (22 iPhone sizes, portrait+landscape)
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PWA = os.path.join(ROOT, "pwa")
SRC = os.path.join(PWA, "icon-source.png")

BG = (7, 5, 12)
TITLE = "赛博道士 · 清场"
SUB = "TAOIST ZERO"
DIM = (138, 127, 160)
GOLD = (255, 226, 178)

SPLASH_SIZES = [
    # (w, h) portrait, then landscape — same set as monster-world
    (1320, 2868), (1290, 2796), (1284, 2778), (1260, 2736), (1206, 2622),
    (1242, 2688), (1179, 2556), (1170, 2532), (1125, 2436), (828, 1792), (750, 1334),
    (2868, 1320), (2796, 1290), (2778, 1284), (2736, 1260), (2622, 1206),
    (2688, 1242), (2556, 1179), (2532, 1170), (2436, 1125), (1792, 828), (1334, 750),
]


def load_font(px, bold=False):
    for path, idx in ((r"C:\Windows\Fonts\msyh.ttc", 0), (r"C:\Windows\Fonts\simhei.ttf", 0)):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, px, index=idx)
            except OSError:
                continue
    return ImageFont.load_default()


def rounded(img, radius_ratio=0.225):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle((0, 0, w - 1, h - 1), int(min(w, h) * radius_ratio), fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(img.convert("RGBA"), (0, 0), mask)
    return out


def gen_icons(src):
    icons = os.path.join(PWA, "icons")
    os.makedirs(icons, exist_ok=True)

    # home screen icon + manifest icons: full bleed, iOS applies its own mask
    for name, size in (("apple-touch-icon.png", 180), ("icon-192.png", 192),
                       ("icon-512.png", 512), ("favicon-64.png", 64)):
        src.resize((size, size), Image.LANCZOS).save(os.path.join(icons, name))

    # maskable: content inside central safe zone (~80%), background sampled from edges
    small = src.resize((64, 64), Image.LANCZOS).convert("RGB")
    px = list(small.getdata())
    edge = [p for i, p in enumerate(px) if i // 64 in (0, 63) or i % 64 in (0, 63)]
    bg = tuple(sum(c) // len(edge) for c in zip(*edge))
    bg = tuple(int(c * 0.35) for c in bg)  # darken a bit
    canvas = Image.new("RGB", (512, 512), bg)
    inner = src.resize((410, 410), Image.LANCZOS)  # 80% of 512
    canvas.paste(inner, ((512 - 410) // 2, (512 - 410) // 2))
    canvas.save(os.path.join(icons, "icon-maskable-512.png"))
    print("icons ok", sorted(os.listdir(icons)))


def gen_splash(src):
    splash = os.path.join(PWA, "splash")
    os.makedirs(splash, exist_ok=True)
    for w, h in SPLASH_SIZES:
        m = min(w, h)
        img = Image.new("RGB", (w, h), BG)
        # faint red glow behind the icon
        glow = Image.new("RGB", (w, h), BG)
        gd = ImageDraw.Draw(glow)
        icon_px = int(m * 0.16)
        cy = int(h * 0.44)
        gr = int(icon_px * 1.35)
        gd.ellipse((w // 2 - gr, cy - gr, w // 2 + gr, cy + gr),
                   fill=(120, 22, 34))
        glow = glow.filter(ImageFilter.GaussianBlur(int(icon_px * 0.55)))
        img.paste(glow, (0, 0), glow.point(lambda v: 255).convert("L").point(lambda v: 90))

        icon = rounded(src.resize((icon_px, icon_px), Image.LANCZOS))
        img.paste(icon, (w // 2 - icon_px // 2, cy - icon_px // 2), icon)

        d = ImageDraw.Draw(img)
        tf = load_font(int(m * 0.042))
        sf = load_font(int(m * 0.020))
        title_y = cy + icon_px // 2 + int(m * 0.045)
        d.text((w // 2, title_y), TITLE, font=tf, fill=GOLD, anchor="ma")
        d.text((w // 2, title_y + int(m * 0.062)), SUB, font=sf, fill=DIM, anchor="ma")
        img.save(os.path.join(splash, f"apple-splash-{w}-{h}.png"))
    print("splash ok", len(SPLASH_SIZES), "images")


MANIFEST = """{
  "id": "./",
  "name": "赛博道士 · 清场",
  "short_name": "赛博道士",
  "description": "赛博道士题材像素横版动作游戏：一击必杀，弹反、时停、二段跳",
  "lang": "zh-CN",
  "start_url": "./",
  "scope": "./",
  "display": "standalone",
  "orientation": "landscape",
  "background_color": "#07050c",
  "theme_color": "#07050c",
  "icons": [
    { "src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png" },
    { "src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png" },
    { "src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
"""


def main():
    src = Image.open(SRC).convert("RGB")
    if src.size[0] != src.size[1]:
        s = min(src.size)
        src = src.crop(((src.size[0] - s) // 2, (src.size[1] - s) // 2,
                        (src.size[0] + s) // 2, (src.size[1] + s) // 2))
    gen_icons(src)
    gen_splash(src)
    with open(os.path.join(PWA, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        f.write(MANIFEST)
    print("manifest ok")


if __name__ == "__main__":
    main()

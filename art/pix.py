"""Minimal pixel-art drawing toolkit (Pillow + numpy).

Design rules followed here:
- everything is drawn on the integer pixel grid at 1x (no AA, no resampling)
- silhouette first, then 1px dark outline, then rim light, then optional neon halo
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- palette
PAL = {
    "ink":     (7, 5, 12),
    "d1":      (16, 12, 26),
    "d2":      (26, 20, 42),
    "suit":    (34, 27, 54),
    "suit_l":  (52, 43, 80),
    "b1":      (58, 50, 96),
    "b2":      (86, 74, 132),
    "cyan":    (56, 214, 232),
    "cyan_l":  (150, 246, 255),
    "cyan_d":  (26, 120, 150),
    "pink":    (255, 46, 136),
    "pink_l":  (255, 140, 196),
    "pink_d":  (168, 20, 92),
    "purple":  (150, 80, 230),
    "red":     (214, 24, 48),
    "red_d":   (118, 10, 28),
    "skin":    (226, 170, 136),
    "skin_d":  (176, 120, 92),
    "skin_l":  (248, 206, 174),
    "white":   (240, 236, 228),
    "grey":    (128, 126, 146),
    "grey_d":  (74, 70, 92),
    "gold":    (255, 178, 84),
    "green":   (110, 230, 170),
    "steel":   (186, 198, 220),
    "steel_l": (238, 246, 255),
    "wood":    (96, 62, 42),
}


def rgba(c, a=255):
    """PAL name or 3-tuple -> 4-tuple."""
    if isinstance(c, str):
        c = PAL[c]
    if len(c) == 4:
        return c
    return (c[0], c[1], c[2], a)


def new(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def D(img):
    return ImageDraw.Draw(img)


# ---------------------------------------------------------------- primitives
def px(img, x, y, c):
    if 0 <= x < img.width and 0 <= y < img.height:
        img.putpixel((int(x), int(y)), rgba(c))


def rect(img, x0, y0, x1, y1, c):
    D(img).rectangle([x0, y0, x1, y1], fill=rgba(c))


def poly(img, pts, c):
    D(img).polygon(pts, fill=rgba(c))


def disc(img, cx, cy, r, c):
    D(img).ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgba(c))


def line(img, p0, p1, c, w=1):
    """Pixel line, thickness w in px (centred)."""
    x0, y0 = p0
    x1, y1 = p1
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    half = (w - 1) / 2.0
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        if half == 0:
            px(img, round(x), round(y), c)
        else:
            rect(img, round(x - half), round(y - half),
                 round(x + half), round(y + half), c)


def limb(img, pts, r0, r1, c):
    """Tapered capsule through a polyline -> reads as an arm/leg."""
    n_seg = len(pts) - 1
    for s in range(n_seg):
        (x0, y0), (x1, y1) = pts[s], pts[s + 1]
        t0, t1 = s / n_seg, (s + 1) / n_seg
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            r = r0 + (r1 - r0) * (t0 + (t1 - t0) * t)
            disc(img, x, y, r, c)


# ---------------------------------------------------------------- masks / fx
def _mask(img):
    return np.array(img.split()[3]) > 0


def _dilate(mask, r):
    if r <= 0:
        return mask
    m = np.pad(mask, r)
    h, w = mask.shape
    out = np.zeros((h, w), dtype=bool)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= m[dy:dy + h, dx:dx + w]
    return out


def add_outline(img, c="ink", r=1):
    """1px hard outline hugging the silhouette (classic pixel-art read)."""
    mask = _mask(img)
    edge = _dilate(mask, r) & ~mask
    arr = np.array(img)
    arr[edge] = rgba(c)
    return Image.fromarray(arr)


def add_rim(img, c, side="left", amt=0.55):
    """Edge highlight on one side: sells the neon backlight."""
    mask = _mask(img)
    shifted = np.zeros_like(mask)
    if side == "left":
        shifted[:, 1:] = mask[:, :-1]
    elif side == "right":
        shifted[:, :-1] = mask[:, 1:]
    elif side == "top":
        shifted[1:, :] = mask[:-1, :]
    edge = mask & ~shifted
    arr = np.array(img).astype(np.int16)
    col = np.array(rgba(c)[:3], dtype=np.int16)
    arr[edge, :3] = (arr[edge, :3] * (1 - amt) + col * amt).astype(np.int16)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def halo(img, c, radius=5, amt=0.5):
    """Soft neon glow behind the sprite."""
    a = img.split()[3].filter(ImageFilter.GaussianBlur(radius))
    glow = Image.new("RGBA", img.size, rgba(c)[:3] + (0,))
    glow.putalpha(a.point(lambda v: int(v * amt)))
    base = Image.new("RGBA", img.size)
    base.alpha_composite(glow)
    base.alpha_composite(img)
    return base


def scale_nn(img, f):
    return img.resize((img.width * f, img.height * f), Image.NEAREST)


def checker(w, h, s=8, a=(26, 24, 34), b=(34, 32, 44)):
    img = Image.new("RGBA", (w, h), a + (255,))
    d = ImageDraw.Draw(img)
    for y in range(0, h, s):
        for x in range(0, w, s):
            if ((x // s) + (y // s)) % 2:
                d.rectangle([x, y, x + s - 1, y + s - 1], fill=b + (255,))
    return img

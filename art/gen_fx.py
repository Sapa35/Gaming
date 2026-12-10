"""Slash VFX: 128x128 additive-friendly sprites, pivot at centre.

Layer order on purpose: dissipated streaks -> crescent band -> hot core ->
talisman shards -> sparks -> bloom. The band carries the colour gradient, the
core carries the read at 1x.
"""
import math
import os

from PIL import ImageFilter

from pix import disc, line, new, px, rect, scale_nn

S = 128
C = 64
CX, CY = 54, 68          # arc origin, roughly the character's hand

WHITE = (255, 255, 255)
HOT = (196, 248, 255)
CYAN = (72, 220, 240)
PINK = (255, 64, 150)
MAGENTA = (206, 40, 170)
GOLD = (255, 200, 110)


def _mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def band_color(k):
    """k = |distance from centre line| / half-thickness, 0..1 -> yellow/orange/red"""
    if k < 0.16:
        return (255, 255, 246)
    if k < 0.38:
        return _mix((255, 246, 190), (255, 214, 84), (k - 0.16) / 0.22)
    if k < 0.66:
        return _mix((255, 214, 84), (255, 140, 40), (k - 0.38) / 0.28)
    return _mix((255, 140, 40), (232, 52, 40), (k - 0.66) / 0.34)


def crescent(img, a0, a1, r, tmax, alpha=255, trail=0):
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        ang = math.radians(a0 + (a1 - a0) * t)
        th = tmax * (math.sin(math.pi * t) ** 0.55)
        if th < 0.5:
            continue
        ca, sa = math.cos(ang), math.sin(ang)
        for rr in range(-int(th), int(th) + 1):
            k = abs(rr) / th
            if k > 1:
                continue
            col = band_color(k)
            a = alpha * (1.0 - 0.55 * k ** 2) * (0.35 + 0.65 * math.sin(math.pi * t))
            px(img, CX + ca * (r + rr), CY + sa * (r + rr), col + (int(a),))
    # trailing afterimages
    for j in range(trail):
        off = 5 + j * 5
        b = 1 - j / max(1, trail)
        for i in range(0, steps + 1, 3):
            t = i / steps
            ang = math.radians(a0 - off + (a1 - a0) * t * 0.4)
            th2 = tmax * 0.5 * b * (math.sin(math.pi * t) ** 0.6)
            ca, sa = math.cos(ang), math.sin(ang)
            for rr in range(-int(th2), int(th2) + 1):
                px(img, CX + ca * (r + rr), CY + sa * (r + rr),
                   _mix(CYAN, MAGENTA, 0.6) + (int(60 * b),))


def talisman_shard(img, x, y, ang, col=(236, 228, 206)):
    """A charm caught in the swing, tumbling."""
    ca, sa = math.cos(ang), math.sin(ang)
    w, h = 3, 5
    for dy in range(-h, h + 1):
        for dx in range(-w, w + 1):
            if abs(dx) == w and abs(dy) == h:
                continue
            rx = dx * ca - dy * sa
            ry = dx * sa + dy * ca
            px(img, x + rx, y + ry, col + (235,))
    px(img, x, y, (214, 30, 52, 255))


def sparks(img, a0, a1, r, n=26, seed=3):
    for i in range(n):
        t = (i * 0.6180339887 + seed * 0.1) % 1.0
        ang = math.radians(a0 + (a1 - a0) * t)
        rad = r + (i % 5 - 2) * 3 + (7 if i % 3 else -6)
        x = CX + math.cos(ang) * rad
        y = CY + math.sin(ang) * rad
        col = _mix(HOT, PINK, (i % 4) / 3)
        px(img, x, y, col + (200,))
        if i % 3 == 0:
            px(img, x + 1, y + 1, col + (110,))


def bloom(img, radius=4, amt=0.9):
    glow = img.filter(ImageFilter.GaussianBlur(radius))
    glow.putalpha(glow.split()[3].point(lambda v: int(v * amt)))
    out = new(S, S)
    out.alpha_composite(glow)
    out.alpha_composite(img)
    return out


def f0():
    """Start of the swing: thin, fast, already hot."""
    img = new(S, S)
    crescent(img, -95, -30, 34, 2.0, alpha=210)
    line(img, (CX - 1, CY), (CX + 34, CY - 12), WHITE + (120,), 2)
    sparks(img, -95, -30, 34, 10, 1)
    return bloom(img, 3, 0.8)


def f1():
    """Full arc: the money frame."""
    img = new(S, S)
    crescent(img, -112, 26, 40, 12.0, alpha=255, trail=2)
    # white-hot spine along the arc
    for i in range(120):
        t = i / 119
        ang = math.radians(-112 + (26 + 112) * t)
        rr = 40 + 12.0 * (math.sin(math.pi * t) ** 0.55)
        px(img, CX + math.cos(ang) * rr, CY + math.sin(ang) * rr,
           (255, 255, 255, int(235 * (0.3 + 0.7 * math.sin(math.pi * t)))))
    crescent(img, -108, 22, 52, 3.0, alpha=120)
    # hot leading edge
    for i in range(40):
        t = i / 39
        ang = math.radians(18 - t * 10)
        r = 38 + 6 + t * 6
        px(img, CX + math.cos(ang) * r, CY + math.sin(ang) * r, WHITE + (220 - int(t * 120),))
    # taiji ring flash
    for i in range(360):
        ang = math.radians(-112 + i * (138 / 360))
        px(img, CX + math.cos(ang) * 26, CY + math.sin(ang) * 26, GOLD + (90,))
        px(img, CX + math.cos(ang) * 27, CY + math.sin(ang) * 27, GOLD + (45,))
    # talisman shards riding the arc
    for i, t in enumerate((0.34, 0.62, 0.82)):
        ang = math.radians(-100 + 118 * t)
        rr = 38 + 8
        talisman_shard(img, CX + math.cos(ang) * rr, CY + math.sin(ang) * rr,
                       ang + 0.6, (240, 232, 208))
    sparks(img, -100, 18, 38, 30, 2)
    return bloom(img, 5, 1.0)


def f2():
    """Follow-through: arc has moved on, embers remain."""
    img = new(S, S)
    crescent(img, -40, 60, 44, 3.0, alpha=120, trail=0)
    sparks(img, -40, 60, 44, 18, 4)
    for i in range(14):
        ang = math.radians(-30 + i * 6)
        px(img, CX + math.cos(ang) * (50 + i % 3 * 2),
           CY + math.sin(ang) * (50 + i % 3 * 2), _mix(HOT, PINK, i / 13) + (90,))
    return bloom(img, 6, 0.7)


FRAMES = [("fx_slash_00", f0), ("fx_slash_01", f1), ("fx_slash_02", f2)]


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    made = []
    for name, fn in FRAMES:
        img = fn()
        img.save(os.path.join(outdir, name + ".png"))
        made.append((name, img))
    return made


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    made = build(os.path.join(here, "out", "fx"))
    strip = new(S * 3 * 3, S * 3)
    for i, (_, im) in enumerate(made):
        strip.alpha_composite(scale_nn(im, 3), (i * S * 3, 0))
    strip.save(os.path.join(here, "out", "fx_preview.png"))
    print("ok", len(made))

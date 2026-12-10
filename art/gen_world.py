"""Cyber-Taoist shrine street - 640x360 pixel-art level slice.

Layer order (back to front):
    sky (gradient + moon + cloud haze)
    -> far skyline (cold, hazed, blurred)
    -> apartment block (brick, balconies, AC, pipes, fire escape)
    -> overhead cables + talismans
    -> shrine gate + interior + side hall   <- focal point
    -> wet street (stones, asphalt, gutter, puddles)
    -> light spill (pools, cones, vertical reflections)
    -> characters
    -> rain + splashes + mist
    -> out-of-focus foreground frame
    -> bloom / grade / vignette

Everything is drawn at 1x on the integer grid; large structures sit on a
16px grid (ground line y=300, gate columns x=360/540, roof x=344..588).
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageFilter

from pix import disc, line, new, poly, px, scale_nn
from pix import rect as _rect

W, H = 640, 360
GROUND = 300


def rect(img, x0, y0, x1, y1, c):
    """Order-safe rect: reversed coordinates are normalised instead of crashing."""
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    _rect(img, x0, y0, x1, y1, c)

# ---------------------------------------------------------------- palette
INK = (8, 6, 14)
CYAN = (64, 222, 238)
CYAN_L = (170, 246, 255)
CYAN_D = (24, 104, 128)
MAG = (255, 70, 119)
MAG_L = (255, 158, 196)
MAG_D = (122, 18, 60)
GOLD = (230, 180, 92)
GOLD_L = (255, 230, 168)
GOLD_D = (132, 94, 42)
WARM = (255, 174, 116)
WARM_L = (255, 226, 176)
WARM_D = (166, 88, 54)
RED = (150, 34, 42)
RED_L = (198, 66, 62)
RED_D = (86, 18, 28)
PAPER = (228, 218, 190)
STEEL = (108, 118, 140)
STEEL_D = (46, 50, 66)
SKY_TOP = (7, 6, 20)
SKY_MID = (25, 14, 46)
SKY_HOR = (92, 42, 72)
FOG = (86, 62, 106)


# ---------------------------------------------------------------- helpers
def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def sh(c, f):
    return (max(0, min(255, int(c[0] * f))),
            max(0, min(255, int(c[1] * f))),
            max(0, min(255, int(c[2] * f))))


def jitter(c, rng, amt=6):
    return tuple(max(0, min(255, int(v + rng.uniform(-amt, amt)))) for v in c[:3])


def vgrad(img, x0, y0, x1, y1, c0, c1, gamma=1.0):
    n = max(1, y1 - y0)
    for y in range(int(y0), int(y1) + 1):
        t = ((y - y0) / n) ** gamma
        rect(img, x0, y, x1, y, mix(c0, c1, t))


def grain(img, box_, amt, seed):
    x0, y0, x1, y1 = box_
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    a = np.array(img)
    sub = a[y0:y1, x0:x1, :3].astype(np.int16)
    n = np.random.default_rng(int(seed) * 7919 + x0 * 31 + y0 * 17 + x1 * 3).integers(
        -amt, amt + 1, (y1 - y0, x1 - x0, 1))
    a[y0:y1, x0:x1, :3] = np.clip(sub + n, 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(a))


def lowfreq(img, box_, scale, amt, seed):
    """Blotchy brightness variation so large surfaces are never flat."""
    x0, y0, x1, y1 = box_
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    sw, shh = max(2, (x1 - x0) // scale + 2), max(2, (y1 - y0) // scale + 2)
    lo = np.random.default_rng(int(seed) * 104729 + x1).random((shh, sw)).astype(np.float32)
    up = np.array(Image.fromarray((lo * 255).astype(np.uint8)).resize(
        (x1 - x0, y1 - y0), Image.BICUBIC)).astype(np.float32) / 255.0
    up = (up - 0.5) * 2.0 * amt
    a = np.array(img)
    sub = a[y0:y1, x0:x1, :3].astype(np.float32)
    a[y0:y1, x0:x1, :3] = np.clip(sub + up[..., None], 0, 255).astype(np.uint8)
    img.paste(Image.fromarray(a))


def bricks(img, box_, bw, bh, base, mortar, seed, vary=0.10):
    x0, y0, x1, y1 = [int(v) for v in box_]
    r = random.Random(seed)
    rect(img, x0, y0, x1, y1, mortar)
    row = 0
    for by in range(y0, y1 + 1, bh):
        off = (row % 2) * (bw // 2)
        row += 1
        for bx in range(x0 - off, x1 + 1, bw):
            c = sh(base, 1.0 + r.uniform(-vary, vary))
            ax0, ay0 = max(x0, bx + 1), by + 1
            ax1, ay1 = min(x1, bx + bw - 1), min(y1, by + bh - 1)
            if ax1 < ax0 or ay1 < ay0:
                continue
            rect(img, ax0, ay0, ax1, ay1, c)
            rect(img, ax0, ay0, ax1, ay0, sh(c, 1.16))
            if r.random() < 0.12:
                rect(img, ax0, ay0, ax0 + r.randint(1, 2), ay1, sh(c, 0.82))


def stain(img, x, y0, y1, col, seed, wob=2):
    """Vertical water stain, alpha-faded towards the bottom."""
    r = random.Random(seed)
    w = r.randint(2, 7)
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0))
        a = int(52 * (1 - t) ** 1.3)
        if a <= 1:
            break
        ox = int(math.sin(y * 0.35 + seed) * wob)
        rect(img, x + ox, y, x + ox + w, y, col + (a,))


def wires_x(img, x0, y0, x1, y1, sag, col):
    n = max(2, int(max(abs(x1 - x0), abs(y1 - y0))))
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + sag * math.sin(math.pi * t)
        px(img, int(x), int(y), col)


# ----------------------------------------------------------- pseudo glyphs
G = [
    ["..#..", ".#.#.", "#####", "..#..", "#####", "..#..", "..#.."],
    ["#####", "..#..", ".###.", "..#..", "..#..", "..#..", "#####"],
    [".###.", "#...#", "#####", "#...#", "#####", "#...#", ".###."],
    ["#.#.#", "#.#.#", "#####", "..#..", "..#..", "#...#", ".###."],
    ["#####", "#...#", "#####", "#...#", "#####", "..#..", "..#.."],
    ["#...#", "#...#", ".###.", "..#..", ".###.", "#...#", "#...#"],
    ["#.#.#", "#####", "..#..", ".###.", "..#..", "#####", "..#.."],
    ["#####", "#...#", "#...#", "#####", "#...#", "#...#", "#####"],
    ["..#..", "..#..", "#####", "..#..", "..#..", "#...#", ".###."],
    ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#####"],
]


def glyph(img, x, y, idx, col, s=1):
    pat = G[idx % len(G)]
    for gy, row in enumerate(pat):
        for gx, ch in enumerate(row):
            if ch == "#":
                rect(img, x + gx * s, y + gy * s, x + gx * s + s - 1, y + gy * s + s - 1, col)


def glass_text(img, x, y, idxs, col, s=1, gap=2):
    for i, gi in enumerate(idxs):
        glyph(img, x, y + i * (7 * s + gap), gi, col, s)


# ---------------------------------------------------------------- sky
def sky(moon=True):
    img = new(W, H)
    for y in range(H):
        t = y / (H - 1)
        if t < 0.52:
            c = mix(SKY_TOP, SKY_MID, (t / 0.52) ** 0.85)
        else:
            c = mix(SKY_MID, SKY_HOR, ((t - 0.52) / 0.48) ** 1.7)
        rect(img, 0, y, W - 1, y, c)
    grain(img, (0, 0, W, 210), 2, 3)

    # city glow sitting on the horizon
    gl = new(W, H)
    for rr in range(240, 4, -6):
        a = int(16 * (1 - rr / 240) ** 2.2)
        disc(gl, 430, 314, rr, (255, 118, 78, a))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(26)))

    # moon: low, just left of the gate roof
    if not moon:
        return img
    mx, my, mr = 292, 76, 11
    halo = new(W, H)
    for rr in range(42, 6, -2):
        a = int(8 * (1 - rr / 42) ** 2)
        disc(halo, mx, my, rr, (196, 186, 236, a))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(7)))
    disc(img, mx, my, mr, (206, 202, 226))
    disc(img, mx - 1, my - 2, mr - 2, (222, 218, 238))
    for (cx, cy, cr) in ((-3, -1, 2), (2, 3, 3), (4, -4, 2), (-2, 4, 1)):
        disc(img, mx + cx, my + cy, cr, (190, 184, 214))
    disc(img, mx + mr - 1, my + 3, 2, (184, 178, 208))
    # thin cloud passing the moon
    mcl = new(W, H)
    for i in range(9):
        a = 46 - i * 3
        rect(mcl, mx - 26 + i, my + 6 - i // 3, mx + 18 - i, my + 7 - i // 3,
             (44, 28, 62, max(4, a)))
    img.alpha_composite(mcl.filter(ImageFilter.GaussianBlur(2)))

    # stars
    r = random.Random(4)
    for _ in range(120):
        x, y = r.randint(0, W - 1), r.randint(0, 180)
        a = r.randint(30, 120)
        px(img, x, y, (170, 176, 226, a))
    for _ in range(12):
        x, y = r.randint(4, W - 5), r.randint(2, 120)
        px(img, x, y, (226, 228, 255, 190))
        px(img, x - 1, y, (170, 172, 220, 90))
        px(img, x + 1, y, (170, 172, 220, 90))
        px(img, x, y - 1, (200, 202, 240, 90))
        px(img, x, y + 1, (200, 202, 240, 90))

    # cloud banks
    for (y0, y1, a, col, seed) in ((-6, 64, 120, (18, 12, 34), 11),
                                   (34, 96, 46, (46, 28, 66), 12),
                                   (86, 148, 40, (62, 36, 78), 13),
                                   (146, 196, 34, (84, 48, 88), 14)):
        cloud_band(img, y0, y1, a, col, seed)

    # distant traffic: a hover car with a light trail, plus a far one
    hover(img, 132, 52, 1.0)
    hover(img, 398, 34, 0.55)
    return img


def hover(img, x, y, sc=1.0):
    """Small sky traffic silhouette; keeps the empty sky from reading dead."""
    ln = int(20 * sc)
    for i in range(ln):
        a = int(44 * (1 - i / ln) * sc)
        px(img, x - i, y + (i // 4), (120, 124, 186, max(2, a)))
    w = max(6, int(20 * sc))
    h = max(3, int(5 * sc))
    rect(img, x - w // 2, y - h, x + w // 2, y, (18, 17, 28))
    rect(img, x - w // 2, y - h, x + w // 2, y - h, (44, 44, 64))
    rect(img, x - w // 2 + 2, y - h, x + w // 2 - 4, y - h - 1, (30, 30, 46))
    px(img, x + w // 2 - 1, y - h // 2, (255, 110, 110))
    px(img, x - w // 2, y - h // 2, (130, 240, 250))
    gl = new(W, H)
    disc(gl, x + w // 2 - 1, y - h // 2, 3, (255, 80, 90, 90))
    disc(gl, x - w // 2, y - h // 2, 2, (110, 236, 250, 80))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(1.5)))


def cloud_band(img, y0, y1, alpha, col, seed):
    r = np.random.default_rng(seed)
    xs = np.arange(W, dtype=np.float32)
    prof = np.zeros(W, dtype=np.float32)
    for amp, freq in ((1.0, 0.011), (0.55, 0.027), (0.3, 0.061), (0.16, 0.131)):
        prof += amp * np.sin(xs * freq + r.random() * 6.283)
    prof = (prof - prof.min()) / (prof.max() - prof.min() + 1e-6)
    prof = prof ** 1.6
    h = y1 - y0
    yy = np.arange(h, dtype=np.float32)
    vprof = np.exp(-((yy - h / 2) / (h * 0.42)) ** 2)
    a = (prof[None, :] * vprof[:, None] * alpha).astype(np.uint8)
    layer = np.zeros((h, W, 4), dtype=np.uint8)
    layer[..., 0], layer[..., 1], layer[..., 2] = col
    layer[..., 3] = a
    img.alpha_composite(Image.fromarray(layer).filter(ImageFilter.GaussianBlur(1.6)), (0, int(y0)))


# ---------------------------------------------------------------- far city
def far_city():
    img = new(W, H)
    r = random.Random(21)
    x = -12
    base = mix((30, 26, 54), FOG, 0.50)
    while x < W + 12:
        w = r.randint(20, 54)
        h = r.randint(96, 240)
        top = 306 - h
        if 190 < x < 330:                 # keep the moon clear
            top = max(top, 104)
        body = mix(base, (16, 14, 30), r.uniform(0.0, 0.42))
        rect(img, x, top, x + w, 306, body)
        rect(img, x, top, x + w, top, mix(body, (150, 130, 172), 0.32))
        rect(img, x + w, top, x + w, 306, sh(body, 0.72))
        # dim windows
        for wy in range(top + 5, 300, 6):
            for wx in range(x + 3, x + w - 2, 5):
                v = r.random()
                if v < 0.11:
                    rect(img, wx, wy, wx + 1, wy + 1, mix((150, 130, 168), body, 0.42))
                elif v < 0.17:
                    rect(img, wx, wy, wx + 1, wy + 1, mix((110, 150, 180), body, 0.34))
        # vertical neon strip on a few towers
        if r.random() < 0.28:
            nx = x + r.randint(2, max(3, w - 4))
            rect(img, nx, top + 6, nx, top + r.randint(40, 120),
                 mix(MAG, body, 0.55))
            px(img, nx, top + 5, mix(MAG_L, body, 0.5))
        # roof clutter / antennae
        if r.random() < 0.55:
            cx = x + r.randint(2, max(3, w - 10))
            rect(img, cx, top - 5, cx + r.randint(4, 9), top - 1, sh(body, 0.78))
        if r.random() < 0.5:
            ax = x + r.randint(2, max(3, w - 4))
            ah = r.randint(8, 26)
            rect(img, ax, top - ah, ax, top - 1, sh(body, 0.7))
            px(img, ax, top - ah - 1, (255, 84, 96, 170))
            rect(img, ax - 3, top - ah + 3, ax + 3, top - ah + 3, sh(body, 0.7))
        x += w + r.randint(-2, 5)
    # one lone tower with a lit crown
    rect(img, 550, 110, 574, 306, mix(base, (16, 14, 30), 0.24))
    rect(img, 553, 106, 571, 111, (38, 44, 54))
    rect(img, 554, 107, 570, 108, CYAN_D)
    rect(img, 562, 86, 564, 106, sh(base, 0.68))
    px(img, 563, 84, (140, 240, 250))
    img = img.filter(ImageFilter.GaussianBlur(0.7))

    # haze that separates far city from apartment block
    hz = new(W, H)
    for y in range(120, 306):
        a = int(40 * ((y - 120) / 186) ** 1.3)
        rect(hz, 0, y, W - 1, y, FOG + (a,))
    img.alpha_composite(hz.filter(ImageFilter.GaussianBlur(7)))
    return img


# ---------------------------------------------------------------- props
def ac_unit(img, x, y, seed):
    r = random.Random(seed)
    c = (74, 78, 92)
    rect(img, x - 1, y - 1, x + 9, y + 6, (18, 16, 26))
    rect(img, x, y, x + 8, y + 5, c)
    rect(img, x, y, x + 8, y, sh(c, 1.28))
    rect(img, x, y + 5, x + 8, y + 5, sh(c, 0.6))
    for i in range(3):
        rect(img, x + 1, y + 2 + i, x + 7, y + 2 + i, sh(c, 0.72))
    px(img, x + 8, y + 1, (168, 172, 186))
    # bracket + drip stain
    rect(img, x + 1, y + 6, x + 1, y + 7, (40, 38, 52))
    rect(img, x + 7, y + 6, x + 7, y + 7, (40, 38, 52))
    if r.random() < 0.8:
        st = new(W, H)
        for i in range(r.randint(4, 14)):
            px(st, x + 2 + r.randint(0, 1), y + 7 + i, (40, 38, 60, 60))
        img.alpha_composite(st)


def pot_plant(img, x, y, seed):
    r = random.Random(seed)
    rect(img, x, y, x + 3, y + 3, (96, 62, 54))
    rect(img, x, y, x + 3, y, (128, 84, 68))
    for i in range(3):
        px(img, x + r.randint(0, 3), y - 1 - i, (58, 84, 62))
        px(img, x + r.randint(0, 1) + 1, y - 2 - i, (74, 104, 74))


def lantern(img, lit, cx, cy, w=11, h=14, tone=0):
    """Paper chochin: dark silhouette, vermilion ribbed body, hot inner glow."""
    hw = max(2, w // 2)
    hh = max(3, h // 2)

    def width_at(t, pad=0):
        return int((hw + pad) * math.sqrt(max(0.03, 1 - t * t)))

    # silhouette (1px dark outline all round)
    for dy in range(-hh - 1, hh + 2):
        t = dy / (hh + 1.0)
        ww = max(1, width_at(t, 1))
        rect(img, cx - ww, cy + dy, cx + ww, cy + dy, (14, 10, 14))
    # body
    for dy in range(-hh, hh + 1):
        t = dy / (hh + 0.001)
        ww = max(1, width_at(t))
        f = (1 - abs(t)) ** 1.25
        c = mix((158, 44, 36), (250, 146, 88), f)
        if tone:
            c = mix(c, (255, 196, 150), 0.18)
        rect(img, cx - ww, cy + dy, cx + ww, cy + dy, c)
        if ww >= 2:
            px(img, cx - ww, cy + dy, sh(c, 0.72))
            px(img, cx + ww, cy + dy, sh(c, 0.66))
        if dy % 3 == 2 and ww >= 2:
            rect(img, cx - ww + 1, cy + dy, cx + ww - 1, cy + dy,
                 mix(c, (108, 24, 24), 0.42))
    # hot crescent on the upper left
    for dy in range(-hh // 2 - 1, hh // 3):
        t = dy / (hh + 0.001)
        ww = max(1, width_at(t))
        px(img, cx - ww // 2, cy + dy, (255, 226, 168))
        px(img, cx - ww // 2 + 1, cy + dy, (255, 250, 224))
        if ww > 3:
            px(img, cx - ww // 2 + 2, cy + dy, (255, 206, 142))
    # caps + hanger
    rect(img, cx - hw + 1, cy - hh - 1, cx + hw - 1, cy - hh, (44, 32, 24))
    rect(img, cx - hw + 1, cy - hh - 1, cx + hw - 1, cy - hh - 1, (92, 70, 44))
    rect(img, cx - hw + 1, cy + hh, cx + hw - 1, cy + hh, (44, 32, 24))
    px(img, cx, cy + hh + 1, (196, 156, 96))
    # glow
    gll = new(W, H)
    rad = max(18, w + 10)
    for rr in range(rad, 2, -2):
        a = int(18 * (1 - rr / rad) ** 1.8)
        disc(gll, cx, cy, rr, (255, 158, 94, a))
    lit.alpha_composite(gll.filter(ImageFilter.GaussianBlur(5)))


def talisman(img, x, y, seed, w=5, h=8, col=(212, 190, 126)):
    r = random.Random(seed)
    rect(img, x, y, x + w - 1, y + h - 1, (40, 30, 20))
    rect(img, x + 1, y + 1, x + w - 2, y + h - 2, col)
    rect(img, x + 1, y + 1, x + w - 2, y + 1, mix(col, (255, 255, 255), 0.3))
    for i in range(h - 4):
        if r.random() < 0.55:
            px(img, x + 1 + (i % 2), y + 2 + i, (168, 40, 36))
            px(img, x + 2 + (i % 2), y + 2 + i, (150, 32, 32))


def sign_vertical(img, lit, x, y0, y1, col, glyphs, seed, w=18):
    r = random.Random(seed)
    board = (16, 14, 24)
    rect(img, x - 1, y0 - 1, x + w, y1 + 1, (6, 5, 10))
    rect(img, x, y0, x + w - 1, y1, board)
    rect(img, x, y0, x + w - 1, y0, (46, 40, 60))
    # dirty patches
    for _ in range(5):
        rect(img, x + r.randint(1, w - 4), r.randint(y0 + 2, y1 - 3),
             x + r.randint(2, w - 2), r.randint(y0 + 3, y1 - 2), (22, 19, 30))
    n = (y1 - y0 - 6) // 9
    for i in range(min(n, len(glyphs))):
        gy = y0 + 4 + i * 9
        glyph(img, x + (w - 5) // 2, gy, glyphs[i], sh(col, 0.5))
        glyph(img, x + (w - 5) // 2, gy - 1, glyphs[i], col)
    # neon tube frame + bloom
    rect(lit, x, y0, x, y1, col + (150,))
    rect(lit, x + w - 1, y0, x + w - 1, y1, col + (150,))
    rect(lit, x, y0, x + w - 1, y0, col + (120,))
    gl = new(W, H)
    rect(gl, x - 2, y0 - 2, x + w + 1, y1 + 2, col + (70,))
    lit.alpha_composite(gl.filter(ImageFilter.GaussianBlur(7)))


# ---------------------------------------------------------------- apartments
def apartments():
    img = new(W, H)
    neon = new(W, H)
    soft = new(W, H)          # translucent overlays (stains, glow spill)
    block_a(img, neon, soft)
    block_b(img, neon, soft)
    block_c(img, neon, soft)
    alley(img, neon, soft)
    img.alpha_composite(soft)
    img.alpha_composite(neon)
    return img


def cornice(img, x0, x1, y, col):
    """Roofline band: lit drip edge, then a cast shadow on the wall below."""
    rect(img, x0, y - 2, x1, y - 1, col)
    rect(img, x0, y - 3, x1, y - 3, sh(col, 1.14))
    rect(img, x0, y, x1, y + 1, sh(col, 0.58))
    rect(img, x0, y + 2, x1, y + 4, (18, 17, 26))
    rect(img, x0, y + 5, x1, y + 5, (24, 22, 32))


def block_a(img, neon, soft):
    x0, x1, top = -8, 104, 92
    body = (58, 60, 80)
    vgrad(img, x0, top, x1, GROUND, sh(body, 0.88), mix(body, (74, 60, 78), 0.42))
    lowfreq(img, (x0, top, x1, GROUND), 18, 9, 31)
    grain(img, (x0, top, x1, GROUND), 3, 5)
    # floor slabs
    for fy in range(112, GROUND, 22):
        rect(img, x0, fy, x1, fy, (20, 19, 32))
        rect(img, x0, fy - 1, x1, fy - 1, sh(body, 1.22))
        for vx in (22, 58, 94):
            rect(img, vx, fy - 21, vx, fy, (28, 27, 42))
    # roof parapet + clutter
    rect(img, x0, top - 6, x1, top, (30, 30, 44))
    rect(img, x0, top - 6, x1, top - 6, (58, 56, 74))
    cornice(img, x0, x1, top + 6, (72, 70, 92))
    rect(img, 16, top - 24, 44, top - 5, (26, 26, 38))
    rect(img, 16, top - 24, 44, top - 24, (52, 50, 68))
    for i in range(4):
        rect(img, 22 + i * 6, top - 4, 23 + i * 6, top, (20, 20, 32))
    rect(img, 58, top - 34, 59, top, (38, 36, 52))
    rect(img, 54, top - 33, 63, top - 32, (38, 36, 52))
    px(img, 58, top - 35, (240, 80, 90, 190))
    rect(img, 80, top - 20, 81, top, (38, 36, 52))
    rect(img, 76, top - 19, 86, top - 18, (38, 36, 52))

    # balconies: recessed dark + railing + laundry
    for by in (168, 210, 252):
        rect(img, 6, by - 22, 74, by, (21, 20, 32))
        # window behind
        rect(img, 12, by - 19, 32, by - 5, (15, 13, 22))
        rect(img, 13, by - 18, 31, by - 6, (46, 44, 62) if by != 210 else (120, 96, 62))
        if by == 210:
            rect(img, 14, by - 17, 24, by - 7, (150, 122, 78))
            rect(img, 26, by - 17, 30, by - 7, (92, 70, 48))
        rect(img, 34, by - 19, 52, by - 5, (16, 14, 23))
        rect(img, 35, by - 18, 51, by - 6, (40, 54, 66) if by == 252 else (24, 21, 34))
        if by == 252:
            rect(img, 36, by - 17, 50, by - 12, (58, 84, 96))
        # railing
        for bx in range(5, 76, 4):
            rect(img, bx, by - 22, bx, by - 4, (48, 46, 62))
        rect(img, 4, by - 4, 76, by - 3, (86, 82, 102))
        rect(img, 4, by - 3, 76, by - 1, (32, 30, 44))
        rect(img, 4, by, 76, by + 1, (16, 15, 24))
        rect(img, 2, by - 24, 5, by, (54, 52, 70))
        rect(img, 75, by - 24, 78, by, (54, 52, 70))
        # laundry
        for (lx, lw, lc) in ((18, 9, (196, 202, 206)), (38, 11, (170, 72, 104)),
                             (58, 8, (120, 150, 168))):
            ly = by - 21
            rect(img, lx, ly, lx + lw, ly + 10, (18, 16, 26))
            rect(img, lx + 1, ly + 1, lx + lw - 1, ly + 9, lc)
            rect(img, lx + 1, ly + 1, lx + lw - 1, ly + 1, mix(lc, (255, 255, 255), 0.4))
            for k in range(lw):
                if k % 3 == 0:
                    px(img, lx + k, ly + 10, sh(lc, 0.8))
            rect(img, lx, ly - 1, lx + lw, ly - 1, (60, 58, 76))
        ac_unit(img, 60, by - 12, by)
        pot_plant(img, 42, by - 8, by + 1)
    # horizontal noodle-shop sign
    rect(img, 24, 124, 80, 141, (10, 9, 16))
    rect(img, 25, 125, 79, 140, (26, 24, 34))
    for i in range(3):
        glyph(img, 31 + i * 15, 129, (4, 8, 2)[i], CYAN)
        glyph(img, 31 + i * 15, 128, (4, 8, 2)[i], CYAN_L)
    rect(neon, 24, 124, 80, 124, CYAN + (80,))
    rect(neon, 24, 124, 80, 141, CYAN + (26,))
    rect(img, 27, 141, 28, 147, (34, 32, 46))
    rect(img, 76, 141, 77, 147, (34, 32, 46))
    # air-con cluster + wall boxes
    ac_unit(img, 24, 196, 7)
    ac_unit(img, 68, 236, 11)
    rect(img, 12, 244, 22, 258, (58, 56, 72))
    rect(img, 12, 244, 22, 244, (92, 88, 108))
    rect(img, 13, 248, 21, 248, (34, 32, 46))
    rect(img, 13, 253, 21, 253, (34, 32, 46))
    # vertical shop sign on the corner
    sign_vertical(img, neon, 79, 104, 176, MAG, [0, 5, 2], 3, w=16)
    rect(img, 76, 106, 79, 108, (44, 42, 58))
    rect(img, 76, 168, 79, 170, (44, 42, 58))
    # pipes
    rect(img, 96, top, 99, GROUND, (44, 42, 58))
    rect(img, 96, top, 96, GROUND, (70, 66, 86))
    for py in range(top + 8, GROUND, 26):
        rect(img, 94, py, 100, py + 1, (30, 28, 42))
    for ry in (150, 196, 240):
        rect(img, 97, ry, 98, ry + 3, (96, 56, 36))

    # stains
    for (sx, sy0, sy1) in ((30, 112, 160), (48, 154, 200), (86, 176, 236), (8, 206, 246)):
        stain(soft, sx, sy0, sy1, (12, 12, 26), sx * 7 + sy0, 2)
    # graffiti
    graff(neon, 24, 282, 34, MAG_D)


def block_b(img, neon, soft):
    x0, x1, top = 104, 208, 104
    base = (70, 45, 48)
    bricks(img, (x0, top, x1, GROUND), 9, 4, base, (36, 24, 28), 61, 0.10)
    lowfreq(img, (x0, top, x1, GROUND), 14, 8, 62)
    grain(img, (x0, top, x1, GROUND), 3, 63)
    rect(img, x0, top, x1, top, (86, 58, 60))
    cornice(img, x0, x1, top + 4, (92, 64, 62))
    rect(img, x0, top, x0, GROUND, (24, 18, 24))
    rect(img, x1, top, x1, GROUND, (26, 20, 26))

    win = ((112, 118, 1), (132, 118, 0), (152, 118, 2), (172, 118, 0),
           (112, 146, 0), (132, 146, 3), (152, 146, 0), (172, 146, 1),
           (112, 174, 2), (132, 174, 0), (152, 174, 1), (172, 174, 0),
           (112, 202, 0), (132, 202, 1), (152, 202, 3), (172, 202, 0))
    for (wx, wy, kind) in win:
        apartment_window(img, neon, wx, wy, 12, 16, kind)
        if kind == 0 and (wx + wy) % 3 == 0:
            ac_unit(img, wx + 1, wy + 17, wx + wy)
    # fire escape on the right edge
    fire_escape(img, 186, 214, 120, GROUND)
    # shop
    shop(img, neon, soft, 112, 258, 200, 298)
    sign_vertical(img, neon, 88, 236, 300, CYAN, [8, 4], 9, w=13)
    # roofline clutter
    rect(img, 116, top - 12, 140, top, (52, 34, 38))
    for i in range(3):
        rect(img, 120 + i * 6, top - 12, 121 + i * 6, top, (34, 24, 28))
    rect(img, 168, top - 3, 202, top, (72, 48, 50))
    rect(img, 168, top - 3, 202, top - 3, (100, 72, 70))
    # laundry line from roof
    wires_x(img, 106, top - 8, 166, top - 14, 6, (58, 46, 46))
    for i in range(3):
        lx = 118 + i * 16
        rect(img, lx, top - 8, lx + 7, top - 1, (150, 150, 158))
        rect(img, lx, top - 8, lx + 7, top - 8, (196, 196, 200))
        px(img, lx + 3, top, (120, 120, 130))
    for (sx, sy0, sy1) in ((120, 120, 160), (150, 146, 176), (180, 200, 236)):
        stain(soft, sx, sy0, sy1, (14, 10, 18), sx * 3 + sy1, 2)


def block_c(img, neon, soft):
    x0, x1, top = 208, 300, 120
    body = (52, 51, 68)
    vgrad(img, x0, top, x1, GROUND, sh(body, 0.9), mix(body, (56, 50, 62), 0.35))
    lowfreq(img, (x0, top, x1, GROUND), 22, 10, 71)
    grain(img, (x0, top, x1, GROUND), 3, 72)
    rect(img, x0, top, x1, top, (66, 62, 80))
    cornice(img, x0, x1, top + 3, (78, 74, 98))
    rect(img, x0, top, x0, GROUND, (74, 70, 88))
    rect(img, x1, top, x1, GROUND, (24, 22, 34))
    # concrete panels
    for fy in range(140, GROUND, 26):
        rect(img, x0, fy, x1, fy, (28, 27, 40))
        rect(img, x0, fy - 1, x1, fy - 1, (56, 54, 70))
        rect(img, 252, fy - 25, 252, fy, (30, 29, 42))

    # caged windows (防盗窗), rhythm deliberately broken
    wins = [(216, 146, 2, 1), (240, 146, 0, 0), (264, 146, 1, 1), (286, 146, 0, 1),
            (216, 174, 0, 1), (240, 174, 0, 1), (286, 174, 2, 0),
            (216, 202, 1, 0), (240, 202, 0, 1), (264, 202, 0, 1), (286, 202, 0, 0),
            (240, 230, 0, 1), (264, 230, 2, 1)]
    for (wx, wy, kind, cg) in wins:
        apartment_window(img, neon, wx, wy, 13, 17, kind)
        if cg:
            cage(img, wx - 1, wy - 1, 15, 19)
    # ground floor: shuttered unit + stair door
    rect(img, 212, 258, 256, 300, (24, 23, 34))
    for sy in range(260, 298, 3):
        rect(img, 213, sy, 255, sy, (34, 33, 46))
        rect(img, 213, sy + 1, 255, sy + 1, (44, 42, 58))
    rect(img, 212, 256, 256, 259, (52, 50, 66))
    rect(img, 212, 256, 256, 256, (78, 74, 96))
    # stair doorway with a warm bulb
    rect(img, 258, 254, 290, 300, (16, 14, 22))
    rect(img, 260, 258, 288, 298, (10, 9, 16))
    rect(img, 262, 262, 286, 298, (34, 28, 32))
    rect(img, 266, 266, 282, 298, (74, 56, 48))
    rect(img, 270, 272, 280, 298, (112, 82, 60))
    px(img, 274, 264, (250, 216, 150))
    px(img, 273, 263, (255, 230, 170))
    for i in range(3):
        rect(img, 262, 290 + i * 3, 286, 290 + i * 3, (20, 17, 24))
    rect(img, 258, 254, 290, 254, (54, 40, 34))
    # wall vent + posters
    rect(img, 276, 226, 292, 240, (30, 29, 42))
    for vy in range(228, 240, 3):
        rect(img, 277, vy, 291, vy, (18, 17, 28))
    rect(img, 212, 214, 222, 226, (46, 44, 60))
    rect(img, 212, 214, 222, 214, (72, 68, 88))
    for i in range(3):
        rect(img, 213, 217 + i * 3, 221, 218 + i * 3, (28, 26, 38))
    # big talisman pasted on the wall
    talisman(img, 254, 196, 5, 7, 11, (214, 188, 120))
    talisman(img, 222, 262, 6, 6, 9, (206, 180, 116))
    graff(neon, 210, 280, 40, CYAN_D)
    # rooftop: water tank + tiny shrine
    rect(img, 214, top - 34, 246, top - 2, (32, 31, 44))
    rect(img, 214, top - 34, 246, top - 33, (62, 60, 78))
    for i in range(3):
        rect(img, 218 + i * 10, top - 2, 220 + i * 10, top + 2, (26, 25, 36))
    rect(img, 214, top - 40, 216, top - 34, (44, 42, 58))
    rect(img, 244, top - 40, 246, top - 34, (44, 42, 58))
    # mini torii on the roof
    rect(img, 262, top - 18, 264, top, (128, 40, 44))
    rect(img, 276, top - 18, 278, top, (128, 40, 44))
    rect(img, 258, top - 20, 282, top - 17, (150, 48, 50))
    rect(img, 258, top - 20, 282, top - 20, (188, 74, 68))
    rect(img, 260, top - 14, 280, top - 13, (140, 44, 46))
    rect(img, 266, top - 26, 267, top - 20, (60, 40, 40))
    px(img, 266, top - 27, (255, 190, 120, 200))
    # pipes and cables
    rect(img, 296, top, 299, GROUND, (40, 38, 54))
    rect(img, 296, top, 296, GROUND, (66, 62, 82))
    for py in range(top + 12, GROUND, 30):
        rect(img, 294, py, 299, py + 1, (26, 25, 38))
    for (sx, sy0, sy1) in ((232, 124, 168), (286, 210, 260), (210, 170, 214)):
        stain(soft, sx, sy0, sy1, (12, 12, 24), sx + sy0, 3)


def apartment_window(img, neon, x, y, w, h, kind):
    rect(img, x - 1, y - 1, x + w, y + h, (16, 14, 22))
    rect(img, x, y, x + w - 1, y + h - 1, (12, 11, 18))
    if kind == 1:      # warm lit
        rect(img, x + 1, y + 1, x + w - 2, y + h - 2, (128, 100, 60))
        rect(img, x + 2, y + 2, x + w - 3, y + h - 3, (176, 138, 78))
        rect(img, x + 2, y + 2, x + w - 3, y + h - 4, (206, 168, 100))
        rect(img, x + w - 6, y + 2, x + w - 5, y + h - 3, (150, 116, 68))
        px(img, x + 4, y + 5, (250, 224, 160))
    elif kind == 2:    # cyan TV
        rect(img, x + 1, y + 1, x + w - 2, y + h - 2, (18, 40, 48))
        rect(img, x + 2, y + 3, x + w - 3, y + h - 4, (38, 92, 104))
        rect(img, x + 3, y + 4, x + 6, y + h - 5, (66, 150, 164))
        rect(img, x + 7, y + 2, x + 8, y + h - 3, (30, 74, 86))
    elif kind == 3:    # dim curtained
        rect(img, x + 1, y + 1, x + w - 2, y + h - 2, (34, 26, 38))
        rect(img, x + 2, y + 2, x + 4, y + h - 3, (48, 36, 50))
        rect(img, x + w - 5, y + 2, x + w - 3, y + h - 3, (44, 33, 46))
    else:              # dark, faint sky reflection
        rect(img, x + 1, y + 1, x + w - 2, y + h - 2, (19, 18, 28))
        for i in range(3):
            px(img, x + 2 + i, y + h - 4 - i, (36, 34, 52))
    # frame + sill
    rect(img, x + w // 2, y, x + w // 2, y + h - 1, (20, 18, 28))
    rect(img, x, y + h // 2, x + w - 1, y + h // 2, (20, 18, 28))
    rect(img, x - 1, y + h - 1, x + w, y + h, (54, 50, 66))
    rect(img, x - 1, y + h, x + w, y + h, (26, 24, 36))
    if kind in (1, 2):
        a = 26 if kind == 1 else 18
        rect(neon, x + 1, y + 1, x + w - 2, y + h - 2,
             ((255, 190, 120) if kind == 1 else (90, 200, 220)) + (a,))


def cage(img, x, y, w, h):
    """Metal security grille over a window."""
    c = (40, 40, 54)
    for gx in range(x, x + w, 3):
        rect(img, gx, y, gx, y + h, c)
    for gy in range(y, y + h, 5):
        rect(img, x, gy, x + w, gy, c)
    rect(img, x, y, x + w, y, (64, 62, 80))
    px(img, x, y + h, (20, 20, 30))


def fire_escape(img, x, x1, y0, y1):
    c = (26, 26, 38)
    hi = (78, 76, 98)
    for ly in range(y0, y1 - 8, 24):
        # shadow of the grating on the wall
        rect(img, x, ly + 2, x1, ly + 5, (20, 14, 20))
        # landing
        rect(img, x, ly, x1, ly + 1, c)
        rect(img, x, ly - 1, x1, ly - 1, hi)
        for bx in range(x, x1, 4):
            rect(img, bx, ly - 10, bx, ly - 1, c)
            px(img, bx, ly - 10, hi)
        rect(img, x, ly - 12, x1, ly - 11, c)
        rect(img, x, ly - 12, x1, ly - 12, (96, 94, 116))
        # diagonal ladder down to the next landing
        if ly + 24 < y1:
            for i in range(24):
                px(img, x + 2 + int(i * 0.58), ly + 1 + i, c)
                px(img, x + 5 + int(i * 0.58), ly + 1 + i, c)
                if i % 3 == 0:
                    px(img, x + 2 + int(i * 0.58), ly + 1 + i, hi)
                if i % 4 == 1:
                    rect(img, x + 2 + int(i * 0.58), ly + 1 + i,
                         x + 5 + int(i * 0.58), ly + 1 + i, c)


def shop(img, neon, soft, x0, y0, x1, y1):
    rect(img, x0 - 3, y0 - 3, x1 + 3, y1 + 2, (10, 9, 16))
    # interior
    rect(img, x0, y0, x1, y1 - 2, (36, 42, 52))
    vgrad(img, x0 + 1, y0 + 1, x1 - 1, y1 - 3, (46, 54, 66), (26, 30, 40))
    grain(img, (x0, y0, x1, y1), 3, 91)
    # ceiling light tube
    rect(img, x0 + 6, y0 + 5, x1 - 6, y0 + 7, (198, 222, 232))
    rect(img, x0 + 6, y0 + 8, x1 - 6, y0 + 8, (120, 180, 194))
    # shelves with goods
    for sy in (y0 + 14, y0 + 21, y0 + 28):
        rect(img, x0 + 3, sy + 4, x1 - 3, sy + 5, (28, 30, 38))
        rect(img, x0 + 3, sy - 1, x1 - 3, sy + 3, (22, 24, 32))
        gx = x0 + 4
        r = random.Random(sy)
        while gx < x1 - 5:
            c = r.choice([(196, 82, 76), (210, 168, 80), (92, 168, 156),
                          (168, 92, 152), (110, 132, 190), (198, 198, 190)])
            w = r.randint(2, 4)
            rect(img, gx, sy, gx + w - 1, sy + 3, c)
            rect(img, gx, sy, gx + w - 1, sy, mix(c, (255, 255, 255), 0.45))
            gx += w + 1
    # counter
    rect(img, x0 + 2, y1 - 12, x1 - 2, y1 - 3, (46, 38, 34))
    rect(img, x0 + 2, y1 - 12, x1 - 2, y1 - 12, (92, 76, 62))
    rect(img, x0 + 4, y1 - 16, x0 + 18, y1 - 12, (30, 28, 34))
    # door frame + glass
    rect(img, x0, y0, x0 + 2, y1, (18, 16, 24))
    rect(img, x1 - 2, y0, x1, y1, (18, 16, 24))
    rect(img, x0 + 1, y0 + 1, x0 + 1, y1, (86, 92, 104))
    rect(img, x0 + 44, y0, x0 + 46, y1, (18, 16, 24))
    # window reflections
    for i in range(4):
        xx = x0 + 8 + i * 22
        for k in range(6):
            px(img, xx + k, y0 + 8 + k, (110, 130, 148))
    # awning
    ay = y0 - 3
    rect(img, x0 - 4, ay - 6, x1 + 4, ay - 1, (26, 18, 22))
    for ax in range(x0 - 4, x1 + 4, 6):
        rect(img, ax, ay - 6, ax + 3, ay - 1, (128, 52, 58))
        rect(img, ax + 3, ay - 6, ax + 5, ay - 1, (168, 158, 140))
    rect(img, x0 - 4, ay - 6, x1 + 4, ay - 6, (186, 176, 158))
    # shop sign
    rect(img, x0 + 6, ay - 18, x1 - 6, ay - 8, (14, 12, 20))
    rect(img, x0 + 7, ay - 17, x1 - 7, ay - 9, (30, 26, 38))
    for i in range(4):
        glyph(img, x0 + 12 + i * 18, ay - 16, (1, 4, 0, 3)[i], CYAN)
        glyph(img, x0 + 12 + i * 18, ay - 17, (1, 4, 0, 3)[i], CYAN_L)
    rect(neon, x0 + 6, ay - 18, x1 - 6, ay - 18, CYAN + (120,))
    # light spilling out of the door
    sp = new(W, H)
    poly(sp, [(x0 + 4, y0 + 4), (x1 - 4, y0 + 4), (x1 + 12, GROUND + 6),
              (x0 - 12, GROUND + 6)], (150, 220, 226, 20))
    soft.alpha_composite(sp.filter(ImageFilter.GaussianBlur(7)))
    g = new(W, H)
    rect(g, x0, y0, x1, y1, (150, 236, 240, 32))
    neon.alpha_composite(g.filter(ImageFilter.GaussianBlur(9)))


def graff(layer, x, y, w, col):
    r = random.Random(x * 13 + y)
    for i in range(0, w, 3):
        yy = y + int(2 * math.sin(i * 0.4))
        px(layer, x + i, yy, col + (120,))
        px(layer, x + i + 1, yy + 1, col + (90,))
        if r.random() < 0.4:
            px(layer, x + i, yy - 3, col + (70,))


def alley(img, neon, soft):
    x0, x1 = 300, 344
    # dark recess
    vgrad(img, x0, 150, x1, GROUND, (16, 13, 22), (10, 9, 16))
    rect(img, x0, 150, x1, 154, (30, 26, 38))
    grain(img, (x0, 150, x1, GROUND), 3, 77)
    # stairs going up into the dark
    for i in range(5):
        sy = GROUND - 4 - i * 5
        rect(img, x0 + 6 + i, sy, x1 - 4, sy + 1, (34, 30, 40))
        rect(img, x0 + 6 + i, sy, x1 - 4, sy, (50, 45, 58))
    # doorway with warm light at the top
    rect(img, x1 - 18, 226, x1 - 4, 272, (28, 22, 24))
    rect(img, x1 - 16, 230, x1 - 6, 272, (150, 96, 60))
    rect(img, x1 - 15, 234, x1 - 7, 272, (198, 140, 84))
    rect(img, x1 - 13, 240, x1 - 9, 272, (246, 194, 128))
    rect(img, x1 - 3, 226, x1 - 1, 272, (16, 12, 16))
    lantern(img, neon, x0 + 14, 214, 9, 12)
    # trash bags / crates at the bottom
    r = random.Random(88)
    for i in range(4):
        bx = x0 + 4 + i * 6
        rect(img, bx, GROUND - 8, bx + 5, GROUND - 1, (18, 17, 24))
        rect(img, bx + 1, GROUND - 9, bx + 4, GROUND - 2, (30, 28, 38))
        px(img, bx + 2, GROUND - 8, (48, 46, 60))
    rect(img, x0 + 3, GROUND - 14, x0 + 15, GROUND - 8, (36, 30, 26))
    rect(img, x0 + 3, GROUND - 14, x0 + 15, GROUND - 14, (58, 48, 40))
    # steam
    st = new(W, H)
    for i in range(26):
        yy = GROUND - 6 - i * 3
        ww = 3 + i // 4
        xx = x1 - 4 + int(3 * math.sin(i * 0.5))
        rect(st, xx - ww, yy, xx + ww, yy + 1, (170, 160, 190, max(2, 22 - i)))
    soft.alpha_composite(st.filter(ImageFilter.GaussianBlur(3)))


# ---------------------------------------------------------------- cables
def cables():
    img = new(W, H)
    r = random.Random(33)
    c = (26, 24, 38)
    wires_x(img, -4, 58, 168, 50, 8, c)
    wires_x(img, -4, 66, 208, 62, 12, c)
    wires_x(img, 104, 52, 300, 66, 14, c)
    wires_x(img, 208, 70, 344, 58, 10, c)
    # sagging line with talismans between the block and the gate
    wires_x(img, 300, 240, 360, 250, 12, (30, 26, 40))
    for i in range(3):
        t = 0.25 + i * 0.25
        xx = int(300 + (360 - 300) * t)
        yy = int(240 + 10 * t + 12 * math.sin(math.pi * t))
        talisman(img, xx - 2, yy, 900 + i, 5, 8)
    # small paper ofuda hanging on the big cables
    for i in range(7):
        xx = r.randint(10, 300)
        yy = 0
        if xx < 168:
            yy = 58 + int(8 * math.sin(math.pi * (xx + 4) / 172))
        elif xx < 300:
            yy = 62 + int(14 * math.sin(math.pi * (xx - 104) / 196))
        talisman(img, xx, yy + 1, i * 3, 4, 6, (198, 184, 152))
    return img


# ---------------------------------------------------------------- shrine
def temple():
    img = new(W, H)
    neon = new(W, H)
    glow = new(W, H)
    soft = new(W, H)

    interior(img, neon, soft, glow)
    side_hall(img, neon, soft)
    gate(img, neon, glow, soft)

    img.alpha_composite(soft)
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(neon)
    return img


def interior(img, neon, soft, glow):
    x0, x1 = 380, 590
    # back wall: warm and lit, so the vermilion frame silhouettes against it
    vgrad(img, x0, 146, x1, GROUND, (76, 50, 44), (40, 28, 26))
    grain(img, (x0, 146, x1, GROUND), 3, 101)
    # soft shadow pooling under the roof
    sh_layer = new(W, H)
    for i in range(34):
        a = int(140 * (1 - i / 34) ** 2)
        rect(sh_layer, x0, 146 + i, x1, 146 + i, (8, 6, 10, max(2, a)))
    soft.alpha_composite(sh_layer.filter(ImageFilter.GaussianBlur(5)))
    # warm ambient bounce filling the hall
    amb = new(W, H)
    rect(amb, x0, 180, x1, GROUND, (255, 150, 96, 26))
    soft.alpha_composite(amb.filter(ImageFilter.GaussianBlur(14)))
    # rafter ceiling receding into the dark
    rect(img, x0, 148, x1, 170, (26, 17, 18))
    for rx in range(x0 + 2, x1, 7):
        rect(img, rx, 148, rx + 2, 170, (38, 25, 24))
        px(img, rx, 148, (62, 42, 38))
    rect(img, x0, 170, x1, 171, (16, 11, 13))
    # neon tube under the rafters: tech grafted onto the shrine
    rect(img, 394, 158, 528, 159, (40, 120, 138))
    rect(img, 394, 158, 528, 158, CYAN)
    rect(neon, 394, 158, 528, 159, CYAN + (110,))
    for bx in range(400, 528, 32):
        rect(img, bx, 154, bx, 158, (30, 24, 28))
    glow.alpha_composite(_blob(460, 159, 40, (64, 220, 238, 22)))
    for px_ in range(x0 + 12, x1, 26):
        rect(img, px_, 171, px_ + 1, GROUND, (44, 29, 28))
        px(img, px_, 171, (64, 42, 36))
    # back-wall plaque with gilt characters (reads above the robot's head)
    rect(img, 468, 166, 530, 200, (16, 10, 11))
    rect(img, 470, 168, 528, 198, (46, 30, 26))
    rect(img, 470, 168, 528, 169, (84, 58, 42))
    for i in range(2):
        glyph(img, 479 + i * 20, 175, (2, 6)[i], (34, 22, 18), 2)
        glyph(img, 479 + i * 20, 174, (2, 6)[i], (198, 154, 86), 2)
    # shoji lattice glowing warm, inside a dark timber frame
    rect(img, 390, 166, 460, 248, (32, 20, 20))
    rect(img, 390, 166, 460, 168, (64, 42, 34))
    rect(img, 390, 166, 392, 248, (64, 42, 34))
    rect(img, 458, 166, 460, 248, (64, 42, 34))
    rect(img, 398, 176, 452, 240, (22, 14, 15))
    rect(img, 400, 178, 450, 238, (128, 88, 52))
    rect(img, 401, 179, 449, 237, (176, 128, 74))
    for gy in range(180, 238, 7):
        rect(img, 401, gy, 449, gy, (52, 34, 28))
    for gx in range(402, 449, 8):
        rect(img, gx, 179, gx, 237, (52, 34, 28))
    rect(img, 403, 181, 447, 187, (216, 168, 104))
    rect(img, 401, 232, 449, 237, (196, 148, 90))
    # far lattice window (cool, dim)
    rect(img, 476, 202, 512, 246, (28, 36, 42))
    rect(img, 478, 204, 510, 244, (44, 60, 66))
    for gy in range(204, 244, 6):
        rect(img, 478, gy, 510, gy, (22, 28, 34))
    for gx in range(478, 510, 6):
        rect(img, gx, 204, gx, 244, (22, 28, 34))
    # stone floor with warm reflected light
    rect(img, x0, 290, x1, GROUND, (58, 46, 44))
    for gy in range(292, GROUND, 4):
        rect(img, x0, gy, x1, gy, (40, 30, 32))
    grain(img, (x0, 290, x1, GROUND), 3, 102)
    rect(img, x0, 288, x1, 289, (24, 17, 20))
    # wainscot + ema plaques
    rect(img, 460, 248, 588, 290, (38, 25, 24))
    rect(img, 460, 248, 588, 249, (68, 44, 36))
    for wy in range(254, 288, 12):
        rect(img, 462, wy, 586, wy, (28, 18, 19))
    for i in range(5):
        ex = 466 + i * 11
        rect(img, ex, 174 + (i % 2) * 6, ex + 6, 182 + (i % 2) * 6, (86, 66, 42))
        rect(img, ex, 174 + (i % 2) * 6, ex + 6, 175 + (i % 2) * 6, (120, 94, 58))
        px(img, ex + 2, 177 + (i % 2) * 6, (150, 40, 34))
    # warm light pooling on the interior floor
    fl = new(W, H)
    for i in range(70):
        a = int(66 * (1 - i / 70) ** 2.0)
        rect(fl, 384, GROUND - i, 540, GROUND - i, (255, 164, 96, max(1, a)))
    soft.alpha_composite(fl.filter(ImageFilter.GaussianBlur(4)))
    # hanging scrolls on the back wall (vertical columns of small writing)
    for (sx, sh_) in ((406, 42), (466, 34)):
        rect(img, sx, 234, sx + 6, 234 + sh_, (26, 20, 18))
        rect(img, sx + 1, 235, sx + 5, 233 + sh_, (142, 130, 104))
        rect(img, sx + 1, 235, sx + 5, 236, (170, 156, 126))
        rect(img, sx + 5, 235, sx + 5, 233 + sh_, (104, 94, 74))
        rect(img, sx + 1, 233 + sh_, sx + 5, 233 + sh_, (98, 86, 68))
        for k in range((sh_ - 8) // 9):
            ty = 240 + k * 9
            rect(img, sx + 2, ty, sx + 4, ty, (66, 50, 38))
            rect(img, sx + 2, ty + 2, sx + 3, ty + 2, (80, 62, 44))
            rect(img, sx + 2, ty + 3, sx + 4, ty + 3, (66, 50, 38))
        rect(img, sx - 1, 232, sx + 7, 234, (42, 30, 24))
        px(img, sx + 3, 232, (120, 92, 56))
    # altar
    rect(img, 392, 276, 452, 296, (38, 26, 25))
    rect(img, 392, 276, 452, 277, (86, 60, 48))
    rect(img, 394, 280, 450, 281, (24, 16, 17))
    for cxx in (400, 420, 440):
        rect(img, cxx, 268, cxx + 1, 276, (186, 172, 146))
        px(img, cxx, 266, (255, 236, 180))
        px(img, cxx, 267, (255, 198, 120))
        glow.alpha_composite(_blob(cxx, 266, 12, (255, 190, 110, 70)))
    glow.alpha_composite(_blob(418, 268, 26, (255, 168, 96, 40)))
    # incense burner
    rect(img, 424, 270, 436, 276, (52, 40, 32))
    rect(img, 424, 270, 436, 270, (90, 70, 52))
    rect(img, 428, 264, 429, 270, (56, 46, 40))
    # sake barrels stacked by the altar
    for (bx, by) in ((462, 276), (462, 288), (476, 284)):
        rect(img, bx, by, bx + 12, by + 11, (104, 96, 78))
        rect(img, bx, by, bx + 12, by, (138, 128, 106))
        rect(img, bx, by + 10, bx + 12, by + 11, (64, 60, 50))
        rect(img, bx, by, bx, by + 11, (128, 118, 98))
        rect(img, bx + 11, by, bx + 11, by + 11, (72, 66, 54))
        rect(img, bx + 3, by + 4, bx + 9, by + 4, (120, 32, 30))
        rect(img, bx + 3, by + 7, bx + 9, by + 7, (120, 32, 30))
        px(img, bx + 2, by + 2, (150, 140, 116))
    # incense smoke
    sm = new(W, H)
    for i in range(22):
        yy = 262 - i * 3
        xx = 430 + int(4 * math.sin(i * 0.45))
        rect(sm, xx - 2 - i // 7, yy, xx + 2, yy + 1, (196, 186, 200, max(2, 20 - i)))
    soft.alpha_composite(sm.filter(ImageFilter.GaussianBlur(3)))
    # stone fox guardian
    fox(img, 452, 256, (52, 48, 60), glow)
    # hanging interior lantern (the brightest thing inside the gate)
    rect(img, 452, 146, 453, 168, (34, 26, 24))
    lantern(img, glow, 452, 181, 18, 24, tone=1)
    soft.alpha_composite(_blob(452, 181, 36, (255, 170, 110, 40)))
    # second lantern on the right, above the robot's head
    rect(img, 510, 176, 511, 192, (30, 22, 22))
    lantern(img, glow, 510, 202, 12, 16, tone=0)
    soft.alpha_composite(_blob(510, 202, 24, (255, 160, 100, 30)))

    # light rays from the shoji
    beam = new(W, H)
    poly(beam, [(402, 240), (450, 240), (470, GROUND), (388, GROUND)],
         (255, 178, 112, 17))
    soft.alpha_composite(beam.filter(ImageFilter.GaussianBlur(8)))


def _blob(cx, cy, r, col):
    l = new(W, H)
    for rr in range(r, 1, -2):
        a = int(col[3] * (1 - rr / r) ** 1.6)
        disc(l, cx, cy, rr, col[:3] + (a,))
    return l.filter(ImageFilter.GaussianBlur(3))


def fox(img, x, y, col, glow):
    """Small stone fox statue (kitsune) with a red bib."""
    rect(img, x - 9, y + 26, x + 10, y + 30, (30, 26, 34))
    rect(img, x - 8, y + 22, x + 9, y + 26, (42, 38, 48))
    rect(img, x - 5, y + 10, x + 6, y + 23, col)
    rect(img, x - 4, y + 10, x + 5, y + 22, sh(col, 1.18))
    rect(img, x - 2, y + 4, x + 3, y + 11, sh(col, 1.2))
    rect(img, x - 3, y + 2, x - 1, y + 6, sh(col, 1.05))
    rect(img, x + 2, y + 2, x + 4, y + 6, sh(col, 1.05))
    rect(img, x - 2, y + 6, x + 2, y + 7, sh(col, 0.6))
    rect(img, x - 6, y + 12, x + 7, y + 15, (128, 34, 36))
    px(img, x - 1, y + 8, (240, 210, 164))
    px(img, x + 2, y + 8, (240, 210, 164))
    rect(img, x + 4, y + 16, x + 10, y + 21, sh(col, 0.9))
    rect(img, x - 9, y + 16, x - 4, y + 21, sh(col, 0.9))
    glow.alpha_composite(_blob(x, y + 8, 16, (255, 150, 90, 20)))


def side_hall(img, neon, soft):
    """Temple hall mass on the right edge, behind the gate."""
    x0 = 588
    body = (54, 30, 30)
    vgrad(img, x0, 150, W, GROUND, sh(body, 1.05), sh(body, 0.72))
    grain(img, (x0, 150, W, GROUND), 3, 111)
    for px_ in range(x0 + 8, W, 22):
        rect(img, px_, 152, px_ + 1, GROUND, (30, 16, 18))
    # lattice doorway with warm light
    rect(img, 596, 196, 632, 292, (22, 14, 16))
    rect(img, 598, 198, 630, 292, (118, 82, 52))
    rect(img, 599, 199, 629, 291, (160, 116, 66))
    for gy in range(202, 290, 8):
        rect(img, 599, gy, 629, gy, (48, 32, 26))
    for gx in range(600, 629, 6):
        rect(img, gx, 199, gx, 291, (48, 32, 26))
    rect(img, 604, 204, 624, 216, (208, 164, 100))
    # roof over the hall
    rect(img, 578, 132, W, 142, (30, 34, 42))
    rect(img, 578, 132, W, 133, (76, 86, 96))
    for tx in range(578, W, 5):
        rect(img, tx, 136, tx + 1, 141, (22, 26, 32))
        px(img, tx + 2, 142, (58, 66, 74))
    rect(img, 578, 128, W, 133, (40, 44, 54))
    rect(img, 578, 126, W, 128, (86, 96, 110))
    poly(img, [(570, 140), (582, 126), (586, 128), (576, 146)], (52, 56, 66))
    # big magenta sign
    sign_vertical(img, neon, 606, 150, 190, MAG, [2, 6], 12, w=16)
    rect(img, 590, 154, 604, 156, (40, 30, 34))
    rect(img, 590, 184, 604, 186, (40, 30, 34))
    # hanging lantern on the wall corner
    rect(img, 584, 150, 585, 168, (30, 22, 22))
    lantern(img, neon, 585, 178, 10, 13)
    # steam / smoke escaping
    st = new(W, H)
    for i in range(24):
        yy = 160 - i * 3
        xx = 592 + int(4 * math.sin(i * 0.4))
        rect(st, xx - 3 - i // 6, yy, xx + 3, yy + 1, (150, 140, 170, max(2, 16 - i)))
    soft.alpha_composite(st.filter(ImageFilter.GaussianBlur(4)))


def gate(img, neon, glow, soft):
    roof_x0, roof_x1 = 344, 588
    cl0, cl1 = 360, 384        # left column
    cr0, cr1 = 540, 564        # right column
    lintel_y0, lintel_y1 = 136, 152
    nuki_y0, nuki_y1 = 182, 194

    # dark wash behind the gate so the frame separates from the interior
    wash = new(W, H)
    rect(wash, 344, 128, 588, 300, (0, 0, 0, 56))
    soft.alpha_composite(wash.filter(ImageFilter.GaussianBlur(9)))

    # ---- roof: tile field, ridge, upturned eaves
    tile_roof(img, roof_x0, roof_x1, 82, 132, (52, 58, 72))

    # ---- columns
    for (cx0, cx1) in ((cl0, cl1), (cr0, cr1)):
        rect(img, cx0 - 3, 128, cx1 + 3, lintel_y1 + 2, (24, 14, 18))
        column(img, cx0, cx1, lintel_y1 - 4, GROUND)
        # bracket set (dougong) under the lintel
        for i in range(3):
            bx = cx0 - 6 + i * 10
            rect(img, bx, 128 + i * 3, bx + 8, 136 + i * 3, (46, 30, 30))
            rect(img, bx, 128 + i * 3, bx + 8, 128 + i * 3, (74, 50, 44))

    # ---- stone plinths under the columns
    for (cx0, cx1) in ((cl0, cl1), (cr0, cr1)):
        rect(img, cx0 - 4, GROUND - 9, cx1 + 4, GROUND, (64, 60, 74))
        rect(img, cx0 - 4, GROUND - 9, cx1 + 4, GROUND - 8, (98, 94, 110))
        rect(img, cx0 - 2, GROUND - 4, cx1 + 2, GROUND, (46, 42, 54))
        rect(img, cx0 - 4, GROUND, cx1 + 4, GROUND, (30, 28, 40))

    # ---- nuki (lower beam)
    rect(img, 348, nuki_y0, 576, nuki_y1, (118, 30, 36))
    rect(img, 348, nuki_y0, 576, nuki_y0 + 1, (172, 58, 56))
    rect(img, 348, nuki_y1 - 1, 576, nuki_y1, (60, 14, 22))
    rect(img, 348, nuki_y0 + 3, 576, nuki_y0 + 4, (86, 22, 30))
    for i in range(348, 576, 12):
        rect(img, i, nuki_y0 + 5, i, nuki_y1 - 2, (96, 24, 30))
    # gold end caps
    rect(img, 344, nuki_y0 - 1, 348, nuki_y1 + 1, GOLD_D)
    rect(img, 576, nuki_y0 - 1, 580, nuki_y1 + 1, GOLD_D)
    px(img, 345, nuki_y0 - 2, GOLD)
    px(img, 578, nuki_y0 - 2, GOLD)

    # ---- lintel (kasagi) with lacquer + gold trim
    rect(img, 338, lintel_y0, 590, lintel_y1, (30, 20, 24))
    rect(img, 338, lintel_y0, 590, lintel_y0 + 2, (64, 42, 40))
    rect(img, 338, lintel_y1 - 2, 590, lintel_y1, (16, 10, 14))
    rect(img, 338, lintel_y0 + 4, 590, lintel_y0 + 5, (92, 62, 44))
    for i in range(344, 588, 8):
        rect(img, i, lintel_y0 + 6, i, lintel_y1 - 3, (22, 15, 18))
    # magenta neon strip under the lintel
    rect(img, 344, lintel_y1 + 1, 584, lintel_y1 + 1, MAG)
    rect(img, 344, lintel_y1 + 2, 584, lintel_y1 + 2, MAG_D)
    rect(neon, 344, lintel_y1 + 1, 584, lintel_y1 + 1, MAG + (190,))
    # small neon tubes on the inner faces of the columns
    for (nx, col) in ((cl1 - 2, CYAN), (cr0 + 2, CYAN)):
        rect(img, nx, lintel_y1 + 6, nx + 1, GROUND - 10, col)
        rect(neon, nx, lintel_y1 + 6, nx + 1, GROUND - 10, col + (170,))

    # ---- plaque
    plaque(img, neon, 424, 150, 78, 30)

    # ---- shimenawa + shide
    shimenawa(img, 384, 540, 210)
    # ---- banners hanging outside the columns
    banner(img, 348, 198, 274, 0)
    banner(img, 565, 198, 274, 1)
    # cavity shadow + warm rim on the inner edges of the columns
    rect(img, 385, 152, 389, GROUND, (26, 10, 14))
    rect(img, 390, 152, 390, GROUND, (196, 118, 76))
    rect(img, 535, 152, 539, GROUND, (26, 10, 14))
    rect(img, 534, 152, 534, GROUND, (196, 118, 76))
    # ---- hanging lanterns
    for (lx, ly, big) in ((400, 212, 11), (524, 212, 11), (462, 202, 8)):
        rect(img, lx, nuki_y1 + 1, lx, ly - 8, (36, 28, 26))
        lantern(img, glow, lx, ly, big, big + 3)
        glow.alpha_composite(_blob(lx, ly + 2, 34, (255, 168, 108, 44)))
    # lantern light under the roof
    under = new(W, H)
    rect(under, 384, 150, 540, 200, (255, 150, 96, 16))
    soft.alpha_composite(under.filter(ImageFilter.GaussianBlur(10)))

    # ---- stone steps + base shadow
    rect(img, 350, GROUND - 8, 574, GROUND - 1, (40, 36, 46))
    rect(img, 350, GROUND - 8, 574, GROUND - 8, (74, 68, 82))
    rect(img, 344, GROUND - 5, 580, GROUND - 1, (30, 28, 38))
    rect(img, 344, GROUND - 5, 580, GROUND - 5, (58, 54, 68))
    for sx in range(346, 580, 22):
        rect(img, sx, GROUND - 8, sx, GROUND, (24, 22, 30))
    # lanterns reflect on the polished stone
    stone = new(W, H)
    for (lx, col) in ((400, WARM), (462, WARM), (524, WARM)):
        for i in range(8):
            a = int(40 * (1 - i / 8))
            rect(stone, lx - 4 - i // 2, GROUND - 7 + i, lx + 4 + i // 2, GROUND - 7 + i,
                 col + (a,))
    soft.alpha_composite(stone.filter(ImageFilter.GaussianBlur(1.4)))


def shade_gradient(img, box_, top_f, bot_f, gamma=1.2):
    """Multiply brightness per row inside a box (keeps existing pixel detail)."""
    x0, y0, x1, y1 = [int(v) for v in box_]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W - 1, x1), min(H - 1, y1)
    if x1 <= x0 or y1 <= y0:
        return
    a = np.array(img).astype(np.float32)
    h = y1 - y0 + 1
    f = np.linspace(top_f, bot_f, h).astype(np.float32)
    a[y0:y1 + 1, x0:x1 + 1, :3] *= f[:, None, None]
    img.paste(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))


def column(img, x0, x1, y0, y1):
    """Vermilion pillar: lit left face, dark right face, gold rings."""
    base = (120, 30, 36)
    rect(img, x0, y0, x1, y1, base)
    rect(img, x0, y0, x0 + 2, y1, (158, 48, 48))
    rect(img, x0 + 2, y0, x0 + 5, y1, (134, 36, 40))
    rect(img, x1 - 5, y0, x1 - 1, y1, (86, 18, 26))
    rect(img, x1, y0, x1, y1, (44, 10, 16))
    # grain / weather
    r = random.Random(x0)
    for i in range(18):
        yy = r.randint(y0, y1)
        rect(img, x0 + r.randint(1, 3), yy, x0 + r.randint(3, 6), yy, (102, 24, 30))
    for yy in range(y0 + 20, y1, 46):
        rect(img, x0, yy, x1, yy + 2, (96, 22, 28))
        rect(img, x0, yy, x1, yy, (152, 44, 46))
    # gold rings at base and top
    rect(img, x0 - 1, y1 - 9, x1 + 1, y1 - 4, GOLD_D)
    rect(img, x0 - 1, y1 - 9, x1 + 1, y1 - 8, GOLD)
    rect(img, x0 - 1, y0 + 2, x1 + 1, y0 + 5, GOLD_D)
    rect(img, x0 - 1, y0 + 2, x1 + 1, y0 + 3, GOLD)
    rect(img, x0 - 2, y1 - 3, x1 + 2, y1, (48, 30, 26))
    # rim light on the left edge (moon) and warm bounce on the right
    rect(img, x0 - 1, y0, x0 - 1, y1, (176, 122, 126))
    rect(img, x1 - 4, y0, x1 - 4, y1, (104, 26, 32))
    shade_gradient(img, (x0, y0, x1, y1), 1.02, 0.78, 1.0)


def tile_roof(img, x0, x1, y_ridge, y_eave, col):
    """Front-facing tiled roof: convex tile ridges, courses, scalloped eave."""
    inset = 22
    # body
    for y in range(y_ridge, y_eave + 1):
        t = (y - y_ridge) / (y_eave - y_ridge)
        lx = int(x0 + inset * (1 - t))
        rx = int(x1 - inset * (1 - t))
        c = mix(sh(col, 1.06), sh(col, 0.70), t)
        rect(img, lx, y, rx, y, c)
    # tile ridges (pitch 5 px: groove + rounded barrel + specular)
    for xx in range(x0 + 2, x1 + 1, 5):
        for y in range(y_ridge, y_eave + 1):
            t = (y - y_ridge) / (y_eave - y_ridge)
            lx = int(x0 + inset * (1 - t))
            rx = int(x1 - inset * (1 - t))
            if xx < lx or xx > rx - 4:
                continue
            base = mix(sh(col, 0.92), sh(col, 0.62), t)
            px(img, xx, y, sh(base, 0.55))              # groove
            rect(img, xx + 1, y, xx + 3, y, base)       # barrel
            px(img, xx + 2, y, sh(base, 1.42))          # specular
    # horizontal courses
    for y in range(y_ridge + 2, y_eave - 1, 5):
        t = (y - y_ridge) / (y_eave - y_ridge)
        lx = int(x0 + inset * (1 - t))
        rx = int(x1 - inset * (1 - t))
        rect(img, lx, y, rx, y, sh(col, 0.46))
        rect(img, lx, y + 1, rx, y + 1, sh(col, 1.30))
    # eave: round tile ends + shadow
    for xx in range(x0 + 1, x1, 5):
        rect(img, xx, y_eave, xx + 3, y_eave + 1, sh(col, 1.45))
        px(img, xx + 1, y_eave + 2, sh(col, 0.95))
        px(img, xx + 2, y_eave + 2, sh(col, 0.55))
        px(img, xx + 3, y_eave + 1, sh(col, 0.42))
        px(img, xx + 1, y_eave - 1, sh(col, 1.9))
    rect(img, x0 + 4, y_eave + 3, x1 - 4, y_eave + 3, (11, 10, 17))
    # rafter tails under the eave
    rect(img, x0 + 6, y_eave + 4, x1 - 6, y_eave + 8, (30, 24, 26))
    for xx in range(x0 + 8, x1 - 6, 8):
        rect(img, xx, y_eave + 4, xx + 2, y_eave + 8, (52, 40, 38))
        px(img, xx, y_eave + 4, (78, 60, 50))
    rect(img, x0 + 6, y_eave + 8, x1 - 6, y_eave + 8, (16, 12, 16))
    # upturned eaves: both tips flare up and out
    for (cx, s) in ((x0 + 6, -1), (x1 - 6, 1)):
        tipx = cx + s * 22
        pts = [(cx, y_eave + 9), (cx + s * 8, y_eave - 2), (tipx, y_eave - 15),
               (tipx - s * 3, y_eave - 8), (cx + s * 10, y_eave + 6)]
        poly(img, pts, sh(col, 0.86))
        # lit upper edge
        for i in range(16):
            t = i / 15
            xx = int(cx + s * 8 + s * 14 * t)
            yy = int(y_eave - 2 - 13 * t)
            px(img, xx, yy, (104, 126, 148))
            px(img, xx, yy + 1, sh(col, 1.5))
            px(img, xx - s, yy + 2, sh(col, 0.9))
        # decorative end cap
        rect(img, tipx - (3 if s > 0 else 0), y_eave - 18,
             tipx + (0 if s > 0 else 3), y_eave - 13, (46, 54, 68))
        px(img, tipx - (2 if s > 0 else 0), y_eave - 19, GOLD)
        px(img, tipx - (2 if s > 0 else 0), y_eave - 12, GOLD_D)
    # ridge cap + gilt ends
    rect(img, x0 + inset - 5, y_ridge - 4, x1 - inset + 5, y_ridge + 1, (24, 27, 36))
    rect(img, x0 + inset - 5, y_ridge - 4, x1 - inset + 5, y_ridge - 3, (86, 96, 112))
    rect(img, x0 + inset - 5, y_ridge + 0, x1 - inset + 5, y_ridge + 1, (12, 12, 20))
    for (ex, s) in ((x0 + inset - 5, -1), (x1 - inset + 5, 1)):
        rect(img, ex, y_ridge - 10, ex + s * 5, y_ridge - 2, (42, 48, 60))
        rect(img, ex, y_ridge - 10, ex + s * 5, y_ridge - 9, (92, 104, 120))
        px(img, ex + s * 2, y_ridge - 11, GOLD_L)
        px(img, ex + s * 4, y_ridge - 7, GOLD)
    # gold drip trim under the ridge
    rect(img, x0 + inset, y_ridge + 2, x1 - inset, y_ridge + 2, GOLD_D)
    # katsuogi: short logs lying across the ridge
    for kx in range(x0 + inset + 26, x1 - inset - 20, 30):
        rect(img, kx, y_ridge - 7, kx + 7, y_ridge - 4, (52, 58, 72))
        rect(img, kx, y_ridge - 7, kx + 7, y_ridge - 7, (96, 108, 126))
        rect(img, kx, y_ridge - 4, kx + 7, y_ridge - 4, (22, 24, 34))
        px(img, kx, y_ridge - 6, GOLD)
        px(img, kx + 7, y_ridge - 6, GOLD)
    # onigawara: raised end tiles capping the ridge
    for (ex, s) in ((x0 + inset + 2, -1), (x1 - inset - 2, 1)):
        rect(img, ex - 3, y_ridge - 9, ex + 3, y_ridge - 1, (44, 50, 64))
        rect(img, ex - 3, y_ridge - 9, ex + 3, y_ridge - 8, (92, 104, 124))
        rect(img, ex - 1, y_ridge - 7, ex + 1, y_ridge - 4, (30, 34, 46))
        px(img, ex, y_ridge - 5, GOLD)
    # moon rim on the upper left slope
    for y in range(y_ridge - 4, y_eave - 8):
        t = (y - y_ridge) / (y_eave - y_ridge)
        lx = int(x0 + inset * (1 - t))
        px(img, lx, y, (118, 142, 162))
        px(img, lx + 1, y, (66, 84, 104))
    # warm bounce from the lanterns on the lower slope
    tmp = new(W, H)
    for y in range(y_ridge + 6, y_eave + 2):
        t = (y - y_ridge) / (y_eave - y_ridge)
        lx = int(x0 + inset * (1 - t))
        rx = int(x1 - inset * (1 - t))
        a = int(58 * max(0.0, t) ** 1.7)
        if a > 1:
            rect(tmp, lx, y, rx, y, (255, 146, 88, a))
    img.alpha_composite(tmp)
    # cool rim spreading down the left slope
    tmp2 = new(W, H)
    for i in range(26):
        a = int(46 * (1 - i / 26) ** 1.6)
        rect(tmp2, x0 + 2 + i, y_ridge - 2, x0 + 3 + i, y_eave + 2, (118, 156, 186, max(0, a)))
    img.alpha_composite(tmp2)


def plaque(img, neon, x0, y0, w, h):
    rect(img, x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2, (12, 9, 14))
    rect(img, x0, y0, x0 + w, y0 + h, (30, 22, 26))
    rect(img, x0 + 2, y0 + 2, x0 + w - 2, y0 + h - 2, (16, 12, 18))
    rect(img, x0 + 2, y0 + 2, x0 + w - 2, y0 + 2, (70, 56, 44))
    # gold border
    rect(img, x0, y0, x0 + w, y0, GOLD_D)
    rect(img, x0, y0 + h, x0 + w, y0 + h, GOLD_D)
    rect(img, x0, y0, x0, y0 + h, GOLD_D)
    rect(img, x0 + w, y0, x0 + w, y0 + h, GOLD_D)
    px(img, x0, y0, GOLD_L)
    px(img, x0 + w, y0, GOLD_L)
    for i in range(3):
        gx = x0 + 9 + i * 21
        glyph(img, gx, y0 + 8, (0, 4, 3)[i], (34, 26, 20), 2)
        glyph(img, gx, y0 + 7, (0, 4, 3)[i], GOLD, 2)
        glyph(img, gx, y0 + 6, (0, 4, 3)[i], GOLD_L, 2)
    # cyan backlight behind the plaque
    neon.alpha_composite(_blob(x0 + w // 2, y0 + h // 2, 46, (64, 220, 238, 26)))


def shimenawa(img, xa, xb, y):
    """Twisted rice-straw rope with zigzag paper shide."""
    for x in range(xa, xb + 1):
        t = (x - xa) / (xb - xa)
        yy = y + int(9 * math.sin(math.pi * t)) - 9
        c = (196, 182, 142) if (x // 2) % 2 else (166, 152, 116)
        rect(img, x, yy - 2, x, yy + 2, c)
        px(img, x, yy - 3, (216, 204, 168))
        px(img, x, yy + 3, (128, 114, 84))
    for i in range(5):
        t = 0.1 + i * 0.2
        x = int(xa + (xb - xa) * t)
        yy = y + int(9 * math.sin(math.pi * t)) - 9
        shide(img, x, yy + 4, i)


def shide(img, x, y, idx):
    c = (236, 230, 214)
    d = (188, 182, 166)
    for i in range(4):
        off = (2 if i % 2 else 0)
        rect(img, x + off, y + i * 4, x + off + 4, y + i * 4 + 3, c)
        rect(img, x + off, y + i * 4 + 3, x + off + 4, y + i * 4 + 3, d)
        px(img, x + off + 4, y + i * 4 + 1, c)


def banner(img, x, y0, y1, phase):
    """Long indigo temple banner with a wavy edge and gilt characters."""
    w = 10
    for y in range(y0, y1):
        off = int(2.8 * math.sin((y - y0) * 0.10 + phase * 2.1))
        xx = x + off
        rect(img, xx - 1, y, xx + w + 1, y, (12, 10, 18))
        rect(img, xx, y, xx + w, y, (40, 36, 66))
        rect(img, xx, y, xx + 1, y, (60, 54, 92))
        rect(img, xx + w - 1, y, xx + w, y, (24, 21, 44))
        if y % 3 == 0:
            rect(img, xx + 2, y, xx + w - 2, y, (34, 30, 58))
    # gilt edge top and bottom
    rect(img, x - 1, y0, x + w + 1, y0 + 1, (150, 116, 58))
    rect(img, x - 1, y1 - 2, x + w + 1, y1 - 1, (150, 116, 58))
    # pointed hem + tassel
    for i in range(5):
        rect(img, x + 2 + i, y1 + i, x + w - 2 - i, y1 + i, (34, 30, 58))
    px(img, x + w // 2, y1 + 6, (176, 138, 74))
    px(img, x + w // 2, y1 + 7, (140, 104, 52))
    # glyphs
    for i in range(4):
        glyph(img, x + 3, y0 + 8 + i * 20, (i * 3 + 2) % 10, (206, 170, 96))
    # wooden rod
    rect(img, x - 2, y0 - 3, x + w + 2, y0, (48, 36, 28))
    rect(img, x - 2, y0 - 3, x + w + 2, y0 - 2, (88, 66, 46))
    rect(img, x + w // 2, y0 - 8, x + w // 2, y0 - 3, (40, 32, 26))


# ---------------------------------------------------------------- street
def street():
    img = new(W, H)
    neon = new(W, H)
    soft = new(W, H)
    r = random.Random(55)

    # road / sidewalk base
    rect(img, 0, GROUND, W - 1, H - 1, (44, 42, 53))
    lowfreq(img, (0, GROUND, W, H), 20, 10, 201)
    grain(img, (0, GROUND, W, H), 4, 202)

    # curb at the standing line
    rect(img, 0, GROUND, W - 1, GROUND, (132, 128, 152))
    rect(img, 0, GROUND + 1, W - 1, GROUND + 2, (58, 54, 70))
    rect(img, 0, GROUND + 3, W - 1, GROUND + 3, (18, 17, 26))

    # sidewalk flagstones 16x7
    for ty in range(GROUND + 4, GROUND + 18, 7):
        for tx in range(-8, W, 16):
            c = (46, 45, 58) if ((tx + ty) // 8) % 7 else (52, 49, 62)
            c = jitter(c, r, 5)
            rect(img, tx, ty, tx + 15, ty + 6, c)
            rect(img, tx, ty, tx + 15, ty, mix(c, (126, 118, 136), 0.30))
            rect(img, tx, ty + 6, tx + 15, ty + 6, (20, 18, 28))
            rect(img, tx + 15, ty, tx + 15, ty + 6, (20, 18, 28))
            if r.random() < 0.18:
                rect(img, tx + r.randint(3, 10), ty + 2, tx + r.randint(5, 12), ty + 3,
                     (32, 30, 42))
    # gutter channel
    rect(img, 0, GROUND + 19, W - 1, GROUND + 21, (24, 22, 32))
    rect(img, 0, GROUND + 18, W - 1, GROUND + 18, (86, 80, 100))
    # asphalt below
    vgrad(img, 0, GROUND + 22, W - 1, H - 1, (36, 34, 44), (26, 25, 34))
    lowfreq(img, (0, GROUND + 22, W, H), 30, 8, 203)
    grain(img, (0, GROUND + 22, W, H), 5, 204)
    # asphalt patches + cracks
    for _ in range(9):
        px0, py0 = r.randint(0, W - 30), r.randint(GROUND + 24, H - 8)
        rect(img, px0, py0, px0 + r.randint(8, 22), py0 + r.randint(2, 4), (30, 28, 38))
    for _ in range(7):
        cx, cy = r.randint(10, W - 10), r.randint(GROUND + 24, H - 6)
        for i in range(r.randint(6, 16)):
            px(img, cx + i, cy + (i % 3) - 1, (22, 21, 30))
    # faded road paint
    for i in range(0, W, 48):
        rect(img, i, GROUND + 31, i + 16, GROUND + 32, (74, 68, 48))
        rect(img, i, GROUND + 31, i + 16, GROUND + 31, (98, 90, 62))
    # perspective seams spreading towards the viewer
    for jx in range(-24, W + 40, 34):
        dx = jx - W // 2
        line(img, (W // 2 + dx, GROUND + 22),
             (W // 2 + int(dx * 1.14), H - 1), (19, 18, 27), 1)
    # a few wet sheen streaks on the stones
    for _ in range(26):
        sx = r.randint(0, W - 12)
        sy = r.randint(GROUND + 4, GROUND + 16)
        rect(img, sx, sy, sx + r.randint(4, 11), sy, (78, 76, 92))

    # drain grate
    rect(img, 296, GROUND + 30, 340, GROUND + 42, (12, 12, 18))
    rect(img, 298, GROUND + 31, 338, GROUND + 41, (8, 8, 12))
    for gx in range(299, 338, 4):
        rect(img, gx, GROUND + 31, gx + 2, GROUND + 41, (30, 30, 40))
        rect(img, gx, GROUND + 31, gx + 1, GROUND + 31, (52, 52, 66))
    rect(img, 296, GROUND + 30, 340, GROUND + 30, (56, 54, 70))

    # puddles
    puddles(img, neon)

    # wet sheen: the sky and neon smeared across the asphalt
    sheen = new(W, H)
    for y in range(GROUND + 20, H):
        t = (y - (GROUND + 20)) / (H - (GROUND + 20))
        a = int(30 * (1 - t) ** 1.1)
        rect(sheen, 0, y, W - 1, y, (74, 84, 122, max(1, a)))
    sheen = sheen.filter(ImageFilter.GaussianBlur(2))
    img.alpha_composite(sheen)
    r = random.Random(57)
    for _ in range(90):
        gx = r.randint(0, W - 8)
        gy = r.randint(GROUND + 22, H - 3)
        rect(img, gx, gy, gx + r.randint(2, 6), gy, (66, 72, 96))

    # manhole cover with steam
    mx, my = 78, 334
    disc(img, mx, my, 10, (26, 25, 36))
    disc(img, mx, my, 9, (54, 52, 68))
    disc(img, mx, my, 8, (40, 39, 52))
    for i in range(-7, 8, 3):
        wy = my + int(i * 0.9)
        if abs(i) < 7:
            rect(img, mx - 7, wy, mx + 7, wy, (30, 29, 42))
    for i in range(-6, 7, 4):
        rect(img, mx + i, my - 6, mx + i, my + 6, (30, 29, 42))
    px(img, mx - 5, my - 5, (92, 90, 110))
    px(img, mx + 6, my - 4, (78, 76, 96))
    st = new(W, H)
    for i in range(30):
        yy = my - 10 - i * 3
        ww = 3 + i // 5
        xx = mx + int(6 * math.sin(i * 0.32))
        rect(st, xx - ww, yy, xx + ww, yy + 1, (176, 166, 196, max(2, 26 - i)))
    soft.alpha_composite(st.filter(ImageFilter.GaussianBlur(4)))

    # objects on the street
    props(img, neon, soft, r)

    img.alpha_composite(soft)
    img.alpha_composite(neon)
    return img


def puddles(img, neon):
    r = random.Random(66)
    spots = [(232, 322, 34, 6, (120, 210, 220)), (300, 344, 62, 9, (255, 168, 110)),
             (430, 330, 54, 8, (255, 168, 110)), (500, 350, 46, 7, (255, 168, 110)),
             (600, 314, 30, 5, (255, 90, 130)), (120, 340, 40, 7, (120, 210, 220)),
             (56, 352, 52, 8, (255, 150, 100)), (168, 330, 30, 5, (150, 226, 236))]
    for (px_, py_, w, h, rc) in spots:
        # dark water body
        for dy in range(-h, h + 1):
            t = dy / (h + 0.001)
            ww = int(w * math.sqrt(max(0.02, 1 - t * t)))
            c = mix((14, 16, 28), (26, 26, 40), abs(t))
            rect(img, px_ - ww, py_ + dy, px_ + ww, py_ + dy, c)
        # 1px sky-lit rim
        for dx in range(-w, w + 1):
            t = dx / (w + 0.001)
            if abs(t) > 0.97:
                continue
            yy = py_ - int(h * math.sqrt(max(0.0, 1 - t * t)))
            if (dx + px_) % 3:
                px(img, px_ + dx, yy, (66, 68, 92))
        # coloured reflection streaks inside the water
        for _ in range(3):
            sx = px_ + r.randint(-w + 5, w - 5)
            sy = py_ + r.randint(-h + 2, h - 2)
            ln = r.randint(2, 5)
            for k in range(ln):
                if sy + k > py_ + h:
                    break
                px(img, sx, sy + k, mix(rc, (14, 16, 28), 0.35))
                if k % 2 == 0:
                    px(img, sx + 1, sy + k, mix(rc, (14, 16, 28), 0.62))
        # ripples
        for i in range(3):
            ry = py_ + r.randint(-h + 2, h - 2)
            rw = r.randint(6, max(7, w - 6))
            rx = px_ + r.randint(-w + rw, w - rw)
            for k in range(rw):
                px(img, rx - rw + k, ry, (84, 86, 112))
            for k in range(rw // 2):
                px(img, rx - rw // 2 + k, ry + 1, (48, 50, 70))


def vending(img, neon, x, y):
    """Backlit drinks machine: a cold light source on the warm left side."""
    w, h = 22, 34
    rect(img, x - 1, y - 1, x + w, y + h, (10, 9, 15))
    rect(img, x, y, x + w - 1, y + h - 1, (58, 66, 78))
    rect(img, x, y, x + w - 1, y, (86, 96, 110))
    rect(img, x + w - 4, y, x + w - 1, y + h - 1, (36, 42, 52))
    # bright product window
    rect(img, x + 2, y + 3, x + w - 4, y + 19, (18, 24, 30))
    rect(img, x + 3, y + 4, x + w - 5, y + 18, (168, 216, 224))
    rect(img, x + 3, y + 4, x + w - 5, y + 6, (226, 248, 250))
    r = random.Random(x * 7 + y)
    for row in range(3):
        for i in range(4):
            cx = x + 4 + i * 4
            cy = y + 7 + row * 4
            c = r.choice([(196, 82, 76), (210, 168, 80), (92, 168, 156),
                          (168, 92, 152), (240, 240, 236)])
            rect(img, cx, cy, cx + 2, cy + 3, c)
            px(img, cx, cy, mix(c, (255, 255, 255), 0.5))
    # glass reflection
    for i in range(4):
        px(img, x + 5 + i, y + 5 + i * 2, (230, 250, 255, 120))
    # coin panel + delivery slot
    rect(img, x + 2, y + 21, x + 9, y + 25, (30, 36, 44))
    rect(img, x + 6, y + 22, x + 6, y + 24, (120, 128, 140))
    rect(img, x + 12, y + 21, x + w - 4, y + 24, (24, 28, 34))
    rect(img, x + 2, y + 27, x + w - 4, y + 31, (16, 18, 24))
    rect(img, x + 2, y + 27, x + w - 4, y + 27, (40, 44, 54))
    # glow + wet reflection
    gl = new(W, H)
    for rr in range(30, 3, -2):
        a = int(15 * (1 - rr / 30) ** 1.7)
        disc(gl, x + w // 2, y + 12, rr, (140, 226, 236, a))
    neon.alpha_composite(gl.filter(ImageFilter.GaussianBlur(6)))
    rect(neon, x + 2, y + 3, x + w - 4, y + 19, (140, 226, 236, 26))


def props(img, neon, soft, r):
    vending(img, neon, 206, 266)
    # potted plants by the shop door and the machine
    pot_plant(img, 108, 296, 3)
    pot_plant(img, 234, 297, 4)
    pot_plant(img, 200, 297, 5)
    # fallen talismans
    talisman(img, 176, 330, 7, 5, 8)
    talisman(img, 392, 344, 11, 6, 9, (206, 178, 112))
    talisman(img, 560, 326, 15, 5, 7)
    # cans / cups
    for (cx, cy) in ((262, 338), (352, 352), (470, 322), (614, 340)):
        rect(img, cx, cy, cx + 2, cy + 3, (120, 122, 132))
        rect(img, cx, cy, cx + 2, cy, (168, 170, 180))
        px(img, cx + 1, cy + 1, (86, 88, 100))
    # leaves
    for _ in range(14):
        lx, ly = r.randint(0, W - 3), r.randint(GROUND + 6, H - 3)
        px(img, lx, ly, (52, 62, 50))
        px(img, lx + 1, ly, (44, 52, 44))
        px(img, lx + 1, ly + 1, (36, 42, 38))
    # scattered paper scraps
    for _ in range(8):
        sx, sy = r.randint(0, W - 6), r.randint(GROUND + 5, H - 5)
        rect(img, sx, sy, sx + r.randint(1, 4), sy + 1, (86, 82, 76))
    # a discarded lantern
    rect(img, 596, 334, 606, 344, (120, 44, 40))
    rect(img, 597, 335, 605, 343, (168, 68, 54))
    rect(img, 596, 339, 606, 340, (44, 16, 16))
    px(img, 600, 337, (232, 180, 120))
    # motorbike silhouette at the far left
    for i in range(12):
        px(img, 8 + i, 336 - (i % 3), (18, 17, 24))
    disc(img, 18, 342, 4, (14, 13, 20))
    disc(img, 18, 342, 2, (40, 40, 52))
    disc(img, 38, 342, 4, (14, 13, 20))
    disc(img, 38, 342, 2, (40, 40, 52))
    rect(img, 12, 330, 34, 336, (20, 19, 28))
    rect(img, 12, 330, 34, 330, (34, 33, 46))


# ---------------------------------------------------------------- light
def light_spill():
    img = new(W, H)          # additive-ish glows
    refl = new(W, H)         # ground reflections
    cone = new(W, H)         # volumetric cones
    r = random.Random(77)

    # wide spill from the shrine opening onto the pavement
    spill = new(W, H)
    poly(spill, [(388, GROUND - 2), (534, GROUND - 2), (604, H), (316, H)],
         (255, 148, 86, 34))
    img.alpha_composite(spill.filter(ImageFilter.GaussianBlur(9)))

    # warm pools on the pavement under the gate lanterns
    for (lx, ly, strength) in ((400, 214, 86), (462, 204, 94), (524, 214, 82)):
        g = new(W, H)
        for rr in range(84, 4, -3):
            a = int(strength * (1 - rr / 84) ** 2.0)
            disc(g, lx, GROUND + 8, rr, (255, 146, 78, max(0, a)))
        g = g.filter(ImageFilter.GaussianBlur(9))
        # clip the pool to the ground
        mask = Image.new("L", (W, H), 0)
        px_mask = mask.load()
        for y in range(GROUND, H):
            for x in range(W):
                px_mask[x, y] = 255
        g.putalpha(Image.composite(g.split()[3], Image.new("L", (W, H), 0), mask))
        img.alpha_composite(g)
        # vertical smear
        reflection(refl, lx, GROUND + 2, WARM, 78, 40, 150, r)
    # cyan from the columns
    for lx in (382, 542):
        reflection(refl, lx, GROUND + 2, CYAN, 42, 24, 92, r)
    # magenta from the big sign
    reflection(refl, 614, GROUND + 2, MAG, 42, 32, 82, r)
    # shop light spill
    for lx in (150, 176, 196):
        reflection(refl, lx, GROUND + 2, (150, 220, 226), 42, 24, 84, r)
    # vending machine glow on the pavement
    reflection(refl, 217, GROUND + 2, (140, 226, 236), 34, 20, 74, r)

    # volumetric cones from the lanterns
    for (lx, ly) in ((400, 216), (462, 206), (524, 216)):
        for i in range(GROUND - ly):
            t = i / (GROUND - ly)
            w = int(4 + 36 * t)
            a = int(26 * (1 - t) ** 1.25)
            rect(cone, lx - w, ly + i, lx + w, ly + i, (255, 176, 116, a))
    # cyan cone from the plaque
    for i in range(GROUND + 30 - 176):
        t = i / (GROUND + 30 - 176)
        w = int(10 + 60 * t)
        a = int(6 * (1 - t) ** 1.4)
        rect(cone, 462 - w, 176 + i, 462 + w, 176 + i, (90, 220, 240, a))

    img.alpha_composite(refl.filter(ImageFilter.GaussianBlur(0.8)))
    img.alpha_composite(cone.filter(ImageFilter.GaussianBlur(4)))

    # soft haze around every bright source
    for (gx, gy, rr, col, a) in ((400, 216, 60, (255, 150, 90), 26),
                                 (462, 206, 74, (255, 160, 100), 28),
                                 (524, 216, 60, (255, 150, 90), 26),
                                 (614, 210, 54, (255, 60, 110), 18),
                                 (150, 270, 76, (120, 210, 220), 16),
                                 (462, 164, 46, (80, 220, 240), 14)):
        gl = new(W, H)
        for k in range(rr, 4, -3):
            aa = int(a * (1 - k / rr) ** 2)
            disc(gl, gx, gy, k, col + (max(0, aa),))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(8)))
    return img


def reflection(layer, x, y0, col, length, width, amp, r):
    for i in range(length):
        y = y0 + i
        if y >= H:
            break
        t = i / length
        a = int(amp * (1 - t) ** 1.7)
        if a <= 3 or r.random() < 0.13:
            continue
        w = int(width * (0.35 + 0.95 * t))
        off = int(math.sin(i * 0.55 + x) * 1.4)
        rect(layer, x - w + off, y, x + w + off, y, col + (max(5, a // 2),))
        cw = max(1, int(w * 0.40))
        rect(layer, x - cw + off, y, x + cw + off, y, col + (a,))


# ---------------------------------------------------------------- weather
def rain():
    img = new(W, H)
    r = random.Random(99)
    # far rain: thin, dim
    for _ in range(240):
        x, y = r.randint(-40, W), r.randint(-10, H)
        ln = r.randint(3, 6)
        a = r.randint(12, 28)
        for i in range(ln):
            px(img, int(x - i * 0.16), y + i, (146, 172, 216, a))
    # mid rain
    for _ in range(150):
        x, y = r.randint(-40, W), r.randint(-10, H)
        ln = r.randint(6, 11)
        a = r.randint(34, 64)
        col = (178, 204, 240, a)
        if 340 < x < 590 and y > 120:
            col = (255, 214, 186, min(255, a + 28))
        for i in range(ln):
            px(img, int(x - i * 0.19), y + i, col)
    # near rain: sparse, bright
    for _ in range(56):
        x, y = r.randint(-40, W), r.randint(-20, H)
        ln = r.randint(14, 26)
        a = r.randint(66, 112)
        col = (206, 226, 250, a)
        if 350 < x < 600:
            col = (255, 226, 200, min(255, a + 22))
        for i in range(ln):
            px(img, int(x - i * 0.22), y + i, col)
            if i % 3 == 0:
                px(img, int(x - i * 0.22) + 1, y + i, col[:3] + (max(0, a - 44),))
    img = img.filter(ImageFilter.GaussianBlur(0.35))

    # splash dots on the wet ground
    sp = new(W, H)
    for _ in range(110):
        x = r.randint(0, W - 1)
        y = r.randint(GROUND + 2, H - 1)
        px(sp, x, y, (198, 216, 240, r.randint(70, 150)))
        if r.random() < 0.35:
            px(sp, x - 1, y - 1, (168, 190, 220, 90))
            px(sp, x + 1, y - 1, (168, 190, 220, 90))
    for _ in range(36):
        x = r.randint(0, W - 1)
        y = r.randint(GROUND - 6, GROUND + 2)
        px(sp, x, y, (220, 232, 250, 120))
    img.alpha_composite(sp)

    # ground mist + rain haze near the light pools
    mist = new(W, H)
    for y in range(GROUND - 26, H):
        t = (y - (GROUND - 26)) / (H - GROUND + 26)
        a = int(16 * math.sin(min(1.0, t * 2.2) * math.pi * 0.5))
        rect(mist, 0, y, W - 1, y, (128, 118, 168, a))
    img.alpha_composite(mist.filter(ImageFilter.GaussianBlur(7)))
    return img


# ---------------------------------------------------------------- foreground
def foreground():
    img = new(W, H)
    # out-of-focus railing hugging the bottom edge
    rect(img, -4, 352, W + 4, 354, (8, 7, 12))
    for x in range(-6, W + 8, 30):
        rect(img, x, 344, x + 3, 360, (9, 8, 13))
    rect(img, -4, 358, W + 4, 360, (7, 6, 11))
    # near building corner framing the left edge
    rect(img, -12, -4, 18, GROUND + 4, (10, 9, 15))
    rect(img, 18, -4, 20, GROUND + 4, (24, 22, 32))
    rect(img, 20, -4, 22, GROUND + 4, (14, 13, 20))
    # hanging paper charm bottom-right, out of focus
    for i in range(3):
        rect(img, 600 + i * 3, 302 + i * 9, 616 + i * 3, 318 + i * 9, (20, 17, 13))
        rect(img, 602 + i * 3, 304 + i * 9, 614 + i * 3, 316 + i * 9, (34, 29, 22))
    img = img.filter(ImageFilter.GaussianBlur(1.5))
    return img


# ---------------------------------------------------------------- post
def post(img):
    a = np.array(img.convert("RGB")).astype(np.float32)

    # bloom
    lum = a.max(axis=2)
    m = np.clip((lum - 138) / (255 - 138), 0, 1) ** 1.5
    bright = a * m[..., None]
    b = Image.fromarray(np.clip(bright, 0, 255).astype(np.uint8))
    b = b.filter(ImageFilter.GaussianBlur(4.5))
    ba = np.array(b).astype(np.float32) * 0.75
    a = 255.0 - (255.0 - a) * (255.0 - ba) / 255.0

    # lift the mid-tones (night scene needs information above black)
    a = 255.0 * np.power(np.clip(a / 255.0, 0, 1), 0.90)

    # gentle grade: cool shadows, warm highlights
    lum2 = a.mean(axis=2, keepdims=True) / 255.0
    shade = np.array([16, 12, 34], dtype=np.float32)
    high = np.array([255, 236, 212], dtype=np.float32)
    a = a * (1 - 0.10) + shade * 0.10 * (1 - lum2) + high * 0.05 * lum2

    # vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W * 0.5, H * 0.47
    d = np.sqrt(((xx - cx) / (W * 0.60)) ** 2 + ((yy - cy) / (H * 0.60)) ** 2)
    v = 1.0 - 0.68 * np.clip(d - 0.30, 0, 2.2) ** 1.55
    v = np.clip(v, 0.10, 1.0)[..., None]
    a = a * v

    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    return out


# ---------------------------------------------------------------- build
def _rim(spr, col, amt=0.45):
    """Tint the right-hand silhouette edge of a sprite (light from the shrine)."""
    arr = np.array(spr)
    alpha = arr[..., 3] > 0
    edge = np.zeros_like(alpha)
    edge[:, :-1] = alpha[:, :-1] & ~alpha[:, 1:]
    arr[edge, :3] = (arr[edge, :3].astype(np.float32) * (1 - amt)
                     + np.array(col, dtype=np.float32) * amt)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def build(outdir, hero=None, robot=None):
    os.makedirs(outdir, exist_ok=True)
    base = sky()
    base.alpha_composite(far_city())
    base.alpha_composite(apartments())
    base.alpha_composite(cables())
    base.alpha_composite(temple())
    base.alpha_composite(street())
    base.alpha_composite(light_spill())

    # characters
    for (spr, ox, rim) in ((hero, 150, WARM), (robot, 470, CYAN)):
        if spr is None:
            continue
        s = _rim(spr, rim, 0.35)
        sh_layer = new(W, H)
        for i in range(5):
            rect(sh_layer, ox + 8 + i, GROUND - 1 + i // 3, ox + 56 - i, GROUND - 1 + i // 3,
                 (0, 0, 0, max(6, 90 - i * 18)))
        base.alpha_composite(sh_layer.filter(ImageFilter.GaussianBlur(1.6)))
        base.alpha_composite(s, (ox, GROUND - s.height + 2))

    base.alpha_composite(rain())
    base.alpha_composite(foreground())
    base = post(base)

    base.save(os.path.join(outdir, "level_slice_640x360.png"))
    scale_nn(base, 2).save(os.path.join(outdir, "level_slice_2x.png"))
    return base


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    outdir = os.path.join(here, "out", "maps")

    def _load(name):
        try:
            img = Image.open(os.path.join(here, "out", "sprites", name)).convert("RGBA")
            return img
        except Exception as exc:
            print("sprite skipped:", name, exc)
            return None

    build(outdir, _load("hero_idle_00.png"), _load("enemy_reaper_idle_00.png"))
    print("ok")

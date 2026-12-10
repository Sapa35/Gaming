"""HD hero (128x128) — same rig, redrawn at 2x with a detailed Zhong Kui head.

U = 2 keeps every proportion identical to the 64px version, while the extra pixels
go into the head: horns, gold filigree, fanged mouth, layered beard, hat wing.
"""
import math
import os

from PIL import ImageFilter

from pix import add_outline, add_rim, disc, limb, line, new, poly, px, rect

CW = CH = 128
U = 2

ROBE = (238, 232, 220)
ROBE_D = (186, 178, 166)
ROBE_M = (150, 142, 132)
ROBE_HI = (252, 248, 240)
TROUSER = (108, 112, 138)
TROUSER_D = (52, 56, 78)
SHOE = (40, 34, 44)
RED = (182, 30, 46)
RED_D = (104, 14, 24)
RED_L = (232, 92, 98)
GOLD = (244, 196, 104)
GOLD_D = (146, 100, 40)
GOLD_L = (255, 232, 170)
INK = (10, 8, 14)
MASK = (172, 38, 44)
MASK_L = (218, 82, 70)
MASK_D = (102, 14, 24)
EYE = (255, 212, 108)
SKIN = (232, 180, 148)
SKIN_D = (178, 122, 96)
CYAN = (78, 228, 248)
PINK = (255, 70, 140)


def s(v):
    return int(round(v * U))


# ---------------------------------------------------------------- body parts
def leg(img, hip, knee, foot, front=True):
    t = TROUSER if front else TROUSER_D
    limb(img, [hip, knee], 4.0 * U / 2 * 2, 3.2 * U, t)
    limb(img, [knee, (foot[0], foot[1] - 2 * U)], 3.2 * U, 2.4 * U, t)
    px(img, knee[0] - 2, knee[1] - 2, (150, 156, 182) if front else (110, 114, 140))
    sx, sy = foot
    rect(img, sx - 2 * U, sy - 2 * U, sx + 2 * U, sy, SHOE)
    line(img, (sx - 2 * U, sy), (sx + 2 * U, sy), CYAN if front else (40, 120, 140), 2)
    px(img, sx + 3 * U, sy - 1, SHOE)


def sleeve(img, sh, el, hand, back=False):
    body = ROBE_D if back else ROBE
    hi = ROBE_D if back else ROBE_HI
    ex, ey = el
    limb(img, [sh, el], 3.4 * U, 3.0 * U, body)
    poly(img, [(ex - 5 * U, ey - 2 * U), (ex + 5 * U, ey - 2 * U),
               (ex + 6 * U, ey + 9 * U), (ex - 6 * U, ey + 8 * U)], body)
    if not back:
        poly(img, [(ex - 5 * U, ey - 2 * U), (ex + 5 * U, ey - 2 * U),
                   (ex + 4 * U, ey), (ex - 4 * U, ey)], hi)
    line(img, (ex - 6 * U, ey + 8 * U), (ex + 6 * U, ey + 9 * U), ROBE_M, 2)
    line(img, (ex - 6 * U, ey + 9 * U), (ex + 6 * U, ey + 10 * U), RED, 2)
    line(img, (ex - 6 * U, ey + 10 * U), (ex + 6 * U, ey + 11 * U), CYAN, 2)
    # gold cloud motif on the cuff
    px(img, ex - 2 * U, ey + 4 * U, GOLD)
    px(img, ex - 2 * U + 1, ey + 4 * U, GOLD)
    px(img, ex - 2 * U + 1, ey + 4 * U + 1, GOLD)
    disc(img, hand[0], hand[1], 1.7 * U, SKIN)


# ---------------------------------------------------------------- head (the point)
def head(img, hx, hy):
    """128px profile head: silhouette first, then planes, then features."""
    U2 = U

    # ---------- hat wing (trails back-left)
    rect(img, hx - 16 * U2, hy - 10 * U2, hx - 6 * U2, hy - 8 * U2, (24, 20, 30))
    rect(img, hx - 16 * U2, hy - 10 * U2, hx - 15 * U2, hy - 8 * U2, (54, 46, 68))
    px(img, hx - 16 * U2, hy - 11 * U2, GOLD)

    # ---------- hat: dome + red band + brim
    poly(img, [(hx - 8 * U2, hy - 8 * U2), (hx - 7 * U2, hy - 13 * U2),
               (hx - 2 * U2, hy - 15 * U2), (hx + 4 * U2, hy - 14 * U2),
               (hx + 7 * U2, hy - 9 * U2)], (46, 40, 58))
    poly(img, [(hx - 7 * U2, hy - 13 * U2), (hx - 2 * U2, hy - 15 * U2),
               (hx + 4 * U2, hy - 14 * U2), (hx + 2 * U2, hy - 12 * U2),
               (hx - 3 * U2, hy - 12 * U2)], (78, 70, 96))
    rect(img, hx - 7 * U2, hy - 11 * U2, hx + 6 * U2, hy - 9 * U2, RED)
    rect(img, hx - 7 * U2, hy - 10 * U2, hx + 6 * U2, hy - 10 * U2, RED_L)
    rect(img, hx - 8 * U2, hy - 9 * U2, hx + 7 * U2, hy - 8 * U2, (28, 24, 36))

    # ---------- horns: curved, rising from the mask's top corners
    poly(img, [(hx - 7 * U2, hy - 8 * U2), (hx - 11 * U2, hy - 15 * U2),
               (hx - 6 * U2, hy - 12 * U2), (hx - 3 * U2, hy - 8 * U2)], MASK_D)
    poly(img, [(hx - 7 * U2, hy - 9 * U2), (hx - 10 * U2, hy - 14 * U2),
               (hx - 6 * U2, hy - 11 * U2)], (176, 66, 60))
    px(img, hx - 11 * U2, hy - 15 * U2, (214, 130, 112))
    poly(img, [(hx + 5 * U2, hy - 8 * U2), (hx + 8 * U2, hy - 13 * U2),
               (hx + 7 * U2, hy - 8 * U2)], (88, 12, 22))

    # ---------- mask silhouette (profile, nose to the right)
    face = [
        (hx - 8 * U2, hy - 7 * U2),   # top back
        (hx + 4 * U2, hy - 8 * U2),   # top front
        (hx + 8 * U2, hy - 5 * U2),   # brow ridge
        (hx + 9 * U2, hy - 2 * U2),   # nose bridge
        (hx + 10 * U2, hy),           # nose tip
        (hx + 8 * U2, hy + 1 * U2),   # under nose
        (hx + 9 * U2, hy + 3 * U2),   # lip
        (hx + 6 * U2, hy + 5 * U2),   # chin
        (hx - 1 * U2, hy + 6 * U2),   # jaw
        (hx - 7 * U2, hy + 4 * U2),   # jaw back
        (hx - 9 * U2, hy - 1 * U2),   # cheek back
    ]
    poly(img, face, MASK)

    # planes: light from upper-left, shadow on the far cheek
    poly(img, [(hx - 8 * U2, hy - 7 * U2), (hx + 4 * U2, hy - 8 * U2),
               (hx + 6 * U2, hy - 4 * U2), (hx - 6 * U2, hy - 3 * U2)], MASK_L)
    poly(img, [(hx + 6 * U2, hy - 3 * U2), (hx + 9 * U2, hy - 2 * U2),
               (hx + 8 * U2, hy + 3 * U2), (hx + 5 * U2, hy + 2 * U2)], (206, 66, 58))
    poly(img, [(hx - 9 * U2, hy - 1 * U2), (hx - 3 * U2, hy + 1 * U2),
               (hx - 2 * U2, hy + 6 * U2), (hx - 7 * U2, hy + 4 * U2)], MASK_D)
    # nose highlight
    poly(img, [(hx + 9 * U2, hy - 1 * U2), (hx + 10 * U2, hy),
               (hx + 9 * U2, hy + 1 * U2)], (250, 176, 150))

    # ---------- gold filigree on the forehead
    for (dx, dy, c) in ((-4, -6, GOLD), (-3, -5, GOLD), (-2, -5, GOLD_L),
                        (-3, -4, GOLD), (-1, -4, GOLD), (-4, -4, GOLD_D),
                        (-2, -3, GOLD), (0, -4, GOLD)):
        px(img, hx + dx * U2, hy + dy * U2, c)

    # ---------- brow: thick, angled down toward the nose
    poly(img, [(hx + 1 * U2, hy - 5 * U2), (hx + 8 * U2, hy - 4 * U2),
               (hx + 8 * U2, hy - 3 * U2), (hx + 1 * U2, hy - 4 * U2)], INK)

    # ---------- eye: almond socket + gold iris + glint
    poly(img, [(hx + 2 * U2, hy - 3 * U2), (hx + 7 * U2, hy - 3 * U2),
               (hx + 7 * U2, hy - 1 * U2), (hx + 2 * U2, hy - 2 * U2)], (16, 10, 16))
    poly(img, [(hx + 3 * U2, hy - 3 * U2), (hx + 7 * U2, hy - 3 * U2),
               (hx + 7 * U2, hy - 1 * U2), (hx + 3 * U2, hy - 2 * U2)], EYE)
    px(img, hx + 6 * U2, hy - 3 * U2, (255, 252, 230))
    px(img, hx + 5 * U2, hy - 2 * U2, (206, 140, 40))

    # ---------- mouth: dark slit with three fangs
    poly(img, [(hx + 2 * U2, hy + 3 * U2), (hx + 8 * U2, hy + 2 * U2),
               (hx + 7 * U2, hy + 4 * U2), (hx + 2 * U2, hy + 5 * U2)], (18, 10, 16))
    for k in (2, 4, 6):
        poly(img, [(hx + k * U2, hy + 3 * U2), (hx + (k + 1) * U2, hy + 3 * U2),
                   (hx + k * U2 + U2 // 2, hy + 4 * U2 + U2 // 2)], (246, 242, 232))

    # ---------- beard: layered strands following the jaw
    strands = [(-6, 8), (-4, 11), (-2, 13), (0, 12), (2, 10), (4, 7)]
    for i, (dx, ln) in enumerate(strands):
        x = hx + dx * U2
        w = (3 if i % 2 == 0 else 2)
        poly(img, [(x, hy + 4 * U2), (x + w, hy + 4 * U2),
                   (x + w - 1, hy + ln * U2), (x - 1, hy + ln * U2 - U2)], INK)
    # moustache sweeping back from the lip
    poly(img, [(hx + 2 * U2, hy + 2 * U2), (hx - 4 * U2, hy + 4 * U2),
               (hx - 3 * U2, hy + 5 * U2), (hx + 3 * U2, hy + 3 * U2)], (28, 22, 32))


# ---------------------------------------------------------------- assemble
def draw(j, phase=0.0, speed=0.0):
    j = {k: (s(v[0]), s(v[1])) for k, v in j.items()}
    img = new(CW, CH)
    sh_b, sh_f = j["sh_b"], j["sh_f"]
    wx, wy = j["waist"]
    hip_b, hip_f = j["hip_b"], j["hip_f"]
    hy_head = j["head"][1]

    # ribbon
    bx, by = sh_b[0] - 2 * U, sh_b[1] - 6 * U
    pts = [(bx, by)]
    for i, (dx, dy) in enumerate([(-6, -5), (-13, -4), (-19, 2), (-21, 10), (-19, 20)]):
        t = (i + 1) / 6
        pts.append((bx + dx * U * (0.72 + 0.55 * speed),
                    by + dy * U + math.sin(phase * 6.283 + i * 0.9) * (1.4 + 2.2 * t) * U))
    n = len(pts) - 1
    for i in range(n):
        col = tuple(int(RED[k] + (CYAN[k] - RED[k]) * ((i / n) ** 0.8)) for k in range(3))
        line(img, pts[i], pts[i + 1], col, 2)

    limb(img, [sh_b, j["el_b"]], 2.6 * U, 2.2 * U, ROBE_D)
    leg(img, hip_b, j["knee_b"], j["foot_b"], front=False)

    # robe (hip-length + short back tail)
    hem_l = (wx - 14 * U, wy + 16 * U)
    hem_r = (wx + 12 * U, wy + 12 * U)
    poly(img, [(wx - 8 * U, wy - U), (wx - U, wy - U), (hem_l[0] + 4 * U, hem_l[1]),
               (hem_l[0], hem_l[1] - 2 * U)], ROBE_D)
    poly(img, [(wx - U, wy - U), (wx + 6 * U, wy - U), (hem_r[0], hem_r[1]),
               (wx - 2 * U, wy + 9 * U)], ROBE)
    line(img, (hem_l[0], hem_l[1] - 2 * U), (hem_l[0] + 5 * U, hem_l[1]), RED, 2)
    line(img, (hem_r[0] - 5 * U, hem_r[1] + U), (hem_r[0], hem_r[1]), RED, 2)

    flap_y = wy + 9 * U
    poly(img, [(wx + U, wy - U), (wx + 9 * U, wy - U), (wx + 11 * U, flap_y),
               (wx + 3 * U, flap_y)], ROBE_HI)
    line(img, (wx + 3 * U, flap_y), (wx + 11 * U, flap_y), RED, 2)
    line(img, (wx + 3 * U, flap_y + U), (wx + 11 * U, flap_y + U), CYAN, 2)

    leg(img, hip_f, j["knee_f"], j["foot_f"], front=True)

    # torso
    poly(img, [(wx - 5 * U, sh_b[1]), (wx + 5 * U, sh_b[1]), (wx + 5 * U, wy - U),
               (wx - 5 * U, wy - U)], ROBE)
    line(img, (sh_b[0] + U, sh_b[1]), (wx - 5 * U, wy - 2 * U), ROBE_HI, 2)
    line(img, (sh_f[0] - U, sh_f[1]), (wx + 5 * U, wy - 2 * U), ROBE_D, 2)

    # diagonal red sash + gold edge
    line(img, (sh_b[0] + U, sh_b[1] + U), (wx + 5 * U, wy - U), RED, 5)
    line(img, (sh_b[0] + U, sh_b[1] + U), (wx + 5 * U, wy - U), RED_L, 2)
    line(img, (sh_b[0] + U, sh_b[1] + 3 * U), (wx + 5 * U, wy + U), GOLD, 2)

    # collar
    nk = j["neck"]
    poly(img, [(nk[0] - 3 * U, nk[1]), (nk[0] + 3 * U, nk[1]), (wx + 2 * U, wy - 3 * U),
               (wx - 3 * U, wy - 3 * U)], RED_D)
    poly(img, [(nk[0] - 3 * U, nk[1]), (nk[0] - U, nk[1] + U), (wx - 3 * U, wy - 3 * U),
               (wx - 6 * U, wy - 3 * U)], ROBE_HI)
    poly(img, [(nk[0] + 3 * U, nk[1]), (nk[0] + U, nk[1] + U), (wx + 2 * U, wy - 3 * U),
               (wx + 5 * U, wy - 3 * U)], ROBE_HI)
    line(img, (nk[0] - 3 * U, nk[1]), (wx - 6 * U, wy - 3 * U), RED, 2)
    line(img, (nk[0] + 3 * U, nk[1]), (wx + 5 * U, wy - 3 * U), RED, 2)

    # taiji on chest
    ex, ey = wx - 5 * U, wy - 10 * U
    disc(img, ex, ey, 2.4 * U, GOLD_D)
    disc(img, ex, ey, 1.8 * U, GOLD)
    rect(img, ex + U, ey - 2 * U, ex + 2 * U, ey + 2 * U, INK)
    px(img, ex + U, ey - U, GOLD)
    px(img, ex - U, ey + U, INK)

    # sash + hanging tail
    rect(img, wx - 8 * U, wy - 2 * U, wx + 8 * U, wy, INK)
    rect(img, wx - 8 * U, wy - 2 * U, wx + 8 * U, wy - 2 * U + U - 1, (58, 50, 64))
    rect(img, wx - 2 * U, wy - 3 * U, wx + 2 * U, wy, GOLD)
    px(img, wx, wy - 2 * U, INK)
    line(img, (wx + 6 * U, wy), (wx + 8 * U, wy + 8 * U), RED, 3)
    px(img, wx + 8 * U, wy + 9 * U, GOLD)

    sleeve(img, sh_f, j["el_f"], j["hand_f"], back=False)

    # sword
    hx, hy = j["hand_f"]
    tx, ty = j["tip"]
    dx, dy = tx - hx, ty - hy
    ln = max(abs(dx), abs(dy)) or 1
    ux, uy = dx / ln, dy / ln
    line(img, (hx - ux * 4 * U, hy - uy * 4 * U), (hx, hy), (74, 52, 44), 4)
    px(img, round(hx - ux * 5 * U), round(hy - uy * 5 * U), GOLD)
    line(img, (hx + ux - uy * 3 * U, hy + uy + ux * 3 * U),
         (hx + ux + uy * 3 * U, hy + uy - ux * 3 * U), GOLD, 2)
    line(img, (hx + ux * 2 * U, hy + uy * 2 * U), (tx, ty), (74, 140, 170), 4)
    line(img, (hx + ux * 2 * U - uy, hy + uy * 2 * U + ux), (tx - uy, ty + ux), (170, 250, 255), 2)
    px(img, tx, ty, (255, 255, 255))

    # head
    nx, ny = j["neck"]
    rect(img, nx - 2 * U, ny - 2 * U, nx + 2 * U, ny, SKIN_D)
    rect(img, nx - 2 * U, ny - 3 * U, nx + 2 * U, ny - U, SKIN)
    hx0, hy0 = j["head"]
    head(img, hx0, hy0)

    img = add_rim(img, CYAN, "left", 0.3)
    img = add_rim(img, PINK, "right", 0.24)
    img = add_outline(img, "ink", 2)

    glow = new(CW, CH)
    line(glow, j["hand_f"], j["tip"], (120, 240, 255), 5)
    disc(glow, hx0 + 4 * U, hy0 - 2 * U, 5 * U, (255, 210, 110, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(5))
    out = new(CW, CH)
    out.alpha_composite(glow)
    out.alpha_composite(img)
    return out

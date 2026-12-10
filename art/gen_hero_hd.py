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
    """Front-facing head, per reference:
       black hat + red band + long thin wings, dark-red mask, big yellow eyes,
       angry brows, two fangs, black beard."""
    # ---------- thin wings (展脚) at red-band level
    rect(img, hx - 22, hy - 11, hx - 11, hy - 9, (22, 18, 28))
    rect(img, hx + 11, hy - 11, hx + 22, hy - 9, (22, 18, 28))
    px(img, hx - 22, hy - 11, (52, 44, 66))
    px(img, hx + 21, hy - 11, (52, 44, 66))

    # ---------- hat: flat-top trapezoid + red band
    poly(img, [(hx - 9, hy - 19), (hx + 9, hy - 19), (hx + 10, hy - 12),
               (hx - 10, hy - 12)], (40, 34, 52))
    poly(img, [(hx - 9, hy - 19), (hx + 9, hy - 19), (hx + 9, hy - 17),
               (hx - 9, hy - 17)], (66, 58, 82))
    rect(img, hx - 10, hy - 13, hx + 10, hy - 11, RED)
    rect(img, hx - 10, hy - 12, hx + 10, hy - 12, RED_L)

    # ---------- side horns (small, pointed, red)
    poly(img, [(hx - 10, hy - 10), (hx - 15, hy - 14), (hx - 9, hy - 8)], MASK_D)
    poly(img, [(hx - 10, hy - 10), (hx - 14, hy - 13), (hx - 10, hy - 9)], (186, 62, 58))
    poly(img, [(hx + 10, hy - 10), (hx + 15, hy - 14), (hx + 9, hy - 8)], MASK_D)
    poly(img, [(hx + 10, hy - 10), (hx + 14, hy - 13), (hx + 10, hy - 9)], (160, 48, 48))

    # ---------- mask: rounded top, tapered chin
    mask_pts = [
        (hx - 8, hy - 11), (hx + 8, hy - 11), (hx + 10, hy - 8),
        (hx + 10, hy + 1), (hx + 6, hy + 7), (hx + 2, hy + 10),
        (hx - 2, hy + 10), (hx - 6, hy + 7), (hx - 10, hy + 1),
        (hx - 10, hy - 8),
    ]
    poly(img, mask_pts, MASK)

    # planes: dark temples/jaw, warm centre
    rect(img, hx - 11, hy - 6, hx - 9, hy + 5, MASK_D)
    rect(img, hx + 9, hy - 6, hx + 11, hy + 5, MASK_D)
    rect(img, hx - 6, hy - 10, hx + 6, hy - 8, MASK_L)
    # cheek shading
    rect(img, hx - 8, hy + 3, hx - 6, hy + 6, MASK_D)
    rect(img, hx + 6, hy + 3, hx + 8, hy + 6, MASK_D)

    # ---------- brows: thick, angled down toward the nose
    poly(img, [(hx - 10, hy - 8), (hx - 1, hy - 6), (hx - 1, hy - 4),
               (hx - 10, hy - 6)], INK)
    poly(img, [(hx + 10, hy - 8), (hx + 1, hy - 6), (hx + 1, hy - 4),
               (hx + 10, hy - 6)], INK)

    # ---------- eyes: big, yellow, black pupil, white glint
    for sx in (-1, 1):
        ex = hx + sx * 5
        rect(img, ex - 3, hy - 4, ex + 3, hy + 1, INK)
        rect(img, ex - 3, hy - 3, ex + 3, hy, EYE)
        px(img, ex + sx * 2, hy - 2, INK)
        px(img, ex + sx * 2, hy - 1, INK)
        px(img, ex - sx, hy - 3, (255, 250, 220))

    # ---------- nose (small dark triangle)
    poly(img, [(hx - 1, hy + 1), (hx + 2, hy + 1), (hx, hy + 3)], MASK_D)

    # ---------- mouth: dark slit + two fangs
    rect(img, hx - 4, hy + 4, hx + 4, hy + 6, (20, 12, 18))
    poly(img, [(hx - 4, hy + 4), (hx - 2, hy + 4), (hx - 3, hy + 7)], (246, 242, 232))
    poly(img, [(hx + 2, hy + 4), (hx + 4, hy + 4), (hx + 3, hy + 7)], (246, 242, 232))

    # ---------- beard: wedge around the jaw and under the chin
    poly(img, [(hx - 10, hy + 1), (hx - 7, hy + 8), (hx - 3, hy + 13),
               (hx, hy + 16), (hx + 3, hy + 13), (hx + 7, hy + 8),
               (hx + 10, hy + 1), (hx + 8, hy + 6), (hx + 4, hy + 9),
               (hx, hy + 10), (hx - 4, hy + 9), (hx - 8, hy + 6)], INK)
    # strand highlights
    for dx in (-6, -3, 0, 3, 6):
        px(img, hx + dx, hy + 9, (40, 32, 44))
        px(img, hx + dx, hy + 12, (40, 32, 44))


# ---------------------------------------------------------------- assemble
def draw(j, phase=0.0, speed=0.0):
    j = {k: (s(v[0]), s(v[1])) for k, v in j.items()}
    img = new(CW, CH)
    sh_b, sh_f = j["sh_b"], j["sh_f"]
    wx, wy = j["waist"]
    hip_b, hip_f = j["hip_b"], j["hip_f"]
    hy_head = j["head"][1]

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


# ---------------------------------------------------------------- build
def build(outdir):
    import argparse
    import gen_hero as G
    from rig import sample
    os.makedirs(outdir, exist_ok=True)
    made = []
    for name, (cn, fn, short) in G.ACTIONS.items():
        keys, n, loop = fn()
        frames = sample(keys, n, loop=loop, kind="snap" if name == "attack" else "smooth")
        for i, j in enumerate(frames):
            phase = i / max(1, n) if loop else i / max(1, n - 1)
            speed = 1.0 if name == "run" else 0.0
            img = draw(j, phase=phase, speed=speed)
            fnm = f"hero_{name}_{i:02d}.png"
            img.save(os.path.join(outdir, fnm))
            made.append(fnm)
    return made


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    files = build(os.path.join(here, "..", "game", "assets", "sprites_hd"))
    print("hd frames:", len(files))

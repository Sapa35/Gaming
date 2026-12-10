"""Four chibi robots, 64x64 (drone 40x40), sharing the hero rig so animations line up.

Detail budget at this size goes to: beveled plates, panel seams, rivets, glowing
joints, shoulder spikes and weathered edges. The glow is a separate blurred layer.
"""
import math
import os

from PIL import ImageFilter

from pix import add_outline, add_rim, disc, line, new, poly, px, rect, scale_nn
from rig import pose, sample

CW = CH = 64

STEEL = (82, 88, 106)
STEEL_L = (120, 128, 152)
STEEL_D = (42, 46, 60)
JOINT = (58, 62, 80)
BLACK = (13, 13, 19)
RUST = (108, 66, 48)

RED = (255, 62, 72)
CYAN = (86, 232, 250)
ORANGE = (255, 148, 56)
MAGENTA = (255, 74, 158)


def _mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def plate(img, x0, y0, x1, y1, col=STEEL, hi=STEEL_L, lo=STEEL_D):
    if x1 < x0:
        x0, x1 = x1, x0
    if y1 < y0:
        y0, y1 = y1, y0
    rect(img, x0, y0, x1, y1, col)
    line(img, (x0, y0), (x1, y0), hi, 1)
    line(img, (x0, y0), (x0, y1), hi, 1)
    line(img, (x0, y1), (x1, y1), lo, 1)
    line(img, (x1, y0), (x1, y1), lo, 1)


def armor(img, p0, p1, w, col=STEEL):
    line(img, p0, p1, col, w)
    line(img, (p0[0], p0[1] - 1), (p1[0], p1[1] - 1), _mix(col, (255, 255, 255), 0.28), 1)
    line(img, (p0[0], p0[1] + w // 2), (p1[0], p1[1] + w // 2), STEEL_D, 1)


def joint(img, p, r=2, col=JOINT):
    disc(img, p[0], p[1], r, col)
    px(img, p[0] - 1, p[1] - 1, _mix(col, (255, 255, 255), 0.35))


def eye_bar(img, glow, x, y, w, col, h=2):
    rect(img, x, y, x + w, y + h - 1, BLACK)
    rect(img, x + 1, y + 1, x + w - 1, y + h - 1, col)
    rect(glow, x + 1, y + 1, x + w - 1, y + h - 1, col + (220,))


def finish(img, glow, riml=CYAN, rimr=MAGENTA):
    img = add_rim(img, riml, "left", 0.30)
    img = add_rim(img, rimr, "right", 0.24)
    img = add_outline(img, "ink", 1)
    g = glow.filter(ImageFilter.GaussianBlur(2.6))
    out = new(img.width, img.height)
    out.alpha_composite(g)
    out.alpha_composite(img)
    return out


# ================================================================ REAPER
def draw_reaper(j, phase=0.0, speed=0.0):
    img, glow = new(CW, CH), new(CW, CH)
    j = {k: (int(round(v[0])), int(round(v[1]))) for k, v in j.items()}
    sh_b, sh_f, waist = j["sh_b"], j["sh_f"], j["waist"]
    wx, wy = waist

    # legs
    for (hip, knee, foot, back) in ((j["hip_b"], j["knee_b"], j["foot_b"], True),
                                    (j["hip_f"], j["knee_f"], j["foot_f"], False)):
        col = STEEL_D if back else STEEL
        armor(img, hip, knee, 5, col)
        joint(img, knee, 2, JOINT)
        armor(img, knee, (foot[0], foot[1] - 2), 4, col)
        plate(img, foot[0] - 4, foot[1] - 2, foot[0] + 4, foot[1], col, STEEL_L, BLACK)
        rect(img, foot[0] - 2, foot[1], foot[0] + 4, foot[1], BLACK)

    # pelvis + torso
    plate(img, wx - 7, wy - 3, wx + 7, wy + 2, STEEL_D)
    poly(img, [(sh_b[0], sh_b[1]), (sh_f[0], sh_f[1]), (wx + 7, wy - 2),
               (wx - 7, wy - 2)], STEEL)
    line(img, (sh_b[0], sh_b[1]), (sh_f[0], sh_f[1]), STEEL_L, 1)
    # chest plate + core + vents
    plate(img, wx - 6, wy - 11, wx + 6, wy - 4, _mix(STEEL, (255, 255, 255), 0.10))
    rect(img, wx - 1, wy - 10, wx + 1, wy - 6, BLACK)
    rect(glow, wx - 1, wy - 9, wx + 1, wy - 7, RED + (230,))
    rect(img, wx - 2, wy - 9, wx + 2, wy - 7, RED)
    for vx in (wx - 9, wx + 7):
        rect(img, vx, wy - 9, vx + 2, wy - 5, BLACK)
        rect(img, vx, wy - 8, vx + 2, wy - 6, RED)
        rect(glow, vx, wy - 8, vx + 2, wy - 6, RED + (140,))
    # shoulder spikes
    for (sx, sgn) in ((sh_b[0] - 1, -1), (sh_f[0] + 1, 1)):
        plate(img, sx - 3, sh_b[1] - 2, sx + 3, sh_b[1] + 3, STEEL_L)
        poly(img, [(sx - 3, sh_b[1] - 2), (sx + 3, sh_b[1] - 2),
                   (sx + sgn * 2, sh_b[1] - 8)], STEEL_L)

    # back arm
    armor(img, sh_b, j["el_b"], 4, STEEL_D)
    joint(img, j["el_b"], 2)
    armor(img, j["el_b"], j["hand_b"], 3, STEEL_D)
    plate(img, j["hand_b"][0] - 2, j["hand_b"][1] - 2,
          j["hand_b"][0] + 2, j["hand_b"][1] + 2, STEEL_D)

    # front arm + blade
    armor(img, sh_f, j["el_f"], 4, STEEL)
    joint(img, j["el_f"], 2)
    armor(img, j["el_f"], j["hand_f"], 3, STEEL)
    hx, hy = j["hand_f"]
    tx, ty = j["tip"]
    dx, dy = tx - hx, ty - hy
    n = max(abs(dx), abs(dy)) or 1
    ux, uy = dx / n, dy / n
    line(img, (hx - uy * 2, hy + ux * 2), (hx + uy * 2, hy - ux * 2), STEEL_L, 2)
    line(img, (hx, hy), (tx, ty), (96, 118, 140), 4)
    line(img, (hx, hy), (tx, ty), (226, 240, 250), 2)
    line(img, (hx, hy), (tx, ty), (255, 255, 255), 1)
    line(glow, (hx, hy), (tx, ty), CYAN + (180,), 3)
    px(img, tx, ty, (255, 255, 255))

    # head: visor + antenna
    hx0, hy0 = j["head"]
    plate(img, hx0 - 6, hy0 - 4, hx0 + 6, hy0 + 5, STEEL)
    eye_bar(img, glow, hx0 - 5, hy0 - 1, 10, RED)
    rect(img, hx0 - 6, hy0 - 5, hx0 + 6, hy0 - 5, STEEL_L)
    line(img, (hx0 - 4, hy0 - 4), (hx0 - 6, hy0 - 10), JOINT, 1)
    px(img, hx0 - 6, hy0 - 11, RED)
    rect(glow, hx0 - 6, hy0 - 11, hx0 - 6, hy0 - 11, RED + (200,))
    # neck
    rect(img, hx0 - 2, hy0 + 5, hx0 + 2, hy0 + 7, JOINT)
    return finish(img, glow, CYAN, RED)


# ================================================================ BRUTE
def draw_brute(j, phase=0.0, speed=0.0):
    img, glow = new(CW, CH), new(CW, CH)
    j = {k: (int(round(v[0])), int(round(v[1]))) for k, v in j.items()}
    sh_b, sh_f, waist = j["sh_b"], j["sh_f"], j["waist"]
    wx, wy = waist

    # treads
    for foot in (j["foot_b"], j["foot_f"]):
        fx, fy = foot
        rect(img, fx - 7, fy - 4, fx + 7, fy + 1, BLACK)
        for i in range(fx - 6, fx + 7, 3):
            rect(img, i, fy - 3, i + 1, fy, STEEL_D)
        line(img, (fx - 7, fy - 4), (fx + 7, fy - 4), STEEL_D, 1)
        line(img, (fx - 7, fy + 1), (fx + 7, fy + 1), (28, 28, 38), 1)
        rect(glow, fx - 5, fy + 1, fx + 5, fy + 1, ORANGE + (70,))

    # legs (short, thick)
    for (hip, knee, foot, back) in ((j["hip_b"], j["knee_b"], j["foot_b"], True),
                                    (j["hip_f"], j["knee_f"], j["foot_f"], False)):
        col = STEEL_D if back else STEEL
        armor(img, hip, knee, 6, col)
        armor(img, (knee[0], knee[1]), (foot[0], foot[1] - 4), 6, col)

    # torso: wide slab with vents
    poly(img, [(sh_b[0], sh_b[1] - 2), (sh_f[0], sh_f[1] - 2), (wx + 10, wy),
               (wx - 10, wy)], STEEL)
    line(img, (sh_b[0], sh_b[1] - 2), (sh_f[0], sh_f[1] - 2), STEEL_L, 1)
    plate(img, wx - 8, wy - 12, wx + 8, wy - 3, _mix(STEEL, (255, 255, 255), 0.08))
    rect(img, wx - 8, wy - 12, wx + 8, wy - 12, STEEL_L)
    for vx in range(wx - 6, wx + 6, 3):
        rect(img, vx, wy - 10, vx + 1, wy - 5, BLACK)
        rect(img, vx, wy - 9, vx + 1, wy - 6, ORANGE)
        rect(glow, vx, wy - 9, vx + 1, wy - 6, ORANGE + (150,))
    # pelvis skirt plate
    plate(img, wx - 9, wy - 3, wx + 9, wy + 3, STEEL_D)
    rect(img, wx - 2, wy - 1, wx + 2, wy + 2, _mix(STEEL_D, (0, 0, 0), 0.4))

    # shoulders: big pauldrons
    for (sx, sgn) in ((sh_b[0] - 2, -1), (sh_f[0] + 2, 1)):
        plate(img, sx - 5, sh_b[1] - 4, sx + 5, sh_b[1] + 4, STEEL_L)
        line(img, (sx - 5, sh_b[1] - 4), (sx + 5, sh_b[1] - 4), (150, 158, 184), 1)
        rect(img, sx - 3, sh_b[1], sx + 3, sh_b[1] + 1, RUST)

    # arms: piston + fist
    for (sh, el, hand, back) in ((sh_b, j["el_b"], j["hand_b"], True),
                                 (sh_f, j["el_f"], j["hand_f"], False)):
        col = STEEL_D if back else STEEL
        armor(img, sh, el, 6, col)
        joint(img, el, 3)
        armor(img, el, hand, 5, col)
        hx, hy = hand
        plate(img, hx - 6, hy - 6, hx + 6, hy + 6, col)
        rect(img, hx - 4, hy - 3, hx + 4, hy + 3, _mix(col, (0, 0, 0), 0.42))
        for kx in (-3, 0, 3):
            rect(img, hx + kx, hy - 4, hx + kx, hy - 2, _mix(col, (255, 255, 255), 0.18))
        line(img, (hx - 6, hy + 6), (hx + 6, hy + 6), BLACK, 1)
        line(img, (hx - 4, hy - 6), (hx + 4, hy - 6), _mix(col, (255, 255, 255), 0.3), 1)

    # head: small, sunk between the shoulders
    hx0, hy0 = j["head"]
    plate(img, hx0 - 5, hy0 - 3, hx0 + 5, hy0 + 4, STEEL)
    eye_bar(img, glow, hx0 - 4, hy0, 8, ORANGE)
    rect(img, hx0 - 5, hy0 - 4, hx0 + 5, hy0 - 4, STEEL_L)
    rect(img, hx0 - 2, hy0 + 4, hx0 + 2, hy0 + 6, JOINT)
    return finish(img, glow, ORANGE, RED)


# ================================================================ SNIPER
def draw_sniper(j, phase=0.0, speed=0.0):
    img, glow = new(CW, CH), new(CW, CH)
    j = {k: (int(round(v[0])), int(round(v[1]))) for k, v in j.items()}
    sh_b, sh_f, waist = j["sh_b"], j["sh_f"], j["waist"]
    wx, wy = waist

    for (hip, knee, foot, back) in ((j["hip_b"], j["knee_b"], j["foot_b"], True),
                                    (j["hip_f"], j["knee_f"], j["foot_f"], False)):
        col = STEEL_D if back else STEEL
        armor(img, hip, knee, 4, col)
        joint(img, knee, 2)
        armor(img, knee, (foot[0], foot[1] - 2), 3, col)
        plate(img, foot[0] - 3, foot[1] - 2, foot[0] + 4, foot[1], col, STEEL_L, BLACK)

    # compact torso + backpack
    poly(img, [(sh_b[0], sh_b[1]), (sh_f[0], sh_f[1]), (wx + 6, wy),
               (wx - 6, wy)], STEEL)
    line(img, (sh_b[0], sh_b[1]), (sh_f[0], sh_f[1]), STEEL_L, 1)
    plate(img, wx - 5, wy - 10, wx + 5, wy - 3, _mix(STEEL, (255, 255, 255), 0.1))
    eye_bar(img, glow, wx - 1, wy - 8, 3, CYAN, 2)
    # backpack with vent slats
    plate(img, wx - 12, wy - 14, wx - 6, wy - 2, STEEL_D)
    for sy in range(wy - 12, wy - 3, 2):
        rect(img, wx - 11, sy, wx - 7, sy, BLACK)
    line(img, (wx - 9, wy - 14), (wx - 9, wy - 18), JOINT, 1)

    for (sx, sgn) in ((sh_b[0] - 1, -1), (sh_f[0] + 1, 1)):
        plate(img, sx - 3, sh_b[1] - 2, sx + 3, sh_b[1] + 3, STEEL_L)
        px(img, sx + sgn * 2, sh_b[1] - 3, CYAN)

    # back arm
    armor(img, sh_b, j["el_b"], 3, STEEL_D)
    armor(img, j["el_b"], j["hand_b"], 3, STEEL_D)

    # right arm -> rifle
    hx, hy = j["hand_f"]
    armor(img, sh_f, j["el_f"], 4, STEEL)
    joint(img, j["el_f"], 2)
    rect(img, hx - 2, hy - 3, hx + 3, hy + 3, STEEL_D)
    tx, ty = j["tip"]
    dx, dy = tx - hx, ty - hy
    n = max(abs(dx), abs(dy)) or 1
    ux, uy = dx / n, dy / n
    bx, by = hx + ux * 3, hy + uy * 3
    line(img, (bx, by), (tx, ty), STEEL, 3)
    line(img, (bx, by - 1), (tx, ty - 1), STEEL_L, 1)
    line(img, (bx, by + 1), (tx, ty + 1), BLACK, 1)
    # scope
    mx, my = (bx + tx) / 2, (by + ty) / 2
    rect(img, mx - 1, my - 4, mx + 1, my - 2, STEEL_L)
    px(img, mx, my - 3, CYAN)
    rect(glow, mx, my - 3, mx, my - 3, CYAN + (200,))
    # muzzle glow
    px(img, tx, ty, (255, 236, 190))
    rect(glow, tx, ty, tx, ty, (255, 220, 160, 200))

    # head
    hx0, hy0 = j["head"]
    plate(img, hx0 - 5, hy0 - 4, hx0 + 5, hy0 + 4, STEEL)
    eye_bar(img, glow, hx0 - 4, hy0 - 1, 8, CYAN)
    rect(img, hx0 - 5, hy0 - 5, hx0 + 5, hy0 - 5, STEEL_L)
    line(img, (hx0 - 3, hy0 - 5), (hx0 - 5, hy0 - 11), JOINT, 1)
    px(img, hx0 - 5, hy0 - 12, CYAN)
    rect(img, hx0 - 1, hy0 + 4, hx0 + 2, hy0 + 6, JOINT)
    return finish(img, glow, CYAN, CYAN)


# ================================================================ DRONE
def draw_drone(j, phase=0.0, speed=0.0):
    img, glow = new(40, 40), new(40, 40)
    j = {k: (int(round(v[0])), int(round(v[1]))) for k, v in j.items()}
    wx, wy = j["waist"]
    cx, cy = wx, wy - 18
    bob = int(math.sin(phase * 6.283) * 1.5)

    # hull
    poly(img, [(cx - 8, cy - 4), (cx + 8, cy - 4), (cx + 10, cy + 2),
               (cx + 4, cy + 7), (cx - 4, cy + 7), (cx - 10, cy + 2)], STEEL)
    line(img, (cx - 8, cy - 4), (cx + 8, cy - 4), STEEL_L, 1)
    line(img, (cx - 4, cy + 7), (cx + 4, cy + 7), STEEL_D, 1)
    plate(img, cx - 6, cy - 2, cx + 6, cy + 3, _mix(STEEL, (255, 255, 255), 0.1))
    # eye
    rect(img, cx - 4, cy, cx + 4, cy + 2, BLACK)
    rect(img, cx - 3, cy + 1, cx + 3, cy + 1, MAGENTA)
    rect(glow, cx - 3, cy + 1, cx + 3, cy + 1, MAGENTA + (230,))
    # fins
    for s in (-1, 1):
        xa, xb = sorted((cx + s * 10, cx + s * 14))
        plate(img, xa, cy - 6, xb, cy + 1, STEEL_D)
        line(img, (xa, cy - 6), (xb, cy - 6), STEEL_L, 1)
    # antenna
    line(img, (cx, cy - 4), (cx, cy - 10), JOINT, 1)
    px(img, cx, cy - 11, MAGENTA)
    # bottom cannon
    plate(img, cx - 2, cy + 7, cx + 2, cy + 11, STEEL_D)
    px(img, cx, cy + 11, (255, 220, 160))
    rect(glow, cx - 1, cy + 11, cx + 1, cy + 11, (255, 210, 150, 200))
    # thrusters
    for i in range(3):
        rect(glow, cx - 3 + i, cy + 12, cx + 3 - i, cy + 12, (120, 220, 255, 130 - i * 35))
    out = finish(img, glow, CYAN, MAGENTA)
    return out


# ================================================================ actions
def _scaled(kind):
    """Robots are shorter and wider than the hero; reuse the action shapes."""
    return {}


def A_idle():
    b = pose()
    up = pose(head=(32, 13), neck=(32, 20), sh_b=(24, 23), sh_f=(40, 23),
              waist=(32, 35), hip_b=(28, 36), hip_f=(36, 36),
              knee_b=(26, 46), foot_b=(25, 59), knee_f=(38, 46), foot_f=(39, 59),
              el_b=(20, 30), hand_b=(19, 35), el_f=(44, 30), hand_f=(45, 35),
              tip=(58, 40))
    return [(0.0, b), (0.5, up), (1.0, b)], 4, True


def A_walk():
    c1 = pose(head=(33, 14), neck=(33, 21), sh_b=(25, 24), sh_f=(41, 24), waist=(33, 36),
              hip_b=(29, 37), hip_f=(37, 37),
              knee_b=(24, 46), foot_b=(22, 58), knee_f=(41, 46), foot_f=(42, 59),
              el_b=(21, 31), hand_b=(20, 36), el_f=(45, 31), hand_f=(46, 36),
              tip=(58, 42))
    p1 = pose(head=(33, 14), neck=(33, 21), sh_b=(25, 24), sh_f=(41, 24), waist=(33, 35),
              hip_b=(30, 37), hip_f=(36, 37),
              knee_b=(29, 45), foot_b=(28, 59), knee_f=(38, 45), foot_f=(37, 59),
              el_b=(21, 30), hand_b=(20, 35), el_f=(45, 30), hand_f=(46, 35),
              tip=(58, 41))
    c2 = pose(head=(33, 14), neck=(33, 21), sh_b=(25, 24), sh_f=(41, 24), waist=(33, 36),
              hip_b=(29, 37), hip_f=(37, 37),
              knee_b=(41, 46), foot_b=(43, 59), knee_f=(24, 46), foot_f=(23, 58),
              el_b=(21, 31), hand_b=(20, 36), el_f=(45, 31), hand_f=(46, 36),
              tip=(58, 42))
    p2 = pose(head=(33, 14), neck=(33, 21), sh_b=(25, 24), sh_f=(41, 24), waist=(33, 35),
              hip_b=(30, 37), hip_f=(36, 37),
              knee_b=(38, 45), foot_b=(37, 59), knee_f=(29, 45), foot_f=(28, 59),
              el_b=(21, 30), hand_b=(20, 35), el_f=(45, 30), hand_f=(46, 35),
              tip=(58, 41))
    return [(0.0, c1), (0.25, p1), (0.5, c2), (0.75, p2), (1.0, c1)], 4, True


def A_attack():
    start = pose(tip=(58, 40))
    coil = pose(head=(31, 14), neck=(31, 21), sh_b=(23, 24), sh_f=(37, 23), waist=(30, 36),
                hip_b=(27, 37), hip_f=(35, 37),
                el_b=(19, 31), hand_b=(18, 35), el_f=(40, 25), hand_f=(36, 22),
                tip=(26, 10))
    strike = pose(head=(35, 14), neck=(35, 21), sh_b=(27, 24), sh_f=(43, 23), waist=(35, 36),
                  hip_b=(30, 37), hip_f=(39, 37),
                  knee_b=(24, 46), foot_b=(21, 59), knee_f=(41, 46), foot_f=(45, 59),
                  el_b=(22, 31), hand_b=(21, 36), el_f=(49, 30), hand_f=(50, 30),
                  tip=(63, 33))
    follow = pose(head=(34, 15), neck=(34, 22), sh_b=(26, 25), sh_f=(42, 24), waist=(34, 37),
                  hip_b=(29, 38), hip_f=(38, 38),
                  el_b=(21, 32), hand_b=(20, 37), el_f=(47, 34), hand_f=(48, 36),
                  tip=(61, 48))
    return [(0.0, start), (0.30, coil), (0.55, strike), (0.78, follow), (1.0, start)], 4, False


def A_guard():
    guard = pose(head=(33, 15), neck=(33, 22), sh_b=(25, 25), sh_f=(41, 25), waist=(33, 37),
                 hip_b=(28, 38), hip_f=(37, 38),
                 knee_b=(26, 47), foot_b=(24, 59), knee_f=(38, 47), foot_f=(40, 59),
                 el_b=(23, 32), hand_b=(26, 35), el_f=(46, 30), hand_f=(44, 32),
                 tip=(43, 13))
    brace = pose(head=(32, 16), neck=(32, 23), sh_b=(24, 26), sh_f=(40, 26), waist=(32, 38),
                 hip_b=(27, 39), hip_f=(36, 39),
                 knee_b=(25, 48), foot_b=(23, 59), knee_f=(37, 48), foot_f=(39, 59),
                 el_b=(22, 33), hand_b=(25, 36), el_f=(45, 31), hand_f=(43, 33),
                 tip=(42, 14))
    return [(0.0, guard), (0.5, brace), (1.0, guard)], 3, False


def A_jump():
    crouch = pose(head=(32, 17), neck=(32, 23), sh_b=(24, 26), sh_f=(40, 26), waist=(32, 39),
                  hip_b=(28, 40), hip_f=(36, 40), knee_b=(23, 47), foot_b=(22, 57),
                  knee_f=(41, 47), foot_f=(42, 57), tip=(56, 44))
    rise = pose(head=(32, 11), neck=(32, 18), sh_b=(24, 21), sh_f=(40, 21), waist=(32, 33),
                hip_b=(28, 34), hip_f=(36, 34), knee_b=(26, 43), foot_b=(26, 53),
                knee_f=(38, 43), foot_f=(38, 53), tip=(58, 20))
    apex = pose(head=(32, 12), neck=(32, 19), sh_b=(24, 22), sh_f=(40, 22), waist=(32, 34),
                hip_b=(28, 35), hip_f=(36, 35), knee_b=(21, 41), foot_b=(23, 47),
                knee_f=(43, 41), foot_f=(41, 47), tip=(56, 26))
    fall = pose(head=(32, 12), neck=(32, 19), sh_b=(24, 22), sh_f=(40, 22), waist=(32, 34),
                hip_b=(28, 35), hip_f=(36, 35), knee_b=(25, 44), foot_b=(24, 56),
                knee_f=(39, 44), foot_f=(40, 56), tip=(57, 32))
    return [(0.0, crouch), (0.32, rise), (0.64, apex), (1.0, fall)], 3, False


ACTIONS = {
    "idle":   ("待机呼吸", A_idle),
    "walk":   ("移动", A_walk),
    "attack": ("攻击", A_attack),
    "guard":  ("防御", A_guard),
    "jump":   ("跳跃", A_jump),
}

TYPES = {
    "reaper": ("收割者 · 近战光刃", draw_reaper, CYAN),
    "brute":  ("镇压者 · 近战液压拳", draw_brute, ORANGE),
    "sniper": ("狙击者 · 远程步枪", draw_sniper, CYAN),
    "drone":  ("浮游炮 · 远程悬浮", draw_drone, MAGENTA),
}


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    made = []
    for key, (label, fn, col) in TYPES.items():
        for act, (cn, keys_fn) in ACTIONS.items():
            keys, n, loop = keys_fn()
            frames = sample(keys, n, loop=loop, kind="snap" if act == "attack" else "smooth")
            for i, j in enumerate(frames):
                phase = i / max(1, n)
                speed = 1.0 if act == "walk" else 0.0
                img = fn(j, phase=phase, speed=speed)
                fnm = f"enemy_{key}_{act}_{i:02d}.png"
                img.save(os.path.join(outdir, fnm))
                made.append(dict(file=fnm, kind=key, label=label, action=act,
                                 cn=cn, frame=i + 1, total=n, img=img))
    return made


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    made = build(os.path.join(here, "out", "sprites"))
    kinds = list(TYPES)
    per = {}
    for m in made:
        per.setdefault((m["kind"], m["action"]), []).append(m)
    rows = list(per.items())
    strip = new(max(len(v) for v in per.values()) * 64 * 3, len(rows) * 64 * 3)
    for r, ((kind, act), items) in enumerate(rows):
        for c, m in enumerate(items):
            strip.alpha_composite(scale_nn(m["img"], 3), (c * 64 * 3, r * 64 * 3))
    strip.save(os.path.join(here, "out", "enemy_preview.png"))
    print("ok", len(made))

"""Hero: chibi white-robed Taoist with a Zhong Kui mask. 64x64, facing +x.

Robe design: long back hem that trails, short front flap (前开衩) so the legs are
visible and can actually stride. That is what makes the run readable at 64px.
"""
import math
import os

from PIL import ImageFilter

from pix import add_outline, add_rim, disc, limb, line, new, poly, px, rect, scale_nn
from rig import pose, sample

CW = CH = 64
GROUND = 62

ROBE = (232, 226, 214)
ROBE_D = (186, 178, 166)
ROBE_S = (150, 142, 132)
ROBE_HI = (250, 247, 240)
INNER = (120, 112, 108)
RED = (174, 32, 46)
RED_D = (112, 18, 30)
GOLD = (232, 184, 96)
GOLD_D = (146, 104, 44)
BLACK = (20, 16, 24)
INK = (10, 8, 14)
SKIN = (232, 180, 148)
SKIN_D = (186, 130, 104)
CYAN = (64, 222, 238)
CYAN_HI = (170, 250, 255)
MASK = (170, 36, 42)
MASK_D = (106, 16, 26)
MASK_L = (212, 74, 66)
EYE = (255, 208, 104)
PAPER = (238, 230, 208)
TROUSER = (108, 112, 138)
TROUSER_D = (52, 56, 78)
SHOE = (44, 38, 48)


def _mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def ribbon(img, pts):
    n = len(pts) - 1
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        t = i / max(1, n)
        col = _mix(RED, CYAN, t ** 0.8)
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
        for s in range(steps + 1):
            u = s / steps
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * u
            w = 1.7 * (1 - 0.7 * t)
            disc(img, x, y, max(0.55, w), col)


def talisman(img, x, y, s=1.0):
    rect(img, x - 1, y - 2, x + 2, y + 2, PAPER)
    rect(img, x - 1, y - 2, x + 2, y - 2, (255, 250, 238))
    px(img, x, y - 1, RED)
    px(img, x, y + 1, RED)


def jian(img, hand, tip):
    hx, hy = hand
    dx, dy = tip[0] - hx, tip[1] - hy
    n = max(abs(dx), abs(dy)) or 1
    ux, uy = dx / n, dy / n
    line(img, (hx - ux * 4, hy - uy * 4), (hx, hy), (74, 52, 44), 2)
    px(img, round(hx - ux * 5), round(hy - uy * 5), GOLD)
    line(img, (hx + ux - uy * 3, hy + uy + ux * 3),
         (hx + ux + uy * 3, hy + uy - ux * 3), GOLD, 1)
    line(img, (hx + ux * 2, hy + uy * 2), tip, (74, 140, 170), 2)
    line(img, (hx + ux * 2 - uy, hy + uy * 2 + ux), (tip[0] - uy, tip[1] + ux), CYAN_HI, 1)
    px(img, tip[0], tip[1], (255, 255, 255))
    for i in range(3):
        px(img, round(hx - ux * 4 - 1 + i % 2), round(hy - uy * 4 + 2 + i), RED)


def zhongkui(img, hx, hy):
    rect(img, hx - 6, hy - 10, hx + 6, hy - 6, (48, 42, 60))
    rect(img, hx - 6, hy - 10, hx + 6, hy - 10, (74, 66, 90))
    rect(img, hx - 6, hy - 8, hx + 6, hy - 7, RED)
    rect(img, hx - 9, hy - 9, hx - 6, hy - 8, (26, 22, 34))
    px(img, hx - 9, hy - 9, GOLD)
    for y in range(hy - 6, hy + 4):
        rect(img, hx - 6, y, hx + 6, y, MASK)
        px(img, hx + 6, y, MASK_D)
        px(img, hx - 6, y, MASK_L)
    rectify = [(hy - 6, 5)] if False else None
    rect(img, hx - 5, hy - 6, hx + 5, hy - 6, MASK_L)
    px(img, hx - 6, hy - 7, MASK_D)
    px(img, hx + 6, hy - 7, MASK_D)
    rect(img, hx - 5, hy - 3, hx + 5, hy - 3, INK)
    for ex in (hx - 3, hx + 2):
        rect(img, ex - 1, hy - 2, ex + 1, hy, EYE)
        px(img, ex - 1, hy - 2, (255, 246, 206))
        px(img, ex + 1, hy, (196, 132, 36))
    px(img, hx, hy + 1, MASK_D)
    rect(img, hx - 2, hy + 2, hx + 2, hy + 2, INK)
    px(img, hx - 2, hy + 2, (240, 238, 230))
    px(img, hx + 2, hy + 2, (240, 238, 230))
    for (y, l, r) in ((hy + 3, -3, 3), (hy + 4, -2, 2), (hy + 5, -2, 2),
                      (hy + 6, -1, 1), (hy + 7, -1, 1), (hy + 8, 0, 0)):
        rect(img, hx + l, y, hx + r, y, INK)
    px(img, hx - 2, hy + 5, (56, 50, 62))


def zhongkui_side(img, hx, hy):
    """Profile head: one eye, horn on the crown, beard trailing back."""
    # hat: crown + brim + trailing wing
    rect(img, hx - 7, hy - 10, hx + 4, hy - 6, (48, 42, 60))
    rect(img, hx - 7, hy - 10, hx + 4, hy - 10, (74, 66, 90))
    rect(img, hx - 7, hy - 8, hx + 4, hy - 7, RED)
    rect(img, hx - 9, hy - 6, hx + 6, hy - 5, (32, 27, 40))
    rect(img, hx - 13, hy - 9, hx - 8, hy - 8, (26, 22, 34))
    px(img, hx - 13, hy - 9, GOLD)
    # mask profile
    for y in range(hy - 4, hy + 3):
        rect(img, hx - 4, y, hx + 5, y, MASK)
        px(img, hx - 4, y, MASK_L)
        px(img, hx + 5, y, MASK_D)
    # brow ridge + nose bump
    rect(img, hx + 2, hy - 4, hx + 5, hy - 4, MASK_L)
    px(img, hx + 6, hy - 1, MASK)
    px(img, hx + 6, hy, MASK_D)
    # single eye
    rect(img, hx + 1, hy - 3, hx + 4, hy - 3, INK)
    rect(img, hx + 2, hy - 2, hx + 4, hy - 1, EYE)
    px(img, hx + 4, hy - 2, (255, 246, 206))
    # fanged mouth
    rect(img, hx + 1, hy + 2, hx + 4, hy + 2, INK)
    px(img, hx + 4, hy + 2, (240, 238, 230))
    # beard sweeping back
    for (y, l, r) in ((hy + 3, -1, 3), (hy + 4, -2, 2), (hy + 5, -3, 1),
                      (hy + 6, -4, 0), (hy + 7, -5, -1), (hy + 8, -5, -2),
                      (hy + 9, -6, -3)):
        rect(img, hx + l, y, hx + r, y, INK)
    # horn
    px(img, hx - 2, hy - 6, MASK_D)
    px(img, hx - 3, hy - 7, MASK_D)


def leg(img, hip, knee, foot, front=True):
    """Thigh + shin with a real knee break; small shoe that points along motion."""
    t = TROUSER if front else TROUSER_D
    limb(img, [hip, knee], 4.0, 3.2, t)
    limb(img, [knee, (foot[0], foot[1] - 2)], 3.2, 2.4, t)
    # knee highlight so the bend reads
    px(img, knee[0] - 1, knee[1] - 1, (150, 156, 182) if front else (110, 114, 140))
    px(img, knee[0], knee[1], (86, 90, 116) if front else (62, 66, 88))
    # shoe: 4x2, flat when planted
    sx, sy = foot
    rect(img, sx - 2, sy - 2, sx + 2, sy, SHOE)
    line(img, (sx - 2, sy), (sx + 3, sy), CYAN if front else (40, 120, 140), 1)
    # heel/toe nub
    px(img, sx + 3, sy - 1, SHOE)


def sleeve(img, sh, el, hand, back=False):
    body = ROBE_D if back else ROBE
    hi = ROBE_D if back else ROBE_HI
    ex, ey = el
    limb(img, [sh, el], 3.4, 3.0, body)
    poly(img, [(ex - 5, ey - 2), (ex + 5, ey - 2), (ex + 6, ey + 9), (ex - 6, ey + 8)], body)
    if not back:
        poly(img, [(ex - 5, ey - 2), (ex + 5, ey - 2), (ex + 4, ey), (ex - 4, ey)], hi)
    line(img, (ex - 6, ey + 8), (ex + 6, ey + 9), ROBE_S, 1)
    line(img, (ex - 6, ey + 9), (ex + 6, ey + 10), RED, 1)
    line(img, (ex - 6, ey + 10), (ex + 6, ey + 11), CYAN, 1)
    px(img, ex - 2, ey + 4, GOLD)
    px(img, ex - 1, ey + 4, GOLD)
    disc(img, hand[0], hand[1], 1.7, SKIN)


def draw_hero(j, phase=0.0, speed=0.0, view="front"):
    j = {k: (int(round(v[0])), int(round(v[1]))) for k, v in j.items()}
    img = new(CW, CH)

    sh_b, sh_f = j["sh_b"], j["sh_f"]
    wx, wy = j["waist"]
    hip_b, hip_f = j["hip_b"], j["hip_f"]

    ribbon(img, _ribbon(j, phase, speed))
    if view == "side":
        limb(img, [sh_b, j["el_b"]], 2.6, 2.2, ROBE_D)
    else:
        sleeve(img, sh_b, j["el_b"], j["hand_b"], back=True)

    # ---- back leg behind the cloth
    leg(img, hip_b, j["knee_b"], j["foot_b"], front=False)

    # ---- robe: hip-length tunic + short flaring back tail (前开衩 short robe)
    hem_l = (wx - 14, 50)
    hem_r = (wx + 12, 46)
    poly(img, [(wx - 8, wy - 1), (wx - 1, wy - 1), (hem_l[0] + 4, hem_l[1]),
               (hem_l[0], hem_l[1] - 2)], ROBE_D)
    poly(img, [(wx - 1, wy - 1), (wx + 6, wy - 1), (hem_r[0], hem_r[1]),
               (wx - 2, wy + 9)], ROBE)
    line(img, (hem_l[0], hem_l[1] - 2), (hem_l[0] + 5, hem_l[1]), RED, 1)
    line(img, (hem_r[0] - 5, hem_r[1] + 1), (hem_r[0], hem_r[1]), RED, 1)
    line(img, (wx - 3, wy + 2), (hem_l[0] + 2, hem_l[1] - 2), ROBE_D, 1)

    # short front panel ending just under the sash
    flap_y = wy + 9
    poly(img, [(wx + 1, wy - 1), (wx + 9, wy - 1), (wx + 11, flap_y), (wx + 3, flap_y)],
         ROBE_HI)
    line(img, (wx + 3, flap_y), (wx + 11, flap_y), RED, 1)
    line(img, (wx + 3, flap_y + 1), (wx + 11, flap_y + 1), CYAN, 1)

    # ---- front leg sits in front of the cloth, so the stride reads
    leg(img, hip_f, j["knee_f"], j["foot_f"], front=True)

    # ---- torso
    tw = 5 if view == "side" else 8
    poly(img, [(wx - tw + (2 if view == "side" else 0), sh_b[1]), (wx + tw, sh_b[1]),
               (wx + tw, wy - 1), (wx - tw, wy - 1)], ROBE)
    line(img, (sh_b[0] + 1, sh_b[1]), (wx - 7, wy - 2), ROBE_HI, 1)
    line(img, (sh_f[0] - 1, sh_f[1]), (wx + 7, wy - 2), ROBE_D, 1)

    # 斜披红绶带（封面同款），金线压边
    line(img, (sh_b[0] + 1, sh_b[1] + 1), (wx + 5, wy - 1), RED, 3)
    line(img, (sh_b[0] + 2, sh_b[1] + 1), (wx + 4, wy - 2), (226, 62, 72), 1)
    line(img, (sh_b[0] + 1, sh_b[1] + 3), (wx + 5, wy + 1), GOLD, 1)

    nk = j["neck"]
    poly(img, [(nk[0] - 3, nk[1]), (nk[0] + 3, nk[1]), (wx + 2, wy - 3), (wx - 3, wy - 3)],
         RED_D)
    poly(img, [(nk[0] - 3, nk[1]), (nk[0] - 1, nk[1] + 1), (wx - 3, wy - 3), (wx - 6, wy - 3)],
         ROBE_HI)
    poly(img, [(nk[0] + 3, nk[1]), (nk[0] + 1, nk[1] + 1), (wx + 2, wy - 3), (wx + 5, wy - 3)],
         ROBE_HI)
    line(img, (nk[0] - 3, nk[1]), (wx - 6, wy - 3), RED, 1)
    line(img, (nk[0] + 3, nk[1]), (wx + 5, wy - 3), RED, 1)

    ex, ey = wx - 5, wy - 10
    disc(img, ex, ey, 2.4, GOLD_D)
    disc(img, ex, ey, 1.8, GOLD)
    rect(img, ex + 1, ey - 2, ex + 2, ey + 2, BLACK)
    px(img, ex + 1, ey - 1, GOLD)
    px(img, ex - 1, ey + 1, BLACK)

    rect(img, wx - 8, wy - 2, wx + 8, wy, BLACK)
    rect(img, wx - 8, wy - 2, wx + 8, wy - 2, (58, 50, 64))
    rect(img, wx - 2, wy - 3, wx + 2, wy, GOLD)
    px(img, wx, wy - 2, BLACK)
    line(img, (wx + 6, wy), (wx + 8, wy + 8), RED, 2)
    px(img, wx + 8, wy + 9, GOLD)

    sleeve(img, sh_f, j["el_f"], j["hand_f"], back=False)
    jian(img, j["hand_f"], j["tip"])

    for (tx, ty, _s) in _chars(j, phase):
        talisman(img, tx, ty)

    # ---- head
    hx, hy = j["head"]
    nx, nys = j["neck"]
    rect(img, nx - 2, nys - 2, nx + 2, nys, SKIN_D)
    rect(img, nx - 2, nys - 3, nx + 2, nys - 1, SKIN)
    rect(img, hx - 7, hy - 3, hx - 6, hy + 2, BLACK)
    zhongkui_side(img, hx, hy) if view == "side" else zhongkui(img, hx, hy)

    img = add_rim(img, CYAN, "left", 0.28)
    img = add_rim(img, (255, 70, 150), "right", 0.22)
    img = add_outline(img, "ink", 1)

    glow = new(CW, CH)
    line(glow, j["hand_f"], j["tip"], (120, 240, 255), 3)
    for (tx, ty, _s) in _chars(j, phase):
        disc(glow, tx, ty, 2.2, (255, 214, 170, 150))
    disc(glow, wx - 5, wy - 10, 2.6, (255, 200, 110, 140))
    glow = glow.filter(ImageFilter.GaussianBlur(2.6))
    out = new(CW, CH)
    out.alpha_composite(glow)
    out.alpha_composite(img)
    return out


def _ribbon(j, phase, speed):
    bx, by = j["sh_b"][0] - 2, j["sh_b"][1] - 6
    pts = [(bx, by)]
    base = [(-6, -5), (-13, -4), (-19, 2), (-21, 10), (-19, 20)]
    for i, (dx, dy) in enumerate(base):
        t = (i + 1) / 6
        x = bx + dx * (0.72 + 0.55 * speed)
        y = by + dy + math.sin(phase * 6.283 + i * 0.9) * (1.4 + 2.2 * t)
        pts.append((x, y))
    return pts


def _chars(j, phase):
    wx, wy = j["waist"]
    out = []
    for k, rad in ((0.0, 13), (3.1, 11)):
        a = phase * 6.283 + k
        out.append((wx - 6 + math.cos(a) * rad * 0.55, wy - 12 + math.sin(a) * rad * 0.5, 1.0))
    return out


# ---------------------------------------------------------------- actions
def A_idle():
    b = pose()
    up = pose(head=(32, 12), neck=(32, 19), sh_b=(24, 22), sh_f=(40, 22),
              waist=(32, 34), hip_b=(28, 35), hip_f=(36, 35),
              knee_b=(27, 46), foot_b=(26, 60), knee_f=(37, 46), foot_f=(38, 60),
              el_b=(20, 29), hand_b=(19, 34), el_f=(44, 29), hand_f=(45, 34),
              tip=(56, 24))
    return [(0.0, b), (0.5, up), (1.0, b)], 4, True


def dash_pose(fwd, lift_f, lift_b, bob, arm):
    """Reference-style: body pitched ~45° forward, hips low, short legs."""
    wy = 40 + bob
    waist = (32, wy)
    hx, hy = 43, 19 + bob
    return pose(
        head=(hx, hy), neck=(hx - 3, hy + 6),
        sh_b=(hx - 9, hy + 8), sh_f=(hx - 3, hy + 8),
        waist=waist,
        hip_b=(waist[0] - 2, wy + 1), hip_f=(waist[0] + 2, wy + 1),
        knee_f=(waist[0] + 2 + int(fwd * 0.35), 47 + lift_f),
        foot_f=(waist[0] + 2 + int(fwd * 0.95), 59 + lift_f),
        knee_b=(waist[0] - 2 - int(fwd * 0.30), 46 + lift_b),
        foot_b=(waist[0] - 2 - int(fwd * 0.95), 58 + lift_b),
        el_b=(hx - 14, hy + 14 + arm), hand_b=(hx - 18 - arm, hy + 18 - arm),
        el_f=(hx + 3, hy + 13 - arm), hand_f=(hx + 7 + arm, hy + 17 + arm),
        tip=(hx + 14 + arm, hy + 22 + arm),
    )


def A_run():
    c = dash_pose(+10, 0, -5, 0, +4)
    p = dash_pose(+4, -2, -2, -1, +2)
    f = dash_pose(-2, -7, -6, -3, -2)
    c2 = dash_pose(-10, -5, 0, 0, -4)
    p2 = dash_pose(-4, -2, -2, -1, -2)
    f2 = dash_pose(+2, -6, -7, -3, +2)
    return [(0.0, c), (0.2, p), (0.36, f), (0.5, c2), (0.7, p2), (0.86, f2), (1.0, c)], 6, True


def A_attack():
    start = pose()
    coil = pose(head=(34, 20), neck=(32, 26), sh_b=(27, 28), sh_f=(36, 24), waist=(31, 39),
                hip_b=(29, 40), hip_f=(34, 40), knee_b=(27, 47), foot_b=(26, 59),
                knee_f=(37, 47), foot_f=(39, 59),
                el_b=(24, 32), hand_b=(22, 36), el_f=(38, 26), hand_f=(33, 21), tip=(24, 9))
    strike = pose(head=(46, 22), neck=(44, 28), sh_b=(35, 30), sh_f=(44, 26), waist=(36, 41),
                  hip_b=(33, 42), hip_f=(39, 42), knee_b=(28, 47), foot_b=(24, 59),
                  knee_f=(43, 47), foot_f=(47, 59),
                  el_b=(31, 33), hand_b=(30, 37), el_f=(50, 30), hand_f=(52, 30), tip=(63, 30))
    follow = pose(head=(45, 24), neck=(43, 30), sh_b=(34, 32), sh_f=(43, 28), waist=(35, 42),
                  hip_b=(32, 43), hip_f=(38, 43), knee_b=(27, 48), foot_b=(23, 59),
                  knee_f=(42, 48), foot_f=(46, 59),
                  el_b=(30, 35), hand_b=(29, 39), el_f=(50, 35), hand_f=(51, 37), tip=(60, 46))
    return [(0.0, start), (0.28, coil), (0.55, strike), (0.75, follow), (1.0, start)], 5, False


def A_block():
    guard = pose(head=(33, 14), neck=(33, 21), sh_b=(25, 24), sh_f=(41, 24), waist=(33, 36),
                 hip_b=(28, 37), hip_f=(37, 37), knee_b=(26, 48), foot_b=(24, 60),
                 knee_f=(38, 48), foot_f=(40, 60),
                 el_b=(23, 31), hand_b=(26, 34), el_f=(46, 29), hand_f=(44, 31), tip=(42, 12))
    brace = pose(head=(32, 15), neck=(32, 22), sh_b=(24, 25), sh_f=(40, 25), waist=(32, 37),
                 hip_b=(27, 38), hip_f=(36, 38), knee_b=(25, 49), foot_b=(23, 60),
                 knee_f=(37, 49), foot_f=(39, 60),
                 el_b=(22, 32), hand_b=(25, 35), el_f=(45, 30), hand_f=(43, 32), tip=(41, 13))
    return [(0.0, guard), (0.5, brace), (1.0, guard)], 3, False


def A_jump():
    crouch = pose(head=(32, 17), neck=(32, 23), sh_b=(24, 26), sh_f=(40, 26), waist=(32, 39),
                  hip_b=(28, 40), hip_f=(36, 40), knee_b=(23, 48), foot_b=(22, 58),
                  knee_f=(41, 48), foot_f=(42, 58),
                  el_b=(20, 33), hand_b=(19, 38), el_f=(43, 33), hand_f=(44, 38), tip=(52, 44))
    rise = pose(head=(32, 11), neck=(32, 18), sh_b=(24, 21), sh_f=(40, 21), waist=(32, 33),
                hip_b=(28, 34), hip_f=(36, 34), knee_b=(26, 42), foot_b=(27, 52),
                knee_f=(39, 41), foot_f=(40, 51),
                el_b=(19, 26), hand_b=(17, 21), el_f=(45, 25), hand_f=(47, 19), tip=(57, 6))
    apex = pose(head=(32, 12), neck=(32, 19), sh_b=(24, 22), sh_f=(40, 22), waist=(32, 34),
                hip_b=(28, 35), hip_f=(36, 35), knee_b=(21, 41), foot_b=(24, 47),
                knee_f=(42, 41), foot_f=(40, 47),
                el_b=(20, 28), hand_b=(18, 32), el_f=(45, 27), hand_f=(46, 31), tip=(56, 20))
    fall = pose(head=(32, 12), neck=(32, 19), sh_b=(24, 22), sh_f=(40, 22), waist=(32, 34),
                hip_b=(28, 35), hip_f=(36, 35), knee_b=(25, 44), foot_b=(23, 57),
                knee_f=(39, 44), foot_f=(40, 57),
                el_b=(20, 28), hand_b=(18, 33), el_f=(46, 28), hand_f=(47, 33), tip=(57, 25))
    return [(0.0, crouch), (0.3, rise), (0.62, apex), (1.0, fall)], 4, False


ACTIONS = {
    "idle":   ("待机呼吸", A_idle, "呼吸"),
    "run":    ("跑步", A_run, "跑步"),
    "attack": ("挥剑攻击", A_attack, "攻击"),
    "block":  ("格挡", A_block, "防御"),
    "jump":   ("跳跃", A_jump, "跳跃"),
}


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    made = []
    for name, (cn, fn, short) in ACTIONS.items():
        keys, n, loop = fn()
        frames = sample(keys, n, loop=loop, kind="snap" if name == "attack" else "smooth")
        for i, j in enumerate(frames):
            phase = i / max(1, n) if loop else i / max(1, n - 1)
            speed = 1.0 if name == "run" else 0.0
            img = draw_hero(j, phase=phase, speed=speed, view="side")
            fnm = f"hero_{name}_{i:02d}.png"
            img.save(os.path.join(outdir, fnm))
            made.append(dict(file=fnm, action=name, cn=cn, frame=i + 1, total=n, img=img))
    return made


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    made = build(os.path.join(here, "out", "sprites"))
    rows = {}
    for m in made:
        rows.setdefault(m["action"], []).append(m)
    strip = new(max(len(v) for v in rows.values()) * 64 * 4, len(rows) * 64 * 4)
    for r, (act, items) in enumerate(rows.items()):
        for c, m in enumerate(items):
            strip.alpha_composite(scale_nn(m["img"], 4), (c * 64 * 4, r * 64 * 4))
    strip.save(os.path.join(here, "out", "hero_preview.png"))
    print("ok", len(made))

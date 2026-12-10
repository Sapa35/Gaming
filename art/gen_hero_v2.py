# -*- coding: utf-8 -*-
"""Hero v2: procedural body, reference head pasted unchanged.

Motion is authored from the user's attack/run reference strips (pose only, not the
character design). Head pixels are never rotated or rescaled — only translated.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

from pix import disc, limb, line, new, poly, px, rect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "game", "assets", "sprites")
OUT_ART = os.path.join(HERE, "out")

CW = CH = 64
HEAD_W = 20

ROBE = (238, 234, 222)
ROBE_D = (188, 180, 166)
ROBE_S = (142, 134, 124)
ROBE_HI = (252, 250, 244)
RED = (168, 24, 40)
RED_D = (106, 12, 26)
GOLD = (232, 176, 72)
GOLD_D = (150, 104, 44)
INK = (16, 14, 20)
SKIN = (232, 180, 148)
SKIN_D = (180, 124, 98)
TROUSER = (96, 100, 126)
TROUSER_D = (46, 50, 70)
SHOE = (36, 32, 42)
CYAN = (78, 228, 248)

_HEAD = None


def head_img():
    global _HEAD
    if _HEAD is None:
        im = Image.open(os.path.join(HERE, "in", "ref_head_cut.png")).convert("RGBA")
        h = round(im.height * HEAD_W / im.width)
        _HEAD = im.resize((HEAD_W, h), Image.BOX)
    return _HEAD


# ---------------------------------------------------------------- body pieces
def torso(img, hip, chest, waist_w=9, chest_w=11, lean=0.0):
    """Robe: waist -> shoulders, with red trim and a sash."""
    hx, hy = hip
    cx, cy = chest
    poly(img, [(hx - waist_w, hy), (hx + waist_w, hy), (cx + chest_w, cy), (cx - chest_w, cy)], ROBE)
    # shading: far side darker
    poly(img, [(hx + waist_w - 2, hy), (hx + waist_w, hy), (cx + chest_w, cy), (cx + chest_w - 3, cy)], ROBE_D)
    # red diagonal sash + gold edge
    line(img, (cx - chest_w + 1, cy + 1), (hx + waist_w - 1, hy - 1), RED, 3)
    line(img, (cx - chest_w + 1, cy + 4), (hx + waist_w - 1, hy + 2), GOLD, 1)
    # collar
    line(img, (cx - 4, cy), (cx + 2, cy + 5), RED, 2)


def legs(img, hip, front, back, hip_w=5):
    hx, hy = hip
    for (knee, foot, col, dark) in ((front[0], front[1], TROUSER, TROUSER_D),
                                    (back[0], back[1], TROUSER_D, (30, 34, 50))):
        limb(img, [hip, knee], 3.6, 3.0, col)
        limb(img, [knee, foot], 3.0, 2.2, col)
        px(img, knee[0], knee[1], dark)
        sx, sy = foot
        rect(img, sx - 3, sy - 2, sx + 3, sy, SHOE)
        line(img, (sx - 3, sy), (sx + 3, sy), CYAN, 1)


def arm(img, sh, el, hand, back=False):
    col = ROBE_D if back else ROBE
    limb(img, [sh, el], 3.0, 2.6, col)
    poly(img, [(el[0] - 5, el[1] - 2), (el[0] + 5, el[1] - 2),
               (el[0] + 5, el[1] + 4), (el[0] - 5, el[1] + 4)], col)
    line(img, (el[0] - 5, el[1] + 4), (el[0] + 5, el[1] + 4), RED, 1)
    disc(img, hand[0], hand[1], 1.6, SKIN)


def sword(img, hand, tip, slash=None):
    hx, hy = hand
    tx, ty = tip
    dx, dy = tx - hx, ty - hy
    ln = max(abs(dx), abs(dy)) or 1
    ux, uy = dx / ln, dy / ln
    line(img, (hx - ux * 3, hy - uy * 3), (hx, hy), (72, 50, 42), 2)
    line(img, (hx + ux - uy * 3, hy + uy + ux * 3), (hx + ux + uy * 3, hy + uy - ux * 3), GOLD, 1)
    line(img, (hx + ux * 2, hy + uy * 2), (tx, ty), (74, 140, 170), 3)
    line(img, (hx + ux * 2 - uy, hy + uy * 2 + ux), (tx - uy, ty + ux), (190, 250, 255), 1)
    if slash:
        (cx, cy, r0, r1, a0, a1) = slash
        for i in range(18):
            a = a0 + (a1 - a0) * i / 17
            r = r0 + (r1 - r0) * i / 17
            px(img, round(cx + math.cos(a) * r), round(cy + math.sin(a) * r), (235, 250, 255))


# ---------------------------------------------------------------- pose helper
def P(**kw):
    base = dict(hip=(32, 42), chest=(32, 30), head=(32, 16),
                fknee=(37, 50), ffoot=(38, 59), bknee=(27, 50), bfoot=(26, 59),
                fsh=(39, 31), fel=(43, 37), fhand=(44, 40),
                bsh=(25, 31), bel=(21, 37), bhand=(20, 40),
                tip=(50, 30), slash=None)
    base.update(kw)
    return base


def render(p):
    img = new(CW, CH)
    # 剑在身后先画（背手）
    arm(img, p["bsh"], p["bel"], p["bhand"], back=True)
    legs(img, p["hip"], (p["fknee"], p["ffoot"]), (p["bknee"], p["bfoot"]))
    torso(img, p["hip"], p["chest"])
    arm(img, p["fsh"], p["fel"], p["fhand"], back=False)
    sword(img, p["fhand"], p["tip"], p["slash"])

    # 头：只平移，不旋转不缩放；底部对齐脖子（胸线上方 2px）
    hd = head_img()
    hx, _ = p["head"]
    bottom = p["chest"][1] - 2
    img.alpha_composite(hd, (hx - hd.width // 2, bottom - hd.height))

    img = _rim(img)
    return img


def _rim(img):
    a = img.split()[3]
    alpha = a.load()
    op = img.load()
    for y in range(img.height):
        for x in range(img.width):
            if alpha[x, y] < 40:
                continue
            if x > 0 and alpha[x - 1, y] < 40:
                r, g, b, al = op[x, y]
                op[x, y] = (int(r * .6 + CYAN[0] * .4), int(g * .6 + CYAN[1] * .4), int(b * .6 + CYAN[2] * .4), al)
    return img


# ---------------------------------------------------------------- actions
def A_idle():
    return [
        P(head=(32, 15)),
        P(head=(32, 14), chest=(32, 29), fhand=(44, 39), tip=(50, 29)),
        P(head=(32, 14), chest=(32, 28), fhand=(45, 39), tip=(51, 29)),
        P(head=(32, 15), chest=(32, 30)),
    ]


def A_run():
    # 参考跑姿：前倾、前腿伸展、后腿折叠、手臂摆动
    return [
        P(hip=(34, 40), chest=(38, 28), head=(39, 14),
          fknee=(43, 47), ffoot=(49, 55), bknee=(28, 46), bfoot=(22, 52),
          fsh=(44, 29), fel=(48, 34), fhand=(49, 37), tip=(57, 32),
          bsh=(32, 29), bel=(27, 34), bhand=(25, 38)),
        P(hip=(34, 39), chest=(38, 27), head=(39, 13),
          fknee=(41, 45), ffoot=(43, 57), bknee=(27, 44), bfoot=(24, 48),
          fsh=(44, 28), fel=(47, 33), fhand=(46, 36), tip=(54, 30),
          bsh=(32, 28), bel=(28, 33), bhand=(26, 37)),
        P(hip=(34, 41), chest=(38, 29), head=(39, 15),
          fknee=(36, 47), ffoot=(33, 57), bknee=(30, 44), bfoot=(27, 50),
          fsh=(44, 30), fel=(49, 33), fhand=(52, 35), tip=(59, 36),
          bsh=(32, 30), bel=(27, 35), bhand=(24, 39)),
        P(hip=(34, 40), chest=(38, 28), head=(39, 14),
          fknee=(32, 46), ffoot=(26, 52), bknee=(36, 46), bfoot=(42, 55),
          fsh=(44, 29), fel=(48, 34), fhand=(49, 37), tip=(57, 32),
          bsh=(32, 29), bel=(27, 34), bhand=(25, 38)),
        P(hip=(34, 39), chest=(38, 27), head=(39, 13),
          fknee=(30, 45), ffoot=(26, 48), bknee=(38, 44), bfoot=(44, 57),
          fsh=(44, 28), fel=(47, 33), fhand=(46, 36), tip=(54, 30),
          bsh=(32, 28), bel=(28, 33), bhand=(26, 37)),
        P(hip=(34, 41), chest=(38, 29), head=(39, 15),
          fknee=(33, 47), ffoot=(30, 57), bknee=(40, 44), bfoot=(45, 50),
          fsh=(44, 30), fel=(49, 33), fhand=(52, 35), tip=(59, 36),
          bsh=(32, 30), bel=(27, 35), bhand=(24, 39)),
    ]


def A_attack():
    # 举刀过顶 -> 跨步劈砍 -> 收势
    return [
        P(hip=(31, 43), chest=(30, 30), head=(30, 16),
          fsh=(36, 31), fel=(40, 26), fhand=(43, 20), tip=(52, 8),
          bsh=(25, 31), bel=(21, 26), bhand=(19, 21)),
        P(hip=(32, 43), chest=(32, 30), head=(32, 16),
          fsh=(35, 30), fel=(37, 23), fhand=(40, 16), tip=(48, 3),
          bsh=(27, 31), bel=(22, 27), bhand=(20, 23)),
        P(hip=(35, 44), chest=(37, 31), head=(38, 17),
          fknee=(43, 48), ffoot=(48, 57), bknee=(28, 47), bfoot=(22, 55),
          fsh=(41, 31), fel=(47, 33), fhand=(52, 34), tip=(63, 34),
          bsh=(32, 32), bel=(26, 36), bhand=(23, 40),
          slash=(44, 34, 14, 22, -0.9, 0.35)),
        P(hip=(35, 45), chest=(37, 33), head=(37, 19),
          fknee=(44, 49), ffoot=(49, 58), bknee=(28, 48), bfoot=(23, 56),
          fsh=(41, 33), fel=(46, 37), fhand=(50, 40), tip=(60, 48),
          bsh=(32, 34), bel=(26, 38), bhand=(23, 42),
          slash=(42, 40, 12, 22, 0.1, 1.2)),
        P(hip=(33, 44), chest=(33, 31), head=(33, 17),
          fsh=(38, 32), fel=(42, 37), fhand=(44, 41), tip=(53, 50),
          bsh=(27, 32), bel=(22, 37), bhand=(20, 41)),
    ]


def A_block():
    return [
        P(hip=(31, 43), chest=(30, 31), head=(30, 17),
          fsh=(36, 32), fel=(38, 36), fhand=(38, 40), tip=(38, 22),
          bsh=(25, 32), bel=(24, 36), bhand=(26, 39)),
        P(hip=(31, 44), chest=(29, 32), head=(29, 18),
          fsh=(35, 33), fel=(37, 37), fhand=(37, 41), tip=(37, 23),
          bsh=(24, 33), bel=(23, 37), bhand=(25, 40)),
        P(hip=(31, 43), chest=(30, 31), head=(30, 17),
          fsh=(36, 32), fel=(38, 36), fhand=(38, 40), tip=(38, 22),
          bsh=(25, 32), bel=(24, 36), bhand=(26, 39)),
    ]


def A_jump():
    return [
        P(hip=(32, 41), chest=(32, 29), head=(32, 15),
          fknee=(36, 46), ffoot=(37, 54), bknee=(28, 46), bfoot=(27, 54)),
        P(hip=(32, 38), chest=(34, 26), head=(35, 12),
          fknee=(39, 42), ffoot=(43, 48), bknee=(27, 43), bfoot=(23, 49),
          fsh=(41, 27), fel=(46, 30), fhand=(49, 33), tip=(57, 30)),
        P(hip=(32, 37), chest=(34, 25), head=(35, 11),
          fknee=(40, 41), ffoot=(45, 45), bknee=(26, 42), bfoot=(21, 46),
          fsh=(41, 26), fel=(47, 28), fhand=(50, 30), tip=(58, 26)),
        P(hip=(32, 40), chest=(33, 28), head=(33, 14),
          fknee=(37, 45), ffoot=(39, 52), bknee=(27, 45), bfoot=(25, 52)),
    ]


ACTIONS = [("idle", A_idle), ("run", A_run), ("attack", A_attack),
           ("block", A_block), ("jump", A_jump)]


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)
    counts = {}
    for name, fn in ACTIONS:
        poses = fn()
        counts[name] = len(poses)
        for i, p in enumerate(poses):
            render(p).save(os.path.join(OUT, f"hero_{name}_{i:02d}.png"))
    print("frames", counts)


if __name__ == "__main__":
    main()

"""Reference-style pass: low forward dash + thick warm slash arc, rendered for review."""
import os

from PIL import Image, ImageDraw, ImageFont

from gen_hero import draw_hero
from pix import new, scale_nn
from rig import pose, sample

FONT = "C:/Windows/Fonts/msyh.ttc"
F_BIG = ImageFont.truetype(FONT, 18)
F_SM = ImageFont.truetype(FONT, 12)


def dash_pose(fwd, lift_f, lift_b, bob, arm):
    """Body pitched hard forward, hips low, SHORT legs (hip 41 -> foot 59)."""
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


def run_keys():
    c = dash_pose(+10, 0, -5, 0, +4)
    p = dash_pose(+4, -2, -2, -1, +2)
    f = dash_pose(-2, -7, -6, -3, -2)
    c2 = dash_pose(-10, -5, 0, 0, -4)
    p2 = dash_pose(-4, -2, -2, -1, -2)
    f2 = dash_pose(+2, -6, -7, -3, +2)
    return [(0.0, c), (0.2, p), (0.36, f), (0.5, c2), (0.7, p2), (0.86, f2), (1.0, c)], 6, True


def slash_keys():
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


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    cell = 64 * 5
    W = 2400
    H = 120 + (cell + 60) + 520
    img = new(W, H)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(20, 17, 26, 255))
    d.text((16, 10), "照实机重做 · 贴地前冲 + 粗彩色刀光", font=F_BIG, fill=(240, 236, 250, 255))

    # --- run row
    d.text((16, 44), "跑步（6 帧）", font=F_BIG, fill=(255, 120, 180, 255))
    keys, n, loop = run_keys()
    for i, j in enumerate(sample(keys, n, loop=loop, kind="smooth")):
        im = draw_hero(j, phase=i / n, speed=1.0, view="side")
        img.alpha_composite(scale_nn(im, 5), (24 + i * (cell + 8), 72))

    # --- slash row: hero swing + the fx sprite composited where the blade is
    y0 = 72 + cell + 60
    d.text((16, y0 - 26), "挥刀（5 帧）+ 刀光", font=F_BIG, fill=(255, 200, 120, 255))
    keys, n, loop = slash_keys()
    frames = sample(keys, n, loop=loop, kind="snap")
    hands = [(33, 21), (33, 21), (52, 30), (51, 37), (33, 21)]
    fx_files = ['fx_slash_00.png', 'fx_slash_01.png', 'fx_slash_02.png']
    fxdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'fx')
    cs = 448
    for i, j in enumerate(frames):
        im = draw_hero(j, phase=i / (n - 1), speed=0.0, view="side")
        if i in (2, 3):
            from PIL import Image as _I
            hx, hy = hands[i]
            base = new(128, 128)
            base.alpha_composite(im, (64 - hx, 64 - hy))
            fx = _I.open(os.path.join(fxdir, fx_files[1 if i == 2 else 2])).convert('RGBA')
            base.alpha_composite(fx, (0, 0))
            im = base
            img.alpha_composite(im.resize((cs, cs), Image.NEAREST), (24 + i * (cs + 12), y0 + 10))
        else:
            big = scale_nn(im, 5)
            img.alpha_composite(big, (24 + i * (cs + 12) + (cs - big.width) // 2,
                                      y0 + 10 + (cs - big.height) // 2))

    out = os.path.join(here, "out", "ref_style.png")
    img.convert("RGB").save(out)
    print("wrote", out, img.size)


if __name__ == "__main__":
    main()

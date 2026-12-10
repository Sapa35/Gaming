"""Render three side-view run proposals for review."""
import os

from PIL import ImageDraw, ImageFont

from gen_hero import draw_hero
from pix import new, scale_nn
from rig import pose, sample

FONT = "C:/Windows/Fonts/msyh.ttc"
F_BIG = ImageFont.truetype(FONT, 18)
F_SM = ImageFont.truetype(FONT, 12)


def side_pose(fwd, lift_f, lift_b, bob, lean, arm):
    """Side-on skeleton: shoulders sit close together, so the body reads in profile."""
    hx = 34 + lean
    hy = 12 + bob
    waist = (33 - 2, 34 + bob)
    lead_x = waist[0] + 4 + int(fwd * 1.5)
    trail_x = waist[0] - 4 + int(-fwd * 1.35)
    return pose(
        head=(hx, hy), neck=(hx, hy + 7),
        sh_b=(hx - 2, hy + 10), sh_f=(hx + 4, hy + 10),
        waist=waist,
        hip_b=(waist[0] - 2, waist[1] + 1), hip_f=(waist[0] + 2, waist[1] + 1),
        knee_f=(waist[0] + 2 + int(fwd * 0.9), 44 + lift_f),
        foot_f=(lead_x, 57 + lift_f),
        knee_b=(waist[0] - 3 + int(-fwd * 0.55), 45 + lift_b),
        foot_b=(trail_x, 56 + lift_b),
        el_b=(hx - 8, hy + 17 + arm), hand_b=(hx - 12 - arm, hy + 21 - arm),
        el_f=(hx + 7, hy + 16 - arm), hand_f=(hx + 10 + arm, hy + 21 + arm),
        tip=(hx + 12 + arm, hy + 31 + arm),
    )


def cycle(params):
    fwd, lean, arm = params["stride"], params["lean"], params["arm"]
    c = side_pose(+fwd, 0, -4, params["bob"], lean, +arm)
    p = side_pose(int(fwd * 0.45), -2, -1, params["bob"] - 1, lean, +arm * 0.4)
    f = side_pose(-2, -7, -5, params["bob"] - 3, lean, -arm * 0.6)
    c2 = side_pose(-fwd, -4, 0, params["bob"], lean, -arm)
    p2 = side_pose(int(-fwd * 0.45), -1, -2, params["bob"] - 1, lean, -arm * 0.4)
    f2 = side_pose(+2, -5, -7, params["bob"] - 3, lean, +arm * 0.6)
    return [(0.0, c), (0.2, p), (0.36, f), (0.5, c2), (0.7, p2), (0.86, f2), (1.0, c)], 6, True


VARIANTS = [
    ("方案 A · 标准侧身冲刺", "身体侧对镜头，前倾约 12°，步幅中等，手臂前后摆",
     dict(stride=13, lean=4, arm=5, bob=0)),
    ("方案 B · 低姿冲锋", "压得更低、前倾约 24°，头压低，步幅短而快，更像贴地冲刺",
     dict(stride=10, lean=10, arm=3, bob=5)),
    ("方案 C · 大步滑步", "身体略直、步幅最大（±18），前腿几乎伸直探出，后腿远远蹬开",
     dict(stride=19, lean=1, arm=7, bob=-2)),
]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    cell = 64 * 5
    rows = len(VARIANTS)
    W = 210 + 6 * (cell + 8)
    H = 40 + rows * (cell + 44)
    img = new(W, H)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=(20, 17, 26, 255))
    d.text((16, 10), "跑步三方案（侧身） · 每行 6 帧", font=F_BIG, fill=(240, 236, 250, 255))
    for r, (title, desc, params) in enumerate(VARIANTS):
        y = 40 + r * (cell + 44)
        d.text((16, y + 6), title, font=F_BIG, fill=(255, 120, 180, 255))
        d.text((16, y + 30), desc[:26], font=F_SM, fill=(150, 145, 170, 255))
        d.text((16, y + 46), desc[26:], font=F_SM, fill=(150, 145, 170, 255))
        keys, n, loop = cycle(params)
        frames = sample(keys, n, loop=loop, kind="smooth")
        for c, j in enumerate(frames):
            im = draw_hero(j, phase=c / n, speed=1.0, view="side")
            img.alpha_composite(scale_nn(im, 5), (210 + c * (cell + 8), y))
    out = os.path.join(here, "out", "run_variants.png")
    img.convert("RGB").save(out)
    print("wrote", out, img.size)


if __name__ == "__main__":
    main()

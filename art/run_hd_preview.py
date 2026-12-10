# -*- coding: utf-8 -*-
"""Render HD (128px) hero frames and a 64 vs 128 comparison strip."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image

import gen_hero as H
import gen_hero_hd as HD
from rig import sample

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def render(action, count=4, zoom=4):
    frames, fps, loop = action()
    poses = sample(frames, count, loop)
    imgs = []
    for i, j in enumerate(poses):
        img = HD.draw(j, phase=i / count, speed=1.0 if count > 1 else 0.0)
        imgs.append(img)
    return imgs


def strip(imgs, path, zoom=3):
    w = 128 * zoom
    sheet = Image.new("RGBA", (w * len(imgs), w), (22, 19, 28, 255))
    for i, im in enumerate(imgs):
        sheet.alpha_composite(im.resize((w, w), Image.NEAREST), (i * w, 0))
    sheet.convert("RGB").save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    strip(render(H.A_idle, 2), os.path.join(OUT, "hd_idle.png"))
    strip(render(H.A_run, 4), os.path.join(OUT, "hd_run.png"))
    strip(render(H.A_attack, 4), os.path.join(OUT, "hd_attack.png"))
    print("ok")

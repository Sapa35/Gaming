# -*- coding: utf-8 -*-
"""Assemble captured in-game frames into a GIF + a contact sheet."""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOTS = os.path.join(ROOT, "game", "shots_single")
OUT = os.path.join(ROOT, "art", "out")

RED = np.array([170, 36, 42])
WINDOW = (330, 250, 1030, 650)   # 固定窗口：主角跑动路径


def hero_center(im):
    a = np.array(im.convert("RGB")).astype(int)
    d = np.abs(a - RED).sum(axis=2)
    ys, xs = np.where(d < 70)
    if len(xs) == 0:
        return im.width // 2, im.height // 2
    return int(xs.mean()), int(ys.mean())


def crop_center(im, cx, cy, size):
    x0 = max(0, min(im.width - size, cx - size // 2))
    y0 = max(0, min(im.height - size, cy - size // 2))
    return im.crop((x0, y0, x0 + size, y0 + size))


def main():
    os.makedirs(OUT, exist_ok=True)
    runs = [f"seq_run_{i}" for i in range(8)]
    attacks = [f"seq_attack_{i}" for i in range(5)]

    frames = []
    for name in runs:
        p = os.path.join(SHOTS, name + ".png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        frames.append(im.crop(WINDOW))

    if frames:
        big = [f.resize((f.width, f.height), Image.LANCZOS) for f in frames]
        big[0].save(os.path.join(OUT, "run_ingame.gif"), save_all=True,
                    append_images=big[1:], duration=90, loop=0, optimize=False)
        w, h = frames[0].size
        sc = 0.42
        sw, sh = int(w * sc), int(h * sc)
        sheet = Image.new("RGB", (sw * len(frames), sh), (18, 16, 24))
        for i, f in enumerate(frames):
            sheet.paste(f.resize((sw, sh), Image.LANCZOS), (i * sw, 0))
        sheet.save(os.path.join(OUT, "run_ingame_sheet.png"))
        print("run frames", len(frames))

    aframes = []
    for name in attacks:
        p = os.path.join(SHOTS, name + ".png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        aframes.append(im.crop(WINDOW))
    if aframes:
        w, h = aframes[0].size
        sc = 0.42
        sw, sh = int(w * sc), int(h * sc)
        sheet = Image.new("RGB", (sw * len(aframes), sh), (18, 16, 24))
        for i, f in enumerate(aframes):
            sheet.paste(f.resize((sw, sh), Image.LANCZOS), (i * sw, 0))
        sheet.save(os.path.join(OUT, "attack_ingame_sheet.png"))
        print("attack frames", len(aframes))


if __name__ == "__main__":
    main()

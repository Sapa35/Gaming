# -*- coding: utf-8 -*-
"""All hero actions rebuilt from the user's reference art, at the ORIGINAL size.

The sprite canvas stays 64x64 (the game draws it at 2x in a 2x-canvas, so the
on-screen size is exactly the old one). Frames are animated by rotating and
shifting body parts of the reference, never by scaling the whole character.
"""
import math
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in")
OUT = os.path.join(HERE, "..", "game", "assets", "sprites")
OUT_ART = os.path.join(HERE, "out")

CANVAS = 64
STAND_H = 58          # 站立角色在 64 画布里的高度（与原版 59 基本一致）
RUN_H = 55            # 跑姿略蹲


def keep_largest(im):
    from collections import deque
    m = np.array(im.split()[3]) > 90
    h, w = m.shape
    seen = np.zeros_like(m, dtype=bool)
    best = []
    for sy in range(0, h, 2):
        for sx in range(0, w, 2):
            if m[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)])
                seen[sy, sx] = True
                pts = []
                while q:
                    y, x = q.popleft()
                    pts.append((y, x))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                if len(pts) > len(best):
                    best = pts
    keep = np.zeros_like(m)
    for (y, x) in best:
        keep[y, x] = True
    out = im.copy()
    out.putalpha(Image.fromarray((keep * 255).astype(np.uint8)))
    return out


def load(name, height):
    im = keep_largest(Image.open(os.path.join(IN, name)).convert("RGBA"))
    w = max(1, round(im.width * height / im.height))
    im = im.resize((w, height), Image.BOX)                 # 面积平均降采样，无振铃
    im = im.filter(ImageFilter.UnsharpMask(radius=1, percent=90, threshold=2))
    return im


def rot(im, deg, about=(0.5, 0.9)):
    """绕指定相对位置旋转（默认绕脚底），保持画布尺寸不变。"""
    big = im.rotate(deg, resample=Image.BICUBIC, center=(im.width * about[0], im.height * about[1]))
    return big


def place(im, dx=0, dy=0, deg=0.0, about=(0.5, 0.95)):
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    layer = Image.new("RGBA", (CANVAS * 3, CANVAS * 3), (0, 0, 0, 0))
    # 放在 3 倍画布的中间格，底部对齐
    x0 = CANVAS + (CANVAS - im.width) // 2
    y0 = CANVAS + (CANVAS - im.height) - 2
    layer.alpha_composite(im, (x0, y0))
    if deg:
        cx = x0 + im.width * about[0]
        cy = y0 + im.height * about[1]
        layer = layer.rotate(deg, resample=Image.BICUBIC, center=(cx, cy))
    crop = layer.crop((CANVAS, CANVAS, CANVAS * 2, CANVAS * 2))
    canvas.alpha_composite(crop, (dx, dy))
    return canvas


def build():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)

    stand = load("ref_char.png", STAND_H)
    runA = load("run_pose_A.png", RUN_H)
    runB = load("run_pose_B.png", RUN_H)

    frames = {}

    # 待机：轻微起伏 + 呼吸倾斜
    frames["idle"] = [
        place(stand, dy=0, deg=0),
        place(stand, dy=-1, deg=1.2),
        place(stand, dy=-2, deg=1.8),
        place(stand, dy=-1, deg=1.0),
    ]

    # 跑步：两张跑姿交替 + 起伏
    frames["run"] = [
        place(runA, dy=0, deg=0),
        place(runB, dy=-1, deg=-1),
        place(runA, dy=-2, deg=-2),
        place(runB, dy=-1, deg=-1),
        place(runA, dy=0, deg=1),
        place(runB, dy=-1, deg=0),
    ]

    # 挥刀：整体前倾 + 回正（以脚为轴）
    frames["attack"] = [
        place(stand, deg=-4),
        place(stand, deg=2, dx=1),
        place(stand, deg=9, dx=3),
        place(stand, deg=5, dx=2),
        place(stand, deg=0, dx=0),
    ]

    # 格挡：后仰 + 略下沉
    frames["block"] = [
        place(stand, deg=-3, dy=0),
        place(stand, deg=-5, dy=1),
        place(stand, deg=-3, dy=0),
    ]

    # 跳跃：整体上下 + 前后倾
    frames["jump"] = [
        place(stand, dy=0, deg=-2),
        place(stand, dy=-3, deg=-5),
        place(stand, dy=-5, deg=-6),
        place(stand, dy=-2, deg=-3),
    ]

    for action, imgs in frames.items():
        for i, im in enumerate(imgs):
            im.save(os.path.join(OUT, f"hero_{action}_{i:02d}.png"))
    print("frames:", {k: len(v) for k, v in frames.items()})
    return frames


if __name__ == "__main__":
    build()

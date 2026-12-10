# -*- coding: utf-8 -*-
"""Hero actions: reference art moved only by whole pixels (no resampling).

Rotation/scale resample the image and make it soft, so every frame except the
attack uses an integer translation only — the pixels stay identical to the
reference and nothing flickers (no "blinking" eyes).

Sprite: 64x64, character 58 tall — the original on-screen size.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in")
OUT = os.path.join(HERE, "..", "game", "assets", "sprites")
OUT_ART = os.path.join(HERE, "out")

CANVAS = 64
STAND_H = 58
RUN_H = 56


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
    im = im.resize((w, height), Image.BOX)
    # 一次性的硬边化：alpha 阈值 + 限色，之后不再重采样
    a = im.split()[3].point(lambda v: 255 if v >= 110 else 0)
    rgb = im.convert("RGB").quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGBA")
    rgb.putalpha(a)
    return rgb


def shift(im, dx=0, dy=0):
    """纯整数平移，不重采样。"""
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x = (CANVAS - im.width) // 2 + int(dx)
    y = CANVAS - im.height - 2 + int(dy)
    canvas.alpha_composite(im, (x, y))
    return canvas


def slash_arc(im, cx, cy, r0, r1, a0, a1, col=(235, 250, 255)):
    d = ImageDraw.Draw(im)
    steps = 24
    for i in range(steps):
        t = i / (steps - 1)
        a = a0 + (a1 - a0) * t
        r = r0 + (r1 - r0) * t
        x = cx + math.cos(a) * r
        y = cy + math.sin(a) * r
        w = 2 if t > 0.3 else 1
        d.ellipse([x - w, y - w, x + w, y + w], fill=col + (255,))
    return im


def build():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)

    stand = load("ref_char.png", STAND_H)
    runA = load("run_pose_A.png", RUN_H)
    runB = load("run_pose_B.png", RUN_H)

    frames = {}

    # 待机：只上下 1px，不旋转（避免眼睛闪动）
    frames["idle"] = [shift(stand, dy=0), shift(stand, dy=-1),
                      shift(stand, dy=-1), shift(stand, dy=0)]

    # 跑步：两张跑姿 + 整数起伏，零重采样 → 保持锐利
    frames["run"] = [shift(runA, dy=0), shift(runB, dy=-1), shift(runA, dy=-2),
                     shift(runB, dy=-1), shift(runA, dy=0), shift(runB, dy=-1)]

    # 挥刀：保留倾斜（快速动作），并叠加刀光弧
    atk = [shift(runB, dy=0), shift(runB, dy=-1), shift(runA, dy=-1),
           shift(runA, dy=0), shift(runB, dy=0)]
    atk[2] = slash_arc(atk[2], 40, 34, 12, 24, -1.15, 0.15)
    atk[3] = slash_arc(atk[3], 38, 38, 10, 20, 0.1, 1.05, (190, 235, 250))
    frames["attack"] = atk

    # 格挡：下压 1px
    frames["block"] = [shift(stand, dy=0), shift(stand, dy=1), shift(stand, dy=0)]

    # 跳跃：整数升降
    frames["jump"] = [shift(stand, dy=0), shift(stand, dy=-2),
                      shift(stand, dy=-4), shift(stand, dy=-1)]

    for action, imgs in frames.items():
        for i, im in enumerate(imgs):
            im.save(os.path.join(OUT, f"hero_{action}_{i:02d}.png"))
    print({k: len(v) for k, v in frames.items()})


if __name__ == "__main__":
    build()

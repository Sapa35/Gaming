# -*- coding: utf-8 -*-
"""All hero actions derived from the user's reference images only.

Design rule: the character must look EXACTLY like the reference art. Nothing is
redrawn and no head is re-proportioned — the whole sprite is the reference, and
frames differ only by small transforms (bob / lean / slight rotate / squash).

Sprite: 64x64 canvas, character height 58 (the original on-screen size).
"""
import os

import numpy as np
from PIL import Image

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
    return im.resize((w, height), Image.BOX)


def frame(im, dx=0, dy=0, deg=0.0, sx=1.0, sy=1.0, shear=0.0):
    """把参考图放进 64 画布，只做轻微变换（默认绕脚底）。"""
    w = max(1, int(im.width * sx))
    h = max(1, int(im.height * sy))
    base = im.resize((w, h), Image.BOX) if (sx != 1.0 or sy != 1.0) else im

    big = Image.new("RGBA", (CANVAS * 3, CANVAS * 3), (0, 0, 0, 0))
    x0 = CANVAS + (CANVAS - base.width) // 2
    y0 = CANVAS + (CANVAS - base.height) - 2
    big.alpha_composite(base, (x0, y0))

    if shear:
        # 水平错切：上身前倾，脚不动
        shifted = big.transform(big.size, Image.AFFINE,
                                (1, shear, -shear * (CANVAS * 2), 0, 1, 0),
                                resample=Image.BICUBIC)
        big = shifted

    if deg:
        cx = x0 + base.width * 0.5
        cy = y0 + base.height * 0.98
        big = big.rotate(deg, resample=Image.BICUBIC, center=(cx, cy))

    crop = big.crop((CANVAS, CANVAS, CANVAS * 2, CANVAS * 2))
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    canvas.alpha_composite(crop, (dx, dy))
    return canvas


def build():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)

    stand = load("ref_char.png", STAND_H)
    runA = load("run_pose_A.png", RUN_H)
    runB = load("run_pose_B.png", RUN_H)

    frames = {}

    # 待机：极轻微起伏与倾斜，形象不变
    frames["idle"] = [
        frame(stand, dy=0, deg=0.0),
        frame(stand, dy=-1, deg=0.8),
        frame(stand, dy=-1, deg=1.2),
        frame(stand, dy=0, deg=0.4),
    ]

    # 跑步：两张跑姿交替 + 起伏（不镜像、不换向）
    frames["run"] = [
        frame(runA, dy=0, deg=0.0),
        frame(runB, dy=-1, deg=-0.8),
        frame(runA, dy=-2, deg=-1.6),
        frame(runB, dy=-1, deg=-0.8),
        frame(runA, dy=0, deg=0.6),
        frame(runB, dy=-1, deg=0.0),
    ]

    # 挥刀：用前冲跑姿做基座，先蓄力后劈出（借参考图中的动势）
    frames["attack"] = [
        frame(runB, deg=-5, dy=0),    # 蓄力后仰
        frame(runB, deg=1, dy=-1),    # 起步
        frame(runA, deg=8, dx=1),     # 跨步劈出
        frame(runA, deg=3, dx=1),     # 跟随
        frame(runB, deg=0, dy=0),     # 收势（仍用跑姿，避免跳形）
    ]

    # 格挡：站姿后压、略下沉
    frames["block"] = [
        frame(stand, deg=-2, dy=0, sy=0.99),
        frame(stand, deg=-4, dy=1, sy=0.97),
        frame(stand, deg=-2, dy=0, sy=0.99),
    ]

    # 跳跃：起跳拉伸 -> 空中 -> 落地压缩
    frames["jump"] = [
        frame(stand, deg=-1, dy=0, sy=0.98),
        frame(stand, deg=-3, dy=-2, sy=1.04),
        frame(stand, deg=-4, dy=-4, sy=1.05),
        frame(stand, deg=-1, dy=0, sy=0.97),
    ]

    for action, imgs in frames.items():
        for i, im in enumerate(imgs):
            im.save(os.path.join(OUT, f"hero_{action}_{i:02d}.png"))
    print({k: len(v) for k, v in frames.items()})


if __name__ == "__main__":
    build()

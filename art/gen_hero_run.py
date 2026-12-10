# -*- coding: utf-8 -*-
"""Run cycle: alternating the two reference poses with a bob — no mirroring,
so the character never flips direction. Replace with a true 4-pose cycle once
an opposite-leg reference is available.
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in")
OUT_ART = os.path.join(HERE, "out")
OUT_DIR = os.path.join(HERE, "..", "game", "assets", "sprites_hd")

CANVAS, HERO_H = 128, 112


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


def load(name):
    im = keep_largest(Image.open(os.path.join(IN, name)).convert("RGBA"))
    s = HERO_H / im.height
    return im.resize((max(1, round(im.width * s)), HERO_H), Image.LANCZOS)


def place(im, dy=0):
    c = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    c.alpha_composite(im, ((CANVAS - im.width) // 2, CANVAS - im.height + dy))
    return c


def main():
    os.makedirs(OUT_ART, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    A = load("run_pose_A.png")
    B = load("run_pose_B.png")

    cycle = [(A, 0), (B, -2), (A, -4), (B, -2), (A, -1), (B, -3)]
    for i, (img, dy) in enumerate(cycle):
        place(img, dy).save(os.path.join(OUT_DIR, f"hero_run_{i:02d}.png"))

    sh = Image.new("RGB", (CANVAS * 6, CANVAS), (18, 16, 24))
    for i, (img, dy) in enumerate(cycle):
        f = place(img, dy)
        bg = Image.new("RGBA", f.size, (18, 16, 24, 255))
        bg.alpha_composite(f)
        sh.paste(bg.convert("RGB"), (i * CANVAS, 0))
    sh.save(os.path.join(OUT_ART, "run_cycle.png"))
    print("run cycle: 2-pose alternate, no mirror")


if __name__ == "__main__":
    main()

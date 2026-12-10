# -*- coding: utf-8 -*-
"""Extract the two run poses with tight background tolerance + hole filling.

The hats are near-black (24,20,34); a loose tolerance classifies them as
background and punches holes through them. Tolerance stays at 12, and any
region enclosed by the silhouette is filled back in.
"""
import os
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "run_ref.png")
OUT = os.path.join(HERE, "in")

BG = np.array([26, 20, 41])
TOL = 12


def flood(free, seeds):
    h, w = free.shape
    seen = np.zeros_like(free, dtype=bool)
    q = deque()
    for (y, x) in seeds:
        if free[y, x] and not seen[y, x]:
            seen[y, x] = True
            q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and free[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def largest_component(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    best = []
    for sy in range(0, h, 2):
        for sx in range(0, w, 2):
            if mask[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)])
                seen[sy, sx] = True
                pts = []
                while q:
                    y, x = q.popleft()
                    pts.append((y, x))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                if len(pts) > len(best):
                    best = pts
    keep = np.zeros_like(mask)
    for (y, x) in best:
        keep[y, x] = True
    return keep


def main():
    im = Image.open(SRC).convert("RGB")
    a = np.array(im).astype(np.int16)
    bg = np.abs(a - BG).sum(axis=2) <= TOL
    fg = ~bg
    fg = np.array(Image.fromarray((fg * 255).astype(np.uint8))
                  .filter(ImageFilter.MedianFilter(3))) > 127

    h, w = fg.shape
    seeds = [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)] + \
            [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]
    outside = flood(~fg, seeds)                 # 外部背景（可从边界到达）
    solid = fg & ~outside
    holes = (~fg) & (~outside)                  # 被包住的空洞（帽子内部）
    alpha = solid | holes
    print("holes filled", int(holes.sum()))

    alpha = np.array(Image.fromarray((alpha * 255).astype(np.uint8))
                     .filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))) > 127
    alpha = alpha | holes
    # 形态学处理可能重新开出小洞，再补一次
    outside2 = flood(~alpha, seeds)
    alpha = alpha | ((~alpha) & (~outside2))

    # 分成左右两个角色
    comps = []
    mask = alpha.copy()
    for _ in range(2):
        keep = largest_component(mask)
        if not keep.any():
            break
        comps.append(keep)
        mask = mask & ~keep
    comps.sort(key=lambda m: np.where(m)[1].min())

    for i, m in enumerate(comps):
        ys, xs = np.where(m)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
        crop = im.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGBA")
        crop.putalpha(Image.fromarray((m[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8)))
        crop.save(os.path.join(OUT, f"run_pose_{'AB'[i]}.png"))
        print(f"pose {'AB'[i]}: {crop.size}, opaque {int(m.sum())}")


if __name__ == "__main__":
    main()

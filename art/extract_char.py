# -*- coding: utf-8 -*-
"""Rebuild the background mask from the checkerboard PATTERN (not colour proximity)."""
import os
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "head_ref.png")
OUT = os.path.join(HERE, "in", "ref_char.png")


def detect_pattern(a):
    h, w, _ = a.shape
    row = a[2]                                   # near the top edge: pure background
    changes = [x for x in range(1, 400) if np.abs(row[x] - row[x - 1]).sum() > 6]
    block = changes[1] - changes[0] if len(changes) > 1 else 10
    phase = changes[0] % (block * 2) if changes else 0
    print("block", block, "phase", phase)
    return block, phase


def expected_bg(shape, c1, c2, block, phase):
    h, w = shape
    xs = (np.arange(w) + phase) // block
    ys = np.arange(h) // block
    grid = (xs[None, :] + ys[:, None]) % 2
    out = np.empty((h, w, 3), dtype=np.int16)
    out[...] = c1
    out[grid == 1] = c2
    return out


def flood(mask, seeds):
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    q = deque()
    for (y, x) in seeds:
        if not mask[y, x] and not seen[y, x]:
            seen[y, x] = True
            q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def main():
    im = Image.open(SRC).convert("RGB")
    a = np.array(im).astype(np.int16)
    h, w, _ = a.shape

    c1 = np.array([32, 28, 42])
    c2 = np.array([40, 36, 50])
    # 紧公差：只认真正落在棋盘格两种色上的像素（帽子是 (8,7,15)，距离 72，安全）
    d1 = np.abs(a - c1).sum(axis=2)
    d2 = np.abs(a - c2).sum(axis=2)
    bg = (d1 <= 12) | (d2 <= 12)

    fg = Image.fromarray(((~bg) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
    fg = np.array(fg) > 127

    seeds = [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)] + \
            [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]
    outside = flood(fg, seeds)
    solid = fg & ~outside

    # 只保留最大的连通块，去掉背景噪点
    hh, ww = solid.shape
    seen = np.zeros_like(solid, dtype=bool)
    best = None
    for sy in range(hh):
        for sx in range(ww):
            if solid[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)])
                seen[sy, sx] = True
                comp = []
                while q:
                    y, x = q.popleft()
                    comp.append((y, x))
                    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        ny, nx = y+dy, x+dx
                        if 0 <= ny < hh and 0 <= nx < ww and solid[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                if best is None or len(comp) > len(best):
                    best = comp
    keep = np.zeros_like(solid, dtype=bool)
    for (y, x) in best:
        keep[y, x] = True
    solid = keep
    holes = (~fg) & (~outside) & keep

    # 用膨胀-腐蚀把噪声吃掉
    solid = np.array(Image.fromarray((solid*255).astype(np.uint8))
                     .filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))) > 127
    alpha = solid | holes
    # 收 1px：切掉与棋盘格混出来的灰边
    alpha = np.array(Image.fromarray((alpha * 255).astype(np.uint8))
                     .filter(ImageFilter.MinFilter(3))) > 127
    alpha = alpha | (np.array(Image.fromarray((alpha * 255).astype(np.uint8))
                              .filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))) > 127)

    ys, xs = np.where(alpha)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    crop = im.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGBA")
    crop.putalpha(Image.fromarray((alpha[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8)))

    px = crop.load()
    for yy in range(crop.height):
        for xx in range(crop.width):
            r, g, b, al = px[xx, yy]
            if al and g > r + 18 and b > r + 14 and r < 120:
                px[xx, yy] = (20, 18, 26, al)

    crop.save(OUT)
    print("character", crop.size, "holes", int(holes.sum()))


if __name__ == "__main__":
    main()

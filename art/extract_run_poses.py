# -*- coding: utf-8 -*-
"""Extract the two run poses from the user's reference sheet (data-driven)."""
import os
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "run_ref.png")
OUT = os.path.join(HERE, "in")


def mask_from_bg(a, bg, tol=42):
    d = np.abs(a.astype(np.int16) - bg.astype(np.int16)).sum(axis=2)
    m = d > tol
    return np.array(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))) > 127


def components(mask, min_px=2000):
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    comps = []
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
                if len(pts) >= min_px:
                    comps.append(pts)
    comps.sort(key=len, reverse=True)
    return comps


def main():
    im = Image.open(SRC).convert("RGB")
    a = np.array(im)
    bg = np.array([26, 20, 41])
    m = mask_from_bg(a, bg)
    comps = components(m)
    print("components:", [len(c) for c in comps[:4]])

    boxes = []
    for c in comps[:2]:
        ys = [p[0] for p in c]
        xs = [p[1] for p in c]
        boxes.append((min(xs), min(ys), max(xs), max(ys)))
    boxes.sort(key=lambda b: b[0])
    print("boxes:", boxes)

    for i, (x0, y0, x1, y1) in enumerate(boxes):
        crop = im.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGBA")
        sub = m[y0:y1 + 1, x0:x1 + 1]
        sub = np.array(Image.fromarray((sub * 255).astype(np.uint8))
                       .filter(ImageFilter.MinFilter(3))) > 127
        crop.putalpha(Image.fromarray((sub * 255).astype(np.uint8)))
        crop.save(os.path.join(OUT, f"run_pose_{'AB'[i]}.png"))
        print(f"pose {'AB'[i]}: {crop.size}")


if __name__ == "__main__":
    main()

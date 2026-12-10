# -*- coding: utf-8 -*-
"""Extract pose frames from the user's run/attack reference sheets.

Sheets are white-background pixel art. Each figure is isolated by connected
components, trimmed, and saved into art/in/poses/.
"""
import os
from collections import deque

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in")
OUT = os.path.join(IN, "poses")


def to_alpha(im, thresh=238):
    """参考图自带 alpha；没有 alpha 时再按白底抠。"""
    rgba = im.convert("RGBA")
    al = np.array(rgba.split()[3])
    if (al < 10).mean() > 0.2:
        return rgba
    a = np.array(im.convert("RGB")).astype(np.int16)
    white = (a[..., 0] > thresh) & (a[..., 1] > thresh) & (a[..., 2] > thresh)
    out = im.convert("RGBA")
    out.putalpha(Image.fromarray(((~white) * 255).astype(np.uint8)))
    return out


def comps(mask, min_px=400):
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for sy in range(0, h):
        for sx in range(0, w):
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
                    out.append(pts)
    return out


def extract(path, tag, min_px=400):
    im = Image.open(path).convert("RGBA")
    rgba = to_alpha(im)
    mask = np.array(rgba.split()[3]) > 100
    parts = comps(mask, min_px)
    boxes = []
    for pts in parts:
        ys = [p[0] for p in pts]
        xs = [p[1] for p in pts]
        boxes.append((min(xs), min(ys), max(xs) + 1, max(ys) + 1, len(pts)))
    boxes.sort(key=lambda b: (b[1] // 300, b[0]))     # 先按行再按列
    print(f"{tag}: {len(boxes)} figures")
    names = []
    for i, (x0, y0, x1, y1, n) in enumerate(boxes):
        crop = rgba.crop((x0, y0, x1, y1))
        p = os.path.join(OUT, f"{tag}_{i:02d}.png")
        crop.save(p)
        names.append((p, crop.size, n))
        print(f"  {i}: {crop.size} px={n}")
    return names


def main():
    os.makedirs(OUT, exist_ok=True)
    run = extract(os.path.join(IN, "ref_run_sheet.png"), "run")
    atk = extract(os.path.join(IN, "ref_attack_sheet.png"), "attack")
    print("done", len(run), len(atk))


if __name__ == "__main__":
    main()

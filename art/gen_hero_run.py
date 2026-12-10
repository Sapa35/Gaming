# -*- coding: utf-8 -*-
"""Run cycle built from the user's two reference poses.

Idea: the two poses give "contact" and "pass". The opposite stride is obtained by
mirroring the lower body around the hip axis — so every frame still comes from the
user's art, nothing is redrawn. A small vertical bob is layered on top.
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in")
OUT_DIR = os.path.join(HERE, "..", "game", "assets", "sprites_hd")
OUT_ART = os.path.join(HERE, "out")

CANVAS = 128
HERO_H = 112


def load(path):
    im = Image.open(path).convert("RGBA")
    im = keep_largest(im)          # 去掉参考图里的速度线碎片
    s = HERO_H / im.height
    return im.resize((max(1, round(im.width * s)), HERO_H), Image.LANCZOS)


def keep_largest(im):
    """只保留最大的连通块。"""
    from collections import deque
    m = np.array(im.split()[3]) > 90
    h, w = m.shape
    seen = np.zeros_like(m, dtype=bool)
    best = []
    for sy in range(0, h, 2):
        for sx in range(0, w, 2):
            if m[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)]); seen[sy, sx] = True; pts = []
                while q:
                    y, x = q.popleft(); pts.append((y, x))
                    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
                        ny, nx = y+dy, x+dx
                        if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; q.append((ny, nx))
                if len(pts) > len(best):
                    best = pts
    keep = np.zeros_like(m)
    for (y, x) in best:
        keep[y, x] = True
    out = im.copy()
    out.putalpha(Image.fromarray((keep * 255).astype(np.uint8)))
    return out


def hip_split(im):
    """Row where the robe ends and the legs begin: the widest gap under the belt."""
    m = np.array(im.split()[3]) > 90
    rows = m.sum(axis=1)
    h = im.height
    # 裙摆最宽处以下、宽度骤减的地方
    band = rows[int(h * 0.45):int(h * 0.85)]
    idx = int(np.argmin(band))
    return int(h * 0.45) + idx


def mirror_lower(im, split):
    """Flip the legs around the hip axis to get the opposite stride."""
    lower = im.crop((0, split, im.width, im.height))
    m = np.array(lower.split()[3]) > 90
    xs = np.where(m.any(axis=0))[0]
    if len(xs) == 0:
        return im
    cx = int(round(xs.mean()))
    flipped = lower.transpose(Image.FLIP_LEFT_RIGHT)
    # 让翻转后的重心回到原位置
    m2 = np.array(flipped.split()[3]) > 90
    xs2 = np.where(m2.any(axis=0))[0]
    if len(xs2) == 0:
        return im
    cx2 = int(round(xs2.mean()))
    out = im.copy()
    out.paste((0, 0, 0, 0), (0, split, im.width, im.height))
    out.alpha_composite(flipped, (cx - cx2, split))
    return out


def place(im, dy=0):
    c = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    c.alpha_composite(im, ((CANVAS - im.width) // 2, CANVAS - im.height + dy))
    return c


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)

    A = load(os.path.join(IN, "run_pose_A.png"))
    B = load(os.path.join(IN, "run_pose_B.png"))
    split = hip_split(A)
    splitB = hip_split(B)
    print("hip split", split, splitB)

    A2 = mirror_lower(A, split)
    B2 = mirror_lower(B, splitB)

    # 6 帧：接触 -> 过渡 -> 反脚接触 -> 过渡 -> 接触(起伏) -> 过渡(起伏)
    cycle = [
        ("contact", A, 0),
        ("pass", B, -2),
        ("contact_opp", A2, 0),
        ("pass_opp", B2, -2),
        ("contact_up", A, -4),
        ("pass_up", B, -5),
    ]

    for i, (name, img, dy) in enumerate(cycle):
        place(img, dy).save(os.path.join(OUT_DIR, f"hero_run_{i:02d}.png"))
        print(f"frame {i}: {name}")

    # comparison sheet: the two references vs the 6 frames
    W = CANVAS * 6 + 20
    sheet = Image.new("RGB", (W, CANVAS * 2), (18, 16, 24))
    for i, (name, img, dy) in enumerate(cycle):
        f = Image.open(os.path.join(OUT_DIR, f"hero_run_{i:02d}.png"))
        bg = Image.new("RGBA", f.size, (18, 16, 24, 255))
        bg.alpha_composite(f)
        sheet.paste(bg.convert("RGB"), (i * (CANVAS + 4), 0))
    sheet.paste(Image.new("RGB", (CANVAS, CANVAS), (18, 16, 24)), (0, CANVAS))
    for j, im in enumerate((A, B)):
        bg = Image.new("RGBA", (CANVAS, CANVAS), (18, 16, 24, 255))
        bg.alpha_composite(place(im), (0, 0))
        sheet.paste(bg.convert("RGB"), (j * (CANVAS + 4), CANVAS))
    sheet.save(os.path.join(OUT_ART, "run_cycle.png"))
    print("sheet ->", os.path.join(OUT_ART, "run_cycle.png"))


if __name__ == "__main__":
    build()

# -*- coding: utf-8 -*-
"""Extract the FULL character from the user's reference and use it verbatim.

No redrawing: the sprite is the user's art, only scaled and given tiny per-frame
transforms (bob / lean / squash) so the game still has motion.
"""
import os
from collections import deque

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "head_ref.png")
OUT_CHAR = os.path.join(HERE, "in", "ref_char.png")
OUT_DIR = os.path.join(HERE, "..", "game", "assets", "sprites_hd")


def frame_variants(char, size=128, hero_h=112):
    """Tiny transforms only — the art itself is untouched."""
    # 参考图是 ~5 倍放大的像素画：先按整数 5 还原到原生分辨率，避免 NEAREST 取点错位
    k = 5
    base = char.resize((max(1, char.width // k), max(1, char.height // k)), Image.NEAREST)
    variants = []

    def place(img, dx=0, dy=0, rot=0.0, sy=1.0, sx=1.0):
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        im = img
        if sx != 1.0 or sy != 1.0:
            im = im.resize((max(1, int(im.width * sx)), max(1, int(im.height * sy))), Image.NEAREST)
        if rot:
            im = im.rotate(rot, resample=Image.NEAREST, expand=True)
        x = (size - im.width) // 2 + dx
        y = size - im.height + dy
        canvas.alpha_composite(im, (x, y))
        return canvas

    # idle: breathing bob (4)
    for i, dy in enumerate((0, 1, 2, 1)):
        variants.append(("idle", i, place(base, dy=-dy)))
    # run: bob + slight lean (6)
    for i, (dy, dx, rot) in enumerate(((0, 0, -2), (1, 1, -1), (2, 2, 0),
                                       (1, 2, 1), (0, 1, 2), (1, 0, 0))):
        variants.append(("run", i, place(base, dx=dx, dy=-dy, rot=rot)))
    # attack: lean into the swing (5)
    for i, (rot, dx, dy) in enumerate(((-1, -1, 0), (2, 2, -1), (5, 4, -2),
                                       (2, 3, -1), (0, 1, 0))):
        variants.append(("attack", i, place(base, dx=dx, dy=dy, rot=rot)))
    # block: slight squash (3)
    for i, sy in enumerate((1.0, 0.985, 1.0)):
        variants.append(("block", i, place(base, sy=sy)))
    # jump: stretch / squash (4)
    for i, (sy, dy) in enumerate(((1.04, -2), (1.0, -1), (0.97, 0), (0.99, 0))):
        variants.append(("jump", i, place(base, sy=sy, dy=dy)))

    return variants


def build():
    os.makedirs(OUT_DIR, exist_ok=True)
    if not os.path.exists(OUT_CHAR):
        raise SystemExit("先运行 art/extract_char.py 生成 ref_char.png")
    char = Image.open(OUT_CHAR).convert("RGBA")
    made = 0
    for action, i, img in frame_variants(char):
        img.save(os.path.join(OUT_DIR, f"hero_{action}_{i:02d}.png"))
        made += 1
    print("frames:", made, "->", OUT_DIR)


if __name__ == "__main__":
    build()

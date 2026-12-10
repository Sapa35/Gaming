# -*- coding: utf-8 -*-
"""Build hero action frames from the user's pose sheets + standing reference.

Scale is matched by HEAD WIDTH (the red mask), not by bounding-box height, so a
crouching run pose does not end up bigger than a standing one.
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "in")
POSES = os.path.join(IN, "poses")
OUT = os.path.join(HERE, "..", "game", "assets", "sprites")

CANVAS = 64
STAND_H = 58

MASK_LO = np.array([120, 10, 20])
MASK_HI = np.array([210, 70, 70])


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


def mask_width(im):
    """头部红色面具的宽度：只在顶部 30% 内找最大的红色连通块。"""
    from collections import deque
    a = np.array(im.convert("RGBA"))
    al = a[..., 3] > 120
    if al.sum() == 0:
        return None
    ys, xs = np.where(al)
    y0, y1 = ys.min(), ys.max()
    cut = y0 + max(8, int((y1 - y0) * 0.30))
    sub = a[y0:cut]
    m = sub[..., 3] > 120
    r, g, b = sub[..., 0].astype(int), sub[..., 1].astype(int), sub[..., 2].astype(int)
    red = m & (r > 110) & (g < 90) & (b < 100)
    if red.sum() < 20:
        return None
    hh, ww = red.shape
    seen = np.zeros_like(red, dtype=bool)
    best = []
    for sy in range(hh):
        for sx in range(ww):
            if red[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)])
                seen[sy, sx] = True
                pts = []
                while q:
                    y, x = q.popleft()
                    pts.append((y, x))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < hh and 0 <= nx < ww and red[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                if len(pts) > len(best):
                    best = pts
    if not best:
        return None
    bx = [p[1] for p in best]
    return int(max(bx) - min(bx) + 1)


def sharpen_quant(im, colors=32):
    a = im.split()[3].point(lambda v: 255 if v >= 110 else 0)
    rgb = im.convert("RGB").quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGBA")
    rgb.putalpha(a)
    return rgb


def place(im, dy=0):
    c = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    c.alpha_composite(im, ((CANVAS - im.width) // 2, CANVAS - im.height - 2 + int(dy)))
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    stand_src = keep_largest(Image.open(os.path.join(IN, "ref_char.png")).convert("RGBA"))
    ref_head = mask_width(stand_src)

    # 站立：按高度 58 缩放，作为基准
    w = max(1, round(stand_src.width * STAND_H / stand_src.height))
    stand = sharpen_quant(stand_src.resize((w, STAND_H), Image.BOX))
    stand_head = mask_width(stand)
    print("stand head px", stand_head, "src head px", ref_head)

    def norm(im, target_head=stand_head):
        # 参考图里的角色面朝左，游戏默认面朝右 -> 水平翻转
        hw = mask_width(im)
        if not hw or not target_head:
            s = STAND_H / im.height
        else:
            s = target_head / hw
        # 夹紧：避免个别姿势测头宽失败导致整体被放大
        s = min(s, 62 / im.width, 60 / im.height)
        s = max(s, 10 / im.width)
        nw = max(1, round(im.width * s))
        nh = max(1, round(im.height * s))
        out = im.resize((nw, nh), Image.BOX).transpose(Image.FLIP_LEFT_RIGHT)
        return sharpen_quant(out)

    frames = {}
    frames["idle"] = [place(stand, 0), place(stand, -1), place(stand, -1), place(stand, 0)]
    frames["block"] = [place(stand, 0), place(stand, 1), place(stand, 0)]
    frames["jump"] = [place(stand, 0), place(stand, -2), place(stand, -4), place(stand, -1)]

    run = []
    for i in range(6):
        p = os.path.join(POSES, f"run_{i:02d}.png")
        if os.path.exists(p):
            run.append(place(norm(Image.open(p).convert("RGBA"))))
    frames["run"] = run

    atk_src = []
    for i in range(3):
        p = os.path.join(POSES, f"attack_{i:02d}.png")
        if os.path.exists(p):
            atk_src.append(norm(Image.open(p).convert("RGBA")))
    # 5 帧：蓄力 -> 蓄力(微移) -> 劈 -> 劈(微移) -> 收势
    atk = []
    if len(atk_src) >= 3:
        atk = [place(atk_src[0]), place(atk_src[0], -1), place(atk_src[1]),
               place(atk_src[1], 1), place(atk_src[2])]
    frames["attack"] = atk

    for action, imgs in frames.items():
        for i, im in enumerate(imgs):
            im.save(os.path.join(OUT, f"hero_{action}_{i:02d}.png"))
    print({k: len(v) for k, v in frames.items()})


if __name__ == "__main__":
    main()

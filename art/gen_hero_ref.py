# -*- coding: utf-8 -*-
"""Procedural hero generator driven by the user's reference sprite.

Pipeline (all code, no hand-drawn assets):
  1. read art/in/head_ref.png, remove the checkerboard background by exact colour match,
  2. try a range of native grids + palette sizes, keep the one with the lowest
     reconstruction error against the source (measured, not eyeballed),
  3. emit the 22 game frames with only tiny transforms,
  4. write a comparison sheet + metrics JSON next to the output.
"""
import json
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "head_ref.png")
OUT_CHAR = os.path.join(HERE, "in", "ref_char.png")
OUT_DIR = os.path.join(HERE, "..", "game", "assets", "sprites_hd")
OUT_ART = os.path.join(HERE, "out")

C1 = np.array([32, 28, 42])
C2 = np.array([40, 36, 50])


# ---------------------------------------------------------------- extraction
def extract():
    im = Image.open(SRC).convert("RGB")
    a = np.array(im).astype(np.int16)

    d1 = np.abs(a - C1).sum(axis=2)
    d2 = np.abs(a - C2).sum(axis=2)
    bg = (d1 <= 12) | (d2 <= 12)

    fg = Image.fromarray(((~bg) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))
    fg = np.array(fg) > 127

    # keep the largest connected component
    h, w = fg.shape
    seen = np.zeros_like(fg, dtype=bool)
    best = []
    from collections import deque
    for sy in range(0, h, 2):
        for sx in range(0, w, 2):
            if fg[sy, sx] and not seen[sy, sx]:
                q = deque([(sy, sx)])
                seen[sy, sx] = True
                comp = []
                while q:
                    y, x = q.popleft()
                    comp.append((y, x))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < h and 0 <= nx < w and fg[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                if len(comp) > len(best):
                    best = comp

    solid = np.zeros_like(fg)
    for (y, x) in best:
        solid[y, x] = True
    solid = np.array(Image.fromarray((solid * 255).astype(np.uint8))
                     .filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))) > 127

    # 补齐被包住的空洞（帽子内部是深色，容易和棋盘格混淆而被挖空）
    from collections import deque as _dq

    def _flood(free, seeds):
        hh, ww = free.shape
        seen2 = np.zeros_like(free, dtype=bool)
        qq = _dq()
        for (sy, sx) in seeds:
            if free[sy, sx] and not seen2[sy, sx]:
                seen2[sy, sx] = True
                qq.append((sy, sx))
        while qq:
            y, x = qq.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < hh and 0 <= nx < ww and free[ny, nx] and not seen2[ny, nx]:
                    seen2[ny, nx] = True
                    qq.append((ny, nx))
        return seen2

    hh, ww = solid.shape
    seeds = [(0, x) for x in range(ww)] + [(hh - 1, x) for x in range(ww)] + \
            [(y, 0) for y in range(hh)] + [(y, ww - 1) for y in range(hh)]
    for _ in range(2):
        outside = _flood(~solid, seeds)
        solid = solid | ((~solid) & (~outside))

    ys, xs = np.where(solid)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    crop = im.crop((x0, y0, x1 + 1, y1 + 1)).convert("RGBA")
    mask = Image.fromarray((solid[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8))
    mask = mask.filter(ImageFilter.MinFilter(3))
    crop.putalpha(mask)

    px = crop.load()
    for yy in range(crop.height):
        for xx in range(crop.width):
            r, g, b, al = px[xx, yy]
            if al and g > r + 18 and b > r + 14 and r < 120:
                px[xx, yy] = (20, 18, 26, al)

    crop.save(OUT_CHAR)
    return crop


# ---------------------------------------------------------------- grid search
def reconstruct(char, height, colors):
    """Downscale to `height`, quantise, upscale back — and report the error."""
    scale = height / char.height
    small = char.resize((max(1, round(char.width * scale)), height), Image.LANCZOS)
    rgb = small.convert("RGB")
    q = rgb.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGBA")
    q.putalpha(small.split()[3])
    back = q.resize(char.size, Image.NEAREST)
    a = np.array(back.convert("RGB")).astype(np.float32)
    b = np.array(char.convert("RGB")).astype(np.float32)
    m = np.array(char.split()[3]) > 127
    err = np.abs(a - b).mean(axis=2)[m]
    return q, float(err.mean()), float((err < 24).mean())


def choose_grid(char):
    best = None
    for height in range(72, 121, 4):   # 上限 120，保证能放进 128 画布
        for colors in (256,):   # 不压色：这张图有细腻渐变，降色反而出橙斑
            q, err, ok = reconstruct(char, height, colors)
            if best is None or err < best["err"]:
                best = {"height": height, "colors": colors, "err": err,
                        "ok_pct": ok, "img": q}
    return best


# ---------------------------------------------------------------- frames
def frames(base, height=None, size=128):
    """base 已经是量化后的成品尺寸，直接使用，不再缩放。"""

    def place(dx=0, dy=0, rot=0.0, sy=1.0):
        im = base
        if sy != 1.0:
            im = im.resize((im.width, max(1, int(im.height * sy))), Image.NEAREST)
        if rot:
            im = im.rotate(rot, resample=Image.NEAREST, expand=True)
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        canvas.alpha_composite(im, ((size - im.width) // 2 + dx, size - im.height + dy))
        return canvas

    out = []
    for i, dy in enumerate((0, 1, 2, 1)):
        out.append(("idle", i, place(dy=-dy)))
    for i, (dy, dx, rot) in enumerate(((0, 0, -2), (1, 1, -1), (2, 2, 0),
                                       (1, 2, 1), (0, 1, 2), (1, 0, 0))):
        out.append(("run", i, place(dx=dx, dy=-dy, rot=rot)))
    for i, (rot, dx, dy) in enumerate(((-1, -1, 0), (2, 2, -1), (5, 4, -2),
                                       (2, 3, -1), (0, 1, 0))):
        out.append(("attack", i, place(dx=dx, dy=dy, rot=rot)))
    for i, sy in enumerate((1.0, 0.985, 1.0)):
        out.append(("block", i, place(sy=sy)))
    for i, (sy, dy) in enumerate(((1.04, -2), (1.0, -1), (0.97, 0), (0.99, 0))):
        out.append(("jump", i, place(sy=sy, dy=dy)))
    return out


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(OUT_ART, exist_ok=True)

    char = Image.open(OUT_CHAR).convert("RGBA") if os.path.exists(OUT_CHAR) else extract()
    if not os.path.exists(OUT_CHAR):
        char.save(OUT_CHAR)

    best = choose_grid(char)
    print(f"chosen grid: height={best['height']} colors={best['colors']} "
          f"err={best['err']:.2f} ok={best['ok_pct']*100:.1f}%")

    made = 0
    for action, i, img in frames(best["img"]):
        img.save(os.path.join(OUT_DIR, f"hero_{action}_{i:02d}.png"))
        made += 1

    # comparison sheet: reference | reconstruction | in-game frame (all on dark bg)
    def on_dark(img, h):
        w = max(1, round(img.width * h / img.height))
        im = img.resize((w, h), Image.NEAREST)
        bg = Image.new("RGBA", im.size, (18, 16, 24, 255))
        bg.alpha_composite(im)
        return bg.convert("RGB")

    H = 420
    p1 = on_dark(char, H)
    p2 = on_dark(best["img"], H)
    frame = Image.open(os.path.join(OUT_DIR, "hero_idle_00.png")).convert("RGBA")
    p3 = on_dark(frame, H)
    sheet = Image.new("RGB", (p1.width + p2.width + p3.width + 40, H), (18, 16, 24))
    x = 0
    for p_ in (p1, p2, p3):
        sheet.paste(p_, (x, 0))
        x += p_.width + 20
    sheet.save(os.path.join(OUT_ART, "hero_compare.png"))

    metrics = {"grid_height": best["height"], "colors": best["colors"],
               "recon_mae": round(best["err"], 2),
               "match_pct": round(best["ok_pct"] * 100, 1),
               "frames": made, "character_px": list(char.size)}
    with open(os.path.join(OUT_ART, "hero_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(json.dumps(metrics, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""Foreground layer: out-of-focus railing + hanging cables, 800x360 transparent.

Wider than the 640 view so it can slide with the player without exposing edges.
"""
import os

from PIL import ImageFilter

from pix import disc, line, new, px, rect

W, H = 800, 360


def build():
    img = new(W, H)

    # --- bottom railing (closest to camera, heavy blur later)
    rect(img, 0, 318, W, 326, (10, 8, 15))
    rect(img, 0, 318, W, 319, (26, 22, 36))
    for x in range(-10, W + 20, 26):
        rect(img, x, 320, x + 5, H, (9, 7, 13))
        px(img, x, 320, (30, 26, 42))
    rect(img, 0, H - 12, W, H, (7, 6, 10))

    # --- hanging cables with paper charms, top corners
    for (cx, sag, col) in ((90, 40, (12, 10, 18)), (560, 26, (13, 11, 19))):
        pts = []
        for i in range(0, 300, 6):
            t = i / 300
            pts.append((cx + i, 6 + sag * (1 - (2 * t - 1) ** 2)))
        for i in range(len(pts) - 1):
            line(img, pts[i], pts[i + 1], col, 2)
        # charm hanging from the cable
        hx, hy = pts[len(pts) // 2]
        line(img, (hx, hy), (hx, hy + 18), (18, 15, 24), 1)
        rect(img, hx - 3, hy + 18, hx + 3, hy + 27, (206, 198, 176))
        px(img, hx, hy + 21, (176, 32, 44))
        px(img, hx, hy + 23, (176, 32, 44))

    # --- left foreground pillar / building corner sliver
    rect(img, -20, 0, 26, H, (11, 9, 16))
    rect(img, 24, 0, 30, H, (18, 14, 24))
    for y in range(0, H, 40):
        rect(img, 2, y, 26, y + 2, (8, 7, 12))

    # --- a lantern silhouette at the very front, out of focus
    lx, ly = 690, 96
    line(img, (lx, 40), (lx, ly), (16, 13, 22), 2)
    rect(img, lx - 9, ly, lx + 9, ly + 22, (28, 20, 26))
    rect(img, lx - 9, ly, lx + 9, ly + 2, (58, 40, 44))
    rect(img, lx - 9, ly + 20, lx + 9, ly + 22, (18, 14, 20))
    rect(img, lx - 6, ly + 4, lx + 6, ly + 18, (150, 74, 58))
    disc(img, lx, ly + 11, 4, (226, 150, 110))

    # depth of field: the foreground must read as "closer than the action"
    img = img.filter(ImageFilter.GaussianBlur(1.4))
    return img


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(here, "game", "assets", "fg_near.png")
    build().save(out)
    print("fg ->", out, os.path.getsize(out))

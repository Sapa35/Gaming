# -*- coding: utf-8 -*-
"""Front-facing Zhong Kui head matching the user's reference (128px sprite)."""
import io
import sys

P = "art/gen_hero_hd.py"
s = io.open(P, encoding="utf-8").read()

start = s.index("def head(img, hx, hy):")
end = s.index("# ---------------------------------------------------------------- assemble")

new = '''def head(img, hx, hy):
    """Front-facing head, per reference:
       black hat + red band + long thin wings, dark-red mask, big yellow eyes,
       angry brows, two fangs, black beard."""
    # ---------- thin wings (展脚) at red-band level
    rect(img, hx - 22, hy - 11, hx - 11, hy - 9, (22, 18, 28))
    rect(img, hx + 11, hy - 11, hx + 22, hy - 9, (22, 18, 28))
    px(img, hx - 22, hy - 11, (52, 44, 66))
    px(img, hx + 21, hy - 11, (52, 44, 66))

    # ---------- hat: flat-top trapezoid + red band
    poly(img, [(hx - 9, hy - 19), (hx + 9, hy - 19), (hx + 10, hy - 12),
               (hx - 10, hy - 12)], (40, 34, 52))
    poly(img, [(hx - 9, hy - 19), (hx + 9, hy - 19), (hx + 9, hy - 17),
               (hx - 9, hy - 17)], (66, 58, 82))
    rect(img, hx - 10, hy - 13, hx + 10, hy - 11, RED)
    rect(img, hx - 10, hy - 12, hx + 10, hy - 12, RED_L)

    # ---------- side horns (small, pointed, red)
    poly(img, [(hx - 10, hy - 10), (hx - 15, hy - 14), (hx - 9, hy - 8)], MASK_D)
    poly(img, [(hx - 10, hy - 10), (hx - 14, hy - 13), (hx - 10, hy - 9)], (186, 62, 58))
    poly(img, [(hx + 10, hy - 10), (hx + 15, hy - 14), (hx + 9, hy - 8)], MASK_D)
    poly(img, [(hx + 10, hy - 10), (hx + 14, hy - 13), (hx + 10, hy - 9)], (160, 48, 48))

    # ---------- mask: rounded top, tapered chin
    mask_pts = [
        (hx - 9, hy - 11), (hx + 9, hy - 11), (hx + 11, hy - 8),
        (hx + 11, hy + 1), (hx + 8, hy + 6), (hx + 4, hy + 9),
        (hx - 4, hy + 9), (hx - 8, hy + 6), (hx - 11, hy + 1),
        (hx - 11, hy - 8),
    ]
    poly(img, mask_pts, MASK)

    # planes: dark temples/jaw, warm centre
    rect(img, hx - 11, hy - 6, hx - 9, hy + 5, MASK_D)
    rect(img, hx + 9, hy - 6, hx + 11, hy + 5, MASK_D)
    rect(img, hx - 6, hy - 10, hx + 6, hy - 8, MASK_L)
    # cheek shading
    rect(img, hx - 8, hy + 3, hx - 6, hy + 6, MASK_D)
    rect(img, hx + 6, hy + 3, hx + 8, hy + 6, MASK_D)

    # ---------- brows: thick, angled down toward the nose
    poly(img, [(hx - 10, hy - 8), (hx - 1, hy - 6), (hx - 1, hy - 4),
               (hx - 10, hy - 6)], INK)
    poly(img, [(hx + 10, hy - 8), (hx + 1, hy - 6), (hx + 1, hy - 4),
               (hx + 10, hy - 6)], INK)

    # ---------- eyes: big, yellow, black pupil, white glint
    for sx in (-1, 1):
        ex = hx + sx * 5
        rect(img, ex - 3, hy - 4, ex + 3, hy + 1, INK)
        rect(img, ex - 3, hy - 3, ex + 3, hy, EYE)
        px(img, ex + sx * 2, hy - 2, INK)
        px(img, ex + sx * 2, hy - 1, INK)
        px(img, ex - sx, hy - 3, (255, 250, 220))

    # ---------- nose (small dark triangle)
    poly(img, [(hx - 1, hy + 1), (hx + 2, hy + 1), (hx, hy + 3)], MASK_D)

    # ---------- mouth: dark slit + two fangs
    rect(img, hx - 4, hy + 4, hx + 4, hy + 6, (20, 12, 18))
    poly(img, [(hx - 4, hy + 4), (hx - 2, hy + 4), (hx - 3, hy + 7)], (246, 242, 232))
    poly(img, [(hx + 2, hy + 4), (hx + 4, hy + 4), (hx + 3, hy + 7)], (246, 242, 232))

    # ---------- beard: wedge around the jaw and under the chin
    poly(img, [(hx - 11, hy + 1), (hx - 8, hy + 8), (hx - 4, hy + 13),
               (hx, hy + 15), (hx + 4, hy + 13), (hx + 8, hy + 8),
               (hx + 11, hy + 1), (hx + 9, hy + 6), (hx + 5, hy + 9),
               (hx, hy + 10), (hx - 5, hy + 9), (hx - 9, hy + 6)], INK)
    # strand highlights
    for dx in (-6, -3, 0, 3, 6):
        px(img, hx + dx, hy + 9, (40, 32, 44))
        px(img, hx + dx, hy + 12, (40, 32, 44))


'''
s = s[:start] + new + s[end:]
io.open(P, "w", encoding="utf-8").write(s)
print("front-facing head installed")

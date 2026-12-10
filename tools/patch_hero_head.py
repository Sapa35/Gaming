# -*- coding: utf-8 -*-
"""Rebuild the profile head with sane vertical proportions (64px budget)."""
import io
import sys

P = "art/gen_hero.py"
s = io.open(P, encoding="utf-8").read()

start = s.index("def zhongkui_side(img, hx, hy):")
end = s.index("def leg(img, hip, knee, foot, front=True):")

new = '''def zhongkui_side(img, hx, hy):
    """Profile head with a strict vertical budget:
       y-11..-9 hat, y-9 brim, y-8..+2 mask, y+2..+8 beard."""
    # --- long wing trailing back (hat tassel)
    rect(img, hx - 15, hy - 9, hx - 7, hy - 8, (22, 18, 28))
    px(img, hx - 15, hy - 9, GOLD)

    # --- hat: crown 2px + red band 1px
    rect(img, hx - 6, hy - 11, hx + 4, hy - 9, (46, 40, 58))
    rect(img, hx - 6, hy - 11, hx + 4, hy - 11, (76, 68, 94))
    rect(img, hx - 6, hy - 10, hx + 4, hy - 10, RED)
    # brim
    rect(img, hx - 7, hy - 9, hx + 6, hy - 9, (28, 24, 36))
    px(img, hx - 7, hy - 9, (56, 48, 70))

    # --- horns: small nubs rising from the mask's top corners
    rect(img, hx - 5, hy - 11, hx - 4, hy - 10, MASK_D)
    px(img, hx - 5, hy - 12, (170, 86, 72))
    rect(img, hx + 3, hy - 11, hx + 4, hy - 10, MASK_D)
    px(img, hx + 4, hy - 12, (150, 70, 60))

    # --- mask shell: 10 rows, tapered jaw
    rows = [(hy - 8, 4, 5), (hy - 7, 5, 5), (hy - 6, 5, 5), (hy - 5, 5, 5),
            (hy - 4, 5, 5), (hy - 3, 5, 5), (hy - 2, 5, 5), (hy - 1, 4, 5),
            (hy, 4, 4), (hy + 1, 3, 4), (hy + 2, 2, 3)]
    for (y, l, r) in rows:
        rect(img, hx - l, y, hx + r, y, MASK)
        px(img, hx - l, y, MASK_L)
        px(img, hx + r, y, MASK_D)

    # planes: light forehead (near side), dark far cheek, bright nose ridge
    rect(img, hx - 4, hy - 8, hx + 3, hy - 7, (214, 76, 66))
    rect(img, hx + 3, hy - 4, hx + 5, hy, (140, 26, 34))
    rect(img, hx - 5, hy - 3, hx - 4, hy + 1, (198, 64, 58))

    # forehead gold filigree
    px(img, hx, hy - 7, GOLD)
    px(img, hx - 1, hy - 6, GOLD_L if "GOLD_L" in globals() else (255, 232, 170))
    px(img, hx + 1, hy - 6, GOLD)

    # brow
    rect(img, hx + 1, hy - 5, hx + 4, hy - 5, INK)

    # eye: 2x2 gold, white core, glows
    rect(img, hx + 2, hy - 4, hx + 4, hy - 3, EYE)
    px(img, hx + 3, hy - 4, (255, 250, 216))
    px(img, hx + 4, hy - 3, (198, 132, 36))

    # nose + fanged mouth
    px(img, hx + 5, hy - 2, MASK)
    px(img, hx + 5, hy - 1, MASK_D)
    rect(img, hx + 1, hy, hx + 4, hy, INK)
    px(img, hx + 4, hy, (244, 240, 230))

    # beard: 5 strands, tapering, over the collar
    strands = [(-4, 5), (-2, 7), (0, 8), (2, 6), (4, 4)]
    for (dx, ln) in strands:
        rect(img, hx + dx, hy + 2, hx + dx + 1, hy + 2 + ln, INK)
    px(img, hx - 5, hy + 1, (34, 28, 38))
    px(img, hx + 5, hy + 1, (34, 28, 38))


'''
s = s[:start] + new + s[end:]
io.open(P, "w", encoding="utf-8").write(s)
print("head rebuilt")

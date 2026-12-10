# -*- coding: utf-8 -*-
"""Replace the HD head with a real profile silhouette (brow, nose, jaw, fangs)."""
import io
import sys

P = "art/gen_hero_hd.py"
s = io.open(P, encoding="utf-8").read()

start = s.index("def head(img, hx, hy):")
end = s.index("# ---------------------------------------------------------------- assemble")

new = '''def head(img, hx, hy):
    """128px profile head: silhouette first, then planes, then features."""
    U2 = U

    # ---------- hat wing (trails back-left)
    rect(img, hx - 16 * U2, hy - 10 * U2, hx - 6 * U2, hy - 8 * U2, (24, 20, 30))
    rect(img, hx - 16 * U2, hy - 10 * U2, hx - 15 * U2, hy - 8 * U2, (54, 46, 68))
    px(img, hx - 16 * U2, hy - 11 * U2, GOLD)

    # ---------- hat: dome + red band + brim
    poly(img, [(hx - 8 * U2, hy - 8 * U2), (hx - 7 * U2, hy - 13 * U2),
               (hx - 2 * U2, hy - 15 * U2), (hx + 4 * U2, hy - 14 * U2),
               (hx + 7 * U2, hy - 9 * U2)], (46, 40, 58))
    poly(img, [(hx - 7 * U2, hy - 13 * U2), (hx - 2 * U2, hy - 15 * U2),
               (hx + 4 * U2, hy - 14 * U2), (hx + 2 * U2, hy - 12 * U2),
               (hx - 3 * U2, hy - 12 * U2)], (78, 70, 96))
    rect(img, hx - 7 * U2, hy - 11 * U2, hx + 6 * U2, hy - 9 * U2, RED)
    rect(img, hx - 7 * U2, hy - 10 * U2, hx + 6 * U2, hy - 10 * U2, RED_L)
    rect(img, hx - 8 * U2, hy - 9 * U2, hx + 7 * U2, hy - 8 * U2, (28, 24, 36))

    # ---------- horns: curved, rising from the mask's top corners
    poly(img, [(hx - 7 * U2, hy - 8 * U2), (hx - 11 * U2, hy - 15 * U2),
               (hx - 6 * U2, hy - 12 * U2), (hx - 3 * U2, hy - 8 * U2)], MASK_D)
    poly(img, [(hx - 7 * U2, hy - 9 * U2), (hx - 10 * U2, hy - 14 * U2),
               (hx - 6 * U2, hy - 11 * U2)], (176, 66, 60))
    px(img, hx - 11 * U2, hy - 15 * U2, (214, 130, 112))
    poly(img, [(hx + 5 * U2, hy - 8 * U2), (hx + 8 * U2, hy - 13 * U2),
               (hx + 7 * U2, hy - 8 * U2)], (88, 12, 22))

    # ---------- mask silhouette (profile, nose to the right)
    face = [
        (hx - 8 * U2, hy - 7 * U2),   # top back
        (hx + 4 * U2, hy - 8 * U2),   # top front
        (hx + 8 * U2, hy - 5 * U2),   # brow ridge
        (hx + 9 * U2, hy - 2 * U2),   # nose bridge
        (hx + 10 * U2, hy),           # nose tip
        (hx + 8 * U2, hy + 1 * U2),   # under nose
        (hx + 9 * U2, hy + 3 * U2),   # lip
        (hx + 6 * U2, hy + 5 * U2),   # chin
        (hx - 1 * U2, hy + 6 * U2),   # jaw
        (hx - 7 * U2, hy + 4 * U2),   # jaw back
        (hx - 9 * U2, hy - 1 * U2),   # cheek back
    ]
    poly(img, face, MASK)

    # planes: light from upper-left, shadow on the far cheek
    poly(img, [(hx - 8 * U2, hy - 7 * U2), (hx + 4 * U2, hy - 8 * U2),
               (hx + 6 * U2, hy - 4 * U2), (hx - 6 * U2, hy - 3 * U2)], MASK_L)
    poly(img, [(hx + 6 * U2, hy - 3 * U2), (hx + 9 * U2, hy - 2 * U2),
               (hx + 8 * U2, hy + 3 * U2), (hx + 5 * U2, hy + 2 * U2)], (206, 66, 58))
    poly(img, [(hx - 9 * U2, hy - 1 * U2), (hx - 3 * U2, hy + 1 * U2),
               (hx - 2 * U2, hy + 6 * U2), (hx - 7 * U2, hy + 4 * U2)], MASK_D)
    # nose highlight
    poly(img, [(hx + 9 * U2, hy - 1 * U2), (hx + 10 * U2, hy),
               (hx + 9 * U2, hy + 1 * U2)], (250, 176, 150))

    # ---------- gold filigree on the forehead
    for (dx, dy, c) in ((-4, -6, GOLD), (-3, -5, GOLD), (-2, -5, GOLD_L),
                        (-3, -4, GOLD), (-1, -4, GOLD), (-4, -4, GOLD_D),
                        (-2, -3, GOLD), (0, -4, GOLD)):
        px(img, hx + dx * U2, hy + dy * U2, c)

    # ---------- brow: thick, angled down toward the nose
    poly(img, [(hx + 1 * U2, hy - 5 * U2), (hx + 8 * U2, hy - 4 * U2),
               (hx + 8 * U2, hy - 3 * U2), (hx + 1 * U2, hy - 4 * U2)], INK)

    # ---------- eye: almond socket + gold iris + glint
    poly(img, [(hx + 2 * U2, hy - 3 * U2), (hx + 7 * U2, hy - 3 * U2),
               (hx + 7 * U2, hy - 1 * U2), (hx + 2 * U2, hy - 2 * U2)], (16, 10, 16))
    poly(img, [(hx + 3 * U2, hy - 3 * U2), (hx + 7 * U2, hy - 3 * U2),
               (hx + 7 * U2, hy - 1 * U2), (hx + 3 * U2, hy - 2 * U2)], EYE)
    px(img, hx + 6 * U2, hy - 3 * U2, (255, 252, 230))
    px(img, hx + 5 * U2, hy - 2 * U2, (206, 140, 40))

    # ---------- mouth: dark slit with three fangs
    poly(img, [(hx + 2 * U2, hy + 3 * U2), (hx + 8 * U2, hy + 2 * U2),
               (hx + 7 * U2, hy + 4 * U2), (hx + 2 * U2, hy + 5 * U2)], (18, 10, 16))
    for k in (2, 4, 6):
        poly(img, [(hx + k * U2, hy + 3 * U2), (hx + (k + 1) * U2, hy + 3 * U2),
                   (hx + k * U2 + U2 // 2, hy + 4 * U2 + U2 // 2)], (246, 242, 232))

    # ---------- beard: layered strands following the jaw
    strands = [(-6, 8), (-4, 11), (-2, 13), (0, 12), (2, 10), (4, 7)]
    for i, (dx, ln) in enumerate(strands):
        x = hx + dx * U2
        w = (3 if i % 2 == 0 else 2)
        poly(img, [(x, hy + 4 * U2), (x + w, hy + 4 * U2),
                   (x + w - 1, hy + ln * U2), (x - 1, hy + ln * U2 - U2)], INK)
    # moustache sweeping back from the lip
    poly(img, [(hx + 2 * U2, hy + 2 * U2), (hx - 4 * U2, hy + 4 * U2),
               (hx - 3 * U2, hy + 5 * U2), (hx + 3 * U2, hy + 3 * U2)], (28, 22, 32))


'''
s = s[:start] + new + s[end:]
io.open(P, "w", encoding="utf-8").write(s)
print("HD head rebuilt with a real silhouette")

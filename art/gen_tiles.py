"""16x16 tileset matching the new street palette (dark surfaces + neon trim)."""
import os

from pix import PAL, line, new, px, rect, scale_nn

TS = 16


def asphalt_top(t):
    rect(t, 0, 0, 15, 15, (30, 28, 44))
    rect(t, 0, 0, 15, 1, (46, 42, 64))
    rect(t, 0, 0, 15, 0, (96, 92, 124))
    rect(t, 0, 2, 15, 2, (22, 20, 32))
    for (x, y) in ((2, 6), (7, 10), (12, 5), (5, 13), (10, 12), (14, 8)):
        px(t, x, y, (38, 35, 52))


def asphalt_fill(t):
    rect(t, 0, 0, 15, 15, (22, 20, 32))
    for (x, y) in ((3, 3), (9, 6), (13, 11), (6, 12)):
        px(t, x, y, (30, 27, 42))


def concrete_top(t):
    rect(t, 0, 0, 15, 15, (38, 36, 52))
    rect(t, 0, 0, 15, 1, (64, 62, 82))
    rect(t, 0, 3, 15, 3, (28, 26, 40))
    for x in (3, 9, 14):
        px(t, x, 7, (30, 28, 42))
    px(t, 7, 11, (30, 28, 42))


def brick(t):
    rect(t, 0, 0, 15, 15, (40, 32, 48))
    for row in range(4):
        y = row * 4
        line(t, (0, y), (15, y), (26, 20, 32), 1)
        off = 4 if row % 2 else 0
        for bx in range(0, 16, 8):
            px(t, (bx + off) % 16, y + 2, (26, 20, 32))
    px(t, 2, 2, (54, 44, 64))
    px(t, 10, 6, (54, 44, 64))


def panel(t):
    rect(t, 0, 0, 15, 15, (34, 32, 48))
    line(t, (4, 0), (4, 15), (22, 20, 32), 1)
    line(t, (11, 0), (11, 15), (22, 20, 32), 1)
    line(t, (5, 0), (5, 15), (46, 44, 64), 1)
    rect(t, 12, 4, 14, 5, (66, 64, 86))


def window_lit(t):
    rect(t, 0, 0, 15, 15, (26, 22, 38))
    rect(t, 2, 2, 13, 13, (18, 14, 28))
    rect(t, 3, 3, 12, 12, (150, 120, 78))
    rect(t, 3, 3, 12, 3, (206, 176, 118))
    line(t, (8, 4), (8, 11), (40, 32, 40), 1)
    line(t, (4, 8), (11, 8), (40, 32, 40), 1)


def window_dark(t):
    rect(t, 0, 0, 15, 15, (26, 22, 38))
    rect(t, 2, 2, 13, 13, (18, 14, 28))
    rect(t, 3, 3, 12, 12, (24, 22, 36))
    line(t, (3, 3), (12, 3), (40, 36, 54), 1)
    line(t, (8, 4), (8, 11), (30, 26, 40), 1)


def neon_pink(t):
    rect(t, 0, 0, 15, 15, (18, 14, 28))
    rect(t, 6, 1, 9, 14, (168, 20, 92))
    rect(t, 7, 1, 8, 14, PAL["pink"])
    rect(t, 7, 1, 7, 14, PAL["pink_l"])


def neon_cyan(t):
    rect(t, 0, 0, 15, 15, (18, 14, 28))
    rect(t, 6, 1, 9, 14, (26, 120, 150))
    rect(t, 7, 1, 8, 14, PAL["cyan"])
    rect(t, 7, 1, 7, 14, PAL["cyan_l"])


def door(t):
    rect(t, 0, 0, 15, 15, (26, 24, 36))
    rect(t, 2, 1, 13, 15, (40, 34, 52))
    rect(t, 3, 2, 12, 6, (26, 22, 36))
    rect(t, 11, 9, 12, 10, (200, 192, 180))
    line(t, (2, 1), (13, 1), (62, 54, 78), 1)
    px(t, 7, 0, PAL["red"])


def vent(t):
    rect(t, 0, 0, 15, 15, (30, 28, 42))
    for y in range(3, 14, 3):
        rect(t, 2, y, 13, y, (16, 14, 22))
        rect(t, 2, y + 1, 13, y + 1, (48, 44, 64))


def pipe_h(t):
    rect(t, 0, 6, 15, 9, (52, 54, 70))
    rect(t, 0, 6, 15, 6, (92, 96, 120))
    rect(t, 0, 9, 15, 9, (32, 34, 48))
    rect(t, 6, 5, 7, 10, (40, 42, 56))


def railing(t):
    rect(t, 0, 3, 15, 4, (80, 84, 108))
    rect(t, 0, 3, 15, 3, (120, 126, 154))
    rect(t, 2, 4, 3, 15, (60, 64, 84))
    rect(t, 12, 4, 13, 15, (60, 64, 84))


def ladder(t):
    rect(t, 3, 0, 4, 15, (70, 72, 94))
    rect(t, 11, 0, 12, 15, (70, 72, 94))
    for y in (3, 8, 13):
        rect(t, 4, y, 11, y, (92, 96, 122))


def lamp(t):
    rect(t, 7, 2, 8, 15, (50, 52, 70))
    rect(t, 4, 1, 11, 2, (62, 64, 84))
    rect(t, 5, 2, 10, 3, (255, 206, 150))
    px(t, 6, 4, (255, 190, 110))
    px(t, 9, 4, (255, 190, 110))


def sign_board(t):
    rect(t, 0, 0, 15, 15, (16, 12, 24))
    rect(t, 1, 2, 14, 12, (30, 22, 40))
    rect(t, 2, 3, 13, 4, PAL["pink"])
    rect(t, 2, 6, 13, 7, (200, 66, 120))
    rect(t, 2, 9, 9, 10, (150, 60, 110))
    rect(t, 1, 12, 14, 13, (44, 32, 56))


TILES = [("asphalt_top", asphalt_top), ("asphalt_fill", asphalt_fill),
         ("concrete_top", concrete_top), ("brick", brick), ("panel", panel),
         ("window_lit", window_lit), ("window_dark", window_dark),
         ("neon_pink", neon_pink), ("neon_cyan", neon_cyan), ("door", door),
         ("vent", vent), ("pipe_h", pipe_h), ("railing", railing),
         ("ladder", ladder), ("lamp", lamp), ("sign_board", sign_board)]

COLS = 8


def build(outdir):
    import os
    os.makedirs(outdir, exist_ok=True)
    rows = (len(TILES) + COLS - 1) // COLS
    sheet = new(COLS * TS, rows * TS)
    for i, (name, fn) in enumerate(TILES):
        tile = new(TS, TS)
        fn(tile)
        sheet.alpha_composite(tile, ((i % COLS) * TS, (i // COLS) * TS))
    sheet.save(os.path.join(outdir, "tileset_16.png"))
    return sheet


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sheet = build(os.path.join(here, "out", "tiles"))
    scale_nn(sheet, 5).save(os.path.join(here, "out", "tileset_preview.png"))
    print("ok")

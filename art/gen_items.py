"""16x16 item icons on a shared 16x16 grid."""
import os

from pix import PAL, add_outline, add_rim, disc, line, new, poly, px, rect, scale_nn

GLASS = (34, 58, 72)
DARK = (24, 20, 34)
DARK_L = (46, 40, 62)


def finish(img):
    img = add_rim(img, PAL["cyan"], "left", 0.30)
    img = add_outline(img, "ink", 1)
    return img


def chronos():
    img = new(16, 16)
    rect(img, 6, 2, 9, 11, GLASS)
    rect(img, 7, 4, 8, 11, PAL["cyan"])
    rect(img, 7, 4, 7, 10, PAL["cyan_l"])
    rect(img, 5, 1, 10, 2, (128, 132, 150))
    rect(img, 7, 0, 8, 0, (176, 180, 198))
    line(img, (7, 12), (7, 14), PAL["steel"], 1)
    px(img, 7, 14, PAL["steel_l"])
    px(img, 6, 12, (110, 114, 132))
    return finish(img)


def cassette():
    img = new(16, 16)
    rect(img, 1, 3, 14, 11, DARK)
    rect(img, 1, 3, 14, 3, DARK_L)
    rect(img, 1, 11, 14, 11, (16, 12, 24))
    rect(img, 4, 5, 11, 7, (10, 8, 16))
    disc(img, 5, 6, 1, PAL["cyan_d"])
    disc(img, 10, 6, 1, PAL["cyan_d"])
    px(img, 5, 6, PAL["cyan_l"])
    px(img, 10, 6, PAL["cyan_l"])
    rect(img, 2, 8, 13, 10, PAL["pink_d"])
    rect(img, 3, 8, 9, 8, PAL["pink"])
    px(img, 2, 4, (96, 90, 112))
    px(img, 13, 4, (96, 90, 112))
    return finish(img)


def keycard():
    img = new(16, 16)
    rect(img, 2, 4, 13, 11, (38, 42, 60))
    rect(img, 2, 4, 13, 5, PAL["pink"])
    rect(img, 2, 4, 13, 4, PAL["pink_l"])
    rect(img, 4, 7, 6, 9, PAL["gold"])
    rect(img, 4, 8, 6, 8, (196, 128, 52))
    rect(img, 8, 7, 11, 7, (150, 156, 180))
    rect(img, 8, 9, 10, 9, (96, 102, 126))
    rect(img, 11, 9, 12, 9, (96, 102, 126))
    px(img, 2, 11, (16, 14, 24))
    return finish(img)


def katana():
    """Daoist straight sword (jian) with a charged edge."""
    img = new(16, 16)
    line(img, (4, 12), (13, 3), (70, 130, 160), 2)
    line(img, (3, 12), (13, 2), PAL["cyan_l"], 1)
    line(img, (4, 13), (12, 5), PAL["steel_l"], 1)
    px(img, 13, 2, (255, 255, 255))
    # guard + grip + pommel
    line(img, (2, 11), (6, 15), PAL["gold"], 1)
    line(img, (1, 15), (3, 13), PAL["wood"], 2)
    px(img, 1, 15, (236, 182, 96))
    # tassel
    px(img, 3, 15, (214, 60, 90))
    px(img, 2, 14, (236, 120, 140))
    # qi spark
    px(img, 8, 7, (255, 255, 255))
    return finish(img)


def pistol():
    img = new(16, 16)
    rect(img, 2, 5, 12, 7, (48, 50, 64))
    rect(img, 2, 5, 12, 5, (76, 80, 102))
    rect(img, 11, 6, 13, 6, (58, 60, 78))
    px(img, 13, 6, (156, 162, 184))
    poly(img, [(7, 8), (10, 8), (9, 12), (7, 11)], (36, 30, 42))
    px(img, 8, 9, (54, 48, 62))
    px(img, 6, 8, (58, 52, 68))
    px(img, 2, 7, (18, 16, 26))
    return finish(img)


def pills():
    img = new(16, 16)
    rect(img, 3, 6, 12, 10, PAL["red"])
    rect(img, 8, 6, 12, 10, (232, 228, 220))
    rect(img, 3, 6, 7, 6, (238, 96, 110))
    rect(img, 3, 10, 7, 10, PAL["red_d"])
    rect(img, 8, 10, 12, 10, (186, 182, 176))
    rect(img, 2, 7, 2, 9, PAL["red"])
    rect(img, 13, 7, 13, 9, (232, 228, 220))
    rect(img, 9, 6, 9, 10, (150, 146, 146))
    px(img, 4, 7, (255, 210, 214))
    return finish(img)


ITEMS = {"chronos": chronos, "cassette": cassette, "keycard": keycard,
         "katana": katana, "pistol": pistol, "pills": pills}


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    made = []
    for name, fn in ITEMS.items():
        img = fn()
        f = os.path.join(outdir, f"icon_{name}.png")
        img.save(f)
        made.append((name, img))
    return made


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    made = build(os.path.join(here, "out", "icons"))
    strip = new(16 * len(made) * 10, 16 * 10)
    for i, (_, im) in enumerate(made):
        strip.alpha_composite(scale_nn(im, 10), (i * 16 * 10, 0))
    strip.save(os.path.join(here, "out", "icon_preview.png"))
    print("ok", len(made))

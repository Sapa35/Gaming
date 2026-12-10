import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pix import new, scale_nn  # noqa: E402

here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, "out")

pairs = [("hero_slash_00.png", "fx_slash_00.png"),
         ("hero_slash_01.png", "fx_slash_01.png"),
         ("hero_slash_02.png", "fx_slash_02.png")]

canvas = new(128 * 3, 128)
for i, (hf, ff) in enumerate(pairs):
    hero = Image.open(os.path.join(out, "sprites", hf)).convert("RGBA")
    fx = Image.open(os.path.join(out, "fx", ff)).convert("RGBA")
    base = new(128, 128)
    # align FX centre with the hand position in the hero frame
    hand = {"hero_slash_00.png": (35, 20), "hero_slash_01.png": (50, 28),
            "hero_slash_02.png": (48, 33)}[hf]
    base.alpha_composite(hero, (64 - hand[0], 64 - hand[1]))
    base.alpha_composite(fx, (0, 0))
    canvas.alpha_composite(base, (i * 128, 0))

canvas = scale_nn(canvas, 3)
bg = new(canvas.width, canvas.height)
from PIL import ImageDraw  # noqa: E402
d = ImageDraw.Draw(bg)
d.rectangle([0, 0, canvas.width, canvas.height], fill=(14, 11, 22, 255))
bg.alpha_composite(canvas)
bg.convert("RGB").save(os.path.join(out, "slash_composite.png"))
print("ok")

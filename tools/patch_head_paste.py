# -*- coding: utf-8 -*-
"""Paste the user's reference head onto the body instead of drawing it."""
import io
import sys

P = "art/gen_hero_hd.py"
s = io.open(P, encoding="utf-8").read()

start = s.index("def head(img, hx, hy):")
end = s.index("# ---------------------------------------------------------------- assemble")

new = '''_REF_CACHE = {}


def _ref_head(width):
    """Load the head cropped from the user's reference sprite, scaled to `width`."""
    key = int(width)
    if key in _REF_CACHE:
        return _REF_CACHE[key]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "in", "ref_head_core.png")
    im = Image.open(path).convert("RGBA")
    h = max(1, round(im.height * width / im.width))
    im = im.resize((int(width), h), Image.LANCZOS)
    _REF_CACHE[key] = im
    return im


def head(img, hx, hy, width=None):
    """Paste the reference head; anchor its chin near the neck joint."""
    w = width or HEAD_W
    hd = _ref_head(w)
    x = hx - hd.width // 2
    y = int(hy + HEAD_DY) - hd.height
    img.alpha_composite(hd, (x, y))


'''
s = s[:start] + new + s[end:]

# imports + tunables
if "from PIL import Image" not in s:
    s = s.replace("from PIL import ImageFilter", "from PIL import Image, ImageFilter")
if "HEAD_W" not in s.split("def head(")[0]:
    s = s.replace("CW = CH = 128", "CW = CH = 128\nHEAD_W = 30        # 参考头缩放后的宽度\nHEAD_DY = 14       # 下巴相对头关节的偏移")

io.open(P, "w", encoding="utf-8").write(s)
print("head pasted from reference (w=%s)" % "HEAD_W")

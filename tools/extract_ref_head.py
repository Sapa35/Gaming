# -*- coding: utf-8 -*-
"""Extract the head from the user's reference sprite (remove baked checkerboard)."""
import io

import numpy as np
from PIL import Image, ImageFilter

SRC = "art/in/head_ref.png"
OUT_HEAD = "art/in/ref_head.png"
OUT_MASK = "art/out/ref_mask_preview.png"

im = Image.open(SRC).convert("RGB")
a = np.array(im).astype(np.int16)
h, w, _ = a.shape

# two checkerboard tones
c1 = np.array([32, 28, 42])
c2 = np.array([40, 36, 50])
d1 = np.abs(a - c1).sum(axis=2)
d2 = np.abs(a - c2).sum(axis=2)
bg = (d1 < 26) | (d2 < 26)

# keep the character: everything not background, then remove bg-connected blobs
fg = ~bg
fg_img = Image.fromarray((fg * 255).astype(np.uint8))
fg_img = fg_img.filter(ImageFilter.MedianFilter(5))
fg = np.array(fg_img) > 127

# flood fill background from the borders through the FALSE region
from collections import deque

visited = np.zeros_like(fg, dtype=bool)
q = deque()
for x in range(w):
    for y in (0, h - 1):
        if not fg[y, x] and not visited[y, x]:
            visited[y, x] = True
            q.append((y, x))
for y in range(h):
    for x in (0, w - 1):
        if not fg[y, x] and not visited[y, x]:
            visited[y, x] = True
            q.append((y, x))
while q:
    y, x = q.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < h and 0 <= nx < w and not fg[ny, nx] and not visited[ny, nx]:
            visited[ny, nx] = True
            q.append((ny, nx))

solid = fg & ~visited          # keep only character-connected foreground
solid_img = Image.fromarray((solid * 255).astype(np.uint8))
solid_img = solid_img.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
solid = np.array(solid_img) > 127

# close interior holes (hat interior, beard gaps) with a light blur+threshold
filled = Image.fromarray((solid * 255).astype(np.uint8))
filled = filled.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
solid = np.array(filled) > 127

rows = solid.sum(axis=1)
top = int(np.argmax(rows > 20))
# neck: narrowest row in the lower half of the head
head_rows = rows[top:top + 340]
neck = top + int(np.argmin(np.where(head_rows > 0, head_rows, 10**6)[120:330]) + 120)

cols = np.where(solid[top:neck].any(axis=0))[0]
left, right = int(cols.min()), int(cols.max())
print("head bbox", left, top, right, neck, "->", right - left, "x", neck - top)

crop = im.crop((left, top, right + 1, neck + 1))
mask = solid[top:neck + 1, left:right + 1]
rgba = crop.convert("RGBA")
rgba.putalpha(Image.fromarray((mask * 255).astype(np.uint8)))
rgba.save(OUT_HEAD)
print("saved", OUT_HEAD, rgba.size)

# preview: head over magenta so holes are obvious
prev = Image.new("RGB", rgba.size, (255, 0, 255))
prev.paste(rgba, (0, 0), rgba)
prev.resize((rgba.width * 2, rgba.height * 2), Image.NEAREST).save(OUT_MASK)
print("preview", OUT_MASK)

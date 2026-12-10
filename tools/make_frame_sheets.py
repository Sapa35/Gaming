# -*- coding: utf-8 -*-
"""Render labeled per-frame sheets for every hero action (4x zoom)."""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPR = os.path.join(ROOT, "game", "assets", "sprites")
OUT = os.path.join(ROOT, "art", "out")

ACTIONS = [
    ("idle", "待机呼吸", 4),
    ("run", "跑步", 6),
    ("attack", "挥刀攻击", 5),
    ("block", "格挡", 3),
    ("jump", "跳跃", 4),
]

SCALE = 5
CELL = 64 * SCALE
PAD = 8
LABEL_H = 22

FONT = "C:/Windows/Fonts/msyh.ttc"


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    title_font = ImageFont.truetype(FONT, 20)
    small = ImageFont.truetype(FONT, 13)

    for key, cn, n in ACTIONS:
        frames = []
        for i in range(n):
            p = os.path.join(SPR, f"hero_{key}_{i:02d}.png")
            if os.path.exists(p):
                frames.append(Image.open(p).convert("RGBA"))
        w = len(frames) * (CELL + PAD) + PAD
        h = CELL + LABEL_H * 2 + PAD
        row = Image.new("RGB", (w, h), (18, 16, 24))
        d = ImageDraw.Draw(row)
        d.text((PAD, 2), f"{cn}  ({key})  {n} 帧", font=title_font, fill=(240, 236, 250))
        for i, f in enumerate(frames):
            x = PAD + i * (CELL + PAD)
            y = LABEL_H
            bg = Image.new("RGBA", f.size, (34, 30, 42, 255))
            bg.alpha_composite(f)
            row.paste(bg.convert("RGB").resize((CELL, CELL), Image.NEAREST), (x, y))
            d.text((x + 4, y + CELL + 2), f"帧 {i + 1}", font=small, fill=(150, 146, 170))
        rows.append(row)

    W = max(r.width for r in rows)
    H = sum(r.height for r in rows)
    sheet = Image.new("RGB", (W, H), (18, 16, 24))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    sheet.save(os.path.join(OUT, "hero_frames_all.png"))
    print("sheet", sheet.size)

    # 每个动作单独一张
    for r, (key, cn, n) in zip(rows, ACTIONS):
        r.save(os.path.join(OUT, f"frames_{key}.png"))
    print("per-action sheets written")


if __name__ == "__main__":
    main()

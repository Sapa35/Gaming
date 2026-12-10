"""把一张插画转成像素风 App 图标（含描边、辉光重建与全套尺寸）。

    python tools/pixelate.py art/in/icon_raw.png --grid 128 --colors 30 \
        --brightness 1.18 --gamma 0.82 --glow 0.9 --zoom 1.12

流程：方形裁切(+可选放大) → 降采样到像素网格 → 提亮/伽马/饱和 → 调色板量化
     → 高光辉光重建 → 1px 深色描边 → 多尺寸导出
"""
import argparse
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter


# 游戏内使用的调色板：深靛蓝 / 青霓虹 / 品红 / 朱红 / 金 / 纸白
GAME_PALETTE = [
    (8, 6, 12), (16, 12, 24), (26, 20, 40), (38, 28, 58), (54, 40, 78),
    (78, 58, 104), (110, 82, 130), (150, 120, 150),
    (30, 120, 150), (60, 200, 224), (140, 240, 250),
    (120, 30, 70), (190, 40, 96), (240, 80, 140), (255, 150, 190),
    (96, 16, 24), (160, 30, 40), (210, 70, 60), (240, 130, 96),
    (150, 100, 40), (210, 160, 70), (250, 210, 130),
    (232, 226, 212), (190, 182, 168), (140, 132, 122), (86, 80, 74),
    (235, 180, 145), (195, 135, 105),
]


def quantize_with_palette(rgb, colors):
    pal = GAME_PALETTE[:colors] if colors <= len(GAME_PALETTE) else GAME_PALETTE
    flat = []
    for c in pal:
        flat.extend(c)
    flat += [0] * (768 - len(flat))
    pal_img = Image.new("P", (1, 1))
    pal_img.putpalette(flat)
    return rgb.quantize(palette=pal_img, dither=Image.NONE)


def square_crop(im, focus=(0.5, 0.45), zoom=1.0):
    w, h = im.size
    side = min(w, h)
    cx, cy = int(w * focus[0]), int(h * focus[1])
    left = max(0, min(w - side, cx - side // 2))
    top = max(0, min(h - side, cy - side // 2))
    im = im.crop((left, top, left + side, top + side))
    if zoom > 1.0:
        side2 = int(side / zoom)
        cx2, cy2 = int(side * focus[0]), int(side * focus[1])
        left = max(0, min(side - side2, cx2 - side2 // 2))
        top = max(0, min(side - side2, cy2 - side2 // 2))
        im = im.crop((left, top, left + side2, top + side2))
    return im


def add_outline(im, color=(10, 8, 14), width=1):
    alpha = im.split()[3]
    grown = alpha.filter(ImageFilter.MaxFilter(width * 2 + 1))
    edge = ImageChops.subtract(grown, alpha)
    out = Image.new("RGBA", im.size, color + (0,))
    out.putalpha(edge)
    out.alpha_composite(im)
    return out


def gamma_boost(im, gamma):
    if gamma == 1.0:
        return im
    lut = [min(255, int(255 * ((i / 255) ** gamma))) for i in range(256)]
    return im.point(lut * 3)


def add_glow(px, threshold=190, radius=3.0, strength=0.9):
    """把高光（眼睛、霓虹）糊一层加色辉光，避免量化后发光消失。"""
    arr = np.asarray(px.convert("RGB")).astype(np.float32)
    lum = arr.max(axis=2)
    mask = (lum >= threshold).astype(np.float32)[..., None]
    src = (arr * mask).astype(np.uint8)
    glow = np.asarray(Image.fromarray(src).filter(
        ImageFilter.GaussianBlur(radius))).astype(np.float32)
    out = 255 - (255 - arr) * (255 - glow * strength) / 255
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    res.putalpha(px.split()[3])
    return res


def pixelate(src, grid, colors, outline=True, saturation=1.12, contrast=1.08,
             brightness=1.0, gamma=1.0, glow=0.0, zoom=1.0, focus=(0.5, 0.45),
             preblur=0.0, glow_threshold=225, use_palette=False, median=0):
    im = Image.open(src).convert("RGBA")
    im = square_crop(im, focus, zoom)
    small = im.resize((grid, grid), Image.LANCZOS)
    if preblur > 0:
        small = small.filter(ImageFilter.GaussianBlur(preblur))
    if median >= 3:
        small = small.filter(ImageFilter.MedianFilter(size=median))

    rgb = small.convert("RGB")
    if brightness != 1.0:
        rgb = ImageEnhance.Brightness(rgb).enhance(brightness)
    rgb = gamma_boost(rgb, gamma)
    if saturation != 1.0:
        rgb = ImageEnhance.Color(rgb).enhance(saturation)
    if contrast != 1.0:
        rgb = ImageEnhance.Contrast(rgb).enhance(contrast)

    if colors >= 256:
        pixel = rgb.convert("RGBA")          # 不量化：保留插画色彩的高分辨率像素画
    elif use_palette:
        q = quantize_with_palette(rgb, colors)
        pixel = q.convert("RGBA")
    else:
        q = rgb.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE)
        pixel = q.convert("RGBA")

    # 原图有透明区域时保留
    if im.getextrema()[3][0] < 250:
        a = im.resize((grid, grid), Image.LANCZOS).split()[3].point(lambda v: 255 if v > 110 else 0)
        pixel.putalpha(a)

    if glow > 0:
        pixel = add_glow(pixel, threshold=glow_threshold, strength=glow, radius=2.0)
    if outline:
        pixel = add_outline(pixel)
    return pixel


def export(pixel, outdir, upscale=8):
    os.makedirs(outdir, exist_ok=True)
    big = pixel.resize((pixel.width * upscale, pixel.height * upscale), Image.NEAREST)
    if big.width != 1024:
        big = big.resize((1024, 1024), Image.LANCZOS)
    big.save(os.path.join(outdir, "icon_1024.png"))

    for s in (512, 256, 128, 64, 32):
        big.resize((s, s), Image.LANCZOS).save(os.path.join(outdir, f"icon_{s}.png"))

    big.resize((256, 256), Image.LANCZOS).save(
        os.path.join(outdir, "favicon.ico"),
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    return sorted(os.listdir(outdir))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--grid", type=int, default=160)
    ap.add_argument("--colors", type=int, default=28)
    ap.add_argument("--out", default="art/out/icon_v3")
    ap.add_argument("--no-outline", action="store_true")
    ap.add_argument("--saturation", type=float, default=1.12)
    ap.add_argument("--contrast", type=float, default=1.08)
    ap.add_argument("--brightness", type=float, default=1.0)
    ap.add_argument("--gamma", type=float, default=1.0, help="<1 提亮暗部")
    ap.add_argument("--glow", type=float, default=0.0, help="高光辉光强度 0~1.5")
    ap.add_argument("--zoom", type=float, default=1.0, help="裁切放大，1.12 约等于贴近脸")
    ap.add_argument("--focus-x", type=float, default=0.5)
    ap.add_argument("--focus-y", type=float, default=0.45)
    ap.add_argument("--preblur", type=float, default=0.0, help="量化前轻微模糊，去掉颗粒噪点")
    ap.add_argument("--glow-threshold", type=float, default=225)
    ap.add_argument("--palette", action="store_true", help="使用游戏限定调色板")
    ap.add_argument("--median", type=int, default=0, help="中值滤波尺寸 3/5，去噪更像手绘")
    a = ap.parse_args()

    px = pixelate(a.src, a.grid, a.colors, not a.no_outline, a.saturation, a.contrast,
                  a.brightness, a.gamma, a.glow, a.zoom, (a.focus_x, a.focus_y),
                  a.preblur, a.glow_threshold, a.palette, a.median)
    os.makedirs(a.out, exist_ok=True)
    px.save(os.path.join(a.out, f"pixel_{a.grid}.png"))
    files = export(px, a.out)
    print(f"grid={a.grid} colors={a.colors} glow={a.glow} -> {a.out}")
    print("files:", files)


if __name__ == "__main__":
    main()

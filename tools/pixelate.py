"""把一张插画转成像素风 App 图标（含描边与全套尺寸）。

    python tools/pixelate.py art/in/icon_raw.png --grid 160 --colors 28 --out art/out/icon_v3

流程：方形裁切 → 降采样到像素网格 → 调色板量化 → 1px 深色描边 → 多尺寸导出。
"""
import argparse
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def square_crop(im, focus=(0.5, 0.45)):
    """居中裁成方图，focus 控制裁切中心（0~1）。"""
    w, h = im.size
    side = min(w, h)
    cx, cy = int(w * focus[0]), int(h * focus[1])
    left = max(0, min(w - side, cx - side // 2))
    top = max(0, min(h - side, cy - side // 2))
    return im.crop((left, top, left + side, top + side))


def add_outline(im, color=(10, 8, 14), width=1):
    """给不透明区域外扩一圈深色描边（像素画的标准做法）。"""
    alpha = im.split()[3]
    grown = alpha.filter(ImageFilter.MaxFilter(width * 2 + 1))
    edge = ImageChops.subtract(grown, alpha)
    out = Image.new("RGBA", im.size, color + (0,))
    out.putalpha(edge)
    out.alpha_composite(im)
    return out


def pixelate(src, grid, colors, outline=True, saturation=1.12, contrast=1.08):
    im = Image.open(src).convert("RGBA")
    im = square_crop(im)
    small = im.resize((grid, grid), Image.LANCZOS)

    # 提饱和 / 提对比，抵消降采样后的发灰
    rgb = small.convert("RGB")
    if saturation != 1.0 or contrast != 1.0:
        from PIL import ImageEnhance
        rgb = ImageEnhance.Color(rgb).enhance(saturation)
        rgb = ImageEnhance.Contrast(rgb).enhance(contrast)

    # 中位切分量化：强制压到有限调色板，形成像素画色彩
    q = rgb.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE)
    pixel = q.convert("RGBA")

    # 保留原图 alpha（抠图后仍透明）
    if im.getextrema()[3][0] < 250:
        a = im.resize((grid, grid), Image.LANCZOS).split()[3].point(lambda v: 255 if v > 110 else 0)
        pixel.putalpha(a)

    if outline:
        pixel = add_outline(pixel)
    return pixel


def export(pixel, outdir, upscale=8):
    os.makedirs(outdir, exist_ok=True)
    big = pixel.resize((pixel.width * upscale, pixel.height * upscale), Image.NEAREST)
    big = big.resize((1024, 1024), Image.LANCZOS) if big.width != 1024 else big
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
    ap.add_argument("--grid", type=int, default=160, help="像素网格边长，越小越像素")
    ap.add_argument("--colors", type=int, default=28, help="调色板色数 8~64")
    ap.add_argument("--out", default="art/out/icon_v3")
    ap.add_argument("--no-outline", action="store_true")
    ap.add_argument("--saturation", type=float, default=1.12)
    ap.add_argument("--contrast", type=float, default=1.08)
    a = ap.parse_args()

    px = pixelate(a.src, a.grid, a.colors, not a.no_outline, a.saturation, a.contrast)
    os.makedirs(a.out, exist_ok=True)
    px.save(os.path.join(a.out, f"pixel_{a.grid}.png"))
    files = export(px, a.out)
    print(f"grid={a.grid} colors={a.colors} -> {a.out}")
    print("files:", files)


if __name__ == "__main__":
    main()

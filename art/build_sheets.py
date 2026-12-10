"""Annotated frame cards + contact sheets (Chinese captions on every frame)."""
import os

from PIL import Image, ImageDraw, ImageFont

from pix import new, scale_nn

FONT = "C:/Windows/Fonts/msyh.ttc"
F_TINY = ImageFont.truetype(FONT, 11)
F_SM = ImageFont.truetype(FONT, 12)
F_MID = ImageFont.truetype(FONT, 15)
F_BIG = ImageFont.truetype(FONT, 22)

DARK = (22, 20, 30, 255)
DARK2 = (30, 27, 39, 255)
TXT = (226, 222, 236, 255)
DIM = (146, 141, 166, 255)
PINK = (255, 96, 164, 255)
CYAN = (110, 230, 245, 255)
GOLD = (240, 200, 120, 255)


def card(spr, text, scale=2, bar=34, accent=CYAN):
    """One frame centred in a card with a Chinese caption strip underneath."""
    D0 = ImageDraw.Draw(new(4, 4))
    tw = D0.textlength(text, font=F_SM)
    w = max(spr.width * scale + 16, int(tw) + 20)
    h = spr.height * scale + bar
    out = new(w, h)
    D = ImageDraw.Draw(out)
    D.rectangle([0, 0, w, h], fill=DARK)
    ox = (w - spr.width * scale) // 2
    for y in range(0, spr.height * scale, 8):
        for x in range(ox, ox + spr.width * scale, 8):
            if ((x // 8) + (y // 8)) % 2:
                D.rectangle([x, y, x + 7, y + 7], fill=(32, 29, 42, 255))
    out.alpha_composite(scale_nn(spr, scale), (ox, 0))
    D.rectangle([0, h - bar, w, h], fill=DARK2)
    D.line([0, h - bar, w, h - bar], fill=accent, width=1)
    D.text(((w - tw) / 2, h - bar + 6), text, font=F_SM, fill=TXT)
    return out


def row_sheet(title, subtitle, rows, cols_hint=6, scale=3, accent=CYAN):
    """rows: [(left_label, [card...])]"""
    cellw = max(c.width for _, cards in rows for c in cards)
    cellh = max(c.height for _, cards in rows for c in cards)
    left = 168
    ncol = max(len(c) for _, c in rows)
    W = left + ncol * (cellw + 12) + 20
    H = 96 + len(rows) * (cellh + 20)
    out = new(W, H)
    D = ImageDraw.Draw(out)
    D.rectangle([0, 0, W, H], fill=DARK)
    D.text((28, 22), title, font=F_BIG, fill=(240, 236, 250, 255))
    D.text((28, 52), subtitle, font=F_TINY, fill=DIM)
    D.line([28, 78, W - 28, 78], fill=(48, 43, 64, 255))
    for r, (label, cards) in enumerate(rows):
        y = 92 + r * (cellh + 20)
        D.text((28, y + 8), label, font=F_MID, fill=accent)
        for c, cardimg in enumerate(cards):
            x = left + c * (cellw + 12)
            out.alpha_composite(cardimg, (x, y))
    return out


def build_cards(hero, robots, ann_dir):
    """Write annotated PNGs and return the card lists per action."""
    os.makedirs(ann_dir, exist_ok=True)
    hero_cards, robot_cards = {}, {}
    for m in hero:
        loop = m["action"] in ("idle", "run")
        text = f"道士 · {m['cn']} · 第{m['frame']}/{m['total']}帧" + ("（循环）" if loop else "")
        c = card(m["img"], text, scale=2)
        c.save(os.path.join(ann_dir, m["file"].replace(".png", "_标注.png")))
        hero_cards.setdefault(m["action"], []).append(c)
    for m in robots:
        loop = m["action"] in ("idle", "walk")
        text = f"{m['label'].split(' · ')[0]} · {m['cn']} · 第{m['frame']}/{m['total']}帧" + ("（循环）" if loop else "")
        c = card(m["img"], text, scale=2)
        c.save(os.path.join(ann_dir, m["file"].replace(".png", "_标注.png")))
        robot_cards.setdefault(m["kind"], {}).setdefault(m["action"], []).append(c)
    return hero_cards, robot_cards


def sheet_hero(hero_cards, order, outpath):
    rows = [(f"{cn}  {key}", hero_cards[key]) for key, cn in order]
    img = row_sheet("男主 · 赛博道士（钟馗面具）",
                    "64x64 · 每个动作逐帧 · 帧下方为中文标注 · PPU 16 · pivot 底边居中",
                    rows, scale=3, accent=CYAN)
    img.save(outpath)
    return img


def sheet_robot(kind, label, cards, order, outpath, accent=PINK):
    rows = [(f"{cn}  {key}", cards[key]) for key, cn in order]
    img = row_sheet(f"敌人 · {label}",
                    "64x64 · 每个动作逐帧 · 帧下方为中文标注",
                    rows, scale=3, accent=accent)
    img.save(outpath)
    return img


def manifest(hero, robots, path):
    lines = ["# 逐帧说明表（中文）", "",
             "> 每张图下方也直接印有相同的说明。文件名规则：`对象_动作_序号.png`。", "",
             "## 男主 · 赛博道士", "",
             "| 动作 | 帧序号 | 说明 | 循环 | 文件 |",
             "| --- | --- | --- | --- | --- |"]
    cn_action = {"idle": "待机呼吸", "run": "跑步", "attack": "挥剑攻击",
                 "block": "格挡", "jump": "跳跃"}
    for m in hero:
        loop = "是" if m["action"] in ("idle", "run") else "否"
        lines.append(f"| {cn_action[m['action']]} | 第{m['frame']}/{m['total']}帧 | "
                     f"{m['cn']}第{m['frame']}帧 | {loop} | `sprites/{m['file']}` |")
    lines += ["", "## 敌人 · 机器人", "",
              "| 单位 | 动作 | 帧序号 | 说明 | 循环 | 文件 |",
              "| --- | --- | --- | --- | --- | --- |"]
    for m in robots:
        loop = "是" if m["action"] in ("idle", "walk") else "否"
        lines.append(f"| {m['label']} | {m['cn']} | 第{m['frame']}/{m['total']}帧 | "
                     f"{m['label'].split(' · ')[0]}{m['cn']}第{m['frame']}帧 | {loop} | "
                     f"`sprites/{m['file']}` |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

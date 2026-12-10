"""Build pack v0.3: chibi white-robed Taoist hero + detailed robots + full action sets."""
import os
import zipfile

from PIL import Image, ImageDraw, ImageFont

import build_sheets as BS
import gen_fx
import gen_hero
import gen_items
import gen_robots
import gen_tiles
import gen_world
from pix import new, scale_nn

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
PACK = os.path.join(HERE, "..", "taoist_pixel_pack_v03")

F_TITLE = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 24)
F_SEC = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)
F_SM = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 12)
F_TINY = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 11)

DARK = (22, 20, 30, 255)
TXT = (226, 222, 236, 255)
DIM = (146, 141, 166, 255)
PINK = (255, 96, 164, 255)
CYAN = (110, 230, 245, 255)

HERO_ORDER = [("idle", "待机呼吸"), ("run", "跑步"), ("attack", "挥剑攻击"),
              ("block", "格挡"), ("jump", "跳跃")]
ROBOT_ORDER = [("idle", "待机"), ("walk", "移动"), ("attack", "攻击"),
               ("guard", "防御"), ("jump", "跳跃")]


def overview(hero, robots, icons, path):
    W, H = 1400, 780
    img = new(W, H)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=DARK)
    d.text((30, 20), "赛博道士 · 像素资源包 v0.3", font=F_TITLE, fill=(240, 236, 250, 255))
    d.text((30, 50), "Q 版白袍道士 + 钟馗面具 / 4 种机器人 / 全动作逐帧 / 中文标注",
           font=F_TINY, fill=DIM)
    d.line([30, 74, W - 30, 74], fill=(48, 43, 64, 255))

    def label(x, y, s, col=TXT, f=F_SM):
        d.text((x, y), s, font=f, fill=col)

    label(30, 88, "男主 · 5 个动作（待机/跑步/攻击/格挡/跳跃，共 22 帧）", PINK, F_SEC)
    idle = [m for m in hero if m["action"] == "idle"]
    x = 30
    for m in idle:
        img.alpha_composite(scale_nn(m["img"], 2), (x, 116))
        label(x, 250, f"待机 第{m['frame']}/{m['total']}帧", DIM, F_TINY)
        x += 140
    for act, cn, idx in (("run", "跑步", 1), ("attack", "攻击", 2),
                         ("block", "格挡", 0), ("jump", "跳跃", 1)):
        m = [q for q in hero if q["action"] == act][idx]
        img.alpha_composite(scale_nn(m["img"], 2), (x, 116))
        label(x, 250, f"{cn} 第{m['frame']}/{m['total']}帧", DIM, F_TINY)
        x += 140

    label(30, 292, "敌人 · 4 种机器人（每种 5 个动作，共 72 帧）", PINK, F_SEC)
    x = 30
    for kind in ("reaper", "brute", "sniper", "drone"):
        m = [q for q in robots if q["kind"] == kind and q["action"] == "idle"][0]
        img.alpha_composite(scale_nn(m["img"], 2), (x, 320))
        label(x, 454, m["label"].split(" · ")[0], TXT, F_SM)
        label(x, 470, m["label"].split(" · ")[1], DIM, F_TINY)
        x += 150

    label(30, 512, "道具 16x16", PINK, F_SEC)
    x = 30
    for name, im in icons:
        img.alpha_composite(scale_nn(im, 5), (x, 540))
        label(x, 624, name, DIM, F_TINY)
        x += 100

    label(700, 512, "调色板", PINK, F_SEC)
    pal = [("白袍", "#E8E2D6"), ("袍阴影", "#BAB2A6"), ("朱红", "#AE202E"),
           ("金", "#E8B860"), ("青霓虹", "#40DEEE"), ("品红", "#FF4A9C"),
           ("装甲", "#525A6C"), ("装甲暗", "#2A2E3C"), ("符纸", "#EEE6D0")]
    for i, (n, hx) in enumerate(pal):
        cx = 700 + (i % 3) * 220
        cy = 542 + (i // 3) * 52
        c = tuple(int(hx[j:j + 2], 16) for j in (1, 3, 5))
        d.rectangle([cx, cy, cx + 26, cy + 20], fill=c + (255,), outline=(90, 84, 112, 255))
        d.text((cx + 32, cy + 1), n, font=F_SM, fill=TXT)
        d.text((cx + 32, cy + 15), hx, font=F_TINY, fill=DIM)
    img.save(path)
    return img


def fx_sheet(fx, hero, path):
    W, H = 1400, 760
    img = new(W, H)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=DARK)
    d.text((30, 20), "挥刀特效 · 弓形光刃 + 符纸飞散", font=F_TITLE, fill=(240, 236, 250, 255))
    d.text((30, 50), "128x128 / 3 帧 / 独立 SpriteRenderer / Additive + Bloom", font=F_TINY, fill=DIM)
    d.line([30, 74, W - 30, 74], fill=(48, 43, 64, 255))
    x = 30
    for name, im in fx:
        big = scale_nn(im, 2)
        img.alpha_composite(big, (x, 96))
        d.text((x, 356), name, font=F_TINY, fill=DIM)
        x += 290

    d.text((930, 96), "合成顺序（Unity）", font=F_SEC, fill=CYAN)
    tips = ["出刀帧：hero_attack_02 起播 FX", "FX 中心挂到剑柄空物体",
            "材质 Sprites/Additive", "Sorting Order 高于角色 1",
            "命中帧：顿帧 0.06s + 抖动", "FX 用 Bilinear 过滤"]
    for i, t in enumerate(tips):
        d.text((930, 126 + i * 22), "· " + t, font=F_SM, fill=DIM)

    d.text((30, 386), "实际观感（角色 + 特效合成）", font=F_SEC, fill=PINK)
    m = [q for q in hero if q["action"] == "attack"][2]
    hand = (50, 30)
    base = new(128, 128)
    base.alpha_composite(m["img"], (64 - hand[0], 64 - hand[1]))
    base.alpha_composite(fx[1][1], (0, 0))
    img.alpha_composite(scale_nn(base, 3), (30, 418))
    img.save(path)
    return img


def world_sheet(tileset, level, path):
    W, H = 1400, 900
    img = new(W, H)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, H], fill=DARK)
    d.text((30, 20), "场景 · 赛博神社街道", font=F_TITLE, fill=(240, 236, 250, 255))
    d.text((30, 50), "16px tiles / 640x360 关卡切片 / 多层视差 / 湿地反射", font=F_TINY, fill=DIM)
    d.line([30, 74, W - 30, 74], fill=(48, 43, 64, 255))

    big = scale_nn(tileset, 4)
    plate = Image.new("RGBA", big.size, (58, 56, 70, 255))
    plate.alpha_composite(big)
    img.alpha_composite(plate, (30, 96))
    for i in range(len(gen_tiles.TILES)):
        gx = 30 + (i % 8) * 64
        gy = 96 + (i // 8) * 64
        d.rectangle([gx, gy, gx + 63, gy + 63], outline=(94, 88, 120, 255))
    for i, (name, _) in enumerate(gen_tiles.TILES):
        cx = 600 + (i % 2) * 250
        cy = 100 + (i // 2) * 22
        d.text((cx, cy), f"{i:02d}  {name}", font=F_SM, fill=TXT)

    d.text((30, 246), "关卡切片 640x360", font=F_SEC, fill=PINK)
    img.alpha_composite(level, (30, 276))
    d.rectangle([30, 276, 30 + level.width, 276 + level.height], outline=(70, 62, 96, 255))
    d.text((690, 280), "分层与视差", font=F_SEC, fill=CYAN)
    for i, t in enumerate(["天空 + 雾带            0.10x",
                           "远景楼群（压暗）      0.25x",
                           "中景建筑 + 霓虹       0.50x",
                           "道观门楼（焦点）      0.70x",
                           "街道 / 地面           1.00x",
                           "前景栏杆 + 雨         1.20x"]):
        d.text((690, 312 + i * 22), t, font=F_SM, fill=DIM)
    img.save(path)
    return img


def write_spec():
    L = []
    a = L.append
    a("# 赛博道士 · 像素资源包 v0.3")
    a("")
    a("> 原创致敬素材（美术语言参考《武士零》，角色与敌人为原创）。")
    a("> **Q 版比例**：约 3.6 头身，白袍道士 + 钟馗面具；敌人为 4 种机器人。")
    a("")
    a("## 1. 规格（Unity）")
    a("")
    a("| 项 | 值 |")
    a("| --- | --- |")
    a("| 引擎 | Unity 2021+ / 2D（URP 或 Built-in） |")
    a("| 世界单位 | 1 unit = 16 px（PPU 16） |")
    a("| 角色/机器人 | **64x64**，pivot 底边居中 (0.5, 0)，约 3.2 单位高 |")
    a("| 浮游炮 | 40x40 |")
    a("| 特效 | **128x128**，pivot 居中 |")
    a("| 图标 | 16x16 |")
    a("| Tile | 16x16 |")
    a("")
    a("### 导入设置")
    a("")
    a("- Sprite, PPU 16, Filter **Point**, Compression **None**, Mip Maps off,")
    a("  Mesh Type **Full Rect**, Alpha Is Transparency on")
    a("- 特效：Filter **Bilinear**，材质 `Sprites/Additive`")
    a("- Tileset：Sprite Mode Multiple + Grid By Cell Size 16x16")
    a("- 辉光交给 URP Bloom（Threshold 0.85 / Intensity 1.0~1.6）")
    a("")
    a("## 2. 动作与帧数")
    a("")
    a("**男主（22 帧）**")
    a("")
    a("| 动作 | 帧数 | 循环 | 建议 fps |")
    a("| --- | --- | --- | --- |")
    a("| idle 待机呼吸 | 4 | 是 | 8 |")
    a("| run 跑步 | 6 | 是 | 12 |")
    a("| attack 挥剑 | 5 | 否 | 14 |")
    a("| block 格挡 | 3 | 否 | 10 |")
    a("| jump 跳跃 | 4 | 否 | 12 |")
    a("")
    a("**机器人（每种 18 帧，共 72 帧）**")
    a("")
    a("| 动作 | 帧数 | 循环 | 建议 fps |")
    a("| --- | --- | --- | --- |")
    a("| idle 待机 | 4 | 是 | 6 |")
    a("| walk 移动 | 4 | 是 | 10 |")
    a("| attack 攻击 | 4 | 否 | 12 |")
    a("| guard 防御 | 3 | 否 | 8 |")
    a("| jump 跳跃 | 3 | 否 | 12 |")
    a("")
    a("## 3. 中文标注")
    a("")
    a("- `annotated/` 下每张图都带中文说明条，例如 `道士 · 待机呼吸 · 第1/4帧（循环）`。")
    a("- `逐帧说明表.md` 是全部 94 帧的文字索引（动作 / 第几帧 / 是否循环 / 文件名）。")
    a("- 游戏里用 `sprites/` 里的**无字**版本，标注版只用于查阅与对接。")
    a("")
    a("## 4. 设计说明")
    a("")
    a("- **白袍**：整张图最大的亮块，负责在暗背景里第一时间抓到视线；")
    a("  滚边用朱红 + 下摆 1px 青霓虹，白袍才不会糊成一片。")
    a("- **钟馗面具**：红脸、金眼、黑须、乌纱帽（带一根后飘的展脚）。"
      "在 64px 下能读出来的只有“红脸+金眼+黑胡子”三件事，其余都做减法。")
    a("- **飘带**从肩后绕出（品红→青渐变），是静止帧里唯一的动势来源。")
    a("- **符纸**两枚，绕身缓慢浮动，暖白纸+红字，在冷色调里做反差。")
    a("- **Q 版**：约 3.6 头身，腿短、袖子大、武器夸张，方便读动作。")
    a("- **机器人**：硬边装甲 + 倒角高光 + 发光缝（红/橙/青/品红区分类别），"
      "剪影上和软质道袍完全区分。")
    a("")
    a("## 5. 敌人一览")
    a("")
    a("| 单位 | 类型 | 武器 | 主色光 |")
    a("| --- | --- | --- | --- |")
    a("| reaper 收割者 | 近战 | 前臂光刃 | 红 |")
    a("| brute 镇压者 | 近战 | 液压铁拳 + 履带 | 橙 |")
    a("| sniper 狙击者 | 远程 | 长管步枪 + 瞄镜 | 青 |")
    a("| drone 浮游炮 | 远程 | 底部炮 + 悬浮 | 品红 |")
    a("")
    a("## 6. 文件结构")
    a("")
    a("```")
    a("sprites/    角色与敌人（无标注，游戏用）")
    a("annotated/  同一批帧 + 中文说明条")
    a("fx/         挥刀特效 128x128")
    a("icons/      16x16 道具")
    a("tiles/      tileset")
    a("maps/       关卡切片")
    a("preview_*.png  总览图")
    a("```")
    a("")
    a("## 7. 下一步")
    a("")
    a("- [ ] 受击 / 死亡 / 冲刺 帧")
    a("- [ ] 机器人爆炸 4 帧 + 弹道")
    a("- [ ] 二段斩（换紫色光刃）")
    a("- [ ] 可平铺视差层 + 室内场景")
    a("")
    a("## 8. 关于场景图的说明")
    a("")
    a("maps/level_slice_640x360.png 是一张**美术气氛切片**（相当于概念图/背板），不是\n"
      "可以直接碰撞的 tilemap。它由程序逐像素绘制，用于定调、做宣传图和给关卡设计做参考。\n"
      "要真正在 Unity 里跑，建议：")
    a("1. 把远景/中景拆成 3 层可平铺图，做视差；")
    a("2. 地面用 	iles/tileset_16.png 里的 16px tile 拼 Tilemap + Composite Collider；")
    a("3. 灯笼/招牌的光池、雨、雾做成独立的粒子或 Decal，别烤进背景。")
    with open(os.path.join(PACK, "ART_SPEC.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    os.makedirs(PACK, exist_ok=True)
    for sub in ("sprites", "annotated", "icons", "tiles", "maps", "fx"):
        os.makedirs(os.path.join(PACK, sub), exist_ok=True)

    hero = gen_hero.build(os.path.join(PACK, "sprites"))
    robots = gen_robots.build(os.path.join(PACK, "sprites"))
    icons = gen_items.build(os.path.join(PACK, "icons"))
    fx = gen_fx.build(os.path.join(PACK, "fx"))
    tiles = gen_tiles.build(os.path.join(PACK, "tiles"))

    hero_img = [m for m in hero if m["action"] == "idle"][0]["img"]
    robot_img = [m for m in robots if m["kind"] == "reaper" and m["action"] == "idle"][0]["img"]
    level = gen_world.build(os.path.join(PACK, "maps"), hero_img, robot_img)

    hero_cards, robot_cards = BS.build_cards(hero, robots, os.path.join(PACK, "annotated"))
    BS.sheet_hero(hero_cards, HERO_ORDER, os.path.join(PACK, "preview_hero_actions.png"))
    for kind in ("reaper", "brute", "sniper", "drone"):
        label = gen_robots.TYPES[kind][0]
        BS.sheet_robot(kind, label, robot_cards[kind], ROBOT_ORDER,
                       os.path.join(PACK, f"preview_robot_{kind}.png"))
    BS.manifest(hero, robots, os.path.join(PACK, "逐帧说明表.md"))

    overview(hero, robots, icons, os.path.join(PACK, "preview_overview.png"))
    fx_sheet(fx, hero, os.path.join(PACK, "preview_fx.png"))
    world_sheet(tiles, level, os.path.join(PACK, "preview_world.png"))
    write_spec()

    zpath = os.path.join(HERE, "..", "taoist_pixel_pack_v03.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(PACK):
            for fn in files:
                fp = os.path.join(root, fn)
                z.write(fp, os.path.relpath(fp, os.path.dirname(PACK)))
    print("pack ->", PACK)
    print("zip  ->", zpath)


if __name__ == "__main__":
    main()

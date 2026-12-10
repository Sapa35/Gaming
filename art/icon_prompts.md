# 图标美术需求书 + AI 出图提示词

> 目标：王者荣耀 App 图标那种**高质量人物半身像**——3/4 侧脸、强逆光、厚涂质感、电影级打光。
> 用法：用下面提示词在任意文生图模型出图（推荐 1:1 方图，1024×1024），
> 然后把图丢给我，我用 `tools/pixelate.py` 转成像素风图标并输出全套尺寸。

---

## 一、美术设定（给模型的核心信息）

| 项 | 设定 |
| --- | --- |
| 角色 | 赛博道士，男性，肩部以上半身像 |
| 面具 | **钟馗面具**：赤红脸膛、怒目金瞳、连眉、獠牙、浓密黑须、两侧短角 |
| 头饰 | 黑色乌纱帽，朱红帽箍，帽后有向侧后方飘出的展脚 |
| 服装 | 白色道袍，交领右衽，朱红滚边，金线刺绣，胸口太极纹 |
| 气质 | 冷峻、威压、不怒自威；不要可爱、不要 Q 版 |
| 视角 | **3/4 侧脸**（脸朝画面左下或右下约 30–40°），不要纯正面、不要纯侧脸 |
| 光 | 左后方青色霓虹逆光勾勒轮廓，右前方暖金侧光打亮面具，两只金瞳自发光 |
| 背景 | 深靛蓝近黑，霓虹招牌虚化光斑，漂浮的符纸与火星，斜雨 |
| 色调 | 深靛蓝 + 品红 + 青 + 朱红 + 金，高对比 |
| 构图 | 头顶留白少、肩部出血裁切，人物略偏一侧，非对称 |

---

## 二、提示词（英文，通用）

### 主图（推荐先出这张）

```
dramatic app icon, half-body bust portrait of a cyberpunk taoist priest, three-quarter
view turned to his left, fierce Zhong Kui mask with crimson lacquered face, glowing
golden eyes, thick black beard, two short horns, black official hat with red band and
a long wing sweeping back, white taoist robe with crimson trim and gold embroidery,
cyan neon rim light from behind-left, warm golden key light on the mask, dark indigo
background with blurred neon signage and floating paper talismans, embers, light rain,
high contrast, cinematic lighting, rich detail, painterly splash-art rendering,
centered composition, 1:1 square, no text
```

### 备选 A：更冷、更“夜行”

```
app icon key art, cyberpunk taoist exorcist, three-quarter profile, glowing jade-gold
eyes, red demon mask, black beard, black hat with trailing wing, white robe, standing
in neon rain at night, teal and magenta rim light, deep shadow, film noir mood,
ultra detailed painterly, square 1:1, no text
```

### 备选 B：更燃、更“王者荣耀海报”

```
mobile game app icon, hero portrait, dynamic three-quarter angle, red Zhong Kui mask
with fangs and gold eyes, horn silhouettes, white and crimson taoist robe, sword hilt
over shoulder, swirling paper talismans, glowing bagua seal behind head, magenta and
cyan neon backlight, sparks, dramatic god rays, epic splash art, highly detailed,
square 1:1, no text
```

### 备用：只出面具特写（当头像）

```
extreme close-up of a cyberpunk Zhong Kui mask, lacquered crimson, gold glowing eyes,
engraved patterns, fangs, black beard, neon reflections, dark background, macro detail,
painterly, square 1:1, no text
```

---

## 三、转像素的执行方式

出图后放到工作区，例如 `art/in/icon_raw.png`，然后：

```bash
python tools/pixelate.py art/in/icon_raw.png --grid 160 --colors 28 --out art/out/icon_v3
```

脚本会：
1. 等比裁切成方图
2. 降采样到 `--grid` 像素网格（这就是“像素感”的来源）
3. 用中位切分量化到 `--colors` 色（保留霓虹对比）
4. 自动补 1px 深色描边（像素画的关键）
5. 输出 1024/512/256/128/64/32 + favicon.ico

网格建议：

| 想要的效果 | --grid |
| --- | --- |
| 经典像素（颗粒大、辨识强） | 96–128 |
| 精细像素（推荐） | 160–192 |
| 极精细（接近插画，像素感弱） | 256 |

---

## 四、为什么要走这条路

我这边没有文生图模型，只能用几何图形程序化绘制。那种方式的天花板是「干净的独立游戏像素画」，
到不了王者荣耀那种厚涂海报质感——后者需要画师笔触级的细节与真实光影。

**分工建议**：AI 负责“好看”，我负责“把它变成正确尺寸、正确调色板、带描边的像素图标”，
以及后续的启动页、商店图、游戏内 logo。

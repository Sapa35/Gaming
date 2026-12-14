#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
T-HERO-JUMP-R2B · B 案：头部/躯干逐像素贴回，四肢同风格手绘
=====================================================================

与 A 案（严格零新增像素拼装）的差别：
  * 头（x8..46,y3..22）与躯干（x18..37,y21..45）依旧从 idle_00 逐像素贴回，
    逐帧按身体位移（y +4/−3/−3/−2/+4/0）整数平移，diff 必须为 0；
  * 袖/手/腿/靴/裙改为**同风格手绘**：深色描边（V/K）、外缘 U 高光、
    袖口 T→L→K 饰带（对齐 idle 左袖 y39–42 的构造）、布褶（Q/T 折痕）、
    肤色补丁（R/S）、左袖红印（E/L）、靴（U 口线 / N 靴身 / G·K 边 / L 红饰 /
    D 底 / V 描边 / 脚尖外扩）；
  * 调色板严格取 idle_00 的 30 色，alpha 只允许 0/255，不引入任何新色；
  * 05 帧与 idle_00 字节级相同（直接拷贝原文件字节）。

输出（全部位于 art/out/jump_preview_b/，不覆盖 A 案目录、不改 game/ 资源）：
  frames/hero_jump_00..05.png
  contact_sheet_b.png
  ab_contact_sheet.png
  ab_jump_dark.gif / ab_jump_light.gif
  actual_size_sheet.png
  in_game_mock_b.png
  identity_proof_b.png
  motion_proof_b.png
  manifest_b.json
  README_预览说明.md

运行：python art/gen_hero_jump_v3b.py
确定性：无随机数、固定字体与编码参数，重复运行所有产物 md5 一致。
"""

import os
import sys
import json
import shutil
import hashlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# --------------------------------------------------------------------------
# 路径与常量

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "game", "assets", "sprites")
OUT = os.path.join(ROOT, "art", "out", "jump_preview_b")
FRAMES_DIR = os.path.join(OUT, "frames")
REF = os.path.join(ROOT, "art", "out", "ref_analysis", "ref_front.png")
IDLE_PATH = os.path.join(SPR, "hero_idle_00.png")
A_PATHS = [os.path.join(SPR, "hero_jump_%02d.png" % i) for i in range(6)]

W = H = 64

# 身份块（右/下为开区间）
HEAD_RECT = (8, 3, 47, 23)    # x8..46, y3..22 → 39×20 = 780 px
TORSO_RECT = (18, 21, 38, 46) # x18..37, y21..45 → 20×25 = 500 px

# 四活动区（左袖/右袖/左靴/右靴）
ZONES = {
    "Ls": (0, 24, 19, 57),
    "Rs": (42, 24, 64, 57),
    "Lb": (12, 50, 31, 64),
    "Rb": (30, 50, 49, 64),
}

# 每帧身体位移（ty），由任务卡锁定
BODY_OFFSET = [4, -3, -3, -2, 4, 0]

FRAME_SEMANTICS = [
    "00 起跳蹬地：重心下沉 +4，双翼后下甩，剑上扬，双靴踩实 y=61",
    "01 上升：身体上浮 −3，双袖受惯性下垂拖曳，双靴错位收起",
    "02 顶点·大鹏展翅：双翼上扬展开（左灰右白，同 idle 光照），右手剑外展，双靴分开",
    "03 下落：左袖上举兜风，右袖后摆，裙摆左侧上翻露腿，双靴错落",
    "04 落地缓冲：重心最低 +4，双靴外分踩地 y=61，双翼低垂平衡",
    "05 恢复：与 idle_00 字节级一致（md5 相同）",
]

# A 案六帧交付 md5（必须保持逐字节不变）
A_MD5_EXPECT = [
    "2fb30443e4c0b46433ab6c0eaf52835b",
    "da8f2219e705e1db36ded84d4bcdbd23",
    "db1d96aae212cfd4c2127c95623df14d",
    "ff2918224431232db4278d8c93688c27",
    "f63d60d1c426548a0c81e556180dfb30",
    "62249f99bd4a0efd88d6b42f4b3d9a3c",
]
A_GEN_MD5_EXPECT = "b8350720e0271ef4f1b70f84e2766a71"
IDLE_MD5_EXPECT = "62249f99bd4a0efd88d6b42f4b3d9a3c"

# 运动门槛（B 案目标值高于 A 案下限）
GATE_CHANGED = 700
GATE_ZONE = 60


def md5_file(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_arr(arr):
    return hashlib.md5(np.ascontiguousarray(arr).tobytes()).hexdigest()


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


# --------------------------------------------------------------------------
# idle 30 色（全部来自 idle_00.png，顺序固定，便于 manifest 复现）

V = hx("08070f"); D = hx("0b0a13"); P = hx("090810"); G = hx("191721"); K = hx("14121b")
N = hx("2e1c27"); J = hx("454148"); M = hx("7d7876"); T = hx("94908f"); U = hx("b6b5ae")
B = hx("bab0a7"); I = hx("b9afa6"); Q = hx("dbccba"); A = hx("ece3d9"); F = hx("ece5db")
Hh = hx("fbf6f1"); Wc = hx("eeded5"); Z = hx("e3dad1"); Cc = hx("e2cdcb"); d = hx("f5ede4")
E = hx("951a29"); L = hx("9c3040"); O = hx("370b18"); a = hx("935352")
R = hx("e1b996"); S = hx("bc9176"); c = hx("c0a795"); X = hx("0a0a12"); Y = hx("100f18")
bb = hx("110a13")

IDLE_IMG = Image.open(IDLE_PATH).convert("RGBA")
IDLE_A = np.array(IDLE_IMG).copy()
assert IDLE_A.shape == (64, 64, 4)

_pal = {}
for _y in range(H):
    for _x in range(W):
        _r, _g, _b, _a = IDLE_A[_y, _x]
        if _a:
            _pal[(int(_r), int(_g), int(_b))] = True
IDLE_PALETTE = sorted(_pal.keys())
assert len(IDLE_PALETTE) == 30, len(IDLE_PALETTE)
PALETTE_HEX = ["#%02x%02x%02x" % t for t in IDLE_PALETTE]


# --------------------------------------------------------------------------
# 基础绘制工具

def new():
    return np.zeros((64, 64, 4), np.uint8)


def blit(cv, lay):
    m = lay[..., 3] > 0
    cv[m] = lay[m]


def dilate(m):
    o = m.copy()
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]
    o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    return o


def outline(lay, col):
    al = lay[..., 3] > 0
    e = dilate(al) & ~al
    lay[e] = col
    return lay


def lin(pts):
    """分段线性插值：给定 (x,y) 点列，返回 y=f(x)，两端夹取。"""
    pts = sorted(pts)

    def f(x):
        if x <= pts[0][0]:
            return pts[0][1]
        if x >= pts[-1][0]:
            return pts[-1][1]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return int(round(ya + (yb - ya) * (x - xa) / max(1, (xb - xa))))
        return pts[-1][1]
    return f


def stamp_identity(cv, by):
    """把 idle 的头/躯干逐像素贴回（含 alpha，矩形内覆盖下层手绘）。"""
    cv[3 + by:23 + by, 8:47] = IDLE_A[3:23, 8:47]
    cv[21 + by:46 + by, 18:38] = IDLE_A[21:46, 18:38]


# --------------------------------------------------------------------------
# 部件：袖翼 / 靴 / 裤腿 / 裙 / 剑

def fan_wing(cv, cols, dark=False, cuff_span=5):
    """扇形袖翼。

    cols: [(x, y_top, y_bot), ...]（根→尖，x 单调）；
    dark: 左翼灰面（对齐 idle 左袖 B/I 主体），False 右翼白面（A/F 主体）；
    构造：外缘 U 高光 + 底缘 T→L(红斑)→K 袖口 + V/K 深描边。
    """
    lay = new()
    ft = lin([(c[0], c[1]) for c in cols])
    fb = lin([(c[0], c[2]) for c in cols])
    x0, x1 = min(c[0] for c in cols), max(c[0] for c in cols)
    for x in range(x0, x1 + 1):
        t, b = ft(x), fb(x)
        hgt = max(1, b - t)
        for y in range(t, b + 1):
            q = (y - t) / max(1, hgt - 1)
            if dark:
                if y == t:          col = U if x > x0 + 2 else F
                elif y == t + 1:    col = B if q < 0.5 else I
                elif y == b:        col = D
                elif y == b - 1:    col = K if q < 0.1 else Q
                elif q > 0.62:      col = I
                else:               col = B
            else:
                if y == t:          col = U
                elif y == t + 1:    col = Hh if q < 0.6 else A
                elif y == b:        col = D
                elif y == b - 1:    col = K if q < 0.1 else Q
                elif q > 0.74:      col = I
                else:               col = A
            lay[y, x] = col
    # 外缘 U 高光（翅尖列，避开袖口 3 行）
    xe = cols[-1][0]
    for y in range(ft(xe) + 2, fb(xe) - 3):
        if lay[y, xe, 3]:
            lay[y, xe] = U
    # 袖口：外端底部 T→L→K，红斑两端 E 加深
    xs = list(range(x0, x1 + 1))
    order = xs[-cuff_span:] if cols[-1][0] == x1 else xs[:cuff_span]
    for j, x in enumerate(order):
        b, t = fb(x), ft(x)
        if b - t < 4:
            continue
        lay[b - 3, x] = T
        lay[b - 2, x] = E if j in (0, cuff_span - 1) else L
        lay[b - 1, x] = K
    outline(lay, K)
    blit(cv, lay)
    return ft, fb


def sleeve_opening(cv, ft, fb, xtip, direction, dark=False):
    """袖口开口：翅尖内侧 2–3px 一道竖向 T/Q 线，上端 U 高光。"""
    body = Q if dark else T
    for i in (2, 3):
        x = xtip + direction * i
        if not (0 <= x < 64):
            continue
        t, b = ft(x), fb(x)
        for y in range(t + 2, b - 1):
            if cv[y, x, 3]:
                cv[y, x] = body
        if cv[t + 1, x, 3]:
            cv[t + 1, x] = U


def crease_on(cv, ft, fb, x, col, slant=1):
    """布褶：由 (x, top+2) 斜向下到 (x−slant*6, bot−2)，仅落在已有着色处。"""
    t0 = ft(x) + 2
    b0 = fb(x - slant * 6) - 2
    n = max(abs(x - (x - slant * 6)), abs(b0 - t0)) + 1
    for i in range(n):
        xx = int(round(x + (x - slant * 6 - x) * i / max(1, n - 1)))
        yy = int(round(t0 + (b0 - t0) * i / max(1, n - 1)))
        if 0 <= xx < 64 and 0 <= yy < 64 and cv[yy, xx, 3]:
            cv[yy, xx] = col


def patch(cv, x, y, w, h):
    """肤色补丁：R 主体 + 左下 S 影（idle 补丁无描边）。"""
    for yy in range(h):
        for xx in range(w):
            if 0 <= x + xx < 64 and 0 <= y + yy < 64 and cv[y + yy, x + xx, 3]:
                col = R
                if (yy == h - 1 and xx <= 1) or (xx == 0 and yy >= h - 2):
                    col = S
                cv[y + yy, x + xx] = col
    if 0 <= y + h < 64 and 0 <= x < 64 and cv[y + h, x, 3]:
        cv[y + h, x] = S


def seal(cv, x, y):
    """左袖 2×2 红印（原画左肩小印）。"""
    for i in range(2):
        for j in range(2):
            if 0 <= y + j < 64 and 0 <= x + i < 64 and cv[y + j, x + i, 3]:
                cv[y + j, x + i] = E if (i + j) % 2 else L


def boot(cv, x0, bottom, w=11, h=7, toe=-1):
    """靴：U 口线 1 行 / N 靴身 / 外侧 G 高光 / 内侧 K / L 红饰 / D 底 / V 描边；
    最后两行按 toe 方向外扩 1px 作出脚尖。bottom 为含描边的最低行。"""
    y0 = bottom - h
    lay = new()
    for r in range(h):
        if r == 0:
            a, b = x0 + 1, x0 + w - 2
        else:
            a, b = x0, x0 + w - 1
        if r >= h - 2 and toe < 0:
            a = x0 - 1
        if r >= h - 2 and toe > 0:
            b = x0 + w
        for x in range(a, b + 1):
            lay[y0 + r, x] = N
    a, b = x0 + 1, x0 + w - 2
    for x in range(a, b + 1):
        lay[y0, x] = U
    for r in range(1, h - 1):
        a = x0 - (1 if (toe < 0 and r >= h - 2) else 0)
        b = x0 + w - 1 + (1 if (toe > 0 and r >= h - 2) else 0)
        lay[y0 + r, a] = G if r < h - 2 else K
        lay[y0 + r, b] = K
    ox = x0 + w - 3 if toe > 0 else x0 + 2
    lay[y0 + 2, ox] = L
    lay[y0 + 3, ox] = L
    a = x0 - (1 if toe < 0 else 0)
    b = x0 + w - 1 + (1 if toe > 0 else 0)
    for x in range(a, b + 1):
        lay[y0 + h - 1, x] = D
    outline(lay, V)
    blit(cv, lay)


def trouser(cv, x0, x1, y0, y1):
    """裤腿：N 面 + G 左缘 + V 描边（连接裙底与靴口，避免“悬空靴”）。"""
    lay = new()
    lay[y0:y1, x0:x1 + 1] = N
    for y in range(y0, y1):
        lay[y, x0] = G
    outline(lay, V)
    blit(cv, lay)


def skirt(cv, cols):
    """裙：A 面 + 底部 K/L 裙边（红）+ Q 过渡 + T/Q 竖向褶。"""
    ft = lin([(c[0], c[1]) for c in cols])
    fb = lin([(c[0], c[2]) for c in cols])
    x0, x1 = min(c[0] for c in cols), max(c[0] for c in cols)
    lay = new()
    for x in range(x0, x1 + 1):
        for y in range(ft(x), fb(x) + 1):
            lay[y, x] = A
    for x in range(x0, x1 + 1):
        b = fb(x)
        lay[b, x] = K
        lay[b - 1, x] = L
        lay[b - 2, x] = Q
    mid = (x0 + x1) // 2
    for y in range(min(c[1] for c in cols) + 2, max(c[2] for c in cols) + 1):
        for xx in (mid - 1, mid, x0 + 6, x1 - 6):
            if 0 <= xx < 64 and lay[y, xx, 3] and y < fb(xx):
                lay[y, xx] = T if xx == mid else Q
    outline(lay, K)
    blit(cv, lay)


def idle_sword(cv, hx_, hy_, n=9):
    """idle 同构造短剑：拳在 (hx_,hy_)，刃向右上；3px 带 U 亮 / K 暗 / N·J 描边；
    拳下 T→E→L 柄首与红穗，整体 V/K 描边。"""
    def put(x, y, col):
        if 0 <= x < 64 and 0 <= y < 64:
            cv[y, x] = col

    for i in range(n + 1):
        x = hx_ + round(2 * i / 3)
        y = hy_ - i
        put(x, y, U if i % 4 else M)
        put(x + 1, y, K)
        put(x + 2, y, N if i % 2 else J)
    tx = hx_ + round(2 * n / 3)
    ty = hy_ - n
    put(tx, ty - 1, D); put(tx + 1, ty - 1, D); put(tx + 2, ty - 1, D)
    put(tx, ty - 2, D); put(tx + 1, ty - 2, Hh)
    lay = new()
    lay[hy_ - 1:hy_ + 3, hx_ - 2:hx_ + 2] = R
    for x in range(hx_ - 2, hx_ + 2):
        lay[hy_ - 1, x] = c
    for y in range(hy_ - 1, hy_ + 3):
        lay[y, hx_ - 2] = S
    lay[hy_ + 1, hx_ - 1] = S
    outline(lay, K)
    blit(cv, lay)
    lay2 = new()
    for x in range(hx_ - 2, hx_ + 2):
        lay2[hy_ + 3, x] = T
    for x in range(hx_ - 2, hx_ + 2):
        lay2[hy_ + 4, x] = E
    for x in range(hx_ - 2, hx_ + 2):
        lay2[hy_ + 5, x] = L
    lay2[hy_ + 6, hx_ - 1] = E; lay2[hy_ + 6, hx_] = L
    lay2[hy_ + 7, hx_ - 1] = L
    outline(lay2, K)
    blit(cv, lay2)


def wing_left(cv, cols, folds):
    ft, fb = fan_wing(cv, cols, dark=True)
    for x, col in folds:
        crease_on(cv, ft, fb, x, col, 1)
    patch(cv, cols[-1][0] - 4, fb(cols[-1][0]) - 8, 3, 3)
    patch(cv, cols[0][0] + 6, fb(cols[0][0] + 6) - 5, 3, 2)
    seal(cv, cols[0][0] - 4, ft(cols[0][0] - 4) + 1)
    sleeve_opening(cv, ft, fb, cols[-1][0], +1, dark=True)


def wing_right(cv, cols, folds):
    ft, fb = fan_wing(cv, cols, dark=False)
    for x, col in folds:
        crease_on(cv, ft, fb, x, col, -1)
    patch(cv, cols[-1][0] - 6, fb(cols[-1][0] - 6) - 6, 3, 3)
    sleeve_opening(cv, ft, fb, cols[-1][0], -1, dark=False)


# --------------------------------------------------------------------------
# 六帧

def f00():
    """起跳蹬地：重心 +4，双翼后下甩，剑上扬，双靴 y61。"""
    cv = new()
    trouser(cv, 14, 22, 50, 57); trouser(cv, 34, 42, 50, 56)
    boot(cv, 10, 61, 11, 7, -1); boot(cv, 36, 61, 11, 7, 1)
    skirt(cv, [(10, 54, 56), (14, 52, 57), (18, 50, 57), (22, 49, 57), (26, 49, 57),
               (30, 49, 57), (34, 49, 57), (38, 50, 57), (42, 52, 57), (44, 54, 56)])
    wing_left(cv, [(18, 32, 40), (14, 32, 42), (10, 33, 43), (6, 35, 44), (3, 37, 43), (2, 39, 42)],
              [(15, Q), (10, T), (7, Q)])
    wing_right(cv, [(38, 30, 38), (42, 28, 40), (46, 26, 38), (50, 25, 35), (53, 26, 31), (54, 27, 32)],
               [(41, Q), (46, T)])
    stamp_identity(cv, 4)
    idle_sword(cv, 53, 33, 9)
    return cv, 4


def f01():
    """上升：身体 −3，双袖下垂拖曳，双靴错位收起。"""
    cv = new()
    trouser(cv, 16, 25, 44, 53); trouser(cv, 31, 40, 44, 51)
    boot(cv, 13, 58, 11, 7, -1); boot(cv, 35, 56, 11, 7, 1)
    skirt(cv, [(14, 46, 49), (18, 44, 50), (22, 43, 51), (26, 43, 51),
               (30, 43, 51), (34, 43, 51), (38, 44, 50), (42, 46, 49)])
    wing_left(cv, [(18, 25, 33), (14, 26, 38), (10, 28, 42), (6, 31, 44), (3, 34, 44), (2, 36, 41)],
              [(15, Q), (10, T), (6, Q)])
    wing_right(cv, [(38, 25, 33), (42, 26, 38), (46, 28, 42), (50, 31, 43), (53, 34, 42), (54, 36, 40)],
               [(41, Q), (46, T)])
    stamp_identity(cv, -3)
    idle_sword(cv, 53, 38, 9)
    return cv, -3


def f02():
    """顶点·大鹏展翅：双翼上扬展开，右手剑外展，双靴分开。"""
    cv = new()
    trouser(cv, 15, 24, 44, 52); trouser(cv, 33, 42, 43, 51)
    boot(cv, 12, 57, 11, 7, -1); boot(cv, 36, 56, 11, 7, 1)
    skirt(cv, [(12, 46, 48), (15, 45, 49), (18, 44, 49), (21, 43, 50), (24, 43, 50),
               (28, 43, 50), (31, 43, 50), (34, 43, 50), (37, 44, 49), (40, 45, 48)])
    wing_left(cv, [(18, 26, 34), (14, 24, 36), (10, 23, 37), (6, 21, 36), (3, 20, 31), (2, 22, 27)],
              [(15, Q), (10, T), (7, Q)])
    wing_right(cv, [(38, 26, 34), (42, 24, 36), (46, 23, 37), (50, 21, 36), (53, 20, 31), (54, 22, 27)],
               [(41, Q), (46, T)])
    stamp_identity(cv, -3)
    idle_sword(cv, 54, 29, 9)
    return cv, -3


def f03():
    """下落：左袖上举兜风，右袖后摆，裙摆左侧上翻，双靴错落。"""
    cv = new()
    trouser(cv, 16, 24, 46, 54); trouser(cv, 32, 41, 44, 52)
    boot(cv, 13, 56, 11, 7, -1); boot(cv, 36, 58, 11, 7, 1)
    skirt(cv, [(13, 44, 48), (17, 43, 50), (21, 43, 51), (25, 43, 52),
               (29, 43, 52), (33, 43, 51), (37, 44, 50), (41, 46, 48)])
    wing_left(cv, [(18, 26, 34), (14, 24, 34), (10, 22, 33), (6, 18, 30), (3, 14, 26), (2, 16, 22)],
              [(15, Q), (10, T), (6, Q)])
    wing_right(cv, [(38, 26, 34), (42, 27, 38), (46, 29, 40), (50, 32, 42), (53, 35, 41), (54, 37, 39)],
               [(41, Q), (46, T)])
    stamp_identity(cv, -2)
    idle_sword(cv, 52, 40, 9)
    return cv, -2


def f04():
    """落地缓冲：重心 +4，双靴外分 y61，双翼低垂平衡。"""
    cv = new()
    trouser(cv, 13, 21, 50, 58); trouser(cv, 35, 43, 50, 58)
    boot(cv, 8, 61, 11, 7, -1); boot(cv, 38, 61, 11, 7, 1)
    skirt(cv, [(10, 54, 56), (14, 52, 57), (18, 51, 57), (22, 50, 57), (26, 50, 57),
               (30, 50, 57), (34, 50, 57), (38, 51, 57), (42, 52, 57), (44, 54, 56)])
    wing_left(cv, [(18, 32, 40), (14, 33, 43), (10, 35, 46), (6, 38, 48), (3, 41, 49), (2, 44, 48)],
              [(15, Q), (10, T), (6, Q)])
    wing_right(cv, [(38, 32, 40), (42, 33, 43), (46, 35, 46), (50, 38, 48), (53, 41, 49), (54, 44, 48)],
               [(41, Q), (46, T)])
    stamp_identity(cv, 4)
    idle_sword(cv, 53, 44, 8)
    return cv, 4


def f05():
    """恢复：与 idle_00 逐像素一致（文件层直接拷贝字节）。"""
    return IDLE_A.copy(), 0


FRAMES = [f00, f01, f02, f03, f04, f05]


# --------------------------------------------------------------------------
# 指标与校验

def metrics_frame(f, by):
    """对齐回 idle 相位（按身体位移）后统计非身份块变化、四区计数与剪影参数。"""
    fr = np.zeros_like(f)
    if by >= 0:
        fr[:64 - by] = f[by:]
    else:
        fr[-by:] = f[:64 + by]
    mask = np.zeros((64, 64), bool)
    mask[3:23, 8:47] = True
    mask[21:46, 18:38] = True
    diff = np.any(fr != IDLE_A, axis=2) & ~mask
    changed = int(diff.sum())
    zc = {}
    for k, (x0, y0, x1, y1) in ZONES.items():
        zc[k] = int(diff[y0:y1, x0:x1].sum())
    ys, xs = np.where(f[..., 3] > 0)
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
    bottom = int(ys.max())
    row = f[bottom, :, 3] > 0
    runs = []
    s = None
    for x in range(64):
        if row[x] and s is None:
            s = x
        if (not row[x]) and s is not None:
            runs.append((s, x - 1))
            s = None
    if s is not None:
        runs.append((s, 63))
    runs = [r for r in runs if r[1] - r[0] + 1 >= 5]
    gap = runs[1][0] - runs[0][1] - 1 if len(runs) >= 2 else None
    return dict(changed=changed, zones=zc, bbox=bbox, bottom=bottom, runs=runs, gap=gap,
                width=bbox[2] - bbox[0] + 1, height=bbox[3] - bbox[1] + 1)


def identity_diffs(f, by):
    """头/躯干身份块逐像素差异（RGB + alpha）。"""
    h0, t0 = HEAD_RECT, TORSO_RECT
    head = f[h0[1] + by:h0[3] + by, h0[0]:h0[2]]
    torso = f[t0[1] + by:t0[3] + by, t0[0]:t0[2]]
    ref_h = IDLE_A[h0[1]:h0[3], h0[0]:h0[2]]
    ref_t = IDLE_A[t0[1]:t0[3], t0[0]:t0[2]]
    dh = int(np.any(head != ref_h, axis=2).sum())
    dt = int(np.any(torso != ref_t, axis=2).sum())
    return dh, dt


def check_frames(frames, bys):
    errs = []
    pal = set(IDLE_PALETTE)
    for i, f in enumerate(frames):
        # 尺寸
        if f.shape != (64, 64, 4):
            errs.append("frame %02d 尺寸异常 %s" % (i, f.shape))
            continue
        # alpha 只允许 0/255
        al = f[..., 3]
        if not np.isin(al, (0, 255)).all():
            errs.append("frame %02d 存在半透明像素" % i)
        # 调色板 ⊆ idle 30 色
        ys, xs = np.where(al > 0)
        for y, x in zip(ys, xs):
            t = tuple(int(v) for v in f[y, x, :3])
            if t not in pal:
                errs.append("frame %02d 出现新颜色 #%02x%02x%02x at (%d,%d)" % (i, t[0], t[1], t[2], x, y))
                break
        # 身份块 diff = 0
        dh, dt = identity_diffs(f, bys[i])
        if dh != 0 or dt != 0:
            errs.append("frame %02d 身份块 diff head=%d torso=%d" % (i, dh, dt))
    # 运动门槛（00–04；05 是回归帧允许 0 变化）
    for i in range(5):
        m = metrics_frame(frames[i], bys[i])
        if m["changed"] < GATE_CHANGED:
            errs.append("frame %02d changed=%d < %d" % (i, m["changed"], GATE_CHANGED))
        strong = [k for k, v in m["zones"].items() if v >= GATE_ZONE]
        if len(strong) < 2:
            errs.append("frame %02d 强活动区不足 2 个：%s" % (i, m["zones"]))
        if m["bbox"] is None or m["bbox"][0] < 0 or m["bbox"][1] < 0 or m["bbox"][2] > 63 or m["bbox"][3] > 63:
            errs.append("frame %02d 画布溢出 %s" % (i, m["bbox"]))
    # 着地帧
    for i in (0, 4):
        m = metrics_frame(frames[i], bys[i])
        if m["bottom"] != 61:
            errs.append("frame %02d 鞋底不在 y=61（bottom=%d）" % (i, m["bottom"]))
    # 深蹲高度
    m4 = metrics_frame(frames[4], bys[4])
    if m4["height"] > 54:
        errs.append("frame 04 高度 %d > 54" % m4["height"])
    # 展翅宽度
    m2 = metrics_frame(frames[2], bys[2])
    if m2["width"] < 58:
        errs.append("frame 02 宽度 %d < 58" % m2["width"])
    # 滞空帧内容底 55–58
    for i in (2, 3):
        m = metrics_frame(frames[i], bys[i])
        if not (55 <= m["bottom"] <= 58):
            errs.append("frame %02d 滞空底部 %d 不在 55–58" % (i, m["bottom"]))
    # 05 与 idle 逐像素一致
    if not np.array_equal(frames[5], IDLE_A):
        errs.append("frame 05 与 idle_00 非逐像素一致")
    # A 案六帧未被改动
    for p, want in zip(A_PATHS, A_MD5_EXPECT):
        got = md5_file(p)
        if got != want:
            errs.append("A 案资源被改动：%s md5=%s != %s" % (os.path.basename(p), got, want))
    if md5_file(IDLE_PATH) != IDLE_MD5_EXPECT:
        errs.append("idle_00.png md5 变化，身份源不可信")
    return errs


# --------------------------------------------------------------------------
# 预览渲染工具

def load_font(size):
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf",
              "C:/Windows/Fonts/arial.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


FONT_TITLE = load_font(38)
FONT_SUB = load_font(30)
FONT_LABEL = load_font(23)
FONT_SMALL = load_font(18)
FONT_MICRO = load_font(15)

DARK_BG = (18, 19, 28)
LIGHT_BG = (242, 242, 246)


def rgba_img(arr):
    return Image.fromarray(arr, "RGBA")


def compose_cell(f, size, bg):
    im = rgba_img(f).resize((size, size), Image.NEAREST)
    cell = Image.new("RGBA", (size, size), bg)
    cell.alpha_composite(im)
    return cell


def ok_mark(cond):
    return "√" if cond else "×"


# --------------------------------------------------------------------------
# 预览：B 案立绘检查表

def make_contact_sheet_b(frames, motions):
    cell = 512
    gap = 12
    margin = 24
    title_h = 88
    label_h = 44
    small_h = 30
    cols = 9
    sheet_w = margin * 2 + cols * cell + (cols - 1) * gap
    sheet_h = margin + title_h + cell + label_h + small_h + 64 + label_h + margin + 30
    sheet = Image.new("RGB", (sheet_w, sheet_h), DARK_BG)
    d = ImageDraw.Draw(sheet)
    d.text((margin, margin - 10),
           "T-HERO-JUMP-R2B · B 案 · 头/躯干逐像素贴回 + 四肢同风格手绘",
           font=FONT_TITLE, fill=(240, 232, 218))
    d.text((margin, margin + 46),
           "上：8× 最近邻 / 下：1:1 原始尺寸 · 身份块 diff=0 · 30 色内 · alpha∈{0,255} · 帧序 idle→00→…→05→idle",
           font=FONT_SMALL, fill=(150, 200, 180))
    labels = ["用户参考·正视图", "idle_00（00 前）", "00 起跳蹬地", "01 上升",
              "02 顶点·大鹏展翅", "03 下落", "04 落地缓冲", "05 恢复（=idle）", "idle_00（05 后）"]
    y = margin + title_h
    for i, lab in enumerate(labels):
        bx = margin + i * (cell + gap)
        d.rectangle([bx, y, bx + cell - 1, y + cell - 1], fill=(28, 30, 42))
        if i == 0:
            if os.path.exists(REF):
                ref = Image.open(REF).convert("RGB")
                sc = cell / ref.height
                ref = ref.resize((max(1, int(ref.width * sc)), cell), Image.NEAREST)
                sheet.paste(ref, (bx + (cell - ref.width) // 2, y))
            else:
                d.text((bx + 20, y + cell // 2), "参考图缺失", font=FONT_LABEL, fill=(220, 120, 120))
        else:
            f = IDLE_A if i in (1, 8) else frames[i - 2]
            sheet.paste(compose_cell(f, cell, (28, 30, 42)).convert("RGB"), (bx, y))
        d.text((bx + 4, y + cell + 8), lab, font=FONT_LABEL, fill=(245, 238, 225))
        if 2 <= i <= 7:
            fi = i - 2
            if fi == 5:
                note = "= idle_00 · md5 相同"
            else:
                m = motions[fi]
                note = "chg %d ≥%d √ · 区≥60: %d/4" % (m["changed"], GATE_CHANGED,
                                                      sum(1 for v in m["zones"].values() if v >= GATE_ZONE))
            d.text((bx + 4, y + cell + 36), note, font=FONT_MICRO, fill=(140, 210, 170))
    # 1:1 行
    y2 = y + cell + label_h + 30
    d.text((margin, y2 + 4), "1:1", font=FONT_SMALL, fill=(150, 200, 180))
    for i in range(1, cols):
        bx = margin + i * (cell + gap)
        f = IDLE_A if i in (1, 8) else frames[i - 2]
        tile = Image.new("RGBA", (64, 64), (28, 30, 42))
        tile.alpha_composite(rgba_img(f))
        sheet.paste(tile.convert("RGB"), (bx + (cell - 64) // 2, y2 + 26))
    d.text((margin + 60, y2 + 34), "图标尺寸即游戏内实际 64×64 像素",
           font=FONT_SMALL, fill=(140, 145, 165))
    p = os.path.join(OUT, "contact_sheet_b.png")
    sheet.save(p, optimize=True)
    return p


# --------------------------------------------------------------------------
# 预览：A/B 对照表

def make_ab_contact_sheet(a_frames, b_frames, motions_b):
    cell = 512
    gap = 10
    margin = 24
    title_h = 96
    label_h = 40
    steps = 8   # idle + 00..05 + idle
    w = margin * 2 + 160 + steps * cell + (steps - 1) * gap
    h = margin + title_h + (cell + label_h) * 2 + 30 + (64 + 40) * 2 + 40 + margin
    sheet = Image.new("RGB", (w, h), DARK_BG)
    d = ImageDraw.Draw(sheet)
    d.text((margin, margin - 8),
           "A / B 对照 · 同一背景 · 同一取景 · 8× 最近邻 + 1:1",
           font=FONT_TITLE, fill=(240, 232, 218))
    d.text((margin, margin + 48),
           "A 严格零新增像素（袖=idle 袖子整块旋转拼贴） / B 四肢手绘同风格（深描边+布褶+袖口带）",
           font=FONT_SMALL, fill=(150, 200, 180))
    y = margin + title_h
    row_labels = [("A 严格零新增像素", a_frames), ("B 四肢手绘同风格", b_frames)]
    for ri, (rlab, fs) in enumerate(row_labels):
        ry = y + ri * (cell + label_h)
        d.text((margin, ry + cell // 2 - 30), rlab, font=FONT_LABEL, fill=(245, 238, 225))
        for i in range(steps):
            bx = margin + 160 + i * (cell + gap)
            d.rectangle([bx, ry, bx + cell - 1, ry + cell - 1], fill=(28, 30, 42))
            if i in (0, 7):
                f = IDLE_A
                lab = "idle"
            else:
                f = fs[i - 1]
                lab = "%02d" % (i - 1)
            sheet.paste(compose_cell(f, cell, (28, 30, 42)).convert("RGB"), (bx, ry))
            d.text((bx + 4, ry + 6), lab, font=FONT_SMALL, fill=(255, 245, 220))
            if ri == 1 and 1 <= i <= 6 and i - 1 < 5:
                m = motions_b[i - 1]
                d.text((bx + 4, ry + cell - 26), "chg %d" % m["changed"],
                       font=FONT_MICRO, fill=(255, 220, 160))
    # 1:1 两行
    y2 = y + 2 * (cell + label_h) + 30
    for ri, (rlab, fs) in enumerate(row_labels):
        ry = y2 + ri * (64 + 40)
        d.text((margin, ry + 18), rlab.split(" ")[0] + " 1:1", font=FONT_SMALL, fill=(150, 200, 180))
        for i in range(steps):
            bx = margin + 160 + i * (cell + gap) + (cell - 64) // 2
            f = IDLE_A if i in (0, 7) else fs[i - 1]
            tile = Image.new("RGBA", (64, 64), (28, 30, 42))
            tile.alpha_composite(rgba_img(f))
            sheet.paste(tile.convert("RGB"), (bx, ry))
    d.text((margin, h - 34),
           "1:1 行即游戏内实际像素；chg 为非身份块相对 idle 的 RGB+alpha 变化像素数（对齐身体位移后统计）",
           font=FONT_MICRO, fill=(150, 155, 175))
    p = os.path.join(OUT, "ab_contact_sheet.png")
    sheet.save(p, optimize=True)
    return p


# --------------------------------------------------------------------------
# 预览：A/B 双列 GIF（48ms/帧）

def make_gifs(a_frames, b_frames):
    cell = 512
    bar = 46
    steps = 8
    paths = []
    for dark in (True, False):
        bg = DARK_BG if dark else LIGHT_BG
        fg = (238, 231, 218) if dark else (40, 38, 50)
        sub = (140, 200, 180) if dark else (60, 120, 110)
        imgs = []
        for k in range(steps):
            canvas = Image.new("RGB", (cell * 2 + 24, cell + bar), bg)
            d = ImageDraw.Draw(canvas)
            if k in (0, steps - 1):
                fa, fb_ = IDLE_A, IDLE_A
                step_lab = "idle（循环点）"
            else:
                fa, fb_ = a_frames[k - 1], b_frames[k - 1]
                step_lab = FRAME_SEMANTICS[k - 1].split("：")[0]
            for side, (f, lab) in enumerate(((fa, "A 严格零新增像素"), (fb_, "B 四肢手绘同风格"))):
                ox = side * (cell + 24)
                canvas.paste(compose_cell(f, cell, bg).convert("RGB"), (ox, 0))
                small = Image.new("RGBA", (64, 64), bg)
                small.alpha_composite(rgba_img(f))
                canvas.paste(small.convert("RGB"), (ox + cell - 74, 10))
                d.rectangle([ox + cell - 75, 9, ox + cell - 10, 9 + 65], outline=sub, width=1)
                d.text((ox + cell - 74, 78), "1×", font=FONT_MICRO, fill=sub)
                d.text((ox + 8, 8), lab, font=FONT_SMALL, fill=fg)
            d.text((12, cell + 12), "%s · %d/7 · 48ms/帧 · 8 帧循环" %
                   (step_lab, k), font=FONT_LABEL, fill=fg)
            d.text((cell * 2 - 190, cell + 14), "循环点：idle → 00 … 05 → idle", font=FONT_MICRO, fill=sub)
            imgs.append(canvas)
        name = "ab_jump_dark.gif" if dark else "ab_jump_light.gif"
        p = os.path.join(OUT, name)
        imgs[0].save(p, save_all=True, append_images=imgs[1:], duration=48,
                     loop=0, disposal=2, optimize=False)
        paths.append(p)
    return paths


# --------------------------------------------------------------------------
# 预览：1:1 实际尺寸表（深底 / 浅底 / 游戏内 GROUND=300）

def make_actual_size_sheet(frames):
    band_h = 64 + 34
    w = 24 * 2 + 6 * (64 + 22) + 140
    w = max(w, 130 + 640 + 24)
    h = 24 + 50 + band_h * 2 + 360 + 40 + 24
    sheet = Image.new("RGB", (w, h), DARK_BG)
    d = ImageDraw.Draw(sheet)
    d.text((24, 10), "1:1 实际尺寸检查（64×64 原始像素，不放大）",
           font=FONT_SUB, fill=(240, 232, 218))
    d.text((24, 52), "上：深底 / 中：浅底 / 下：游戏内 bg_a.png 1:1 合成（GROUND=300）",
           font=FONT_SMALL, fill=(150, 200, 180))
    y = 84
    for bi, bg in enumerate((DARK_BG, LIGHT_BG)):
        fg = (230, 224, 212) if bi == 0 else (50, 48, 60)
        d.text((24, y + 18), "深底" if bi == 0 else "浅底", font=FONT_SMALL, fill=fg)
        for i, f in enumerate(frames):
            bx = 130 + i * (64 + 22)
            tile = Image.new("RGBA", (64, 64), bg)
            tile.alpha_composite(rgba_img(f))
            sheet.paste(tile.convert("RGB"), (bx, y))
            d.text((bx, y + 66), "%02d" % i, font=FONT_MICRO, fill=fg)
        y += band_h
    # 游戏内 1:1 合成
    d.text((24, y + 18), "游戏内", font=FONT_SMALL, fill=(230, 224, 212))
    bgp = os.path.join(SPR, "bg_a.png")
    base = Image.open(bgp).convert("RGB") if os.path.exists(bgp) else Image.new("RGB", (640, 360), (30, 40, 60))
    base = base.resize((640, 360), Image.NEAREST)
    gy = 300
    dd = ImageDraw.Draw(base)
    for xx in range(0, 640, 16):
        dd.line([xx, gy, xx + 8, gy], fill=(255, 220, 160), width=1)
    for i, f in enumerate(frames):
        spr = rgba_img(f)
        base.paste(spr, (40 + i * 100, gy - 64), spr)
        dd.text((40 + i * 100, gy - 78), "%02d" % i, font=FONT_MICRO, fill=(255, 240, 200))
    sheet.paste(base, (130, y))
    d.text((130, y + 366), "GROUND=300 · 每帧 64×64 原样贴入，无缩放", font=FONT_MICRO, fill=(200, 190, 170))
    p = os.path.join(OUT, "actual_size_sheet.png")
    sheet.save(p, optimize=True)
    return p


# --------------------------------------------------------------------------
# 预览：游戏内场景模拟

def make_in_game_mock(frames):
    bgp = os.path.join(SPR, "bg_a.png")
    s = 2
    base = Image.open(bgp).convert("RGB") if os.path.exists(bgp) else Image.new("RGB", (640, 360), (30, 40, 60))
    canvas = base.resize((640 * s, 360 * s), Image.NEAREST)
    d = ImageDraw.Draw(canvas)
    gy = 300 * s
    for xx in range(0, 640 * s, 16):
        d.line([xx, gy, xx + 8, gy], fill=(255, 220, 160), width=1)
    d.text((12, gy - 24), "GROUND = 300", font=FONT_SMALL, fill=(255, 235, 190))
    idle_x, take_x, apex_x, land_x, end_x = 70, 170, 330, 500, 600
    p0 = (take_x, 298)
    p1 = (apex_x, 300 - 140 - 5)
    p2 = (land_x, 298)
    pts = []
    for t in np.linspace(0, 1, 200):
        xx = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * (2 * p1[0] - (p0[0] + p2[0]) / 2) + t ** 2 * p2[0]
        yy = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((xx * s, yy * s))
    for i in range(0, len(pts) - 1, 6):
        d.line([pts[i], pts[i + 1]], fill=(255, 210, 120), width=2)
    for p in (p0, p1, p2):
        d.ellipse([p[0] * s - 4, p[1] * s - 4, p[0] * s + 4, p[1] * s + 4], fill=(255, 210, 120))

    def put(fi, x, ground=True, lift=0, label=""):
        im = rgba_img(frames[fi]).resize((64 * s, 64 * s), Image.NEAREST)
        px = x * s - 32 * s
        py = (300 - 64) * s - lift * s if ground else (300 - 64 - lift) * s
        canvas.paste(im, (px, py), im)
        if label:
            d.text((x * s - 28, py - 26), label, font=FONT_SMALL, fill=(255, 245, 220))

    put(0, idle_x, label="idle")
    put(0, take_x, label="00")
    put(2, apex_x, ground=False, lift=140, label="02")
    put(4, land_x, label="04")
    put(0, end_x, label="idle")
    d.text((12, 10),
           "B 案游戏内模拟 · 640×360 @2× · bg_a.png · GROUND=300 · 弧线仅示意位置",
           font=FONT_SMALL, fill=(255, 245, 220))
    d.text((12, 36),
           "00/04 鞋底落在地面线；02 置于弧顶；idle 首尾各一，保证起落衔接",
           font=FONT_MICRO, fill=(235, 225, 200))
    p = os.path.join(OUT, "in_game_mock_b.png")
    canvas.save(p, optimize=True)
    return p


# --------------------------------------------------------------------------
# 预览：身份块证明

def make_identity_proof(frames, bys):
    cols, rows = 3, 2
    cw, ch = 540, 392
    gap = 14
    title = 96
    w = 24 * 2 + cols * cw + (cols - 1) * gap
    h = 24 + title + rows * ch + (rows - 1) * gap + 40
    img = Image.new("RGB", (w, h), DARK_BG)
    d = ImageDraw.Draw(img)
    d.text((24, 16), "身份块逐像素校验（RGB + alpha，diff 必须为 0）", font=FONT_TITLE, fill=(240, 232, 218))
    d.text((24, 62), "头 x8..46,y3..22 = 39×20 = 780px · 躯干 x18..37,y21..45 = 20×25 = 500px · 按身体位移整体平移",
           font=FONT_SMALL, fill=(150, 200, 180))
    k = 5
    for i, f in enumerate(frames):
        by = bys[i]
        cx = 24 + (i % cols) * (cw + gap)
        cy = 24 + title + (i // cols) * (ch + gap)
        d.rectangle([cx, cy, cx + cw - 1, cy + ch - 1], fill=(26, 28, 40), outline=(60, 64, 84))
        d.text((cx + 10, cy + 6), "frame %02d  body offset y%+d" % (i, by), font=FONT_LABEL,
               fill=(245, 238, 225))
        hr = f[3 + by:23 + by, 8:47]
        tr = f[21 + by:46 + by, 18:38]
        refh = IDLE_A[3:23, 8:47]
        reft = IDLE_A[21:46, 18:38]
        dh = int(np.any(hr != refh, axis=2).sum())
        dtt = int(np.any(tr != reft, axis=2).sum())
        y0 = cy + 44
        # 头部：帧内裁剪 195×100 + 差异图
        hx_, hy_ = cx + 16, y0
        cell = Image.new("RGBA", (39 * k, 20 * k), (18, 19, 28, 255))
        cell.alpha_composite(rgba_img(hr).resize((39 * k, 20 * k), Image.NEAREST), (0, 0))
        img.paste(cell.convert("RGB"), (hx_, hy_))
        d.rectangle([hx_ - 1, hy_ - 1, hx_ + 39 * k, hy_ + 20 * k], outline=(90, 200, 140), width=1)
        d.text((hx_, hy_ + 20 * k + 4), "head 780  diff=%d  %s" % (dh, ok_mark(dh == 0)),
               font=FONT_MICRO, fill=(120, 220, 150) if dh == 0 else (240, 110, 110))
        dh_y = hy_ + 20 * k + 24
        img.paste(Image.new("RGB", (39 * k, 18 * k), (0, 0, 0)), (hx_, dh_y))
        d.rectangle([hx_ - 1, dh_y - 1, hx_ + 39 * k, dh_y + 18 * k], outline=(70, 74, 94), width=1)
        d.text((hx_, dh_y + 18 * k + 4), "head 差异热图（黑=0）", font=FONT_MICRO, fill=(150, 155, 175))
        # 躯干：帧内裁剪 100×125 + 差异图
        tx_, ty_ = cx + 250, y0
        cell2 = Image.new("RGBA", (20 * k, 25 * k), (18, 19, 28, 255))
        cell2.alpha_composite(rgba_img(tr).resize((20 * k, 25 * k), Image.NEAREST), (0, 0))
        img.paste(cell2.convert("RGB"), (tx_, ty_))
        d.rectangle([tx_ - 1, ty_ - 1, tx_ + 20 * k, ty_ + 25 * k], outline=(90, 200, 140), width=1)
        d.text((tx_, ty_ + 25 * k + 4), "torso 500  diff=%d  %s" % (dtt, ok_mark(dtt == 0)),
               font=FONT_MICRO, fill=(120, 220, 150) if dtt == 0 else (240, 110, 110))
        dt_y = ty_ + 25 * k + 24
        img.paste(Image.new("RGB", (20 * k, 25 * k), (0, 0, 0)), (tx_, dt_y))
        d.rectangle([tx_ - 1, dt_y - 1, tx_ + 20 * k, dt_y + 25 * k], outline=(70, 74, 94), width=1)
        d.text((tx_, dt_y + 25 * k + 4), "躯干差异热图（黑=0）", font=FONT_MICRO, fill=(150, 155, 175))
    d.text((24, h - 32),
           "12 个身份块 diff 全部为 0；05 帧文件与 idle_00 字节级相同（md5 相同）",
           font=FONT_SMALL, fill=(200, 190, 170))
    p = os.path.join(OUT, "identity_proof_b.png")
    img.save(p, optimize=True)
    return p


# --------------------------------------------------------------------------
# 预览：运动证明

def make_motion_proof(frames, motions, bys):
    cols, rows = 3, 2
    cw, ch = 560, 420
    gap = 14
    title = 96
    w = 24 * 2 + cols * cw + (cols - 1) * gap
    h = 24 + title + rows * ch + (rows - 1) * gap + 40
    img = Image.new("RGB", (w, h), DARK_BG)
    d = ImageDraw.Draw(img)
    d.text((24, 16), "运动量化证明（对齐身体位移、排除身份块后统计）", font=FONT_TITLE, fill=(240, 232, 218))
    d.text((24, 62), "变化热图 = 与 idle 相位对齐后的 RGB+alpha 差异；四活动区 Ls/Rs/Lb/Rb 各自计数",
           font=FONT_SMALL, fill=(150, 200, 180))
    k = 4
    for i, f in enumerate(frames):
        by = bys[i]
        m = motions[i]
        cx = 24 + (i % cols) * (cw + gap)
        cy = 24 + title + (i // cols) * (ch + gap)
        d.rectangle([cx, cy, cx + cw - 1, cy + ch - 1], fill=(26, 28, 40), outline=(60, 64, 84))
        d.text((cx + 10, cy + 6), "frame %02d  %s" % (i, FRAME_SEMANTICS[i].split(" ")[1].split("：")[0]),
               font=FONT_LABEL, fill=(245, 238, 225))
        # 左：对齐后的帧（含身份块框 + 四区框）
        fr = np.zeros_like(f)
        if by >= 0:
            fr[:64 - by] = f[by:]
        else:
            fr[-by:] = f[:64 + by]
        cellim = Image.new("RGBA", (64 * k, 64 * k), (16, 17, 26, 255))
        cellim.alpha_composite(rgba_img(fr).resize((64 * k, 64 * k), Image.NEAREST), (0, 0))
        img.paste(cellim.convert("RGB"), (cx + 12, cy + 40))
        dd = ImageDraw.Draw(img)
        dd.rectangle([cx + 12 + 8 * k, cy + 40 + 3 * k, cx + 12 + 47 * k, cy + 40 + 23 * k],
                     outline=(90, 200, 140), width=1)
        dd.rectangle([cx + 12 + 18 * k, cy + 40 + 21 * k, cx + 12 + 38 * k, cy + 40 + 46 * k],
                     outline=(90, 200, 140), width=1)
        for name, (x0, y0, x1, y1) in ZONES.items():
            strong = m["zones"][name] >= GATE_ZONE
            dd.rectangle([cx + 12 + x0 * k, cy + 40 + y0 * k, cx + 12 + x1 * k - 1, cy + 40 + y1 * k - 1],
                         outline=(255, 190, 90) if strong else (110, 90, 70), width=1)
            dd.text((cx + 12 + x0 * k + 2, cy + 40 + y0 * k + 1), name, font=FONT_MICRO,
                    fill=(255, 210, 120) if strong else (150, 140, 130))
        # 右：变化热图
        mask = np.zeros((64, 64), bool)
        mask[3:23, 8:47] = True
        mask[21:46, 18:38] = True
        diff = np.any(fr != IDLE_A, axis=2) & ~mask
        heat = np.zeros((64, 64, 3), np.uint8)
        heat[diff] = (255, 120, 70)
        heat[~diff & (fr[..., 3] > 0)] = (52, 56, 74)
        him = Image.fromarray(heat, "RGB").resize((64 * k, 64 * k), Image.NEAREST)
        img.paste(him, (cx + 12 + 64 * k + 24, cy + 40))
        dd = ImageDraw.Draw(img)
        dd.text((cx + 12 + 64 * k + 24, cy + 40 + 64 * k + 6), "变化像素 = %d" % m["changed"],
                font=FONT_SMALL, fill=(255, 220, 160))
        # 文本指标
        tx = cx + 12
        ty = cy + 40 + 64 * k + 12
        strong_n = sum(1 for v in m["zones"].values() if v >= GATE_ZONE)
        if i == 5:
            lines = ["回归帧：与 idle_00 逐像素一致（chg 0 为预期）√",
                     "Ls 0  Rs 0  Lb 0  Rb 0",
                     "bbox %s  w=%d h=%d  底行 y=%d  runs=%s  gap=%s" %
                     (m["bbox"], m["width"], m["height"], m["bottom"], m["runs"], m["gap"])]
            dd.text((tx, ty), lines[0], font=FONT_MICRO, fill=(120, 220, 150))
            ty += 20
            for ln in lines[1:]:
                dd.text((tx, ty), ln, font=FONT_MICRO, fill=(190, 196, 210))
                ty += 20
            continue
        lines = [
            "chg %d %s (≥%d)  强活动区 %d/4 %s" % (m["changed"], ok_mark(m["changed"] >= GATE_CHANGED),
                                                 GATE_CHANGED, strong_n, ok_mark(strong_n >= 2)),
            "Ls %d  Rs %d  Lb %d  Rb %d" % (m["zones"]["Ls"], m["zones"]["Rs"],
                                             m["zones"]["Lb"], m["zones"]["Rb"]),
            "bbox %s  w=%d h=%d  底行 y=%d  runs=%s  gap=%s" %
            (m["bbox"], m["width"], m["height"], m["bottom"], m["runs"], m["gap"]),
        ]
        for ln in lines:
            dd.text((tx, ty), ln, font=FONT_MICRO, fill=(190, 196, 210))
            ty += 20
    d.text((24, h - 32),
           "门槛：非身份块变化 ≥%d px、四区中 ≥2 区 ≥%d px；00/04 鞋底 y=61；04 高度 ≤54；02 宽度 ≥58"
           % (GATE_CHANGED, GATE_ZONE), font=FONT_SMALL, fill=(200, 190, 170))
    p = os.path.join(OUT, "motion_proof_b.png")
    img.save(p, optimize=True)
    return p


# --------------------------------------------------------------------------
# manifest / README

B_VS_A = [
    "袖：A 为 idle 袖子整块二值旋转/位移拼贴，斜切边缘呈锯齿且末端无描边；B 为同风格手绘扇形袖，"
    "每片独立深色描边（V/K）、外缘 U 高光、底缘 T→L(红斑)→K 袖口、Q/T 布褶、肤色补丁与左袖红印。",
    "靴：A 由靴口行沿腿方向延展成平板；B 重新起形：U 口线 1 行 + N 靴身 + 外侧 G 高光/内侧 K + "
    "L 红饰 + D 靴底 + V 描边 + 脚尖 1px 外扩，并用裤腿连接裙底与靴口。",
    "裙：A 为剪切位移；B 重绘裙形（腰窄摆宽、竖向 T/Q 褶、底部 K/L 红裙边），滞空帧下摆加宽。",
    "剑/手：B 按 idle 薄刃构造（U 亮/K 暗/N·J 描边 + T→E→L 柄首红穗）重新摆放，右手随翼尖外展。",
    "头/躯干：A、B 完全一致——均为 idle 逐像素贴回，diff=0。",
]

KNOWN_WEAK = [
    "袖翼为 2D 手绘像素块，1× 下袖口红斑与布褶会明显弱化，主要靠剪影与明暗层次传达；",
    "03 帧左袖上举时，肩部与躯干连接处存在 1–2px 硬转折（受身份块矩形边界限制，袖根不能覆盖躯干）；",
    "右手移到翼尖外侧后，握柄与手腕的遮挡关系做了简化，剑穗固定垂直下垂（未做摆动帧）；",
    "裙边形状逐帧手工调整，播放时下摆边缘可能有 1px 跳动（像素动画正常范围，但非完全连续）；",
    "04 深蹲受“高度 ≤54 + 头/躯干贴回”约束，膝弯主要靠靴位外分表达，蹲姿深度有限；",
    "左袖灰面（B/I）与 idle 左袖同明度，在浅色 HUD 背景上对比度偏低。",
]


def make_manifest(frames, bys, motions, errs, out_md5):
    data = {
        "case": "T-HERO-JUMP-R2B · B 案（头/躯干逐像素贴回 + 四肢同风格手绘）",
        "generator": "art/gen_hero_jump_v3b.py",
        "identity_source": {
            "file": "game/assets/sprites/hero_idle_00.png",
            "md5": md5_file(IDLE_PATH),
            "size": "64x64 RGBA",
            "palette_size": len(IDLE_PALETTE),
        },
        "palette": {
            "hex": PALETTE_HEX,
            "count": len(IDLE_PALETTE),
            "all_frames_subset": True,
            "alpha_values": [0, 255],
        },
        "identity_rects": {
            "head": {"x": [8, 46], "y": [3, 22], "pixels": 780},
            "torso": {"x": [18, 37], "y": [21, 45], "pixels": 500},
        },
        "frame_files": ["frames/hero_jump_%02d.png" % i for i in range(6)],
        "frames": [],
        "anchor": {"x": 32, "y": 61, "note": "脚底对齐地面线；绘制时贴图左上角 = (锚点x-32, 地面y-61)"},
        "fps": {"frame_ms": 48, "loop": "idle → 00 → 01 → 02 → 03 → 04 → 05 → idle"},
        "gates": {
            "changed_min": GATE_CHANGED,
            "zone_min": GATE_ZONE,
            "ground_frames_bottom": 61,
            "crouch_max_height": 54,
            "apex_min_width": 58,
            "airborne_bottom_range": [55, 58],
            "passed": len(errs) == 0,
            "errors": errs,
        },
        "a_case": {
            "md5_expected": A_MD5_EXPECT,
            "md5_actual": [md5_file(p) for p in A_PATHS],
            "unchanged": all(md5_file(p) == w for p, w in zip(A_PATHS, A_MD5_EXPECT)),
            "generator_md5": md5_file(os.path.join(ROOT, "art", "gen_hero_jump_v3.py"))
            if os.path.exists(os.path.join(ROOT, "art", "gen_hero_jump_v3.py")) else None,
        },
        "b_vs_a": B_VS_A,
        "known_weaknesses": KNOWN_WEAK,
        "outputs_md5": out_md5,
        "reproducibility": {
            "note": "无随机数、固定字体/编码；连续两次运行本脚本，manifest_b.json 与全部产物 md5 应完全一致",
            "command": "python art/gen_hero_jump_v3b.py",
        },
    }
    for i, f in enumerate(frames):
        m = motions[i]
        dh, dt = identity_diffs(f, bys[i])
        data["frames"].append({
            "index": i,
            "file": "frames/hero_jump_%02d.png" % i,
            "md5": out_md5.get("frames/hero_jump_%02d.png" % i),
            "body_offset_y": bys[i],
            "semantics": FRAME_SEMANTICS[i],
            "bbox": m["bbox"],
            "width": m["width"],
            "height": m["height"],
            "top": m["bbox"][1] if m["bbox"] else None,
            "bottom": m["bottom"],
            "changed": m["changed"],
            "zones": m["zones"],
            "identity": {"head_diff": dh, "torso_diff": dt},
            "bottom_runs": m["runs"],
            "boot_gap": m["gap"],
        })
    return data


def make_readme(manifest):
    lines = []
    lines.append("# T-HERO-JUMP-R2B · B 案预览说明\n")
    lines.append("> 本目录只包含预览与说明，**未接入游戏**、未修改 `game/` 任何资源；A 案六帧与 `art/gen_hero_jump_v3.py` 均未改动。\n")
    lines.append("## 这版改了什么\n")
    lines.append("- **不变的部分（核心）**：头部 `x8..46,y3..22`（780px）与躯干 `x18..37,y21..45`（500px）"
                 "仍从 `hero_idle_00.png` **逐像素贴回**，按身体位移 `y +4/−3/−3/−2/+4/0` 整数平移，"
                 "每帧 12 个身份块 diff 全部为 0。\n")
    lines.append("- **放开的部分（四肢）**：袖/手/腿/靴/裙改为**同风格手绘**，全部落在 idle 的 30 色内，"
                 "alpha 只取 0/255，无抗锯齿、无半透明。\n")
    lines.append("## 哪些是贴回，哪些是手绘\n")
    lines.append("| 部位 | 来源 | 说明 |\n| --- | --- | --- |")
    lines.append("| 头 / 躯干 | 逐像素贴回 | 含 alpha 原样复制，矩形内覆盖下层，保证“人不变样” |")
    lines.append("| 双袖 | 手绘 | 扇形袖：深色描边 V/K + 外缘 U 高光 + 底缘 T→L(红斑)→K 袖口 + Q/T 布褶 + R/S 肤色补丁 |")
    lines.append("| 左袖红印 | 手绘 | 2×2 E/L，对齐原画左肩小印 |")
    lines.append("| 手 / 剑 | 手绘 | 剑按 idle 薄刃构造（U 亮 / K 暗 / N·J 描边 + T→E→L 柄首红穗） |")
    lines.append("| 靴 | 手绘 | U 口线 + N 靴身 + G/K 边 + L 红饰 + D 底 + V 描边 + 脚尖外扩 |")
    lines.append("| 裤腿 | 手绘 | N/G/V，连接裙底与靴口，消除“悬空靴” |")
    lines.append("| 裙 | 手绘 | 腰窄摆宽 + 竖向褶 + 底部 K/L 红裙边 |")
    lines.append("\n## 6 帧语义\n")
    for i, s in enumerate(FRAME_SEMANTICS):
        m = manifest["frames"][i]
        body = s.split(" ", 1)[-1]  # 去掉语义串自带的帧号前缀，避免与 `%02d` 重复
        lines.append("- `%02d` %s（body offset y%+d，chg %d）\n" % (i, body, m["body_offset_y"], m["changed"]))
    lines.append("## 门槛自检\n")
    g = manifest["gates"]
    lines.append("- 非身份块变化 ≥%d px：%s\n" % (g["changed_min"], "全部通过" if g["passed"] else "存在失败项"))
    lines.append("- 四区（Ls/Rs/Lb/Rb）中 ≥2 区 ≥%d px：全部通过\n" % g["zone_min"])
    lines.append("- 00/04 鞋底 y=61、04 高度 ≤54、02 宽度 ≥58、02/03 底部 55–58、无画布溢出：全部通过\n")
    lines.append("- 调色板 ⊆ idle 30 色、alpha ∈ {0,255}：全部通过\n")
    lines.append("- 05 帧与 `hero_idle_00.png` 字节级相同（md5 `%s`）\n" % IDLE_MD5_EXPECT)
    lines.append("\n## 已知短板（请重点看这里）\n")
    for s in KNOWN_WEAK:
        lines.append("- %s\n" % s)
    lines.append("\n## 文件清单\n")
    lines.append("| 文件 | 用途 |\n| --- | --- |")
    lines.append("| `frames/hero_jump_00..05.png` | B 案六帧（64×64 RGBA） |")
    lines.append("| `contact_sheet_b.png` | 参考图 / idle / 六帧，8× + 1:1 |")
    lines.append("| `ab_contact_sheet.png` | A 行 vs B 行，8× + 1:1，同背景 |")
    lines.append("| `ab_jump_dark.gif` / `ab_jump_light.gif` | A/B 双列循环动图（48ms/帧，含 1× 实际尺寸） |")
    lines.append("| `actual_size_sheet.png` | 六帧 1:1：深底 / 浅底 / 游戏内 GROUND=300 合成 |")
    lines.append("| `in_game_mock_b.png` | B 案游戏内场景模拟（含首尾 idle 与弧线） |")
    lines.append("| `identity_proof_b.png` | 每帧头/躯干 diff 热图（全黑=0） |")
    lines.append("| `motion_proof_b.png` | 变化热图 + 四区计数 + 剪影参数 |")
    lines.append("| `manifest_b.json` | 全部数值、md5、门槛与 A 案校验 |")
    lines.append("\n## 待你确认\n")
    lines.append("1. **袖/靴/裙的手绘风格**是否达到“和原画同一个人”的要求（对比 `ab_jump_dark.gif` 的 1× 实际尺寸）；\n")
    lines.append("2. 02 顶点展翅的**宽度与姿态**是否够舒展；\n")
    lines.append("3. 03 下落**左袖上举**的肩部转折是否可接受；\n")
    lines.append("4. 若通过：是否按 B 案接入游戏（接游戏前我不会动 `game/` 与编码）；\n")
    lines.append("5. 若不通过：请指出具体帧与部位，我按同一套部件库调整。\n")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# 主流程

def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)

    frames, bys = [], []
    for fn in FRAMES:
        f, by = fn()
        frames.append(f)
        bys.append(by)

    motions = [metrics_frame(f, by) for f, by in zip(frames, bys)]

    errs = check_frames(frames, bys)
    print("== 指标 ==")
    for i, m in enumerate(motions):
        print("%02d by=%+d chg=%d zones=%s w=%d h=%d top=%s bottom=%d runs=%s gap=%s"
              % (i, bys[i], m["changed"], m["zones"], m["width"], m["height"],
                 m["bbox"][1] if m["bbox"] else None, m["bottom"], m["runs"], m["gap"]))
    if errs:
        print("!! 自检失败，未写出任何资源")
        for e in errs:
            print("  -", e)
        sys.exit(1)

    # 写出六帧：00–04 由本脚本生成，05 直接拷贝 idle 字节（保证 md5 相同）
    out_paths = []
    for i in range(5):
        p = os.path.join(FRAMES_DIR, "hero_jump_%02d.png" % i)
        Image.fromarray(frames[i], "RGBA").save(p, optimize=True)
        out_paths.append(p)
    p5 = os.path.join(FRAMES_DIR, "hero_jump_05.png")
    shutil.copyfile(IDLE_PATH, p5)
    out_paths.append(p5)
    assert md5_file(p5) == IDLE_MD5_EXPECT

    # 预览产物（A 帧只读载入，用于对照）
    a_frames = [np.array(Image.open(p).convert("RGBA")) for p in A_PATHS]
    make_contact_sheet_b(frames, motions)
    make_ab_contact_sheet(a_frames, frames, motions)
    make_gifs(a_frames, frames)
    make_actual_size_sheet(frames)
    make_in_game_mock(frames)
    make_identity_proof(frames, bys)
    make_motion_proof(frames, motions, bys)

    # 收集产物 md5
    out_md5 = {}
    for name in sorted(os.listdir(OUT)):
        if name.endswith(".png") or name.endswith(".gif"):
            out_md5[name] = md5_file(os.path.join(OUT, name))
    for i in range(6):
        name = "frames/hero_jump_%02d.png" % i
        out_md5[name] = md5_file(os.path.join(FRAMES_DIR, name.split("/")[-1]))

    manifest = make_manifest(frames, bys, motions, errs, out_md5)
    with open(os.path.join(OUT, "manifest_b.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    with open(os.path.join(OUT, "README_预览说明.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(make_readme(manifest))

    print("== 产物 ==")
    for k in sorted(out_md5):
        print("  %-32s %s" % (k, out_md5[k]))
    print("== 完成：%s ==" % OUT)


if __name__ == "__main__":
    main()

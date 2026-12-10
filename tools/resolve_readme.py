# -*- coding: utf-8 -*-
"""Resolve the README conflict: keep both PWA and HD-hero entries."""
import io

P = "README.md"
lines = io.open(P, encoding="utf-8").read().splitlines(True)

start = next(i for i, l in enumerate(lines) if l.startswith("<<<<<<<"))
end = next(i for i, l in enumerate(lines) if l.startswith(">>>>>>>"))

new_block = """### v0.16 — 主角高清化 + 2 倍画布（当前）
- 主角改用 128×128 像素网格重绘（`art/gen_hero_hd.py`），头部按参考图重做：正面钟馗面具、黑色乌纱帽 + 朱红帽箍 + 两侧细长展脚、大金瞳黑瞳、怒眉、双獠牙、黑须
- 画布分辨率 640×360 → **1280×720**，渲染时整体 ×2（逻辑坐标不变，手感与关卡比例完全不动）
- 主角以 128px 原图绘制、按逻辑 64 显示，细节是原来的 4 倍
- 打包脚本改为内联 `assets/sprites_hd`
- 双端测试 16/16 通过

### v0.15 — iPhone PWA（添加到主屏幕即 App）
- 新增 PWA 安装支持：Safari「分享 → 添加到主屏幕」后全屏运行，无地址栏
- 应用图标：用户提供的封面插画方图（`pwa/icon-source.png`，与 v0.14 图标同源），含 maskable 版本
- 22 张 iOS 启动图（各机型竖屏 + 横屏），深色底 + 图标 + 标题
- `art/gen_pwa.py` 一键重新生成全部图标与启动图：`python art/gen_pwa.py`
- `deploy/` 目录已补齐 PWA 资源，任意静态托管即可安装
- 更新流程：服务器文件更新后，App 内重开即新版；若图标/启动图/名字有变，需删除主屏幕图标重新添加（iOS 缓存行为）

"""

lines[start:end + 1] = [new_block]
io.open(P, "w", encoding="utf-8").write("".join(lines))
print("README conflict resolved")

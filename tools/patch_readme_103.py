# -*- coding: utf-8 -*-
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

entry = """### v0.103 — 跨平台细节修复
- **时停金色拖尾改为逐像素着色**：原来依赖 `ctx.filter`（iOS Safari 不支持、部分安卓 WebView 也忽略），改用 HSV 手动着色，三端颜色一致
- **全屏键仅安卓显示**：iPhone Safari 无元素级 Fullscreen API，按钮直接隐藏；支持能力 + UA 双重判断
- **全屏切换更可靠**：增加 `fsWanted` 状态兜底（部分安卓内核对 `fullscreenElement` 上报滞后），进入/退出后延时重排两次
- **按键尺寸跟随画面缩放**：`applyControlScale(s)` 用画布缩放比驱动按键整体缩放（0.85×~1.5×），全屏放大后按键不再偏小
- Android 布局测试扩到 18 项，新增「iOS 隐藏全屏按钮」断言

"""

anchor = "### v0.102"
if "### v0.103" in s:
    print("already present")
else:
    i = s.find(anchor)
    assert i > 0, "anchor missing"
    s = s[:i] + entry + s[i:]
    io.open(P, "w", encoding="utf-8").write(s)
    print("README v0.103 added")

# -*- coding: utf-8 -*-
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

entry = """### v0.102 — 全屏与缩放修复
- 全屏键改为**切换**（进入/退出），图标随状态在 ⛶ / ⤡ 之间切换，监听 `fullscreenchange` 重排
- 移除 Android 按键的 CSS 双重缩小（`transform: scale` 与 `min(206px,46vh)` 叠加，导致全屏后按键过小），缩放系数改为 `0.56 × 视口高`
- 新增**缩放守卫**：拦截 Safari `gesturestart/change`、画布上的双击放大，`html,body` 加 `touch-action: manipulation`
- 说明：iPhone Safari 不支持元素级 Fullscreen API，iOS 的误放大问题靠缩放守卫 + 添加到主屏幕解决

"""

anchor = "### v0.101"
if "### v0.102" in s:
    print("already present")
else:
    i = s.find(anchor)
    assert i > 0, "anchor missing"
    s = s[:i] + entry + s[i:]
    io.open(P, "w", encoding="utf-8").write(s)
    print("README v0.102 added")

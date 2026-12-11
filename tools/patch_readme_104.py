# -*- coding: utf-8 -*-
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

entry = """### v0.104 — Android 双击缩放修复
- 双击缩放拦截从 canvas 提升到 **document**（Android Chrome 的缩放判定在文档层，挂在 canvas 上拦不住）
- 新增 `dblclick` 默认行为拦截、多指 `touchstart` 拦截（防双指缩放）
- 拦截逻辑排除 `button` 元素，保证「跳/斩/移/停/法/全屏」的 click 正常触发
- CSS：`#stage/#rot/#touch` 设 `touch-action: manipulation`，按键与摇杆保持 `none`（既不缩放也不滚动）

"""

anchor = "### v0.103"
if "### v0.104" in s:
    print("already present")
else:
    i = s.find(anchor)
    assert i > 0, "anchor missing"
    s = s[:i] + entry + s[i:]
    io.open(P, "w", encoding="utf-8").write(s)
    print("README v0.104 added")

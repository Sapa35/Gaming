# -*- coding: utf-8 -*-
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

entry = """### v0.105 — 时停改为可随时关闭的开关
- 时停期间再按一次（空格 / 手机「停」键）即可**提前结束**，不必等 3 秒耗尽
- 提前结束同样进入 **8 秒冷却**；开启后 0.12 秒内不响应关闭（防同帧误触）
- 提前结束时附带一圈解除特效（细环 + 烟尘 + 轻微闪白）
- 桌面端 HUD 提示改为「时停中 · 再按结束」
- 原本时长：普通 **3.0 秒**，法天象地期间 **4.0 秒**（3 × 4/3），冷却 8 秒
- 新增 `tools/test_ts_toggle.js` 验证 开启/关闭/冷却/自然耗尽

"""

anchor = "### v0.104"
if "### v0.105" in s:
    print("already present")
else:
    i = s.find(anchor)
    assert i > 0, "anchor missing"
    s = s[:i] + entry + s[i:]
    io.open(P, "w", encoding="utf-8").write(s)
    print("README v0.105 added")

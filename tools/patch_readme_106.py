# -*- coding: utf-8 -*-
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

entry = """### v0.106 — 时停时长与冷却调整
- 普通时停 **5 秒**（原 3 秒），法天象地期间 **7 秒**（原 4 秒）
- **取消冷却**：提前结束或自然耗尽后立即可以再次开启（`ts.cdMax = 0`）
- HUD 充能条按本次实际时长显示（`ts.tStart`），不再出现比例超过 1 的情况
- `DBG.stopNow()` 同步为 5/7 秒

"""

anchor = "### v0.105"
if "### v0.106" in s:
    print("already present")
else:
    i = s.find(anchor)
    assert i > 0, "anchor missing"
    s = s[:i] + entry + s[i:]
    io.open(P, "w", encoding="utf-8").write(s)
    print("README v0.106 added")

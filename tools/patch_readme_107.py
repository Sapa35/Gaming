# -*- coding: utf-8 -*-
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

entry = """### v0.107 — 时停改为充能池
- 时停不再是「开一次固定时长」，而是**充能池**：开启后每秒消耗 1 秒充能
- **取消时停不归零**：消耗 1 秒后取消，充能条从 4 秒（剩余值）开始回复
- 未开启时每秒回复 1 秒充能（从剩余值接着涨，直到上限）
- 上限：普通 **4 秒**，法天象地期间 **5 秒**（大招结束自动回落到 4 秒）
- 充能不足 0.5 秒时不能开启；HUD 进度条直接显示当前充能/上限
- 新增 `tools/test_ts_pool.js` 验证 消耗→取消→回复 的完整链路

"""

anchor = "### v0.106"
if "### v0.107" in s:
    print("already present")
else:
    i = s.find(anchor)
    assert i > 0, "anchor missing"
    s = s[:i] + entry + s[i:]
    io.open(P, "w", encoding="utf-8").write(s)
    print("README v0.107 added")

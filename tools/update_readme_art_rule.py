# -*- coding: utf-8 -*-
"""README: drop the "art must be script-generated" rule, document the current setup."""
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

start = s.index("## 美术管线规范")
end = s.index("## 兼容性要求（每次更新必做）")

new = """## 美术资源

**不再强制「美术必须由脚本生成」。** 资源怎么产生以效果优先，可以直接改图。

| 路径 | 内容 |
| --- | --- |
| `art/in/` | 参考图与中间产物（源素材，不进游戏包） |
| `art/gen_*.py` | 生成脚本，作为可重复批量出图的工具保留 |
| `game/assets/` | 游戏实际使用的资源，**允许直接编辑或替换** |
| `art/out/` | 预览图、对比图、指标（不进游戏包） |

约定：

- 改完资源必须重新打包单文件并跑双端测试，文档只要求结果可验收，不限制产出方式
- 脚本仍建议保留，方便下次批量重出；但不是提交前提

### 主角当前来源

`art/gen_hero_refactions.py` 以 `art/in/ref_char.png`（静态）与 `run_pose_A.png` / `run_pose_B.png`（跑姿）
为源，**只做轻微形变**（起伏 ≤2px、旋转 ≤1.6°、少量挤压）生成 22 帧，形象与参考图一致。

### 常用命令

```bash
python art/gen_hero_refactions.py   # 主角 22 帧
python art/gen_robots.py            # 敌人
python art/gen_world.py             # 场景
python art/build_game_single.py     # 打包单文件
node tools/test_all.js              # 双端验收
```

"""

s = s[:start] + new + s[end:]

s = s.replace("### v0.29 — 形象完全沿用参考图，只做动作形变（当前）", """### v0.30 — 移除「美术必须脚本生成」的约束（当前）
- README 删除 v0.20 定下的硬性规则（`art/gen_*.py` 是唯一产出途径、`game/assets/` 禁止手改）
- 改为：资源以效果优先，`game/assets/` 允许直接编辑或替换；脚本保留为批量出图工具
- 保留唯一硬要求：改完必须重新打包 + 双端测试全绿 + 更新版本记录

### v0.29 — 形象完全沿用参考图，只做动作形变""")

io.open(P, "w", encoding="utf-8").write(s)
print("README updated")

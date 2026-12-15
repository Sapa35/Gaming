# -*- coding: utf-8 -*-
"""Remove the 30-minute scheduled task from README."""
import io

P = "README.md"
s = io.open(P, encoding="utf-8").read()

old_row = "| 计划任务 TaoistZero-PushOnly | 每 30 分钟 | **只推送**已有提交；无提交时什么都不做 |\n"
new_row = "| ~~计划任务 TaoistZero-PushOnly~~ | ~~每 30 分钟~~ | **已停用**（2026-12-15 删除），现在只在提交后由钩子推送 |\n"

assert old_row in s, "row missing"
s = s.replace(old_row, new_row, 1)

old_note = "**刻意不做的事**：定时任务不会 git add / git commit，所以改到一半的代码永远不会被自动记进历史。\n"
new_note = ("**刻意不做的事**：定时任务不会 git add / git commit，所以改到一半的代码永远不会被自动记进历史。\n\n"
            "> 2026-12-15：已删除每 30 分钟的计划任务 `TaoistZero-PushOnly`。现在只在一次提交完成后由 post-commit 钩子自动推送，不再有后台定时行为。\n")
assert old_note in s, "note missing"
s = s.replace(old_note, new_note, 1)

old_cmd = """# 查看 / 移除计划任务
schtasks /query /tn TaoistZero-PushOnly
schtasks /delete /tn TaoistZero-PushOnly /f
"""
new_cmd = """# 计划任务已删除；如需彻底禁用自动推送，可删掉 .git/hooks/post-commit
"""
assert old_cmd in s, "cmd block missing"
s = s.replace(old_cmd, new_cmd, 1)

io.open(P, "w", encoding="utf-8").write(s)
print("README auto-sync section updated")

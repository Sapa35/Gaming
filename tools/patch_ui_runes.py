# -*- coding: utf-8 -*-
"""Smaller right-side buttons + rune ring decoration on all four."""
import io
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "game", "index.html")
VARS = os.path.join(ROOT, "game", "assets", "ui", "ui_vars.css")

css_vars = io.open(VARS, encoding="utf-8").read().strip()
html = io.open(HTML, encoding="utf-8").read()

# 1) 重新嵌入 :root 变量（新增 --rune）
start = html.index("  :root {")
end = html.index("}\n", start) + 2
html = html[:start] + "  :root {\n" + "\n".join("  " + l for l in css_vars.splitlines()) + "\n  }\n" + html[end:]

# 2) 符文环替代虚线环
old_after = """  /* 八卦刻度装饰 */
  body.touch .btn::after {
    content: ''; position: absolute; inset: -5px; border-radius: 50%;
    border: 1px dashed rgba(160, 220, 250, .22);
    pointer-events: none;
  }"""
new_after = """  /* 符文环装饰（缓慢旋转） */
  body.touch .btn::after {
    content: ''; position: absolute; inset: -14%;
    background: var(--rune) center / contain no-repeat;
    opacity: .8; pointer-events: none;
    animation: runeSpin 26s linear infinite;
  }
  @keyframes runeSpin { from { transform: rotate(0deg) } to { transform: rotate(360deg) } }
  @media (prefers-reduced-motion: reduce) { body.touch .btn::after { animation: none } }"""
assert old_after in html, "dashed ring block missing"
html = html.replace(old_after, new_after)

# 3) 四个键整体缩小并重新定位
old_sizes = """  body.touch #btn-jump   { right: 0;     bottom: 0;     width: 96px; height: 96px; }
  body.touch #btn-attack { right: 104px; bottom: 6px;   width: 82px; height: 82px; }
  body.touch #btn-roll   { right: 2px;   bottom: 104px; width: 74px; height: 74px; }
  body.touch #btn-stop   { right: 88px;  bottom: 96px;  width: 60px; height: 60px; }"""
new_sizes = """  body.touch #btn-jump   { right: 0;    bottom: 0;    width: 84px; height: 84px; }
  body.touch #btn-attack { right: 92px; bottom: 4px;  width: 70px; height: 70px; }
  body.touch #btn-roll   { right: 4px;  bottom: 92px; width: 62px; height: 62px; }
  body.touch #btn-stop   { right: 80px; bottom: 86px; width: 50px; height: 50px; }"""
assert old_sizes in html, "size block missing"
html = html.replace(old_sizes, new_sizes)

html = html.replace("    width: 236px; height: 236px;", "    width: 206px; height: 206px;")

io.open(HTML, "w", encoding="utf-8").write(html)
print("buttons resized + rune ring attached, html chars:", len(html))

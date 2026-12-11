# -*- coding: utf-8 -*-
import io

P = "tools/test_android_layout.js"
s = io.open(P, encoding="utf-8").read()
lit = chr(92) + "n"          # 字面量反斜杠 + n
real = chr(10)
n = s.count(lit)
s = s.replace(lit + "    check(", real + "    check(")
s = s.replace(lit + "  await", real + "  await")
io.open(P, "w", encoding="utf-8").write(s)
print("literal newlines fixed:", n)

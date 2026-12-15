# -*- coding: utf-8 -*-
"""Time-stop: 5s normal / 7s during ult, no cooldown."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "game", "game.js")
s = io.open(JS, encoding="utf-8").read()


def rep(old, new, tag):
    global s
    if old not in s:
        sys.exit("anchor missing: " + tag)
    s = s.replace(old, new, 1)
    print("ok:", tag)


rep("const ts = { active: false, t: 0, cd: 0, max: 3.0, cdMax: 8.0, ring: 0 };",
    "const ts = { active: false, t: 0, cd: 0, max: 5.0, cdMax: 0, ring: 0, tStart: 5.0 };",
    "ts constants")

rep("      ts.active = true; ts.t = ts.max * (ult.active ? 4 / 3 : 1); ts.ring = 0;",
    "      ts.active = true; ts.t = ult.active ? 7 : 5; ts.tStart = ts.t; ts.ring = 0;",
    "duration 5/7")

rep("      ts.active = false; ts.t = 0; ts.cd = ts.cdMax;",
    "      ts.active = false; ts.t = 0; ts.cd = 0;",
    "no cooldown on stop")

rep("    if (ts.t <= 0) { ts.active = false; ts.cd = ts.cdMax; }",
    "    if (ts.t <= 0) { ts.active = false; ts.cd = 0; }",
    "no cooldown on expire")

rep("  const ratio = ts.active ? ts.t / ts.max : 1 - ts.cd / ts.cdMax;",
    "  const ratio = ts.active ? Math.min(1, ts.t / (ts.tStart || ts.max)) : 1;",
    "hud ratio")

io.open(JS, "w", encoding="utf-8").write(s)
print("done")

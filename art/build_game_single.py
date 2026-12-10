"""Bundle the game into ONE self-contained HTML (all sprites inlined as data URIs).

No relative paths -> works no matter where the file is opened from (zip preview,
file://, sandboxed iframe, e-mail attachment).
"""
import base64
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "game")
ASSETS = os.path.join(GAME, "assets")

HERO = {"idle": 4, "run": 6, "attack": 5, "block": 3, "jump": 4}
BOTS = {"idle": 4, "walk": 4, "attack": 4, "guard": 3, "jump": 3}
TYPES = ["reaper", "brute", "sniper", "drone"]


def collect():
    items = {}
    for anim, n in HERO.items():
        for i in range(n):
            p = os.path.join(ASSETS, "sprites", f"hero_{anim}_{i:02d}.png")
            items[f"hero_{anim}_{i}"] = p
    for t in TYPES:
        for anim, n in BOTS.items():
            for i in range(n):
                p = os.path.join(ASSETS, "sprites", f"enemy_{t}_{anim}_{i:02d}.png")
                items[f"enemy_{t}_{anim}_{i}"] = p
    for i in range(3):
        items[f"fx_slash_{i}"] = os.path.join(ASSETS, "fx", f"fx_slash_{i:02d}.png")
    items["tiles"] = os.path.join(ASSETS, "tiles", "tileset_16.png")
    items["bg"] = os.path.join(ASSETS, "bg_city.png")
    items["fg"] = os.path.join(ASSETS, "fg_near.png")
    items["talisman"] = os.path.join(ASSETS, "talisman.png")
    for name in ("bg_a", "bg_b", "bg_c"):
        items[name] = os.path.join(ASSETS, "sprites", name + ".png")
    for k in ("ac", "billboard", "awning", "tank"):
        items["prop_" + k] = os.path.join(ASSETS, "sprites", "prop_" + k + ".png")
    for i in range(1, 7):
        items["mid_b%d" % i] = os.path.join(ASSETS, "sprites", "mid_b%d.png" % i)
    for k in ("torii", "paifang", "bridge", "ruins"):
        items["lm_" + k] = os.path.join(ASSETS, "sprites", "lm_" + k + ".png")
    for i in range(4):
        items["txt_death_%d" % i] = os.path.join(ASSETS, "sprites", "txt_death_%d.png" % i)
    items["txt_victory"] = os.path.join(ASSETS, "sprites", "txt_victory.png")
    items["ult_idle"] = os.path.join(ASSETS, "sprites", "ult_idle.png")
    items["fx_sky"] = os.path.join(ASSETS, "sprites", "fx_sky.png")
    for k in ("rail", "debris"):
        items["fg_" + k] = os.path.join(ASSETS, "sprites", "fg_" + k + ".png")
    return items


def data_uri(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def main():
    items = collect()
    missing = [k for k, p in items.items() if not os.path.exists(p)]
    if missing:
        raise SystemExit("missing: " + ", ".join(missing))

    payload = {k: data_uri(p) for k, p in items.items()}
    blob = "{" + ",".join(f'"{k}":"{v}"' for k, v in payload.items()) + "}"

    with open(os.path.join(GAME, "game.js"), encoding="utf-8") as f:
        js = f.read()

    # keep index.html as the single source of truth for markup + styles
    with open(os.path.join(GAME, 'index.html'), encoding='utf-8') as f:
        html = f.read()
    inject = (
        '<script>window.ASSET_DATA = ' + blob + ';</script>\n<script>\n' + js + '\n</script>'
    )
    html = html.replace('<script src="game.js"></script>', inject)

    out = os.path.join(ROOT, "taoist_game.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    size = os.path.getsize(out) / 1024 / 1024
    print(f"built {out}  ({size:.2f} MB, {len(payload)} images inlined)")


if __name__ == "__main__":
    main()

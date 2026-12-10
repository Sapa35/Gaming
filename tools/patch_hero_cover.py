# -*- coding: utf-8 -*-
"""Redraw the hero to match the cover art: horns, red band hat with long wing,
gold filigree forehead, longer beard, diagonal red sash, gold trim."""
import io
import sys

P = "art/gen_hero.py"
s = io.open(P, encoding="utf-8").read()


def rep(old, new):
    global s
    if old not in s:
        sys.exit("anchor missing:\n" + old[:120])
    s = s.replace(old, new)


# ---------------------------------------------------------------- head
start = s.index("def zhongkui_side(img, hx, hy):")
end = s.index("def leg(img, hip, knee, foot, front=True):")
new_head = '''def zhongkui_side(img, hx, hy):
    """3/4 profile head matching the cover: red mask, horns, gold filigree,
    black hat with red band + long trailing wing, long beard."""
    # long trailing wing (behind the head, sweeps back-left)
    rect(img, hx - 16, hy - 9, hx - 7, hy - 7, (24, 20, 30))
    rect(img, hx - 16, hy - 9, hx - 15, hy - 7, (48, 40, 62))
    px(img, hx - 16, hy - 10, GOLD)

    # hat: crown -> red band -> brim
    rect(img, hx - 7, hy - 12, hx + 5, hy - 8, (46, 40, 58))
    rect(img, hx - 7, hy - 12, hx + 5, hy - 12, (74, 66, 90))
    rect(img, hx - 7, hy - 9, hx + 5, hy - 8, RED)
    rect(img, hx - 8, hy - 8, hx + 7, hy - 7, (28, 24, 36))
    rect(img, hx - 8, hy - 8, hx - 7, hy - 7, (54, 46, 68))

    # horns: near one big, far one hinted
    poly(img, [(hx - 2, hy - 7), (hx - 5, hy - 12), (hx + 1, hy - 8)], MASK_D)
    px(img, hx - 5, hy - 12, (168, 84, 70))
    px(img, hx + 4, hy - 8, MASK_D)

    # mask shell (tapered)
    rows = [(hy - 6, 4, 5), (hy - 5, 5, 5), (hy - 4, 5, 5), (hy - 3, 5, 5),
            (hy - 2, 5, 5), (hy - 1, 5, 5), (hy, 5, 4), (hy + 1, 4, 4),
            (hy + 2, 4, 3), (hy + 3, 3, 2)]
    for (y, l, r) in rows:
        rect(img, hx - l, y, hx + r, y, MASK)
        px(img, hx - l, y, MASK_L)
        px(img, hx + r, y, MASK_D)

    # forehead plane + cheek shadow (gives the 3/4 read)
    rect(img, hx - 4, hy - 6, hx + 3, hy - 5, MASK_L)
    rect(img, hx + 2, hy - 3, hx + 5, hy + 1, (146, 28, 36))
    rect(img, hx - 5, hy - 2, hx - 4, hy + 1, (196, 62, 56))

    # gold filigree talisman on the forehead
    px(img, hx, hy - 5, GOLD)
    px(img, hx - 1, hy - 4, GOLD)
    px(img, hx + 1, hy - 4, GOLD)
    px(img, hx, hy - 3, GOLD_D)

    # brow
    rect(img, hx + 1, hy - 3, hx + 4, hy - 3, INK)

    # eye: gold, 2x2 with a white core
    rect(img, hx + 2, hy - 2, hx + 4, hy - 1, EYE)
    px(img, hx + 3, hy - 2, (255, 250, 216))
    px(img, hx + 4, hy - 1, (198, 132, 36))

    # nose + fanged mouth
    px(img, hx + 5, hy, MASK_D)
    px(img, hx + 5, hy + 1, MASK)
    rect(img, hx + 1, hy + 2, hx + 4, hy + 2, INK)
    px(img, hx + 4, hy + 2, (244, 240, 230))
    px(img, hx + 1, hy + 2, (244, 240, 230))

    # long beard: 4 strands falling over the collar
    beard = [(-4, 6), (-1, 8), (2, 7), (4, 5)]
    for (dx, ln) in beard:
        x = hx + dx
        rect(img, x, hy + 3, x + 1, hy + 3 + ln, INK)
    rect(img, hx - 5, hy + 3, hx - 4, hy + 8, (30, 24, 33))
    rect(img, hx + 5, hy + 2, hx + 6, hy + 6, (30, 24, 33))


'''
s = s[:start] + new_head + s[end:]

# ---------------------------------------------------------------- sash + trim
rep('''    nk = j["neck"]
    poly(img, [(nk[0] - 3, nk[1]), (nk[0] + 3, nk[1]), (wx + 2, wy - 3), (wx - 3, wy - 3)],
         RED_D)''',
    '''    # diagonal red sash across the chest (like the cover), gold-edged
    line(img, (sh_b[0] + 1, sh_b[1] + 1), (wx + 5, wy - 1), RED, 3)
    line(img, (sh_b[0] + 2, sh_b[1] + 1), (wx + 4, wy - 2), (224, 60, 70), 1)
    line(img, (sh_b[0] + 1, sh_b[1] + 3), (wx + 5, wy + 1), GOLD, 1)

    nk = j["neck"]
    poly(img, [(nk[0] - 3, nk[1]), (nk[0] + 3, nk[1]), (wx + 2, wy - 3), (wx - 3, wy - 3)],
         RED_D)''')

io.open(P, "w", encoding="utf-8").write(s)
print("hero redrawn to match the cover")

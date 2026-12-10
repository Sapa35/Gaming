"""Three enemy types, same 48x48 rig as the hero. Facing -x is handled by mirroring at
import time in Unity, so these face +x like the hero (engine flips the transform)."""
import os

from gen_hero import draw_hero, pose_idle, pose_run
from pix import add_outline, add_rim, new, px, rect, scale_nn

# ---------------------------------------------------------------- configs
UNITS = {
    # 打手 / Thug: olive work jacket, flat cap, metal pipe
    "thug": dict(
        col=dict(SUIT=(48, 54, 44), SUIT_D=(30, 34, 28), SUIT_L=(68, 76, 62),
                 BOOT=(20, 22, 18), SHIRT=(186, 178, 156), TIE=(48, 54, 44),
                 HAIR=(44, 34, 26), HAIR_L=(74, 58, 44),
                 RIM_L=(255, 120, 60), RIM_R=(255, 60, 120)),
        gear="cap", weapon="pipe",
    ),
    # 枪手 / Gunman: long maroon coat, fedora, pistol
    "gunman": dict(
        col=dict(SUIT=(56, 34, 44), SUIT_D=(36, 21, 29), SUIT_L=(82, 52, 64),
                 BOOT=(24, 16, 22), SHIRT=(206, 196, 184), TIE=(150, 40, 60),
                 HAIR=(30, 20, 26), HAIR_L=(54, 38, 46),
                 RIM_L=(120, 220, 255), RIM_R=(255, 60, 120)),
        gear="fedora", weapon="pistol",
    ),
    # 镇暴 / Riot: plated armour, full helmet with cyan visor, baton
    "riot": dict(
        col=dict(SUIT=(56, 62, 80), SUIT_D=(36, 40, 56), SUIT_L=(84, 92, 116),
                 BOOT=(30, 33, 44), SHIRT=(70, 76, 96), TIE=(56, 62, 80),
                 HAIR=(30, 30, 38), HAIR_L=(52, 54, 66),
                 SKIN=(190, 176, 168), SKIN_D=(140, 128, 122), SKIN_L=(214, 202, 194),
                 RIM_L=(150, 240, 255), RIM_R=(255, 60, 140)),
        gear="helmet", weapon="pipe",
    ),
}


def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    made = []
    for name, cfg in UNITS.items():
        j = pose_idle(0)
        # weapon hand positions per silhouette
        if cfg["weapon"] == "pistol":
            j["hand_f"] = (36, 25)
            j["el_f"] = (33, 26)
            j["tip"] = (44, 24)
        elif cfg["weapon"] == "pipe":
            j["hand_f"] = (35, 28)
            j["el_f"] = (33, 27)
            j["tip"] = (41, 42)
        img = draw_hero(j, col=cfg["col"], gear=cfg["gear"], weapon=cfg["weapon"],
                        armor=(name == "riot"))
        f = os.path.join(outdir, f"enemy_{name}_idle_00.png")
        img.save(f)
        made.append((f"enemy_{name}", img))

        j2 = pose_run(0)
        j2["hand_f"] = j2["hand_f"]
        img2 = draw_hero(j2, col=cfg["col"], gear=cfg["gear"], weapon="pipe"
                         if cfg["weapon"] != "pistol" else "pistol")
        img2.save(os.path.join(outdir, f"enemy_{name}_run_00.png"))
        made.append((f"enemy_{name}_run", img2))
    return made


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    made = build(os.path.join(here, "out", "sprites"))
    strip = new(48 * len(made) * 5, 48 * 5)
    for i, (_, im) in enumerate(made):
        strip.alpha_composite(scale_nn(im, 5), (i * 48 * 5, 0))
    strip.save(os.path.join(here, "out", "enemy_preview.png"))
    print("ok", len(made))

"""Tiny skeleton + keyframe interpolator shared by the hero and the robots.

A pose is just a dict of joint -> (x, y). Animations are authored as key poses at
normalised times and sampled at N frames, which is why the frame sets stay
consistent: every action moves the same skeleton.
"""

JOINTS = ("head", "neck", "sh_b", "sh_f", "el_b", "hand_b", "el_f", "hand_f",
          "waist", "hip_b", "hip_f", "knee_b", "foot_b", "knee_f", "foot_f", "tip")

BASE = {
    "head": (32, 14), "neck": (32, 21),
    "sh_b": (24, 24), "sh_f": (40, 24),
    "el_b": (20, 31), "hand_b": (19, 36),
    "el_f": (44, 31), "hand_f": (45, 36),
    "waist": (32, 36),
    "hip_b": (28, 37), "hip_f": (36, 37),
    "knee_b": (26, 47), "foot_b": (25, 60),
    "knee_f": (38, 47), "foot_f": (39, 60),
    "tip": (56, 27),
}


def pose(**kw):
    p = dict(BASE)
    p.update(kw)
    return p


def ease(t, kind="smooth"):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    if kind == "linear":
        return t
    if kind == "in":
        return t * t
    if kind == "out":
        return 1 - (1 - t) ** 2
    if kind == "snap":          # fast start, long settle — good for slashes
        return 1 - (1 - t) ** 3
    return t * t * (3 - 2 * t)


def lerp_pose(a, b, t):
    out = {}
    for k in JOINTS:
        va, vb = a[k], b[k]
        out[k] = (va[0] + (vb[0] - va[0]) * t, va[1] + (vb[1] - va[1]) * t)
    return out


def sample(keys, n, loop=False, kind="smooth"):
    """keys: [(t, pose), ...] with t ascending in 0..1. Returns n poses."""
    keys = sorted(keys, key=lambda kv: kv[0])
    frames = []
    for i in range(n):
        u = (i / n) if loop else (i / (n - 1) if n > 1 else 0.0)
        p0, p1 = keys[0][1], keys[-1][1]
        t0, t1 = keys[0][0], keys[-1][0]
        for (ta, pa), (tb, pb) in zip(keys, keys[1:]):
            if u <= tb or (tb, pb) == keys[-1]:
                p0, p1, t0, t1 = pa, pb, ta, tb
                if u <= tb:
                    break
        span = (t1 - t0) or 1.0
        local = ease(min(1.0, max(0.0, (u - t0) / span)), kind)
        frames.append(lerp_pose(p0, p1, local))
    return frames

# -*- coding: utf-8 -*-
"""Measure the reference sprite: native pixel grid, palette, exact reconstruction error."""
import json
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "head_ref.png")


def block_uniformity(a, k):
    """Fraction of pixels identical to their k-block's top-left sample."""
    h, w, _ = a.shape
    yy = (np.arange(h) // k) * k
    xx = (np.arange(w) // k) * k
    rep = a[np.ix_(yy, xx)]
    same = np.all(rep == a, axis=2)
    return float(same.mean())


def main():
    im = Image.open(SRC).convert("RGB")
    a = np.array(im)
    h, w, _ = a.shape
    print(f"source {w}x{h}")

    scores = {k: block_uniformity(a, k) for k in range(2, 11)}
    for k, v in sorted(scores.items(), key=lambda kv: -kv[1]):
        print(f"  block {k:2d} uniformity {v*100:6.2f}%")
    best = max(scores, key=scores.get)
    print("best block =", best)

    # exact recovery at the best block
    hh, ww = h // best, w // best
    rec_small = a[::best, ::best][:hh, :ww]
    rec = np.repeat(np.repeat(rec_small, best, axis=0), best, axis=1)
    diff = np.any(rec != a[:hh * best, :ww * best], axis=2)
    print(f"native {ww}x{hh}, mismatch vs source {diff.mean()*100:.2f}%")

    pal = np.unique(rec_small.reshape(-1, 3), axis=0)
    print("palette size", len(pal))

    info = {
        "source": [w, h],
        "block": best,
        "native": [ww, hh],
        "mismatch_pct": round(float(diff.mean() * 100), 2),
        "palette": len(pal),
    }
    with open(os.path.join(HERE, "out", "ref_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=2)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()

"""thumbfoot.py TAKE: when a thumb presses a key: the footprint of its end-bone skin near the key surface (within 3 mm of
the lowest thumb skin): width across the keys, where its two edges sit about the key centre (+ = toward the fingers), the
end bone's heading from the key's long axis (deg, seen from above) and its roll (pad normal's tilt from straight down)."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.piano import is_black, key_x
from blockout.action import MESH_JSON
from blockout.rig.skeleton import Skeleton
d = json.load(open(sys.argv[1])); M = json.load(open(MESH_JSON))["hands"]
for h in "RL":
    sk = Skeleton(h, thumb_axis=d.get("thumb_axis", "rest")); D = M[h]
    V = np.array(D["verts"]); V = sk.h0["wrist"] + sk.scale * (V - sk.h0["wrist"])
    bones = sorted({b for w in D["weights"] for b in w}); W = np.zeros((len(V), len(bones)))
    for i, w in enumerate(D["weights"]):
        for b, x in w.items(): W[i, bones.index(b)] = x
    th = W[:, bones.index("finger1-3")] > 0.5; sg = 1 if h == "R" else -1
    for blk in (False, True):
        rows = []
        for fr in d["frames"][::6]:
            ps = [int(p) for p, hf in fr["press"].items() if hf[0] == h and int(hf[1]) == 1 and bool(is_black(int(p))) == blk]
            if not ps: continue
            H = fr["hands"][h]; Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
            acc = np.zeros((len(V), 3))
            for k, b in enumerate(bones):
                m = W[:, k] > 1e-4; acc[m] += W[m, k, None] * ((V[m] - sk.h0[b]) @ (Wd[b] @ sk.R0[b].T).T + Hd[b])
            T = acc[th]; low = T[T[:, 2] < T[:, 2].min() + 0.003]; x = sg * (low[:, 0] - key_x(ps[0])) * 1e3
            Rb = Wd["finger1-3"]; y = Rb[:, 1]; z = Rb[:, 2]
            rows.append((np.ptp(x), x.min(), x.max(), np.degrees(np.arctan2(sg * y[0], y[1])), np.degrees(np.arccos(np.clip(-z[2], -1, 1))), np.degrees(np.arcsin(np.clip(y[2], -1, 1))),
                         sg * (H["pads"][0][0] - key_x(ps[0])) * 1e3))
        a = np.array(rows); q = lambda c: np.percentile(a[:, c], [10, 50, 90]).round(1).tolist()
        print(h, "black" if blk else "white", len(a), "| footprint width", q(0), "edges", q(1), q(2), "| heading", q(3), "roll-from-down", q(4), "pitch", q(5), "| pad dx", q(6))

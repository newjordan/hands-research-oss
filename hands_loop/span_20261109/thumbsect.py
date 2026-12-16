"""thumbsect.py: the thumb end bone's skin cross-section in the bone frame (x across, z toward the pad): extents at shares
u of the bone, and the same for the index, for the asset selected by HAND_ASSET."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.action import MESH_JSON
from blockout.rig.skeleton import Skeleton
sk = Skeleton("R"); D = json.load(open(MESH_JSON))["hands"]["R"]; V = np.array(D["verts"]); V = sk.h0["wrist"] + sk.scale * (V - sk.h0["wrist"])
for b, nxt in (("finger1-3", None), ("finger1-2", "finger1-3"), ("finger2-3", None)):
    m = np.array([w.get(b, 0) > 0.5 for w in D["weights"]]); loc = (V[m] - sk.h0[b]) @ sk.R0[b]
    L = loc[:, 1].max() if nxt is None else np.linalg.norm(sk.h0[nxt] - sk.h0[b])
    print(b, "verts", int(m.sum()), "skin length mm", round(L * 1e3, 1))
    for u in (0.2, 0.4, 0.6, 0.8, 0.95):
        s = loc[abs(loc[:, 1] - u * L) < 0.003] * 1e3
        if len(s): print("   u %.2f  x %5.1f .. %5.1f (width %4.1f)   z %5.1f .. %5.1f (thick %4.1f)" % (u, s[:, 0].min(), s[:, 0].max(), np.ptp(s[:, 0]), s[:, 2].min(), s[:, 2].max(), np.ptp(s[:, 2])))

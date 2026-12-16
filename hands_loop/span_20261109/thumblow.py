"""thumblow.py TAKE: at frames where a thumb presses a white key: where the thumb's lowest skin sits against its pad point
(mm: z below the pad, sideways from the pad toward the hand's pinky side, along the key), which bone owns it, and the thumb
joint angles against their limits."""
import json, os, sys, collections
os.environ.setdefault("HAND_SCALE", "1")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.piano import is_black, key_x
from blockout.action import MESH_JSON
from blockout.rig.skeleton import Skeleton, LIMITS
d = json.load(open(sys.argv[1])); M = json.load(open(MESH_JSON))["hands"]
for h in "RL":
    sk = Skeleton(h, thumb_axis=d.get("thumb_axis", "rest")); D = M[h]
    V = np.array(D["verts"]); V = sk.h0["wrist"] + sk.scale * (V - sk.h0["wrist"])
    bones = sorted({b for w in D["weights"] for b in w}); W = np.zeros((len(V), len(bones)))
    for i, w in enumerate(D["weights"]):
        for b, x in w.items(): W[i, bones.index(b)] = x
    dom = np.array([bones[k] for k in W.argmax(1)]); th = np.array([b.startswith("finger1") for b in dom])
    rows = []; ang = collections.defaultdict(list); own = collections.Counter()
    for fr in d["frames"][::12]:
        ps = [int(p) for p, hf in fr["press"].items() if hf[0] == h and int(hf[1]) == 1 and not is_black(int(p))]
        if not ps: continue
        H = fr["hands"][h]; Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
        acc = np.zeros((len(V), 3))
        for k, b in enumerate(bones):
            m = W[:, k] > 1e-4; acc[m] += W[m, k, None] * ((V[m] - sk.h0[b]) @ (Wd[b] @ sk.R0[b].T).T + Hd[b])
        T = acc[th]; i = T[:, 2].argmin(); pad = np.array(H["pads"][0]); sg = 1 if h == "R" else -1
        rows.append(((T[i, 2] - pad[2]) * 1e3, sg * (T[i, 0] - pad[0]) * 1e3, (T[i, 1] - pad[1]) * 1e3, T[i, 2] * 1e3, pad[2] * 1e3,
                     sg * (T[:, 0].min() if h == "R" else -T[:, 0].max()) * 1e3 - sg * key_x(ps[0]) * 1e3 if 0 else (T[:, 0].min() - key_x(ps[0])) * 1e3, (T[:, 0].max() - key_x(ps[0])) * 1e3))
        own[dom[th][i]] += 1
        for b in ("finger1-1", "finger1-2", "finger1-3"):
            for k, v in H["angles"][b].items(): ang[(b, k)].append(v)
    a = np.array(rows); q = lambda c: np.percentile(a[:, c], [10, 50, 90]).round(1)
    print(h, len(a), "lowest skin vs pad: dz", q(0), "across", q(1), "along", q(2), "| lowest z", q(3), "pad z", q(4), "| thumb skin x-extent about key centre", q(5), q(6), dict(own))
    print("   angles p10/50/90:", {f"{b[-1]}.{k}": np.percentile(v, [10, 50, 90]).round(0).tolist() for (b, k), v in ang.items()})
print({k: v for k, v in LIMITS.items() if "thumb" in k or "cmc" in k})

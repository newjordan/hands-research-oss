"""span.py [RIG_LIMITS json]: the widest two pads of the stock hand get at once, on one flat plane (the key tops).
For each finger pair: maximise the across-distance between the two pads, both at the same height below the knuckles,
at most 60 mm apart front-to-back. Joint limits only (no comfort, no collisions). HAND_SCALE=1, the recipe's thumb pad."""
import itertools, json, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
if len(sys.argv) > 1:
    os.environ["RIG_LIMITS"] = sys.argv[1]
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from scipy.optimize import minimize
from blockout.rig.hand import HandRig

rig = HandRig("R")
ac, fwd, up = rig.M_rest
Rr, pr = rig.sk.rest_root()
bases = rig.bases(Rr, pr)
kn = float(np.mean([rig.sk.h0[f"finger{f}-1"] for f in range(2, 6)], 0) @ up)

def pad(f, q):
    ch = rig.chains[f]; P, R = ch._fk(bases[f][0], bases[f][1], q)
    e = ch._effector(P, R)
    return np.array([e @ ac, e @ fwd, e @ up - kn])

def best(i, j, drop):
    ci, cj = rig.chains[i], rig.chains[j]; ni = len(ci.lo)
    lo = np.concatenate([ci.lo, cj.lo]); hi = np.concatenate([ci.hi, cj.hi])
    obj = lambda x: -abs(pad(j, x[ni:])[0] - pad(i, x[:ni])[0])
    cons = [{"type": "eq", "fun": lambda x: pad(i, x[:ni])[2] + drop},
            {"type": "eq", "fun": lambda x: pad(j, x[ni:])[2] + drop},
            {"type": "ineq", "fun": lambda x: 0.06 - abs(pad(i, x[:ni])[1] - pad(j, x[ni:])[1])}]
    rng = np.random.default_rng(0); out = 0.0
    for s in range(24):
        x0 = lo + rng.random(len(lo)) * (hi - lo)
        r = minimize(obj, x0, bounds=list(zip(lo, hi)), constraints=cons, method="SLSQP", options={"maxiter": 200})
        if r.success and max(abs(c["fun"](r.x)) for c in cons[:2]) < 5e-4 and cons[2]["fun"](r.x) > -1e-4:
            out = max(out, -r.fun)
    return out * 1000

names = "T I M R P".split()
print("limits:", {k: v for k, v in __import__("blockout.rig.skeleton", fromlist=["LIMITS"]).LIMITS.items() if k in ("mcp", "mcp_edge", "cmc")})
for drop in [float(v) for v in os.environ.get('DROPS','0.05,0.07,0.09').split(',')]:
    print("pads %d mm below the knuckle line:" % (drop * 1000), "  ".join(
        "%s-%s %3.0f" % (names[i], names[j], best(i, j, drop)) for i, j in ([(0, 4), (0, 1)] if os.environ.get('TP') else [(0, 4), (0, 1), (1, 4), (1, 2), (2, 3), (3, 4), (0, 2), (0, 3)])))

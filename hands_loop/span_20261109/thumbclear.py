"""thumbclear.py: static chords (as chord.py: HandRig.solve with the piano's weights, no key collisions) with the thumb's
key pressed to the bottom: how deep the thumb's skin (all three thumb bones) sits below the white key tops over keys that
are not its own (mm, 0 = clear), per chord, + the end bone's heading / pitch. Env: PITCH (rad, default -0.25), KZ (knuckle
centre height m, default 0.070), REST="cmc_abd,cmc_flex,mcp,ip" deg (thumb rest override), HAND_ASSET / HAND_ASSET_DIR."""
import json, math, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
if os.environ.get("LIM"): os.environ["RIG_LIMITS"] = os.environ["LIM"]
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.rig.hand import HandRig
from blockout import piano
from blockout.action import MESH_JSON
rig = HandRig("R"); sk = rig.sk
if os.environ.get("REST"):
    rig.q_rest[:rig.sl[1]] = np.radians([float(v) for v in os.environ["REST"].split(",")]); rig.chains[0].q_rest = rig.q_rest[:rig.sl[1]].copy()
D = json.load(open(MESH_JSON))["hands"]["R"]; V = np.array(D["verts"]); V = sk.h0["wrist"] + sk.scale * (V - sk.h0["wrist"])
bones = sorted({b for w in D["weights"] for b in w}); Wt = np.zeros((len(V), len(bones)))
for i, w in enumerate(D["weights"]):
    for b, x in w.items(): Wt[i, bones.index(b)] = x
th = sum(Wt[:, bones.index(b)] for b in ("finger1-1", "finger1-2", "finger1-3")) > 0.5
W0 = {**piano.RIG_W, "comfort_abd": 5.0}
p = float(os.environ.get("PITCH", -0.25)); KZ = float(os.environ.get("KZ", 0.070))
M = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
CH = {"1-2 59": {0: 0, 1: 58.75}, "1-2 82": {0: 0, 1: 82.25}, "1-3 106": {0: 0, 2: 105.75}, "1-5 octave": {0: 0, 4: 164.5}, "1-5 ninth": {0: 0, 4: 188},
      "1-2-4-5 C E A C": {0: 0, 1: 47, 3: 117.5, 4: 164.5}, "1-2-3-5 C E G C": {0: 0, 1: 47, 2: 94, 4: 164.5}, "1-2-5 C F C": {0: 0, 1: 70.5, 4: 164.5},
      "1-2-3-4-5 CDEFG": {0: 0, 1: 23.5, 2: 47, 3: 70.5, 4: 94}, "1 alone": {0: 0}, "1-2 D F# (thumb white, index black)": {0: 0, 1: 47.0}}
tot = 0; tm = 0
for name, ch in CH.items():
    xs = list(ch.values()); cx = (min(xs) + max(xs)) / 2000 if len(xs) > 1 else 0.062
    T = [None] * 5; w = [0.0] * 5
    for f, x in ch.items():
        T[f] = np.array([x / 1000, 0.017 if f == 0 else 0.03 if f == 4 else 0.045, -0.010]); w[f] = np.array([6.0, 3.0, 3.0])
    Rr, pr = rig.root_from_hand_frame(M, np.array([cx, 0.11 - 0.045 - 0.058, KZ]))     # (knuckles ~6 cm behind the long pads)
    x = None
    for _ in range(4):
        x, pose, miss = rig.solve(Rr, pr, T, w, prev=x, W=dict(W0))
    rr, rp, pts, eff = pose
    names = sk.names; Hq = {}
    ang = {}
    k = 0
    for c in rig.chains:
        for b, n, *_r in c.dofs:
            ang.setdefault(b, {})[n] = float(x[6 + k]); k += 1
    Wd, Hd, _ = sk.fk(rr, rp, ang)
    acc = np.zeros((len(V), 3))
    for k, b in enumerate(bones):
        m = Wt[:, k] > 1e-4; acc[m] += Wt[m, k, None] * ((V[m] - sk.h0[b]) @ (Wd[b] @ sk.R0[b].T).T + Hd[b])
    S = acc[th]; other = (np.abs(S[:, 0]) > 0.01175 + 0.0005) & (S[:, 1] > 0.0) & (S[:, 1] < 0.145)
    dep = max(0.0, float(-S[other, 2].min()) * 1000) if other.any() else 0.0
    P_ = np.array(pts[0]); y = P_[-1] - P_[-2]; y /= np.linalg.norm(y)
    dx = float(eff[0][0] - T[0][0]) * 1000; dz = float(eff[0][2] - T[0][2]) * 1000
    tot += dep; tm += abs(dx) + abs(dz)
    print("  %-36s thumb skin in other keys %5.1f mm | pad miss dx %+.1f dz %+.1f | heading %4.0f pitch %4.0f | wrist z %3.0f cmc z %3.0f | q %s" % (
        name, dep, dx, dz, math.degrees(math.atan2(y[0], y[1])), math.degrees(math.asin(y[2])), Hd["wrist"][2] * 1000, Hd["finger1-1"][2] * 1000, np.degrees(x[6:6 + rig.sl[1]]).round(0).tolist()))
print("  TOTAL depth %.0f mm, pad miss %.0f mm" % (tot, tm))

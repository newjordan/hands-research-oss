import json, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.rig.hand import HandRig
t = json.load(open(sys.argv[1])); h, f, a, b = sys.argv[2], int(sys.argv[3]) - 1, int(sys.argv[4]), int(sys.argv[5])
rig = HandRig(h); ch = rig.chains[f]
for j in range(a, b):
    x = t["frames"][j]; H = x["hands"][h]; R0, P0 = np.array(H["root"]["rot"]), np.array(H["root"]["pos"])
    bR, bH = rig.bases(R0, P0)[f]; q = np.array([H["angles"][bn][n] for bn, n, *_ in ch.dofs]); P, Rs = ch.fk(bR, bH, q)
    tip = ch.effector(P, Rs); loc = (tip - P0) @ R0
    pr = {p: v for p, v in x.get("press", {}).items() if v[0] == h}
    print(j, "tip world mm", np.round(1000 * tip, 0), "in hand", np.round(1000 * loc, 0), "q deg", np.round(np.degrees(q), 0), "wrist", np.round(1000 * P0, 0), pr)

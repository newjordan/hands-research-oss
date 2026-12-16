"""kappa.py TAKE PLAYED : fit PAD_KAPPA for the flank judge. At each blow, the launching finger's skin is set
d mm into a flat surface under its lowest point; S(d) = sum(area * cos^2 * squash). PAD_KAPPA = 1 N / S(1 mm)."""
import json, os, sys
import numpy as np
os.environ["ACTION_FLANK"] = "1"; os.environ["ACTION_KEY_MASS"] = "0.2"
sys.path.insert(0, "/home/frosty40/h3b_pm_judge")
from blockout import action as A
anim = json.load(open(sys.argv[1])); blows = json.load(open(sys.argv[2]))
C, r, ids = A.spheres(anim); nz, area = A._SKIN["nz"], A._SKIN["area"]
fid = np.array([("RL".index(h)) * 6 + f for h, f, _p in ids])
tf = anim["start"] + np.array([f["t"] for f in anim["frames"]])
rows = []; low = []
for b in blows[::3]:
    w = b["who"]
    if w == "?" or not w[1].isdigit(): continue
    f = "RL".index(w[0]) * 6 + int(w[1]) - 1
    j = int(np.argmin(abs(tf - b["t_on"]))); sel = fid == f
    z = C[j, sel, 2]; h = z - z.min(); cz = np.maximum(-nz[j, sel], 0)
    low.append(nz[j, sel][np.argmin(z)])
    rows.append([f % 6] + [float((area[sel] * cz ** 2 * np.maximum(d - h, 0)).sum()) for d in (.0005, .001, .002, .003)]
                + [float(area[sel][h < .001].sum() * 1e4)])
R = np.array(rows)
print("blows", len(R), "lowest point's normal z: median %.2f, share < -0.7: %.2f" % (np.median(low), np.mean(np.array(low) < -.7)))
print("contact area at 1 mm in, cm^2: median %.2f" % np.median(R[:, 5]))
for f in range(5):
    m = R[:, 0] == f
    if m.sum(): print("finger", f + 1, "n", m.sum(), "kappa for 1 N at 1 mm: %.2e" % (1 / np.median(R[m, 2])),
                      " F(0.5,1,2,3 mm) at 3.4e7: " + " ".join("%.2f" % (3.4e7 * np.median(R[m, c])) for c in (1, 2, 3, 4)))
print("all: kappa %.3e" % (1 / np.median(R[:, 2])))

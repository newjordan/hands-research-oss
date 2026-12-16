"""minespan.py TAKE...: simultaneous presses of one hand: key distance vs pad distance per finger pair, and where the
joints of the short ones sit in their ranges."""
import json, os, sys, collections
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.rig.hand import HandRig
from blockout.piano import key_x
rigs = {s: HandRig(s) for s in "RL"}
lim = {}
for s, r in rigs.items():
    for ch in r.chains:
        for (b, n, ax, lo, hi) in ch.dofs:
            lim[(s, b, n)] = (lo, hi)
rows = collections.defaultdict(list)
for path in sys.argv[1:]:
    t = json.load(open(path))
    for fr in t["frames"][::3]:
        by = collections.defaultdict(list)
        for p, hf in fr["press"].items():
            by[hf[0]].append((int(hf[1]), int(p)))
        for s, lst in by.items():
            if len(lst) < 2: continue
            h = fr["hands"][s]; pads = h["pads"]; ang = h["angles"]
            lst.sort()
            for a in range(len(lst)):
                for b in range(a + 1, len(lst)):
                    (fi, pi), (fj, pj) = lst[a], lst[b]
                    if fi == fj: continue
                    kd = abs(key_x(pj) - key_x(pi)); pd = abs(pads[fj - 1][0] - pads[fi - 1][0])
                    def rel(f, bone, dof):
                        lo, hi = lim[(s, f"finger{f}-{bone}", dof)]; v = ang.get(f"finger{f}-{bone}", {}).get(dof, 0.0)
                        return (v - lo) / (hi - lo)
                    rows[(fi, fj)].append((kd * 1000, (kd - pd) * 1000, rel(fi, 1, "abd"), rel(fi, 1, "flex"), rel(fj, 1, "abd"), rel(fj, 1, "flex"),
                                           rel(fi, 2, "flex"), rel(fi, 3, "flex"), h["wrist"][2] * 1000, len(lst)))
np.set_printoptions(precision=2, suppress=True)
print("pair  n   keydist p50/p95/max | short>3mm: n, keydist p50, shortfall p50 | of those, joint position in range 0..1 (p50): i.abd i.flex j.abd j.flex i.j2 i.j3 | wrist z")
for k in sorted(rows):
    A = np.array(rows[k]); S = A[A[:, 1] > 3]
    if len(A) < 30: continue
    print(k, len(A), np.percentile(A[:, 0], [50, 95, 100]).round(0), "|", len(S), (np.median(S[:, 0]).round(0), np.median(S[:, 1]).round(1)) if len(S) else "", "|",
          np.median(S[:, 2:8], 0) if len(S) else "", "|", np.median(S[:, 8]).round(0) if len(S) else "")
    W = A[A[:, 0] > np.percentile(A[:, 0], 90)]
    print("      widest 10%%: keydist p50 %.0f, pad dist p50 %.0f, max pad dist %.0f" % (np.median(W[:, 0]), np.median(W[:, 0] - W[:, 1]), (A[:, 0] - A[:, 1]).max()))

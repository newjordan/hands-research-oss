"""joints.py: flat.npz -> joints.json: the flattened LibHand hand in its own hand frame (mm; x across index->pinky,
y forward, z up = back of hand; origin = wrist joint), scaled to a 193 mm hand, with new joint centres: fingertips from
the skin, joints back from each tip by Buchholz's segment shares of hand length, on the finger's centreline."""
import json, numpy as np
HL = 193.0
SEG = {"thumb": (0.251, 0.196, 0.158), "index": (0.245, 0.143, 0.097), "middle": (0.266, 0.170, 0.108),
       "ring": (0.244, 0.165, 0.107), "pinky": (0.204, 0.117, 0.093)}       # Buchholz, Armstrong & Goldstein 1992
d = np.load("flat.npz", allow_pickle=True); V, dom, n, fwd = d["V"], d["dom"], d["n"], d["fwd"]
J = {k: (h, t) for k, h, t in zip(d["jn"], d["jh"], d["jt"])}; O = {k: (h, t) for k, h, t in zip(d["jn"], d["oh"], d["ot"])}
order = [str(x) for x in d["order"]]; th = str(d["thumb"]); wr0 = d["wr"]
mc = np.array([J[f"finger{f}joint1"][0] for f in order])
ac = mc[-1] - mc[0]; ac -= fwd * (ac @ fwd) + n * (ac @ n); ac /= np.linalg.norm(ac)
up = np.cross(ac, fwd)
assert up @ n > 0.9, up @ n
q = (V - wr0) @ fwd; palm = ~np.char.startswith(dom.astype(str), "finger")
ws = (abs(q) < 0.12) & palm; wc = V[ws].mean(0)                    # wrist joint: centre of the skin ring at the wrist
M = np.array([ac, fwd, up])
tipy = max(((V[np.isin(dom, [f"finger{f}joint{j}" for j in "123"])] - wc) @ fwd).max() for f in order)
s = HL / tipy                                                     # mm per unit: wrist to the longest fingertip = HL
X = (V - wc) @ M.T * s
print("scale %.2f mm/unit; hand length %.0f; wrist ring centre moved %.1f mm from their joint" % (s, tipy * s, np.linalg.norm(wc - wr0) * s))
out = {"scale_mm_per_unit": s, "joints": {}, "axes": {}}
names = dict(zip(order + [th], ["index", "middle", "ring", "pinky", "thumb"]))
for f, nm in names.items():
    ch = [f"finger{f}joint{j}" for j in "123"]
    a = (J[ch[2]][1] - J[ch[2]][0]); a = M @ a; a /= np.linalg.norm(a)          # the straightened finger's direction
    m = np.isin(dom, ch); P = X[m]; h0 = (J[ch[0]][0] - wc) @ M.T * s
    t = (P - h0) @ a; tip = t.max()
    sel = t > 0.35 * tip; c = P[sel].mean(0); c = c - a * ((c - h0) @ a)        # centreline: through the skin's centroid
    tipP = c + a * tip
    L = np.array(SEG[nm]) * HL
    pts = [tipP - a * L[2:].sum(), tipP - a * L[1:].sum(), tipP - a * L.sum()][::-1] + [tipP]   # j1, j2, j3, tip
    # curl axis from the model's own rest bend: flexion carries the tip toward z_pad
    d2 = O[ch[1]][1] - O[ch[1]][0]; d3 = O[ch[2]][1] - O[ch[2]][0]; d1 = O[ch[0]][1] - O[ch[0]][0]
    ax = np.cross(d1, d2) / np.linalg.norm(d1) / np.linalg.norm(d2) + np.cross(d2, d3) / np.linalg.norm(d2) / np.linalg.norm(d3)
    ax = M @ ax; ax -= a * (ax @ a); ax /= np.linalg.norm(ax); zp = np.cross(ax, a)
    out["joints"][nm] = [list(map(float, p)) for p in pts]; out["axes"][nm] = {"y": list(map(float, a)), "z_pad": list(map(float, zp))}
    w = [np.ptp((P[(abs(t - u) < 3)] - h0) @ np.cross(a, zp)) for u in (tip - L[2] * 0.45, tip - L[2] - L[1] / 2, tip - L[2] - L[1] - L[0] / 2)]
    print("%-6s tip %s  j1 %s  model's own j1 was %.0f mm from ours | lengths %s | z_pad (ac,fw,up) %s | widths pad/mid/prox %s" % (
        nm, np.round(tipP), np.round(pts[0]), np.linalg.norm(pts[0] - h0), np.round(L), np.round(zp, 2), np.round(w, 1)))
mcp = np.array([out["joints"][k][0] for k in ("index", "middle", "ring", "pinky")])
print("knuckle row index-pinky %.1f mm, spacings %s; skin breadth at the knuckles %.1f" % (np.linalg.norm(mcp[0] - mcp[-1]), np.round(np.linalg.norm(np.diff(mcp, axis=0), axis=1), 1),
      np.ptp(X[(abs(X[:, 1] - mcp[:, 1].mean()) < 4) & ~np.isin(dom, [f"finger{th}joint{j}" for j in "123"]), 0])))
np.savez("hand_local.npz", X=X, T=d["T"]); json.dump(out, open("joints.json", "w"), indent=1)
# 2026-11-10 (v2): the thumb's base joint (CMC) is not on the straightened thumb's line. Set back along that line it landed
# 8 mm radial of the wrist centre, under the middle of the palm, and the thumb then lay across the neighbouring keys to
# reach its own (Rach hum1: thumb tips 214 of 332 wrong keys, white keys half pressed). Anatomical place instead: on the
# radial side of the carpus, 30 mm radial of the wrist centre, 18 mm past the wrist ring, 14 mm palmar.
out["joints"]["thumb"][0] = [-30.0, 18.0, -14.0]; json.dump(out, open("joints.json", "w"), indent=1)

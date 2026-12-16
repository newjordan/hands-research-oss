"""thumbvert.py TAKE: for each wrong key struck by a thumb (judge report): where the striking vertex sits on the thumb's end
bone (fraction along IP->tip, mm off the bone's centreline across / toward the pad), and at that moment its world offset
from the thumb's own key centre (mm across, + = toward the fingers), y in from the key front, and the end-bone heading."""
import json, os, re, sys
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.piano import key_x, is_black
from blockout.action import MESH_JSON
from blockout.rig.skeleton import Skeleton
T = sys.argv[1]; d = json.load(open(T + "/stroke.json")); M = json.load(open(MESH_JSON))["hands"]; fps = d.get("fps", 60)
for ln in open(T + "/judge/report.txt"):
    m = re.search(r"video\s+([\d.]+) s\s+(\S+)\s+by ([LR])1/finger1-3:v(\d+)", ln)
    if not m: continue
    t, nm, h, v = float(m[1]), m[2], m[3], int(m[4]); sk = Skeleton(h, thumb_axis=d.get("thumb_axis", "rest")); D = M[h]; sg = 1 if h == "R" else -1
    i = min(int(round(t * fps)), len(d["frames"]) - 1); fr = d["frames"][i]
    ps = [int(k) for k, hf in fr["press"].items() if hf[0] == h and int(hf[1]) == 1]
    H = fr["hands"][h]; Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
    VV = np.array(D["verts"]); TT = np.array(D["tris"]); EE = np.unique(np.sort(np.concatenate([TT[:, [0, 1]], TT[:, [1, 2]], TT[:, [2, 0]]]), axis=1), axis=0)
    VV = np.concatenate([VV, VV[EE].mean(1)])      # the judge's points: vertices, then edge midpoints
    V0 = sk.h0["wrist"] + sk.scale * (VV[v] - sk.h0["wrist"]); b = "finger1-3"
    loc = sk.R0[b].T @ (V0 - sk.h0[b]); L = np.linalg.norm(np.array(sk.h0.get("finger1-3_tail", sk.h0[b])) - sk.h0[b]) or 0.03
    w = Hd[b] + Wd[b] @ loc; y = Wd[b][:, 1]
    print("%5.2f %-4s %s1 own %s v%-6d bone-local x/y/z mm %s | world dx from own key %s y %5.1f z %5.1f | pad dx %5.1f y %5.1f | head %4.0f" % (
        t, nm, h, ps, v, np.round(loc * 1e3, 1), ["%.1f" % (sg * (w[0] - key_x(p)) * 1e3) for p in ps], w[1] * 1e3, w[2] * 1e3,
        (sg * (H["pads"][0][0] - key_x(ps[0])) * 1e3) if ps else 0, H["pads"][0][1] * 1e3, np.degrees(np.arctan2(sg * y[0], y[1]))))

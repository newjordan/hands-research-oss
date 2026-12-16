"""thumby.py TAKE: thumb presses on white keys: pad distance in from the key front edge (mm), IP joint and CMC same, heights."""
import json, os, sys
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
import blockout.piano as p
from blockout.rig.skeleton import Skeleton
d = json.load(open(sys.argv[1])); y0 = getattr(p, "KEY_Y0", None)
print("key front names", [n for n in dir(p) if "FRONT" in n or n.startswith("KEY_") or n.startswith("WHITE")][:20])
for h in "RL":
    sk = Skeleton(h, thumb_axis=d.get("thumb_axis", "rest")); rows = []
    for fr in d["frames"][::6]:
        ps = [int(k) for k, hf in fr["press"].items() if hf[0] == h and int(hf[1]) == 1 and not p.is_black(int(k))]
        if not ps: continue
        H = fr["hands"][h]; Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
        rows.append([H["pads"][0][1], Hd["finger1-3"][1], Hd["finger1-2"][1], Hd["finger1-1"][1], H["pads"][0][2], Hd["finger1-3"][2], Hd["finger1-2"][2], Hd["finger1-1"][2], H["pads"][2][1]])
    a = np.array(rows) * 1e3
    print(h, len(a), "y pad/IP/MCP/CMC p50", np.median(a[:, :4], 0).round(0), "z pad/IP/MCP/CMC", np.median(a[:, 4:8], 0).round(0), "middle pad y", np.median(a[:, 8]).round(0))

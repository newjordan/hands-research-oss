"""thumbev.py TAKE [SIDE]: per sampled thumb-press frame (every 6th): frame, key, other keys that hand holds, end-bone and
metacarpal heading from the key's long axis (deg, + = toward the fingers), thumb joint angles (deg)."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.piano import key_x, is_black
from blockout.rig.skeleton import Skeleton
d = json.load(open(sys.argv[1])); h = sys.argv[2] if len(sys.argv) > 2 else "L"
sk = Skeleton(h, thumb_axis=d.get("thumb_axis", "rest")); sg = 1 if h == "R" else -1
for i, fr in list(enumerate(d["frames"]))[::6]:
    ps = sorted(int(p) for p, hf in fr["press"].items() if hf[0] == h and int(hf[1]) == 1)
    if not ps: continue
    H = fr["hands"][h]
    oth = sorted((int(p), int(hf[1])) for p, hf in fr["press"].items() if hf[0] == h and int(hf[1]) != 1)
    Wd, Hd, _ = sk.fk(np.array(H["root"]["rot"]), np.array(H["root"]["pos"]), H["angles"])
    y = Wd["finger1-3"][:, 1]; m = Wd["finger1-1"][:, 1]
    ang = [round(float(np.degrees(x))) for b, v in sorted(H["angles"].items()) if b.startswith("finger1") for k, x in sorted(v.items())]
    print(i, ps[0], "B" if is_black(ps[0]) else "W", "others", oth, "span", round(max([abs(key_x(p) - key_x(ps[0])) for p, _ in oth] or [0]) * 1e3),
          "head", round(np.degrees(np.arctan2(sg * y[0], y[1]))), "meta", round(np.degrees(np.arctan2(sg * m[0], m[1]))), "q", ang,
          "wrist z", round(Hd["wrist"][2] * 1e3), "yaw", round(np.degrees(np.arctan2(sg * Wd["wrist"][0, 1], Wd["wrist"][1, 1]))))

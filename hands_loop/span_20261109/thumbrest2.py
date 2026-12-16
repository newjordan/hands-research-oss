"""thumbrest.py: the relaxed thumb of the rig in the hand frame (across +pinky, forward, up; origin knuckle-row centre):
end-bone direction, tip and pad position. With FIT=1 (human asset): the thumb angles within limits whose end-bone direction
and pad position best match TARGET (json from a stock run: {"dir": [...], "pad": [...]}; pad scaled by hand breadth)."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from scipy.optimize import least_squares
from blockout.rig.hand import HandRig
rig = HandRig(os.environ.get("SIDE","R")); n = rig.sl[1]
rr, rp = rig.root_from_hand_frame(np.eye(3), np.zeros(3))
def shape(q):
    x = np.concatenate([rp, np.zeros(3), rig.q_rest]); x[6:6 + n] = q
    _, _, pts = rig.points(x, rr); eff = rig.effectors(pts, rig._rots)
    P = np.array(pts[0]); d = P[-1] - P[-2]; d /= np.linalg.norm(d); m = P[1] - P[0]; m /= np.linalg.norm(m)
    idx = np.array(pts[1][0]); pk = np.array(pts[4][0])
    return d, np.array(eff[0]), m, np.linalg.norm(pk - idx), np.array(eff[1]), P
d, pad, m, br, ipad, P = shape(rig.q_rest[:n])
print("rest q deg", np.degrees(rig.q_rest[:n]).round(0), "end-bone dir", d.round(2), "metacarpal dir", m.round(2), "pad", (pad * 1000).round(0), "index pad", (ipad * 1000).round(0), "knuckle row", round(br * 1000, 1))
if os.environ.get("FIT"):
    T = json.loads(os.environ["TARGET"]); s = br / T["row"]
    tp = np.array(T["ipad"]) * 0 + ipad + (np.array(T["pad"]) - np.array(T["ipad"])) * s       # thumb pad placed from the index pad, scaled
    def res(q):
        d, pad, m, *_ = shape(q); return np.concatenate([(d - T["dir"]) * 0.03, (pad - tp), (m - T["meta"]) * 0.01])
    best = None
    for q0 in (rig.q_rest[:n], np.zeros(n), rig.lo[:n] * 0.5, rig.hi[:n] * 0.5):
        r = least_squares(res, q0, bounds=(rig.lo[:n], rig.hi[:n]))
        if best is None or r.cost < best.cost: best = r
    d, pad, m, *_ = shape(best.x)
    print("FIT q deg", np.degrees(best.x).round(1).tolist(), "end-bone dir", d.round(2), "metacarpal", m.round(2), "pad", (pad * 1000).round(0), "target pad", (tp * 1000).round(0), "lo/hi", np.degrees(rig.lo[:n]).round(0), np.degrees(rig.hi[:n]).round(0))
else:
    print("TARGET=" + json.dumps({"dir": d.round(4).tolist(), "meta": m.round(4).tolist(), "pad": pad.round(5).tolist(), "ipad": ipad.round(5).tolist(), "row": round(float(br), 5)}))

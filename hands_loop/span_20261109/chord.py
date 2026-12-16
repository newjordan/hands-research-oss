"""chord.py: static chords through HandRig.solve with the piano's weights (no key collisions): signed sideways miss per pad
(mm, + = pad toward the pinky side of its key), for a few solver settings. Right hand, thumb on x = 0."""
import json, math, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
if os.environ.get("LIM"): os.environ["RIG_LIMITS"] = os.environ["LIM"]
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.rig.hand import HandRig
from blockout import piano
rig = HandRig("R")
if os.environ.get("REST"):                      # REST="1:0.0,2:-0.15": abduction rest per finger index (0 = thumb)
    for kv in os.environ["REST"].split(","):
        f, v = kv.split(":"); rig.q_rest[rig.sl[int(f)]] = float(v)
W0 = {**piano.RIG_W, "comfort_abd": 5.0}
p = -0.25
M = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])   # rows across / forward / up
CH = {"1-2 59": {0: 0, 1: 58.75}, "1-2 70": {0: 0, 1: 70.5}, "1-2 82": {0: 0, 1: 82.25}, "1-2 94": {0: 0, 1: 94},
      "1-3 106": {0: 0, 2: 105.75}, "2-3 59": {1: 0, 2: 58.75}, "2-3 70": {1: 0, 2: 70.5}, "3-4 47": {2: 0, 3: 47}, "4-5 59": {3: 0, 4: 58.75}, "2-5 141": {1: 0, 4: 141},
      "1-5 octave": {0: 0, 4: 164.5}, "1-5 ninth": {0: 0, 4: 188}, "1-5 tenth": {0: 0, 4: 211.5},
      "1-2-4-5 C E A C": {0: 0, 1: 47, 3: 117.5, 4: 164.5}, "1-2-3-5 C E G C": {0: 0, 1: 47, 2: 94, 4: 164.5}, "1-2-5 C F C": {0: 0, 1: 70.5, 4: 164.5},
      "1-2-3-4-5 CDEFG": {0: 0, 1: 23.5, 2: 47, 3: 70.5, 4: 94}}
def run(W, label):
    print("--", label)
    tot = 0
    for name, ch in CH.items():
        xs = list(ch.values()); cx = (min(xs) + max(xs)) / 2000
        T = [None] * 5; w = [0.0] * 5
        for f, x in ch.items():
            T[f] = np.array([x / 1000, 0.02 if f in (0, 4) else 0.045, -0.008]); w[f] = np.array([6.0, 3.0, 3.0])
        Rr, pr = rig.root_from_hand_frame(M, np.array([cx, 0.11, 0.070]))
        x = None
        for _ in range(4):
            x, pose, miss = rig.solve(Rr, pr, T, w, prev=x, W=dict(W))
        eff = pose[3]
        dx = {f + 1: round(float(eff[f][0] - T[f][0]) * 1000, 1) for f in ch}
        dz = {f + 1: round(float(eff[f][2] - T[f][2]) * 1000, 1) for f in ch}
        atl = [f + 1 for f in ch if f and min(abs(x[6 + rig.sl[f]] - rig.lo[rig.sl[f]]), abs(x[6 + rig.sl[f]] - rig.hi[rig.sl[f]])) < 0.01]
        tot += sum(abs(v) for v in dx.values())
        if os.environ.get("THUMB") and 0 in ch:        # the thumb's end bone: heading from the key's long axis, pitch, and its angles
            P_ = np.array(pose[2][0]); y = P_[-1] - P_[-2]; y /= np.linalg.norm(y); m_ = P_[1] - P_[0]; m_ /= np.linalg.norm(m_)
            name += "  [thumb heading %4.0f pitch %4.0f meta heading %4.0f pitch %4.0f | q %s]" % (math.degrees(math.atan2(y[0], y[1])), math.degrees(math.asin(y[2])), math.degrees(math.atan2(m_[0], m_[1])), math.degrees(math.asin(m_[2])), np.degrees(x[6:6 + rig.sl[1]]).round(0).tolist())
        print("  %-70s dx %-44s dz %-40s abd at limit %s" % (name, dx, dz, atl))
    print("  total |dx| %.0f mm" % tot)
V = os.environ.get("V", "base")
if V == "base": run(W0, "current (comfort_abd 5)")
if V == "abd1": run({**W0, "comfort_abd": 1.0}, "comfort_abd 1")
if V == "press": run({**W0, "comfort_press": 0.05}, "comfort_press 0.05 (pressing fingers nearly free of comfort)")
if V == "nocomf": run({**W0, "comfort": 1e-9}, "no comfort")

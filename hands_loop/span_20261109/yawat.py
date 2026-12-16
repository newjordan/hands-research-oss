"""yawat.py TAG [TAG...]: left hand at each chord of 3+ notes in 108-120.5 s: wrist x / y, the hand's turn (deg, + = thumb
side turned back toward the player), and each pad's y; * marks pads on a black key that are in front of it (y < 55)."""
import json, os, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout.piano import is_black
N = "C C# D D# E F F# G G# A A# B".split(); nm = lambda p: N[p % 12] + str(p // 12 - 1)
for tag in sys.argv[1:]:
    t = json.load(open(("/home/frosty40/h3/pianoman/bench/%s/take.json" if tag.startswith("exc/") else "/home/frosty40/h3/pianoman/bench/%s/rach/take.json") % tag))
    T0 = t.get("start", 0.0); print(tag)
    for ch in t["fingering"]["L"]:
        s = ch[0][0]
        if not (108 < s < 120.5 and len(ch) >= 3): continue
        H = t["frames"][int(round((s + 0.03 - T0) * 60))]["hands"]["L"]; P = np.array(H["pads"]); f5 = np.array(H["fingers"])
        kn = np.array([f5[f][0] for f in (1, 4)]); d = kn[0] - kn[1]      # index knuckle - pinky knuckle
        turn = np.degrees(np.arctan2(-d[1], d[0]))
        el = np.array(H["elbow"]); w = np.array(H["root"]["pos"]); fa = np.degrees(np.arctan2(w[0] - el[0], w[1] - el[1]))
        print("  %.2f wrist x %4.0f y %4.0f z %2.0f | turn %+5.1f | forearm %+5.1f | %s" % (s, w[0] * 1e3, w[1] * 1e3, w[2] * 1e3, turn, fa,
              "  ".join("%d %s y%3.0f%s" % (f + 1, nm(p), P[f][1] * 1e3, "*" if is_black(p) and P[f][1] < 0.055 else "") for _, p, f in ch)))

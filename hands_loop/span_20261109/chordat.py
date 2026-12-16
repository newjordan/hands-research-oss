"""chordat.py TAG HAND T [T...]: at written chord onsets (s), the take's fingering for that hand, each pad's sideways /
height offset from its key (mm; + x = to the right, z above key top) at the onset + 30 ms, and the thumb's angles."""
import json, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout.piano import key_x, is_black
tag, h = sys.argv[1], sys.argv[2]
t = json.load(open(("/home/frosty40/h3/pianoman/bench/%s/take.json" if tag.startswith("exc/") else "/home/frosty40/h3/pianoman/bench/%s/rach/take.json") % tag)); fps = t["fps"]; fg = t["fingering"][h]; T0 = t.get("start", 0.0)
N = "C C# D D# E F F# G G# A A# B".split(); nm = lambda p: N[p % 12] + str(p // 12 - 1)
for T in map(float, sys.argv[3:]):
    ch = min(fg, key=lambda c: abs(c[0][0] - T)); fr = t["frames"][int(round((ch[0][0] + 0.03 - T0) * fps))]; H = fr["hands"][h]
    print("%s %.2f s %s span %.0f mm | wrist x %.0f y %.0f z %.0f mm" % (tag, ch[0][0], h, 1e3 * abs(key_x(ch[-1][1]) - key_x(ch[0][1])), *(1e3 * np.array(H["root"]["pos"]))))
    for s, p, f in ch:
        pad = H["pads"][f]; top = 0.010 if is_black(p) else 0.0
        print("   %s%d %-4s pad dx %+6.1f  y %5.1f  z %+5.1f | key down %.2f | press %s" % (h, f + 1, nm(p), 1e3 * (pad[0] - key_x(p)), 1e3 * pad[1], 1e3 * (pad[2] - top),
              fr["keys"].get(str(p), 0), fr.get("press", {}).get(str(p))))
    print("   thumb", {b: {k: round(float(np.degrees(v)), 0) for k, v in a.items()} for b, a in H["angles"].items() if b.startswith("finger1")},
          "| spread", {b: round(float(np.degrees(a["abd"])), 0) for b, a in H["angles"].items() if "abd" in a and not b.startswith("finger1")})

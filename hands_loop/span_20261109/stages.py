"""stages.py TAG HAND FINGER T [T...]: one finger's pad offset from its key (dx across / z above key top, mm) around written
chord onsets, at each stage on disk (depop, clean, stroke, take): where in the pipeline a pad leaves or misses its key."""
import json, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout.piano import key_x, is_black
tag, h, F = sys.argv[1], sys.argv[2], int(sys.argv[3]) - 1; B = "/home/frosty40/h3/pianoman/bench/%s/rach/" % tag
S = {s: json.load(open(B + s + ".json")) for s in ("depop", "clean", "stroke", "take")}
fg = S["take"]["fingering"][h]; fps = S["take"]["fps"]; OFF = (-6, -3, 0, 2, 4, 8, 12, 18)
for T in map(float, sys.argv[4:]):
    ch = min(fg, key=lambda c: abs(c[0][0] - T)); p = [q for s, q, f in ch if f == F]
    if not p: continue
    p = p[0]; top = 0.010 if is_black(p) else 0.0; i0 = int(round(ch[0][0] * fps))
    print("%.2f s %s%d key %d   frames from onset: %s" % (ch[0][0], h, F + 1, p, "  ".join("%+4d" % o for o in OFF)))
    for s, d in S.items():
        fr = d["frames"]; st = d.get("start", 0.0); row = []
        for o in OFF:
            f = fr[i0 + o - int(round(st * fps))]; pad = f["hands"][h]["pads"][F]
            row.append("%+5.1f/%+5.1f %s" % (1e3 * (pad[0] - key_x(p)), 1e3 * (pad[2] - top), "%.1f" % f["keys"].get(str(p), 0)))
        print("   %-6s %s" % (s, " | ".join(row)))

"""padoff.py TAKE...: pressing pads' sideways offset from their key centre, per finger. + = toward the pinky side of that hand.
Split by how many keys the hand holds and by black / white."""
import json, sys, collections
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.piano import key_x, is_black
rows = collections.defaultdict(list)
for path in sys.argv[1:]:
    t = json.load(open(path))
    for fr in t["frames"][::2]:
        by = collections.defaultdict(list)
        for p, hf in fr["press"].items():
            by[hf[0]].append((int(hf[1]), int(p)))
        for s, lst in by.items():
            sg = 1.0 if s == "R" else -1.0
            pads = fr["hands"][s]["pads"]
            for f, p in lst:
                if fr.get("keys_plan", fr["keys"]).get(str(p), 0) < 0.9: continue
                rows[(f, len(lst) > 1, bool(is_black(p)))].append(sg * (pads[f - 1][0] - key_x(p)) * 1000)
print("finger chord black |   n   offset mm p10 / p50 / p90   |off|>4mm  >6mm")
for k in sorted(rows):
    a = np.array(rows[k])
    if len(a) < 50: continue
    print(k[0], "chord" if k[1] else "alone", "black" if k[2] else "white", "| %6d  %5.1f / %5.1f / %5.1f   %4.0f%%  %4.0f%%" % (len(a), *np.percentile(a, [10, 50, 90]), 100 * (abs(a) > 4).mean(), 100 * (abs(a) > 6).mean()))

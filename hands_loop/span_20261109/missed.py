"""missed.py TAG [TAG2] (TAG exc/NAME: an exc.sh excerpt): the written notes a whole-Rach take did not sound (same matching as the judge, from 1 s):
finger, chord size, the key's deepest travel around the onset, nearest blow of that pitch. With TAG2, which are shared."""
import json, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
from blockout.action import match
B = "/home/frosty40/h3/pianoman/bench/%s/rach/"; D = "/home/frosty40/h3/pianoman/dev/rb/%s_rach_1s/"
N = "C C# D D# E F F# G G# A A# B".split(); nm = lambda p: N[p % 12] + str(p // 12 - 1)
def load(tag):
    b, d = (B % tag, D % tag) if not tag.startswith("exc/") else ("/home/frosty40/h3/pianoman/bench/%s/" % tag, "/home/frosty40/h3/pianoman/bench/%s/judge/" % tag)
    notes = json.load(open(b + "notes.json")); blows = json.load(open(d + "played.json"))
    kp = json.load(open(d + "keys_phys.json")); fg = json.load(open(b + "take.json"))["fingering"]
    who = {(round(t, 3), p): h + str(f + 1) for h in fg for ch in fg[h] for t, p, f in ch}
    size = {(round(t, 3), h): len(ch) for h in fg for ch in fg[h] for t, p, f in ch}
    end = max(n[0] for n in notes) + 1
    m = match(blows, notes, 1.0, end)
    W = [i for i, n in enumerate(notes) if 1.1 <= n[0] < end]
    out = {}
    for i in W:
        if i in m: continue
        s, e, p = notes[i][:3]; w = who.get((round(s, 3), p), "?")
        j0, j1 = int((s - 0.12) * kp["fps"]), int((s + 0.25) * kp["fps"])
        dep = max([kp["frames"][j].get(str(p), [0, 0])[0] for j in range(max(0, j0), min(len(kp["frames"]), j1 + 1))] or [0])
        near = min([b["t_on"] - s for b in blows if b["pitch"] == p] or [9], key=abs)
        out[i] = (s, p, w, size.get((round(s, 3), w[0]), 0), e - s, dep, near)
    return out
a = load(sys.argv[1]); b = load(sys.argv[2]) if len(sys.argv) > 2 else {}
for i, (s, p, w, n, L, dep, near) in sorted(a.items(), key=lambda kv: kv[1][0]):
    print("%7.2f s %-4s %s chord %d len %.2f s  key depth %.2f  nearest blow %+.2f s %s" % (s, nm(p), w, n, L, dep, near, "(also %s)" % sys.argv[2] if i in b else ""))
from collections import Counter
print(len(a), "missed | by finger", dict(sorted(Counter(v[2] for v in a.values()).items())), "| key depth <0.2: %d, 0.2-0.8: %d, >=0.8: %d" % (
    sum(v[5] < 0.2 for v in a.values()), sum(0.2 <= v[5] < 0.8 for v in a.values()), sum(v[5] >= 0.8 for v in a.values())),
    "| len < 0.15 s: %d" % sum(v[4] < 0.15 for v in a.values()), "| late blow 0.12-0.4 s: %d" % sum(0.12 <= abs(v[6]) < 0.4 for v in a.values()),
    ("| shared with %s: %d" % (sys.argv[2], len(set(a) & set(b)))) if b else "")

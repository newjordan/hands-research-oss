import json, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_v18t")
from blockout import piano as P, midi, feeling
ovr = json.loads(sys.argv[1]); a, b = float(sys.argv[2]), float(sys.argv[3])
for k, v in ovr.items():
    setattr(P, k, v)
M = "/home/frosty40/h3b_suite/examples/piano"
notes = midi.read(f"{M}/knights_suite.mid"); bts, dbs = midi.beats(f"{M}/knights_suite.mid", 1.0)
ch = feeling.Chart(f"{M}/knights_suite.feeling.json", dbs); notes, tm = feeling.perform(notes, ch, 0)
rh, lh = P.split_hands(notes)
hands = {}
for name, src in (("R", rh), ("L", lh)):
    ns = [type(n)(n.start, n.end, n.pitch, n.velocity, n.track) for n in src]
    for n, o in zip(ns, src):
        n.touch, n.lift = getattr(o, "touch", 0.3), getattr(o, "lift", 1.0)
    fing = P.fingering(P.slices(ns, hand=name), name)
    ev = P.release_far(fing, P.finger_events(fing), name)
    hands[name] = {"fing": fing, "ev": ev}
if P.REPEAT_GAP is not None:
    P._repeat_release(hands)
d = [e[1] - e[0] for H in hands.values() for f in H["ev"] for e in H["ev"][f] if a <= e[0] < b]
st = [P.strike_time(max(e[5], P.FORCE["touch"] if P.FORCE else 0)) for H in hands.values() for f in H["ev"] for e in H["ev"][f] if a <= e[0] < b]
d = np.array(d)
print(json.dumps(ovr)[:60], f"notes {len(d)}  hold s p10/50/90 {np.round(np.percentile(d, [10, 50, 90]), 3)}  held < 0.06 s: {(d < 0.06).sum()}  strike time p50 {np.median(st):.3f}")

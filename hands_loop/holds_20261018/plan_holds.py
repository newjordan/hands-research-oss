"""plan_holds.py ['{"PEDAL_HOLD": 0.03, ...}'] : the plan alone (fingering -> finger_events -> release_far -> repeat
release) for the whole suite, with PIANO_OVR-style overrides; predicted audible cuts under the harmony pedal (the planned
key release instead of the physics' one), plus fingering stats so a fix that wrecks the fingering shows up."""
import json, sys, copy, collections, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_v18t")
from blockout import piano as P, midi, feeling, sampler
ovr = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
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
    if P.PEDAL_HOLD is not None:
        P._pedal_holds(ns, notes)
    fing = P.fingering(P.slices(ns, hand=name), name)
    ev = P.release_far(fing, P.finger_events(fing), name)
    hands[name] = {"fing": fing, "ev": ev}
if P.REPEAT_GAP is not None:
    P._repeat_release(hands)
W = [n for n in notes if 39.85 <= n.start < 390.5]
ped = sampler.harmony_pedal([(n.start, n.end, n.pitch, n.velocity, n.track) for n in W], transcribed=[(127.0, 390.5)])
pend = lambda e: (ped[k] + 0.04 if (k := np.searchsorted(ped, e)) < len(ped) else e + 3.0)
rel = {}
for name, H in hands.items():
    for f, evs in H["ev"].items():
        for e in evs:
            rel[(round(e[0], 3), e[2])] = (e[1], name, f)
cut = collections.Counter(); tot = collections.Counter()
for n in W:
    if n.end - n.start < 0.08:
        continue
    pc = "Deb" if n.start < 79.9 else "Rach" if n.start < 127 else "Chop"
    r = rel.get((round(n.start, 3), n.pitch))
    if r is None:
        continue
    tot[pc] += 1
    cut[pc] += pend(r[0]) < pend(n.end) - 0.1
same = trav = cross = 0
for name, H in hands.items():
    fing = [s for s in H["fing"] if 39.85 <= s[0][0].start < 390.5]
    sgn = 1 if name == "R" else -1
    for a, b in zip(fing[:-1], fing[1:]):
        dt = b[0][0].start - a[0][0].start
        pa = P._place([(n.pitch, f) for n, f in a], False, name); pb = P._place([(n.pitch, f) for n, f in b], False, name)
        trav += abs(pb - pa)
        for na, fa in a:
            for nb, fb in b:
                if fa == fb and na.pitch != nb.pitch and dt < 0.3:
                    same += 1
                if fa != fb and fa and fb and (nb.pitch - na.pitch) * sgn * (fb - fa) < 0:
                    cross += 1
T = sum(tot.values())
print(f"{json.dumps(ovr):60s} predicted cut {100 * sum(cut.values()) / T:4.1f}% (" +
      " ".join(f"{k} {100 * cut[k] / max(1, tot[k]):.0f}" for k in ("Deb", "Rach", "Chop")) +
      f")  same-finger<0.3s {same}  crossings {cross}  hand travel {trav:.1f} m")

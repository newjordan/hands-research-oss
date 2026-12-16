"""plan_why.py OVR : for every predicted cut (plan release under the harmony pedal), which stage cut it."""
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
W = [n for n in notes if 39.85 <= n.start < 390.5]
ped = sampler.harmony_pedal([(n.start, n.end, n.pitch, n.velocity, n.track) for n in W], transcribed=[(127.0, 390.5)])
pend = lambda e: (ped[k] + 0.04 if (k := np.searchsorted(ped, e)) < len(ped) else e + 3.0)
stage = {}; hands = {}
for name, src in (("R", rh), ("L", lh)):
    ns = [type(n)(n.start, n.end, n.pitch, n.velocity, n.track) for n in src]
    orig = {id(n): n.end for n in ns}
    for n, o in zip(ns, src):
        n.touch, n.lift = getattr(o, "touch", 0.3), getattr(o, "lift", 1.0)
    if P.PEDAL_HOLD is not None:
        P._pedal_holds(ns, notes)
    sl = P.slices(ns, hand=name)
    fing = P.fingering(sl, name)
    rep = {(round(n.start, 3), n.pitch): n.end for s in fing for n, f in s}
    fe = P.finger_events(fing); fe0 = copy.deepcopy(fe)
    ev = P.release_far(fing, fe, name)
    hands[name] = {"fing": fing, "ev": ev}
    for f in ev:
        for e0, e in zip(fe0[f], ev[f]):
            k = (round(e[0], 3), e[2])
            stage[k] = {"orig": None, "repair": rep[k], "fe": e0[1], "rf": e[1], "hand": name, "f": f}
    for n in ns:
        k = (round(n.start, 3), n.pitch)
        if k in stage:
            stage[k]["orig"] = orig[id(n)]
snap = {k: v["rf"] for k, v in stage.items()}
if P.REPEAT_GAP is not None:
    P._repeat_release(hands)
for name, H in hands.items():
    for f, evs in H["ev"].items():
        for e in evs:
            stage[(round(e[0], 3), e[2])]["rg"] = e[1]
c = collections.Counter(); ex = collections.defaultdict(list)
for n in W:
    if n.end - n.start < 0.08:
        continue
    k = (round(n.start, 3), n.pitch); s = stage.get(k)
    if s is None or pend(s["rg"]) >= pend(n.end) - 0.1:
        continue
    need = ped[np.searchsorted(ped, n.end) - 1]
    pc = "Deb" if n.start < 79.9 else "Rach" if n.start < 127 else "Chop"
    if pend(s["repair"]) < pend(n.end) - 0.1: why = "repair let go (no fingering fits the held keys)"
    elif pend(s["fe"]) < pend(n.end) - 0.1: why = "same finger needed again"
    elif pend(s["rf"]) < pend(n.end) - 0.1: why = "release_far (hand moves on)"
    else: why = "repeat release (key struck again)"
    c[(pc, why)] += 1; ex[why].append((n.start - 39.9, n.pitch, s["hand"], s["f"], round(n.end - n.start, 2), round(need - n.start, 2), round(s["rg"] - n.start, 2)))
for k, v in sorted(c.items()):
    print(f"{k[0]:5s} {v:4d}  {k[1]}")
for why, xs in ex.items():
    print(why, xs[:8])

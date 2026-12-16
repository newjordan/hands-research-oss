"""chord2.py TAG HAND T: does ANY wrist put every pad of this chord on its key? Grid of wrist offsets from the take's
(across dx, in dy, down dz mm, turn about the vertical deg), fingers solved from the take's pose with the key collisions
in (as chord1.py), for two sets of aims: the planner's, and whites further in (WHITE_Y) / thumb at the black key's front
(THUMB_Y). Lists the best wrists by pads on key, then by total miss. Working notes only (the judge row is the measure)."""
import json, os, sys, itertools
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout import pianoman
os.environ["PIANO_OVR"] = json.dumps({**pianoman.RECIPE, **json.loads(os.environ.get("PIANO_OVR_EXTRA") or "{}")})
from blockout import piano
from blockout.piano import key_x, is_black, key_lever
from blockout.rig.hand import HandRig
tag, h, T = sys.argv[1], sys.argv[2], float(sys.argv[3])
t = json.load(open("/home/frosty40/h3/pianoman/bench/%s/rach/take.json" % tag)); fps = t["fps"]; fg = t["fingering"][h]
N = "C C# D D# E F F# G G# A A# B".split(); nm = lambda p: N[p % 12] + str(p // 12 - 1)
rig = HandRig(h); names = [(b, n) for ch in rig.chains for b, n, *_ in ch.dofs]; Y0 = piano.WHITE_L - piano.BLACK_L
ch = min(fg, key=lambda c: abs(c[0][0] - T)); fr = t["frames"][int(round((ch[0][0] + 0.03) * fps))]; H = fr["hands"][h]
rot0 = np.array(H["root"]["rot"]); pos0 = np.array(H["root"]["pos"]); q_take = np.array([H["angles"][b][n] for b, n in names])
own = [-1] * 5; pressing = [False] * 5
for s, p, f in ch: own[f] = p; pressing[f] = True
def on(e, p, tgz):
    hw = (piano.BLACK_W if is_black(p) else piano.WHITE_W) / 2
    return abs(e[0] - key_x(p)) < hw and (e[1] >= Y0 if is_black(p) else e[1] > 0) and e[2] - tgz < 0.5 * piano.KEY_TRAVEL + piano.PRESS_OVERSHOOT
def Rz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
print("%s %.2f s %s  %s" % (tag, ch[0][0], h, " ".join("%s%d %s" % (h, f + 1, nm(p)) for s, p, f in ch)))
for lab, wy, ty in (("planner aims", None, None), ("whites at %s, thumb-black at %s" % (os.environ.get("WHITE_Y", "52"), os.environ.get("THUMB_Y", "58")),
                                                   1e-3 * float(os.environ.get("WHITE_Y", 52)), 1e-3 * float(os.environ.get("THUMB_Y", 58)))):
    tg = [np.array(p, float) for p in H["pads"]]
    for s, p, f in ch:
        top = piano.BLACK_H if is_black(p) else 0.0; y = float(piano.contact(p, True, f)[1])
        if wy is not None: y = (ty if f == 0 else y) if is_black(p) else (wy if f in (1, 2, 3) else y)
        tg[f] = np.array([key_x(p), y, top - piano.KEY_TRAVEL * key_lever(p, y) - piano.PRESS_OVERSHOOT])
    w = [np.array(piano.PRESS_AXES_BLACK if is_black(own[f]) else piano.PRESS_AXES) * piano.RIG_W["press"] if pressing[f] else piano.RIG_W["free"] for f in range(5)]
    W = {k: v for k, v in piano.RIG_W.items() if k not in ("press", "free")}
    seed = q_take.copy()                        # CURL=1: fingers 2-4 start curled under (knuckle 60, middle joint 90 deg)
    if os.environ.get("CURL"):
        for i, (bn, n) in enumerate(names):
            if bn[:7] in ("finger2", "finger3", "finger4") and n == "flex":
                seed[i] = np.clip(np.radians({"1": 60, "2": 90, "3": 40}[bn[-1]]), rig.lo[i], rig.hi[i])
    env = piano._key_env({p: 1.0 for p in own if p >= 0}, pressing, None, rig, own=own); res = []
    for dx, dy, dz, yaw in itertools.product((-10, 0, 10), (0, 10, 20, 30), (-10, 0), (-12, 0, 12)):
        rot = Rz(np.radians(yaw)) @ rot0
        x = np.concatenate([pos0 + 1e-3 * np.array([dx, dy, dz], float), np.zeros(3), seed])
        x = rig.solve_fingers(rot, x, tg, w, env=env, W=dict(W), iters=40)
        _, _, pts = rig.points(x, rot); e = rig.effectors(pts, rig._rots)
        ok = [on(e[f], own[f], tg[f][2]) for f in range(5) if pressing[f]]
        miss = sum(np.linalg.norm(e[f] - tg[f]) for f in range(5) if pressing[f]) * 1e3
        res.append((sum(ok), -miss, dx, dy, dz, yaw, "".join("x" if o else "." for o in ok),
                    " ".join("%+.0f/%+.0f/%+.0f" % tuple(1e3 * (e[f] - tg[f])) for f in range(5) if pressing[f])))
    res.sort(reverse=True)
    print(" %s: wrists with every pad on its key: %d of %d" % (lab, sum(r[0] == sum(pressing) for r in res), len(res)))
    for r in res[:5]: print("   on %d (%s) miss %5.1f mm | wrist dx %+3d in %+3d dz %+3d turn %+3d | pad off aim x/y/z %s" % (r[0], r[6], -r[1], *r[2:6], r[7]))

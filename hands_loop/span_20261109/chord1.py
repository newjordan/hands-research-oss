"""chord1.py TAG HAND T [T...]: one chord, solved alone. At each written chord onset (+30 ms) take the take's wrist and
pose, aim every pressing pad at its key (key centre, the take's pad y, the bed + overshoot) with the key collisions in,
and solve the hand under a set of trials: the take's wrist as is / lowered / moved toward the thumb, the thumb warm
from the take or seeded straight, the wrist fixed or free. Per trial: each pressing pad's offset from its key (across / along / above its aim, mm; the aim is the planner's strike point on the key, TAKE_Y=1: the take's pad y), the thumb's angles, knuckle height. Says whether lowering the hand or straightening
the thumb is what gets the thumb onto its key. Env as the take's run (HAND_ASSET, HAND_SCALE, RIG_LIMITS ...)."""
import json, os, sys
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout import pianoman
os.environ["PIANO_OVR"] = json.dumps({**pianoman.RECIPE, **json.loads(os.environ.get("PIANO_OVR_EXTRA") or "{}")})
from blockout import piano
from blockout.piano import key_x, is_black, key_lever
from blockout.rig.hand import HandRig
tag, h = sys.argv[1], sys.argv[2]
t = json.load(open("/home/frosty40/h3/pianoman/bench/%s/rach/take.json" % tag)); fps = t["fps"]; fg = t["fingering"][h]
N = "C C# D D# E F F# G G# A A# B".split(); nm = lambda p: N[p % 12] + str(p // 12 - 1)
rig = HandRig(h); nq = rig.sl[1]; th = rig.chains[0]
names = [(b, n) for ch in rig.chains for b, n, *_ in ch.dofs]
TOT = {}; AIM = not os.environ.get("TAKE_Y")
Y0 = piano.WHITE_L - piano.BLACK_L
def on(e, f, p, tgz):
    hw = (piano.BLACK_W if is_black(p) else piano.WHITE_W) / 2
    return abs(e[0] - key_x(p)) < hw and (e[1] >= Y0 if is_black(p) else e[1] > 0) and e[2] - tgz < 0.5 * piano.KEY_TRAVEL + piano.PRESS_OVERSHOOT
for T in map(float, sys.argv[3:]):
    ch = min(fg, key=lambda c: abs(c[0][0] - T)); fr = t["frames"][int(round((ch[0][0] + 0.03) * fps))]; H = fr["hands"][h]
    rot = np.array(H["root"]["rot"]); pos = np.array(H["root"]["pos"])
    q_take = np.array([H["angles"][b][n] for b, n in names])
    own = [-1] * 5; pressing = [False] * 5; tg = [np.array(p, float) for p in H["pads"]]; top = [0.0] * 5
    nb = any(is_black(p) for s, p, f in ch)
    for s, p, f in ch:
        own[f] = p; pressing[f] = True; top[f] = piano.BLACK_H if is_black(p) else 0.0
        y = float(piano.contact(p, nb, f)[1]) if AIM else H["pads"][f][1]; tg[f] = np.array([key_x(p), y, top[f] - piano.KEY_TRAVEL * key_lever(p, y) - piano.PRESS_OVERSHOOT])
    w = [np.array(piano.PRESS_AXES_BLACK if is_black(own[f]) else piano.PRESS_AXES) * piano.RIG_W["press"] if pressing[f]
         else piano.RIG_W["free"] for f in range(5)]
    W = {k: v for k, v in piano.RIG_W.items() if k not in ("press", "free")}
    xs = [key_x(p) for p in own if p >= 0]
    if piano.WIDE_ABD and max(xs) - min(xs) >= piano.WIDE_ABD[0]: W["comfort_abd"] = piano.WIDE_ABD[1]
    env = piano._key_env({p: 1.0 for p in own if p >= 0}, pressing, None, rig, own=own)
    print("\n%s %.2f s %s  %s  span %.0f mm | take wrist z %.0f mm" % (tag, ch[0][0], h, " ".join("%s%d %s" % (h, f + 1, nm(p)) for s, p, f in ch),
          1e3 * (max(xs) - min(xs)), 1e3 * pos[2]))

    def straight(q):
        q = q.copy()
        for i, (b, n) in enumerate(names):
            if b in ("finger1-2", "finger1-3"): q[i] = 0.0
        return q

    def show(lab, x):
        rr, rp, pts = rig.points(x, rot); e = rig.effectors(pts, rig._rots); a = rig.angles(x)
        kn = 1e3 * np.mean([pts[f][0][2] for f in (1, 2, 3, 4)])
        row = ["%s%d %+5.1f/%+5.1f/%+5.1f" % (h, f + 1, 1e3 * (e[f][0] - tg[f][0]), 1e3 * (e[f][1] - tg[f][1]), 1e3 * (e[f][2] - tg[f][2])) for f in range(5) if pressing[f]]
        ok = sum(1 for f in range(5) if pressing[f] and on(e[f], f, own[f], tg[f][2]))
        thd = " ".join("%s %.0f" % (k.replace("finger1-", "") + n[0], np.degrees(v)) for k, d in a.items() if k.startswith("finger1") for n, v in d.items())
        print("  %-34s %s | on key %d/%d | thumb %s | wrist z %4.0f kn %3.0f" % (lab, "  ".join(row), ok, sum(pressing), thd, 1e3 * rp[2], kn))
        TOT.setdefault(lab, []).append((ok, sum(pressing), pressing[0] and on(e[0], 0, own[0], tg[0][2])))

    sg = 1 if h == "R" else -1                       # the thumb's side of the hand along the keys: toward the middle
    x0 = np.concatenate([pos, np.zeros(3), q_take]); show("take", x0)
    for lab, d, seed in [("fixed wrist, warm", (0, 0, 0), q_take), ("fixed wrist, thumb straight", (0, 0, 0), straight(q_take)),
                         ("wrist -10 mm, warm", (0, 0, -10), q_take), ("wrist -10 mm, thumb straight", (0, 0, -10), straight(q_take)),
                         ("wrist -20 mm, warm", (0, 0, -20), q_take), ("wrist -20 mm, thumb straight", (0, 0, -20), straight(q_take)),
                         ("wrist 10 mm in, warm", (0, 10, 0), q_take), ("wrist 10 mm in, 10 down", (0, 10, -10), q_take), ("wrist 20 mm in, warm", (0, 20, 0), q_take), ("wrist 20 mm in, 10 down", (0, 20, -10), q_take)]:
        x = np.concatenate([pos + 1e-3 * np.array(d, float), np.zeros(3), seed])
        x = rig.solve_fingers(rot, x, tg, w, env=env, W=dict(W), iters=40); show(lab, x)
    for lab, seed, rp_w in [("free wrist, warm", q_take, None), ("free wrist, thumb straight", straight(q_take), None),
                            ("free wrist loose, thumb straight", straight(q_take), 0.002)]:
        Wf = dict(W); Wf["iters"] = 40
        if rp_w is not None: Wf["root_pos"] = rp_w
        x, _, _ = rig.solve(rot, pos, tg, w, prev=np.concatenate([pos, np.zeros(3), seed]), env=env, W=Wf); show(lab, x)
print("\ntotals over %d chords (pads on key / pressing, thumb on key):" % len(sys.argv[3:]))
for lab, v in TOT.items():
    print("  %-34s %d/%d   thumb %d/%d" % (lab, sum(a for a, _, _ in v), sum(b for _, b, _ in v), sum(1 for *_, c in v if c), len(v)))

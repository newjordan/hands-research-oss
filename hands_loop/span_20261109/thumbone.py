"""thumbone.py TAKE FRAME [SIDE]: one frame's thumb alone, wrist as in the take: from a grid of starting poses solve the
thumb to put its pad on its key (key centre, the take's pad y, pad z = TARGET_Z or the take's), no collisions; list the
distinct solutions: angles, pad miss, end-bone heading / pitch, comfort cost. Shows which thumb poses exist for that wrist."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np, itertools
if os.environ.get("ENV"):
    sys.argv_keep = sys.argv; from blockout import pianoman
    os.environ["PIANO_OVR"] = json.dumps({**pianoman.RECIPE, **json.loads(os.environ.get("PIANO_OVR_EXTRA") or "{}")})
from blockout import piano
from blockout.piano import key_x
from blockout.rig.hand import HandRig
d = json.load(open(sys.argv[1])); i = int(sys.argv[2]); h = sys.argv[3] if len(sys.argv) > 3 else "L"; sg = 1 if h == "R" else -1
fr = d["frames"][i]; H = fr["hands"][h]; rig = HandRig(h); nq = rig.sl[1]
ps = [int(k) for k, hf in fr["press"].items() if hf[0] == h and int(hf[1]) == 1]
rot = np.array(H["root"]["rot"]); pos = np.array(H["root"]["pos"]) + np.array([float(v) for v in os.environ.get("SHIFT", "0,0,0").split(",")]) * 1e-3
q_take = np.concatenate([[H["angles"][b][n] for b, n, *_ in ch.dofs] for ch in rig.chains])
x0 = np.concatenate([pos, np.zeros(3), q_take])
def info(x):
    _, _, pts = rig.points(x, rot); e = rig.effectors(pts, rig._rots)[0]; P = np.array(pts[0]); dd = P[-1] - P[-2]; dd /= np.linalg.norm(dd); m = P[1] - P[0]
    return e, np.degrees(np.arctan2(sg * dd[0], dd[1])), np.degrees(np.arcsin(dd[2])), np.degrees(np.arctan2(sg * m[0], m[1])), P
e0, hd, pt, mh, P0 = info(x0)
tz = float(os.environ.get("TARGET_Z", e0[2])); tgt = np.array([key_x(ps[0]), H["pads"][0][1] + float(os.environ.get("DY", 0)), tz]) if ps else e0
print("take: key", ps, "q", np.degrees(q_take[:nq]).round(0), "pad", (e0 * 1e3).round(1), "target", (tgt * 1e3).round(1), "head %.0f pitch %.0f meta %.0f" % (hd, pt, mh), "CMC", (P0[0] * 1e3).round(0), "rest", np.degrees(rig.q_rest[:nq]).round(0))
tg = [tgt, None, None, None, None]; w = [1.0, 0, 0, 0, 0]; sols = []; env = None; WW = {"comfort_press": float(os.environ.get("CP", 1.0))}
if os.environ.get("ENV"):
    own = [-1] * 5; pressing = [False] * 5
    for k, hf in fr["press"].items():
        if hf[0] == h: own[int(hf[1]) - 1] = int(k); pressing[int(hf[1]) - 1] = True
    env = piano._key_env({int(k): piano.KEY_TRAVEL for k in fr["press"]}, pressing, None, rig, own=own)
    WW = {k: v for k, v in piano.RIG_W.items() if k not in ("press", "free", "iters")}; w = [np.array(piano.PRESS_AXES) if getattr(piano, "PRESS_AXES", None) else 1.0, 0, 0, 0, 0]
    print("env on; W", WW, "press w", w[0])
lo, hi = rig.lo[:nq], rig.hi[:nq]
for s in itertools.product(*[np.linspace(a, b, 4) for a, b in zip(lo, hi)]):
    x = x0.copy(); x[6:6 + nq] = s
    x = rig.solve_fingers(rot, x, tg, w, env=env, W=WW, iters=40, only=[0])
    e, hd, pt, mh, _ = info(x); q = x[6:6 + nq]
    c = float(np.sum(((q - rig.q_rest[:nq]) / rig.rng[:nq]) ** 2))
    if not any(np.abs(q - s0[0]).max() < np.radians(4) for s0 in sols): sols.append((q, np.linalg.norm(e - tgt) * 1e3, hd, pt, mh, c))
for q, miss, hd, pt, mh, c in sorted(sols, key=lambda s: s[1] + 0.01 * s[5]):
    xx = x0.copy(); xx[6:6 + nq] = q; print("q", np.degrees(q).round(0), "miss %.1f mm  head %4.0f  pitch %4.0f  meta %4.0f  comfort %.2f" % (miss, hd, pt, mh, c), "pad-target mm", ((info(xx)[0] - tgt) * 1e3).round(1))

"""fe_thumbdir.py [N]: pianists' thumb bone directions in the hand frame (across thumb->pinky, forward, up) while the thumb
presses a white key (FürElise joints): medians for metacarpal, proximal, distal, overall and for wide spans; then the human
rig's thumb angles (within limits) whose three bone directions match best. Run with the human asset env."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from scipy.optimize import least_squares
from blockout import piano
from blockout.furelise import ref
from blockout.rig.hand import HandRig
DS = os.path.expanduser("~/data/for_elise/dataset"); n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
pids = sorted(int(p) for p in os.listdir(DS) if p.isdigit())[:: max(1, len(os.listdir(DS)) // n)][:n]
rows = []
for pid in pids:
    try: _, _, strikes, hands, holding, _ = ref.piece_rows(DS, pid)
    except Exception as e: continue
    for s in strikes:
        if s["finger"] != 0 or s["black"]: continue
        side = s["side"]; P = hands[side][min(s["frame"] + 2, len(hands[side]) - 1)]
        if not np.isfinite(P).all(): continue
        c, Mh = piano.hand_frame(P[0], [P[5], P[9], P[13], P[17]], side)
        d = [Mh @ (P[i + 1] - P[i]) for i in (1, 2, 3)]; d = [v / np.linalg.norm(v) for v in d]
        oth = [f for f in range(1, 5) if holding[side][s["frame"], f]]; tips = P[[8, 12, 16, 20]]
        span = max(abs(tips[f - 1][0] - P[4][0]) for f in oth) if oth else 0.0
        rows.append(np.concatenate(d + [[span], Mh @ (P[1] - c)]))
a = np.array(rows); unit = lambda v: v / np.linalg.norm(v)
T = {}
for nm, m in (("all", np.ones(len(a), bool)), ("span>140", a[:, 9] > 0.14), ("span<60", a[:, 9] < 0.06)):
    T[nm] = [unit(np.median(a[m, i:i + 3], 0)) for i in (0, 3, 6)]
    print(nm, int(m.sum()), "meta", T[nm][0].round(2), "prox", T[nm][1].round(2), "distal", T[nm][2].round(2), "| CMC from knuckle centre mm", (np.median(a[m, 10:13], 0) * 1e3).round(0))
for side in "RL":
    rig = HandRig(side); nq = rig.sl[1]; rr, rp = rig.root_from_hand_frame(np.eye(3), np.zeros(3))
    def dirs(q):
        x = np.concatenate([rp, np.zeros(3), rig.q_rest]); x[6:6 + nq] = q
        P = np.array(rig.points(x, rr)[2][0]); return [unit(P[i + 1] - P[i]) for i in range(3)], P
    if side == "R": print("rig CMC from knuckle centre mm", (dirs(rig.q_rest[:nq])[1][0] * 1e3).round(0), "rest dirs", [v.round(2) for v in dirs(rig.q_rest[:nq])[0]])
    for nm in T:
        best = None
        for q0 in (rig.q_rest[:nq], np.zeros(nq), np.radians([10, -30, 10, 20.0])):
            r = least_squares(lambda q: np.concatenate([u - t for u, t in zip(dirs(q)[0], T[nm])]), np.clip(q0, rig.lo[:nq], rig.hi[:nq]), bounds=(rig.lo[:nq], rig.hi[:nq]))
            if best is None or r.cost < best.cost: best = r
        print(side, nm, "fit q deg", np.degrees(best.x).round(1).tolist(), "resid deg per bone", [round(float(np.degrees(np.arccos(np.clip(u @ t, -1, 1)))), 1) for u, t in zip(dirs(best.x)[0], T[nm])])

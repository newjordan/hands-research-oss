"""score.py DIR... : per window, the rebase metrics (keys in time, pops, broken, crossed) plus the 2026-10-17 ones:
held = share of each note's written length its key is fully down (>= 0.9); held-plan = same over the planned hold;
splay = frames with the pinky at its 18+ deg spread stop; hyper = a finger MCP at its -17 deg stop; flop = the hand turning
> 300 deg/s; overlap = frames with the left hand's skin points > 2 cm past the right's; stroke = pad travel from its height in the 0.3 s before a key goes down to 2 frames after, p50 mm."""
import json, sys, glob, os, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_v18t/tools/v18")
from review_metrics import score as rscore
WINS = ["deb0", "ks_deb", "deb_end", "ks_rach", "rach2", "rach3", "ks_chop", "chop2"]
ALT = {"ks_deb": "/home/frosty40/h3/hands_loop/v18tune_20261016/windows/tune_R3/ks_deb.json",
       "ks_rach": "/home/frosty40/h3/hands_loop/v18tune_20261016/windows/tune_R3/ks_rach.json",
       "ks_chop": "/home/frosty40/h3/hands_loop/v18tune_20261016/windows/tune_R3/ks_chop.json",
       "chop2": "/home/frosty40/h3/hands_loop/v18tune_20261016/windows/tune_R3/chop2.json"}
NOTES = "/home/frosty40/h3/hands_loop/suite_r3_20261017/solve/notes.json"

def extra(d, notes):
    fr = d["frames"]; fps = d["fps"]; st = d["start"]; t = np.array([st + f["t"] for f in fr]); T = len(fr)
    held = []
    for n in notes:
        if not (t[0] + 0.1 <= n[0] < t[-1] - 0.3): continue
        j0 = np.searchsorted(t, n[0] + 2 / fps); j1 = min(np.searchsorted(t, n[1]), T)
        if j1 - j0 < 2: continue
        held.append(np.mean([fr[j]["keys"].get(str(n[2]), 0) >= 0.9 for j in range(j0, j1)]))
    out = {"held %": 100 * np.mean(held)}
    for h in "RL":
        ab5 = np.array([abs(f["hands"][h]["angles"]["finger5-1"]["abd"]) for f in fr]) >= np.radians(18)
        hy = (np.array([[f["hands"][h]["angles"][f"finger{i}-1"]["flex"] for i in range(2, 6)] for f in fr]) <= np.radians(-17)).any(1)
        R = np.array([f["hands"][h]["root"]["rot"] for f in fr]); tr = np.einsum('tij,tij->t', R[1:], R[:-1])
        w = np.degrees(np.arccos(np.clip((tr - 1) / 2, -1, 1))) * fps
        out[f"{h} splay %"] = 100 * ab5.mean(); out[f"{h} hyper %"] = 100 * hy.mean(); out[f"{h} flop %"] = 100 * (w > 300).mean()
    FL = np.array([f["hands"]["L"]["fingers"] for f in fr]); FR = np.array([f["hands"]["R"]["fingers"] for f in fr])
    ov = FL[..., 0].reshape(T, -1).max(1) - FR[..., 0].reshape(T, -1).min(1)
    out["overlap %"] = 100 * (ov > 0.02).mean()
    # pre-strike lift: for each onset, the pressing pad's max height above its key top in the 0.25 s before
    lifts = []
    for j in range(1, T):
        for p, who in fr[j].get("press", {}).items():
            if p in fr[j - 1].get("keys", {}): continue
            h, f = who[0], int(who[1]) - 1
            z = [fr[k]["hands"][h]["pads"][f][2] for k in range(max(0, j - 7), j)]
            zd = fr[min(T - 1, j + 2)]["hands"][h]["pads"][f][2]
            if z: lifts.append(1000 * (max(z) - zd))
    out["stroke mm"] = float(np.median(lifts)) if lifts else 0
    return out

notes = json.load(open(NOTES))
cols = None
for D in sys.argv[1:]:
    print(f"== {D}")
    for w in WINS:
        p = os.path.join(D, f"{w}.json")
        if not os.path.exists(p):
            if os.path.basename(D.rstrip("/")) == "base" and w in ALT: p = ALT[w]
            else: continue
        d = json.load(open(p)); st = d["start"]
        r = rscore(d, notes, st + 0.0, st + len(d["frames"]) / d["fps"])
        r = {"keys %": r["keys in time %"], "pops/m": r["pops/min"], "broken %": r["broken %"], "cross %": r["crossed %"], **extra(d, notes)}
        if cols is None:
            cols = list(r); print(f"{'window':9s}" + "".join(f"{c:>10s}" for c in cols))
        print(f"{w:9s}" + "".join(f"{r[c]:10.1f}" for c in cols))

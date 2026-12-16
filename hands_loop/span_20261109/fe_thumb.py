"""fe_thumb.py [N_PIECES]: what pianists' thumbs do (FürElise, CC BY-NC 4.0, joints only): for thumb strikes on white keys,
the end bone's heading from the key's long axis seen from above (+ = toward the fingers), its pitch (- = tip down), how
stretched the thumb is (CMC-to-tip distance / summed bone lengths), where the tip is from the CMC (out / forward / down),
CMC height, tip y -- overall and split by how far forward the hand's other holding fingertips are and by the hand's span."""
import os, sys
os.environ.setdefault("HAND_SCALE", "1")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from blockout.furelise import ref
DS = os.path.expanduser("~/data/for_elise/dataset"); n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
pids = sorted(int(p) for p in os.listdir(DS) if p.isdigit())[:: max(1, len(os.listdir(DS)) // n)][:n]
rows = []
for pid in pids:
    try: _, _, strikes, hands, holding, _ = ref.piece_rows(DS, pid)
    except Exception as e: print("skip", pid, e); continue
    for s in strikes:
        if s["finger"] != 0 or s["black"]: continue
        side = s["side"]; sg = 1 if side == "R" else -1; P = hands[side][min(s["frame"] + 2, len(hands[side]) - 1)]
        if not np.isfinite(P).all(): continue
        d = P[4] - P[3]; m = P[2] - P[1]; L = sum(np.linalg.norm(P[i + 1] - P[i]) for i in (1, 2, 3)); v = P[4] - P[1]
        hl = np.linalg.norm(P[9] - P[0]) + sum(np.linalg.norm(P[i + 1] - P[i]) for i in (9, 10, 11))
        oth = [f for f in range(1, 5) if holding[side][s["frame"], f]]
        tips = P[[8, 12, 16, 20]]
        ysep = max(tips[f - 1][1] for f in oth) - P[4][1] if oth else np.nan
        span = max(abs(tips[f - 1][0] - P[4][0]) for f in oth) if oth else 0.0
        rows.append([np.degrees(np.arctan2(sg * d[0], d[1])), np.degrees(np.arctan2(sg * m[0], m[1])), np.degrees(np.arcsin(d[2] / np.linalg.norm(d))),
                     np.linalg.norm(v) / L, -sg * v[0] * 1e3, v[1] * 1e3, -v[2] * 1e3, P[1][2] * 1e3, P[4][1] * 1e3, ysep * 1e3, span * 1e3, hl * 1e3, L * 1e3,
                     np.degrees(np.arctan2(sg * (P[9] - P[0])[0], (P[9] - P[0])[1]))])
a = np.array(rows); print("pieces", len(pids), "thumb white strikes", len(a), "| hand length p50 %.0f mm, thumb bones p50 %.0f mm" % (np.median(a[:, 11]), np.median(a[:, 12])))
hdr = "head  meta  pitch  stretch  out  fwd  down  cmc_z  tip_y  hand_yaw"
def show(nm, m):
    if m.sum() < 20: return
    q = lambda c: "%4.0f[%4.0f,%4.0f]" % tuple(np.percentile(a[m, c], [50, 10, 90]))
    print("%-34s n %5d  head %s meta %s pitch %s stretch %.2f[%.2f,%.2f] out %s fwd %s down %s cmc_z %s tip_y %s yaw %s" % (
        nm, m.sum(), q(0), q(1), q(2), *np.percentile(a[m, 3], [50, 10, 90]), q(4), q(5), q(6), q(7), q(8), q(13)))
show("all", np.ones(len(a), bool)); show("thumb alone", a[:, 10] == 0)
for lo, hi in ((0, 60), (60, 100), (100, 140), (140, 200)): show("span %d-%d mm" % (lo, hi), (a[:, 10] > lo) & (a[:, 10] <= hi))
for lo, hi in ((-50, 30), (30, 50), (50, 70), (70, 120)): show("others' tips %d-%d mm ahead" % (lo, hi), (a[:, 9] > lo) & (a[:, 9] <= hi))
show("span>100 & ahead>50", (a[:, 10] > 100) & (a[:, 9] > 50))
np.save("run/fe_thumb.npy", a)

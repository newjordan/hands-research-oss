import sys, numpy as np, json
sys.path.insert(0, "/home/frosty40/h3b_v18t")
import eval_pedal as E
from blockout import sampler
from ped2 import veto
from blockout.action import match

def blur_by_piece(ped):
    out = []
    for nm, a, b in E.PIECES:
        ov = np.array([E.pend(ped, n[1]) - n[1] for n in E.WIN if a <= n[0] < b])
        out.append(f"{nm[:4]} {ov.mean():.2f}/{np.percentile(ov, 90):.2f}")
    return " ".join(out)

def split(ns, t_tr=127.0, after=0.15, bass_delay=0.12, maxlen=None):
    sc = [n for n in ns if n[0] < t_tr]; tr = [n for n in ns if n[0] >= t_tr]
    E1 = E.ped_bass(sc, bass_delay, 0.10)
    if maxlen is not None:
        sc2 = [n for n in sc if n[1] - n[0] <= maxlen]
    v = veto(sc, E1, after)
    p_tr = sampler.harmony_pedal(tr)
    return np.array(sorted(set(np.round(np.concatenate([v[v < t_tr], p_tr[p_tr >= t_tr - 0.2]]), 3))))

H = sampler.harmony_pedal(E.WIN)
print("harmony:", blur_by_piece(H)); E.score(H, "harmony")
A = sampler.auto_pedal(E.WIN); print("auto:", blur_by_piece(A))
for after in (0.15,):
    S = split(E.WIN, after=after); print("split:", blur_by_piece(S)); E.score(S, f"split veto {after}")
S2 = np.array(sorted(set(np.round(np.concatenate([E.ped_bass([n for n in E.WIN if n[0] < 127], 0.12, 0.10), sampler.harmony_pedal([n for n in E.WIN if n[0] >= 127])]), 3))))
print("split no veto:", blur_by_piece(S2)); E.score(S2, "split, no veto")

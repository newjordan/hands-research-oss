import sys, numpy as np, json
sys.path.insert(0, "/home/frosty40/h3b_v18t")
import eval_pedal as E
from blockout import sampler

def veto(ns, ped, after=0.15, before=0.05, scope="bass"):
    low = max({n[4] for n in ns}); L = [n for n in ns if n[4] == low] if scope != "all" else ns
    out = []
    for c in ped:
        live = [n for n in L if n[0] < c - before and n[1] > c + after]
        if scope == "bass":
            cur = [n for n in L if n[0] < c - 1e-3 and n[1] > c - 0.02]       # the lowest note sounding at c
            if cur:
                b = min(cur, key=lambda n: n[2])
                if b in live:
                    continue
        elif live:
            continue
        out.append(c)
    return np.array(out)

H = sampler.harmony_pedal(E.WIN)
E.score(H, "harmony")
for a in (0.1, 0.15, 0.3):
    E.score(veto(E.WIN, H, a), f"harmony, bass-held veto {a}")
E.score(veto(E.WIN, H, 0.15, scope="lower"), "harmony, any lower-track veto")

import itertools, numpy as np, json
import eval_pedal as E
from blockout.action import match
bl = json.load(open(E.RUNS["C3g"])); m = match(bl, E.W, E.T0, E.T1)
def quick(ped):
    ov = np.array([E.pend(ped, n[1]) - n[1] for n in E.WIN])
    c = t = 0
    for i, j in m.items():
        s, e = E.W[i][0], E.W[i][1]
        if e - s < 0.08: continue
        t += 1; c += E.pend(ped, bl[j]["t_off"]) < E.pend(ped, e) - 0.1
    return 100 * c / t, ov.mean(), np.percentile(ov, 90)
res = []
for k, win, d, st, g in itertools.product((2, 3, 4), (0.03, 0.05), (0.05, 0.08, 0.12), (0.1, 0.15, 0.3), (0.08, 0.12, 0.25)):
    ped = E.merge(E.ped_bass(E.WIN, d, st), E.ped_clusters(E.WIN, k, win), gap=g)
    cut, bm, b90 = quick(ped)
    res.append((cut, bm, b90, k, win, d, st, g))
res.sort()
print("cut%  blur  p90   k win  delay settle gap")
for r in [r for r in res if r[1] <= 0.48][:15]:
    print("%5.1f %5.2f %5.2f  %d %.2f %.2f %.2f %.2f" % r)
print("lowest blur:")
for r in sorted(res, key=lambda r: r[1])[:5]:
    print("%5.1f %5.2f %5.2f  %d %.2f %.2f %.2f %.2f" % r)

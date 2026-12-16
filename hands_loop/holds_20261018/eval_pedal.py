"""eval_pedal.py: score pedal models on the suite. For each: pedal changes / min; song blur (how long the song's notes
sound past their written end, mean and p90 s; mean notes sounding at once vs written); audible cuts of the hands
(C3g and V3 played.json) = a matched note whose sound stops > 0.1 s before the song's."""
import json, sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_v18t")
from blockout import sampler
from blockout.action import match
W = json.load(open("/home/frosty40/h3/hands_loop/suite_v3_20261017/solve/notes.json"))
T0, T1 = 39.9, 390.5
WIN = [n for n in W if T0 - 0.05 <= n[0] < T1]
RUNS = {"C3g": "/home/frosty40/h3/hands_loop/action_20261017/suite_c3/cand_g/action_mesh/played.json",
        "V3": "/home/frosty40/h3/hands_loop/action_20261017/v3/action_mesh/played.json"}
PIECES = (("Debussy", 39.9, 79.9), ("Rach", 79.9, 127), ("Chopin", 127, 400))


def pend(ped, e):
    k = np.searchsorted(ped, e)
    return ped[k] + 0.04 if k < len(ped) else e + 3.0


def lower_onsets(ns):
    low = max({n[4] for n in ns}); by = {}
    for n in ns:
        if n[4] == low:
            by.setdefault(round(n[0], 3), []).append(n)
    return low, by


def ped_auto(ns, delay=0.0):
    p = sampler.auto_pedal(ns)
    if not delay:
        return p
    low, by = lower_onsets(ns); ts = np.array(sorted(by))
    out = []
    for t in p:
        k = np.searchsorted(ts, t + 1e-4)                         # next lower onset after this change
        cap = ts[k] - 0.01 if k < len(ts) else t + delay
        out.append(min(t + delay, max(t, cap)))
    return np.array(sorted(out))


def ped_bass(ns, delay=0.08, settle=0.15):
    """change when the bass really moves: the new lowest lower-track note is at or below every lower-track note still
    written-sounding (ignoring ones that end within `settle` s), then wait `delay` s for the legato release."""
    low, by = lower_onsets(ns); L = [n for n in ns if n[4] == low]
    ts = sorted(by); out = []
    for t in ts:
        b = min(n[2] for n in by[t])
        live = [n[2] for n in L if n[0] < t - 1e-3 and n[1] > t + settle]
        if not live or b <= min(live):
            nxt = [u for u in ts if u > t + 1e-3]
            out.append(min(t + delay, nxt[0] - 0.01) if nxt else t + delay)
    return np.array(sorted(set(np.round(out, 3))))


def ped_clusters(ns, k=3, win=0.03):
    E = np.array(sorted(n[1] for n in ns)); out = []; i = 0
    while i < len(E):
        j = i
        while j + 1 < len(E) and E[j + 1] - E[i] < win:
            j += 1
        if j - i + 1 >= k:
            out.append(E[j] + 0.01)
        i = j + 1
    return np.array(out)


def merge(*ps, gap=0.12):
    a = np.sort(np.concatenate(ps)); out = []
    for t in a:
        if out and t - out[-1] < gap:
            out[-1] = max(out[-1], t)
        else:
            out.append(t)
    return np.array(out)


def score(ped, label):
    ov = np.array([pend(ped, n[1]) - n[1] for n in WIN])
    grid = np.arange(T0, T1, 0.01)
    snd = np.zeros_like(grid); wr = np.zeros_like(grid)
    for n in WIN:
        a = np.searchsorted(grid, n[0]); snd[a:np.searchsorted(grid, pend(ped, n[1]))] += 1
        wr[a:np.searchsorted(grid, n[1])] += 1
    row = [f"{label:28s}", f"{60 * len(ped[(ped > T0) & (ped < T1)]) / (T1 - T0):5.1f}/min",
           f"blur mean {ov.mean():.2f} p90 {np.percentile(ov, 90):.2f} s", f"sounding {snd.mean():.1f} (written {wr.mean():.1f})"]
    for r, path in RUNS.items():
        bl = json.load(open(path)); m = match(bl, W, T0, T1)
        cut = {p: [0, 0] for p, _, _ in PIECES}
        for i, j in m.items():
            s, e = W[i][0], W[i][1]
            if e - s < 0.08:
                continue
            pc = next(p for p, a, b in PIECES if a <= s < b)
            cut[pc][1] += 1
            cut[pc][0] += pend(ped, bl[j]["t_off"]) < pend(ped, e) - 0.1
        tot = sum(c[0] for c in cut.values()) / max(1, sum(c[1] for c in cut.values()))
        row.append(f"{r} cut {100 * tot:4.1f}% (" + " ".join(f"{p[0]}{100 * c[0] / max(1, c[1]):.0f}" for p, c in cut.items()) + ")")
    print("  ".join(row), flush=True)


if __name__ == "__main__":
    score(ped_auto(WIN), "auto (now)")
    for d in (0.05, 0.08, 0.12):
        score(ped_auto(WIN, d), f"auto +{d}")
    for d in (0.05, 0.08, 0.12):
        score(ped_bass(WIN, d), f"bass-move +{d}")
    score(ped_clusters(WIN), "end clusters >=3")
    score(merge(ped_bass(WIN, 0.08), ped_clusters(WIN)), "bass-move +0.08 | clusters")

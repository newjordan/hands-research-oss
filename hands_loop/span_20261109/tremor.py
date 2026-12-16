"""tremor.py TAKE [f0 f1]: shake of each hand: wrist position / rotation and joint angles, the part faster than 6 Hz
(what the eye reads as tremor), rms and where in the spectrum it sits."""
import json, sys, numpy as np
from scipy.signal import butter, filtfilt, welch
t = json.load(open(sys.argv[1])); fr = t["frames"]; fps = t["fps"]
a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, len(fr))
bh, ah = butter(3, 6 / (fps / 2), "high")
for h in "RL":
    P = np.array([f["hands"][h]["root"]["pos"] for f in fr[a:b]])
    R = np.array([f["hands"][h]["root"]["rot"] for f in fr[a:b]]).reshape(len(P), -1)
    A = fr[a]["hands"][h]["angles"]; names = [(bn, k) for bn in A for k in A[bn]]
    Q = np.array([[f["hands"][h]["angles"][bn][k] for bn, k in names] for f in fr[a:b]])
    hp = filtfilt(bh, ah, P, axis=0); hr = filtfilt(bh, ah, R, axis=0); hq = filtfilt(bh, ah, Q, axis=0)
    f_, S = welch(P - P.mean(0), fps, nperseg=256, axis=0); S = S.sum(1)
    band = lambda lo, hi: S[(f_ >= lo) & (f_ < hi)].sum() / S[f_ >= 1].sum()
    jq = np.sqrt((hq ** 2).mean(0)); top = np.argsort(jq)[::-1][:4]
    print(h, "wrist >6 Hz rms mm xyz %s  rot %.4f | wrist power 1-6 / 6-12 / 12-30 Hz: %.2f %.2f %.2f | joints >6 Hz rms deg p50 %.2f, top: %s" % (
        np.round(1000 * np.sqrt((hp ** 2).mean(0)), 2), np.sqrt((hr ** 2).mean()), band(1, 6), band(6, 12), band(12, 30),
        np.degrees(np.median(jq)), ", ".join("%s.%s %.1f" % (*names[i], np.degrees(jq[i])) for i in top)))

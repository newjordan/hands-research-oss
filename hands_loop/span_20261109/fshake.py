"""fshake.py TAKE [f0 f1]: each fingertip's shake in its hand's frame (wrist motion removed): mm rms faster than 6 Hz,
across / along / up, all frames and frames where the finger is not pressing; worst second per finger."""
import json, os, sys
os.environ.setdefault("HAND_SCALE", "1"); os.environ.setdefault("RIG_THUMB_EFF_US", "0.85,1.0")
sys.path.insert(0, "/home/frosty40/h3b_pianoman")
import numpy as np
from scipy.signal import butter, filtfilt
from blockout.rig.hand import HandRig
t = json.load(open(sys.argv[1])); fps = t["fps"]; fr = t["frames"]
a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, len(fr))
fr = fr[a:b]; bh, ah = butter(3, 6 / (fps / 2), "high")
for h in "RL":
    rig = HandRig(h); rig.sk.thumb_axis = t.get("thumb_axis", "rest")
    T = np.zeros((len(fr), 5, 3))
    for j, f_ in enumerate(fr):
        H = f_["hands"][h]; R0, P0 = np.array(H["root"]["rot"]), np.array(H["root"]["pos"])
        for f, (ch, (bR, bH)) in enumerate(zip(rig.chains, rig.bases(R0, P0))):
            q = np.array([H["angles"][bn][n] for bn, n, *_ in ch.dofs]); P, Rs = ch.fk(bR, bH, q)
            T[j, f] = (ch.effector(P, Rs) - P0) @ R0
    hp = filtfilt(bh, ah, T, axis=0)
    for f in range(5):
        pr = np.array([any(v == f"{h}{f+1}" for v in x.get("press", {}).values()) for x in fr])
        e = (hp[:, f] ** 2).sum(1); w = int(np.argmax(np.convolve(e, np.ones(fps), "valid")))
        print(h, f + 1, "all", np.round(1000 * hp[:, f].std(0), 2), "idle", np.round(1000 * hp[~pr, f].std(0), 2),
              "| worst second at video %.1f s: %.1f mm rms, pressing %.0f%% of it" % ((a + w) / fps, 1000 * np.sqrt(e[w:w + fps].mean()), 100 * pr[w:w + fps].mean()))

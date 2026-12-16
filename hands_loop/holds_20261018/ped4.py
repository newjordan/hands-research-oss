import sys, numpy as np
sys.path.insert(0, "/home/frosty40/h3b_v18t")
import eval_pedal as E
from blockout import sampler
from ped3 import blur_by_piece
H = sampler.harmony_pedal(E.WIN)
print("harmony:", blur_by_piece(H)); E.score(H, "harmony (all)")
for k in (2, 3):
    sc = [n for n in E.WIN if n[0] < 127]; tr = [n for n in E.WIN if n[0] >= 127]
    a = sampler.harmony_pedal(sc); b = E.ped_clusters(tr, k, 0.03)
    S = np.array(sorted(np.concatenate([a[a < 127.1], b[b >= 126.9]])))
    print(f"split k{k}:", blur_by_piece(S)); E.score(S, f"scores harmony | Chopin clusters k{k}")

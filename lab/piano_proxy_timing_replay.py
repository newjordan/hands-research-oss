"""Second timing replay with direct endpoint Hermite basis and bisection."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import bisect

from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_velocity_preparation_trial import load_frozen


def replay(root):
    patch = json.loads((root/'PATCH.json').read_text())
    protocol = json.loads((root/'PROTOCOL.json').read_text())
    previous = json.loads((root/'PROXY_TIMING_GRADE.json').read_text())
    graph, _ = load_frozen(Path(protocol['frozen']))
    q, v, a, ts = (np.array(patch[k]) for k in ('coordinates', 'velocities', 'accelerations', 'times'))
    def pose(t):
        k = min(max(np.searchsorted(ts, t, side='right')-1, 0), len(ts)-2)
        u, h = (t-ts[k])/(ts[k+1]-ts[k]), ts[k+1]-ts[k]
        h00, h01 = 1-10*u**3+15*u**4-6*u**5, 10*u**3-15*u**4+6*u**5
        h10, h11 = u-6*u**3+8*u**4-3*u**5, -4*u**3+7*u**4-3*u**5
        h20, h21 = (u*u-3*u**3+3*u**4-u**5)/2, (u**3-2*u**4+u**5)/2
        return h00*q[k]+h01*q[k+1]+h*(h10*v[k]+h11*v[k+1])+h*h*(h20*a[k]+h21*a[k+1])
    rows = []
    for source in previous['rows']:
        key = graph.keyboard[source['pitch']]
        def depth(t):
            _, _, pads, _, _ = graph._geometry(pose(t))
            pad = pads[source['digit']]
            assert pad_on_key(pad, key, graph.keyboard)
            return (key['top']-pad[2])/(key['top']-key_surface(key, pad[1], 1.))
        for level in source['threshold_crossings']:
            for crossing in level['upward_crossings']:
                t0, threshold = crossing['time'], level['threshold']
                if not crossing['continuous_root']:
                    continue
                bracket = max(ts[0], t0-.00001), min(ts[-1], t0+.00001)
                t = bisect(lambda t: depth(t)-threshold, *bracket, xtol=1e-14)
                assert abs(t-t0) < 1e-10
                rows.append(dict(source_id=source['source_id'], threshold=threshold, time=t,
                    onset_error_ms=(t-source['source_onset'])*1000, root_residual=abs(depth(t)-threshold),
                    difference_from_first_replay=abs(t-t0), bracket=list(bracket),
                    depth_rate_per_second=(depth(t+1e-6)-depth(t-1e-6))/2e-6))
    out = dict(schema='proxy-timing-independent-hermite-replay/v1', rows=rows, all_roots_reproduced=True,
        brackets_from_first_replay=True, interpolation_and_solver_independent=True,
        notes_and_timing_changed=False, actual_hammer_timing_graded=False, performance_accepted=False,
        input_hashes={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in
            (root/'PATCH.json', root/'PROTOCOL.json', root/'PROXY_TIMING_GRADE.json', Path(__file__))})
    (root/'PROXY_TIMING_INDEPENDENT_REPLAY.json').write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    replay(p.parse_args().root)

"""Independent diagnostic for proxy-key threshold timing; NOT hammer/audio truth.

Native ownership allows depression before onsets and after releases. This replay
reports that permission separately from the candidate's actual proxy actuation.
Thresholds .5/.8/.9 are fixed diagnostics, never newly declared acceptance gates.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_c2_preparation_audit import value
from lab.piano_velocity_preparation_trial import load_frozen


def grade(root, samples=257):
    protocol = json.loads((root/'PROTOCOL.json').read_text())
    patch = json.loads((root/'PATCH.json').read_text())
    assert os.environ.get('HAND_SCALE') == protocol['hand_scale']
    for p, h in protocol['input_hashes'].items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest() == h, f'Input drift: {p}'
    graph, _ = load_frozen(Path(protocol['frozen']))
    q, v, a, ts = (np.array(patch[k]) for k in ('coordinates', 'velocities', 'accelerations', 'times'))
    roles = tuple(map(tuple, patch['roles']))
    coeffs = []
    for k, h in enumerate(np.diff(ts)):
        c = np.zeros((6, q.shape[1])); c[0], c[1], c[2] = q[k], h*v[k], h*h*a[k]/2
        rhs = np.array([q[k+1]-c[0]-c[1]-c[2], h*v[k+1]-c[1]-2*c[2], h*h*a[k+1]-2*c[2]])
        c[3:] = np.linalg.solve([[1., 1., 1.], [3., 4., 5.], [6., 12., 20.]], rhs)
        coeffs.append(c)

    def depths(t):
        k = min(max(np.searchsorted(ts, t, side='right')-1, 0), len(coeffs)-1)
        pose = value(coeffs[k], (t-ts[k])/(ts[k+1]-ts[k]))
        _, _, pads, _, _ = graph._geometry(pose)
        result = []
        for sid, finger in roles:
            key, p = graph.keyboard[graph.by_id[sid].pitch], pads[finger]
            travel = key['top']-key_surface(key, p[1], 1.)
            result.append((key['top']-p[2])/max(travel, 1e-9) if pad_on_key(p, key, graph.keyboard) else 0.)
        return np.array(result)

    # Sample brackets, then solve native nonlinear FK crossings within each.
    events = [z for sid, _ in roles for t in (graph.by_id[sid].start, graph.by_id[sid].end,
              graph.by_id[sid].start-graph.spec.attack_lead, graph.by_id[sid].end+graph.spec.release_tail)
              for z in (np.nextafter(t, -np.inf), t, np.nextafter(t, np.inf)) if ts[0] <= z <= ts[-1]]
    grid = np.unique(np.r_[np.concatenate([np.linspace(l, r, samples) for l, r in zip(ts[:-1], ts[1:])]), events])
    observed = np.array([depths(t) for t in grid])
    rows = []
    for f, (sid, digit) in enumerate(roles):
        duty = graph.by_id[sid]
        crossings = []
        for threshold in (.5, .8, .9):
            hits = []
            y = observed[:, f]-threshold
            for i in range(len(grid)-1):
                if y[i] < 0 <= y[i+1]:
                    t = brentq(lambda t: depths(t)[f]-threshold, grid[i], grid[i+1], xtol=1e-13)
                    # Footprint steps cannot count as continuous threshold hits.
                    residual = abs(depths(t)[f]-threshold)
                    hits.append(dict(time=float(t), onset_error_ms=float((t-duty.start)*1000.),
                                     root_residual=float(residual), continuous_root=bool(residual < 1e-6)))
            crossings.append(dict(threshold=threshold, upward_crossings=hits,
                initially_above=bool(y[0] >= 0), first_observed_time_above=float(grid[np.flatnonzero(y >= 0)[0]]) if np.any(y >= 0) else None))
        start_index = np.searchsorted(grid, duty.start)
        before = grid < duty.start
        after = grid >= duty.end
        rows.append(dict(source_id=sid, digit=digit, pitch=duty.pitch, source_onset=duty.start, source_release=duty.end,
            proxy_depth_at_onset=float(depths(duty.start)[f]) if ts[0] <= duty.start <= ts[-1] else None,
            maximum_sampled_proxy_depth_before_onset=float(np.max(observed[before, f])) if np.any(before) else None,
            maximum_sampled_proxy_depth_after_release=float(np.max(observed[after, f])) if np.any(after) else None,
            threshold_crossings=crossings))
    out = dict(schema='piano-proxy-actuation-timing/v1', rows=rows, sampled_unique_times=len(grid),
        diagnostics_only=True, actual_skin_hinge_graded=False, hammer_graded=False,
        force_graded=False, audio_graded=False, thresholds_are_acceptance_limits=False,
        early_role_permission_is_not_onset_accuracy=True, performance_accepted=False,
        input_hashes={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'PROTOCOL.json', root/'PATCH.json', Path(__file__))})
    (root/'PROXY_TIMING_GRADE.json').write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--samples', type=int, default=257)
    args = p.parse_args()
    if not 33 <= args.samples <= 4097:
        p.error('Finite bracket budget 33..4097 required')
    grade(args.root, args.samples)

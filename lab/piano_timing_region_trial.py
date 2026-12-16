"""Run declared endpoint-region onset/early-depth compatibility exclusions."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_timing_compatibility import TimingCompatibilityIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_handoff_trial import archive, put


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--radius', type=float, default=.001)
    p.add_argument('--full-domain', action='store_true')
    p.add_argument('--cells', type=int, default=32767)
    p.add_argument('--lead', type=float, default=.001)
    p.add_argument('--tube-cells', type=int, default=1)
    p.add_argument('--tube-depth', type=int, default=28)
    a = p.parse_args()
    if (os.environ.get('HAND_SCALE') != '.7284' or
            any(k.startswith('RIG_') or k in ('HAND_MODEL', 'PIANO_OVR') for k in os.environ)):
        raise ValueError('frozen scale and no overrides required')
    if not np.isfinite(a.radius) or a.radius < 0 or not np.isfinite(a.lead) or a.lead <= 0:
        raise ValueError('finite nonnegative radius and positive lead required')
    root = Path('artifacts/realism')
    proto = root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    target = root/'piano_moving_arrival_20261015_iteration28_onset_reach_baseline_v1/TARGET.json'
    g = graph_from_protocol(json.loads(proto.read_text()))
    q = np.array(json.loads(target.read_text())['q'])
    ids = np.arange(3+g.rig.sl[1], 3+g.rig.sl[2])
    low, high = q.copy(), q.copy()
    low[ids] = np.array(g.limits.lower)[ids] if a.full_domain else np.maximum(
        np.array(g.limits.lower)[ids], q[ids]-a.radius)
    high[ids] = np.array(g.limits.upper)[ids] if a.full_domain else np.minimum(
        np.array(g.limits.upper)[ids], q[ids]+a.radius)
    onset = g.by_id[16].start
    a.out.mkdir(parents=True, exist_ok=False)
    put(a.out/'QUERY.json', dict(reference=q.tolist(), lower=low.tolist(), upper=high.tolist(),
        full_digit_domain=a.full_domain, radius_radians=None if a.full_domain else a.radius,
        time=onset-a.lead, onset=onset, source=16, finger=1, pitch=71,
        hitpad=list(g.piano.hitpad(71,1,False)), minimum_depth=g.spec.minimum_hold_depth,
        contact_tolerance=g.spec.contact_tolerance,
        limits={k:list(getattr(g.limits,k)) for k in ('lower','upper','speed','acceleration')}))
    ci = TimingCompatibilityIntervals(g.rig, g.rotation, g.keyboard)
    result = ci.classify(q,low,high,onset-a.lead,onset,1,71,g.piano.hitpad(71,1,False),
                        g.spec.minimum_hold_depth,g.spec.contact_tolerance,g.limits,
                        max_cells=a.cells,max_depth=48,
                          tube_max_cells=a.tube_cells,tube_max_depth=a.tube_depth)
    put(a.out/'RESULT.json',result)
    summary={k:result[k] for k in ('status','evaluated_cells','excluded_leaves','unresolved_leaves')}
    summary['reasons']=dict(Counter(x['reason'] for x in result['leaves']))
    summary.update(full_digit_domain=a.full_domain, radius_radians=None if a.full_domain else a.radius,
                   performance_accepted=False, physical_note_on_certified=False)
    put(a.out/'SUMMARY.json',summary)
    archive(a.out,[proto,target,Path(__file__)])
    print('ENDPOINT_REGION_TIMING',json.dumps(summary),flush=True)


if __name__ == '__main__': main()

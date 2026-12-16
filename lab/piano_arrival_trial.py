"""Immutable signed-velocity arrival experiment, not a motion/performance admission."""
import argparse
import json
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.interval_arrival import ArrivalIntervals
from lab.piano_handoff_trial import put, archive
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    if (os.environ.get('HAND_SCALE') != '.7284' or any(
            k.startswith('RIG_') or k in ('PIANO_OVR', 'HAND_MODEL') for k in os.environ)):
        raise ValueError('frozen hand scale and no model overrides required')
    args.out.mkdir(parents=True, exist_ok=False)
    root = Path('artifacts/realism')
    proto = root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    endpoint = root/'piano_handoff_20261015_iteration26_v3/ENDPOINT_SEARCH.json'
    saved = root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g = graph_from_protocol(json.loads(proto.read_text()))
    q = np.array(json.loads(endpoint.read_text())['survivors'][0]['q'])
    ids = list(range(3+g.rig.sl[1], 3+g.rig.sl[2]))
    onset = g.by_id[16].start
    time = onset-.030001
    edge = onset-g.spec.attack_lead
    assert time < edge
    assert not (g.by_id[16].start-g.spec.attack_lead <= time <= g.by_id[16].end+g.spec.release_tail)
    assert g.by_id[15].start-g.spec.attack_lead <= time <= g.by_id[15].end+g.spec.release_tail
    ci = ArrivalIntervals(g.rig, g.rotation, g.keyboard)
    def run(vl, vu, target=q, **kw):
        return ci.terminal_velocity_forbidden(target, time, onset, 1, 71, g.limits,
            vl, vu, piano=piano, environment_tolerance=g.spec.environment_tolerance,
            possible_other_pitches=iter((69,)), **kw)
    # Do not round the almost-active first joint bound to equality: the frozen
    # target is one ULP below it. No terminal zero-velocity inference is made.
    upper_gap = float(g.limits.upper[ids[0]]-q[ids[0]])
    assert upper_gap >= 0
    cases = [('slow2', [-2.]*4, [2.]*4),
             ('slow2p5', [-2.5]*4, [2.5]*4),
             ('nonnegative_flexion', [0.]*4, [0.,12.,12.,12.]),
             ('flexion_lower_m2', [0.,-2.,-2.,-2.], [0.,12.,12.,12.])]
    results = []
    for name, vl, vu in cases:
        r = run(vl, vu, max_cells=4095, max_depth=28)
        put(args.out/(name+'.json'), r)
        results.append(dict(name=name, **{k:r[k] for k in ('status','evaluated_cells','excluded_leaves','unresolved_leaves')}))
        print('ARRIVAL_EXCLUSION', name, r['status'], r['evaluated_cells'], r['excluded_leaves'], r['unresolved_leaves'], flush=True)
    budget = run([-2.]*4, [2.]*4, max_cells=1, max_depth=0)
    broad = run([-12.]*4, [12.]*4, max_cells=1, max_depth=0)
    hover = np.array(json.loads(saved.read_text())['coordinates'][0])
    negative = run([-2.]*4, [2.]*4, target=hover, max_cells=1, max_depth=0)
    assert budget['status'] == broad['status'] == negative['status'] == 'unresolved'
    # Signed exact terminal velocity produces a shifted box, NOT target +/- radius.
    # First joint at its upper bound with terminal v=-12 cannot have an admissible
    # immediately preceding pose under these bounds: an empty rate-position box.
    empty = run([-12.,0.,0.,0.], [-12.,0.,0.,0.], max_cells=1, max_depth=0)
    assert empty['status']=='certified_infeasible' and empty['exclusion_kind']=='rate_position_empty'
    # Zero bounds must reproduce the prior exact terminal-rest envelope/tree.
    rest = run([0.]*4, [0.]*4, max_cells=2047, max_depth=24)
    old = ci.terminal_rest_forbidden(q,time,onset,1,71,g.limits,piano=piano,
        environment_tolerance=g.spec.environment_tolerance,possible_other_pitches=(69,),
        max_cells=2047,max_depth=24)
    for key in ('status','initial_box','evaluated_cells','excluded_leaves','unresolved_leaves','leaves','splits'):
        assert rest[key] == old[key], key
    invalid=[]
    for vl,vu in (([0.]*3,[0.]*4),([3.]*4,[2.]*4),([-13.]*4,[0.]*4),
                  ([0.]*4,[13.]*4),([float('nan')]*4,[0.]*4)):
        try: run(vl,vu,max_cells=1,max_depth=0)
        except ValueError: invalid.append('refused')
        else: raise AssertionError('invalid velocity bounds admitted')
    put(args.out/'CONTROLS.json', dict(budget=budget,broad=broad,hover=negative,
        empty=empty,rest=rest,rest_tree_equal=True,invalid_velocity_boxes_refused=len(invalid)))
    put(args.out/'TARGET.json', dict(q=q.tolist(),ids=ids,onset=onset,time=time,
        permission_edge=edge,upper_bound_coordinate=ids[0],
        upper_bound_exact_equal=upper_gap==0,upper_bound_gap=upper_gap,
        no_continuation_velocity_constraint_assumed=True))
    put(args.out/'SUMMARY.json', dict(status='reported',results=results,
        physical_note_on_certified=False,full_handoff_certified=False,performance_accepted=False))
    archive(args.out,[proto,endpoint,saved,Path(__file__),Path('lab/piano_arrival_replay.py')])
    print('ARRIVAL_EXPERIMENT_COMPLETE',flush=True)


if __name__=='__main__':
    main()

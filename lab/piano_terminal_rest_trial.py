"""Immutable terminal-rest reverse reach experiment. Never admits a performance."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys

import numpy as np

from blockout import piano
from blockout.rig.interval_reach import ReachIntervals
from lab.piano_handoff_trial import put, archive
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    forbidden = [k for k in os.environ if k.startswith('RIG_') or k in ('PIANO_OVR','HAND_MODEL')]
    if forbidden or os.environ.get('HAND_SCALE') != '.7284':
        raise ValueError('use frozen HAND_SCALE=.7284 and no model overrides')
    args.out.mkdir(parents=True, exist_ok=False)
    root = Path('artifacts/realism')
    proto = root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    endpoint = root/'piano_handoff_20261015_iteration26_v3/ENDPOINT_SEARCH.json'
    saved = root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g = graph_from_protocol(json.loads(proto.read_text()))
    q = np.array(json.loads(endpoint.read_text())['survivors'][0]['q'])
    onset = g.by_id[16].start
    edge = onset-g.spec.attack_lead
    ci = ReachIntervals(g.rig,g.rotation,g.keyboard)
    def run(target, t, **kw):
        assert t < edge
        # Establish the permission assumptions from ORIGINAL roles, not target.
        roles = ((15,0),(16,1))
        possible = {g.by_id[s].pitch for s,f in roles if f != 1 and
                    g.by_id[s].start-g.spec.attack_lead <= t <= g.by_id[s].end+g.spec.release_tail}
        assert not any(f == 1 and g.by_id[s].start-g.spec.attack_lead <= t <=
                       g.by_id[s].end+g.spec.release_tail for s,f in roles)
        return ci.terminal_rest_forbidden(target,t,onset,1,71,g.limits,piano=piano,
            environment_tolerance=g.spec.environment_tolerance,possible_other_pitches=iter(possible),**kw)
    results=[]
    for h in (.030001,.035):
        r=run(q,onset-h,max_cells=2047,max_depth=24)
        put(args.out/f'REVERSE_{h:.6f}.json',r)
        print('TERMINAL_REST_EXCLUSION',h,r['status'],r['evaluated_cells'],r['excluded_leaves'],r['unresolved_leaves'],flush=True)
        assert r['status']=='certified_infeasible'
        results.append({k:r[k] for k in ('time','end','status','evaluated_cells','excluded_leaves','unresolved_leaves')})
    low=run(q,onset-.035,max_cells=1,max_depth=0)
    assert low['status']=='unresolved'
    # The original hovering index need not collide at this earlier time. It is
    # a negative target, NOT a playable held endpoint; do not fabricate exclusion.
    hover=np.array(json.loads(saved.read_text())['coordinates'][0])
    other=run(hover,onset-.030001,max_cells=1,max_depth=0)
    assert other['status']=='unresolved'
    put(args.out/'CONTROLS.json',dict(budget=low,hover_target=other))
    # Explicit iterator/tuple equivalence; reviewer caught an iterable-consumption
    # bug in a preliminary implementation, not used for final evidence.
    t=onset-.030001
    tuple_result=ci.terminal_rest_forbidden(q,t,onset,1,71,g.limits,piano=piano,
        environment_tolerance=g.spec.environment_tolerance,possible_other_pitches=(69,),max_cells=2047,max_depth=24)
    assert tuple_result==json.loads((args.out/'REVERSE_0.030001.json').read_text())
    invalid=[]
    for kw in (dict(finger=0),dict(time=onset),dict(environment_tolerance=float('nan')),
               dict(max_cells=0),dict(possible_other_pitches=(71,)),dict(target=q[:-1])):
        params=dict(target=q,time=t,end=onset,finger=1,pitch=71,limits=g.limits,piano=piano,
                    environment_tolerance=g.spec.environment_tolerance,possible_other_pitches=(69,),max_cells=1,max_depth=0)
        params.update(kw)
        try: ci.terminal_rest_forbidden(**params)
        except ValueError: invalid.append(sorted(kw))
        else: raise AssertionError('invalid input admitted: '+str(kw))
    put(args.out/'TARGET.json',dict(q=q.tolist(),terminal_digit_velocity=[0.]*4,
        onset=onset,permission_edge=edge,source=str(endpoint)))
    put(args.out/'SUMMARY.json',dict(status='reported',exclusions=results,
        budget_status=low['status'],hover_target_status=other['status'],iterator_tuple_equal=True,
        invalid_inputs_rejected=invalid,physical_note_on_certified=False,
        full_handoff_certified=False,performance_accepted=False))
    put(args.out/'ENVIRONMENT.json',dict(hand_scale=os.environ['HAND_SCALE'],python=sys.version,
        packages={k:importlib.metadata.version(k) for k in ('numpy','scipy','mpmath')}))
    archive(args.out,[proto,endpoint,saved,Path(__file__),Path('lab/piano_anticipatory_trial.py'),
                     Path('lab/piano_terminal_rest_replay.py')])
    print('TERMINAL_REST_EXPERIMENT_COMPLETE',flush=True)


if __name__=='__main__':
    main()

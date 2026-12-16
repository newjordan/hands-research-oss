"""Endpoint-conditional rejection of an early half-depth guard, using existing math.

All allowed terminal digit velocities [-V,V] remain in this necessary envelope.
No upper-key safety contract is changed; pad-only query asks half-depth only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_arrival import ArrivalIntervals
from lab.piano_handoff_trial import archive, put
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in('HAND_MODEL','PIANO_OVR')for k in os.environ):
        raise ValueError('frozen scale and no overrides required')
    c=json.loads(a.candidate.read_text())
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(proto.read_text()));d=g.by_id[16]
    assert tuple(map(tuple,c['roles']))==((15,0),(16,1))
    i=c['times'].index(d.start);q=np.array(c['coordinates'][i])
    ids=np.arange(3+g.rig.sl[1],3+g.rig.sl[2]);V=np.array(g.limits.speed)[ids]
    ci=ArrivalIntervals(g.rig,g.rotation,g.keyboard)
    a.out.mkdir(parents=True,exist_ok=False)
    results=[]
    for h in(.001,.002,.003,.005):
        r=ci.terminal_velocity_forbidden(q,d.start-h,d.start,1,71,g.limits,-V,V,
            max_cells=8191,max_depth=28)
        put(a.out/('LEAD_'+format(h,'.3f')+'.json'),r)
        results.append(dict(horizon=h,**{k:r[k]for k in('status','evaluated_cells','excluded_leaves','unresolved_leaves')}))
        print('ENDPOINT_EARLY_GUARD',h,r['status'],r['evaluated_cells'],r['excluded_leaves'],r['unresolved_leaves'],flush=True)
    put(a.out/'TARGET.json',dict(q=q.tolist(),time=d.start,source=16,finger=1,pitch=71,
        candidate_sha256=hashlib.sha256(a.candidate.read_bytes()).hexdigest()))
    put(a.out/'SUMMARY.json',dict(status='reported',results=results,
        endpoint_conditional=True,velocity_restricted_beyond_original_limits=False,
        threshold_acoustically_calibrated=False,physical_note_on_certified=False,
        performance_accepted=False))
    archive(a.out,[proto,a.candidate,Path(__file__)])


if __name__=='__main__':main()

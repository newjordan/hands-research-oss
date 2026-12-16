"""Pair natural/centered endpoint queries at identical budgets and explicit controls."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_arrival import ArrivalIntervals
from blockout.rig.interval_pad_mean import CenteredPadArrivalIntervals
from lab.piano_handoff_trial import archive,put
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284':raise ValueError('frozen scale required')
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    candidate=Path('artifacts/realism/piano_moving_arrival_20261015_iteration28_smoothed_v1/CANDIDATE.json')
    old=Path('artifacts/realism/piano_moving_arrival_20261015_iteration28_onset_reach_centered_v1/LEAD_0.001.json')
    hover=Path('artifacts/realism/piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json')
    g=graph_from_protocol(json.loads(proto.read_text()));c=json.loads(candidate.read_text())
    end=g.by_id[16].start;target=np.array(c['coordinates'][c['times'].index(end)])
    ids=np.arange(7,11);V=np.array(g.limits.speed)[ids]
    ci=CenteredPadArrivalIntervals(g.rig,g.rotation,g.keyboard)
    def query(inst,target=target,**kw):
        return inst.terminal_velocity_forbidden(target,end-.001,end,1,71,g.limits,-V,V,**kw)
    controls=dict(budget=query(ci,max_cells=1,max_depth=0),
        hover=query(ci,np.array(json.loads(hover.read_text())['coordinates'][0]),max_cells=1,max_depth=0))
    assert all(z['status']=='unresolved'for z in controls.values())
    natural=query(ArrivalIntervals(g.rig,g.rotation,g.keyboard),max_cells=32767,max_depth=28)
    centered=json.loads(old.read_text())
    for k in('initial_box','time','end','velocity_lower','velocity_upper'):
        assert natural[k]==centered[k],k
    a.out.mkdir(parents=True,exist_ok=False)
    put(a.out/'NATURAL.json',natural);put(a.out/'CONTROLS.json',controls)
    results={name:{k:z[k]for k in('status','evaluated_cells','excluded_leaves','unresolved_leaves')}
        for name,z in(('natural',natural),('centered',centered))}
    put(a.out/'SUMMARY.json',dict(status='reported',same_budget=32767,same_depth=28,results=results,
        full_handoff_certified=False,performance_accepted=False))
    archive(a.out,[proto,candidate,old,hover,Path(__file__)])
    print('PAD_ENCLOSURE_PAIRED_QUERY',json.dumps(results),flush=True)


if __name__=='__main__':main()

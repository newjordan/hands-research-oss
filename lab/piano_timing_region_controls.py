"""Adversarial diagnostic controls for the endpoint-region classifier.

These are controls, not substitutes for interval certificates or native audits.
"""
import argparse
import copy
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_timing_compatibility import TimingCompatibilityIntervals
from blockout.rig_qa import pad_on_key, key_surface
from lab.piano_handoff_trial import archive, put
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if (os.environ.get('HAND_SCALE')!='.7284' or
            any(k.startswith('RIG_')or k in('HAND_MODEL','PIANO_OVR')for k in os.environ)):
        raise ValueError('frozen scale/no overrides required')
    r=Path('artifacts/realism')
    proto=r/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    qfile=r/'piano_timing_region_20261015_iteration29_local_nested_v1/QUERY.json'
    query=json.loads(qfile.read_text());g=graph_from_protocol(json.loads(proto.read_text()))
    ci=TimingCompatibilityIntervals(g.rig,g.rotation,g.keyboard)
    q,lo,hi=[np.array(query[k])for k in ('reference','lower','upper')]
    ids=np.arange(7,11)
    def classify(x,l,u,time,onset,**kw):
        return ci.classify(x,l,u,time,onset,1,71,query['hitpad'],g.spec.minimum_hold_depth,
            g.spec.contact_tolerance,g.limits,max_cells=1,**kw)
    budget=classify(q,lo,hi,query['time'],query['onset'],tube_max_cells=1)
    assert budget['status']=='unresolved' and budget['unresolved_leaves']>0
    # Freeze a long-duration necessary tube that definitely includes a native
    # ownership escape. Presence of escape does not construct a feasible path.
    long=classify(q,lo,hi,query['onset']-.050,query['onset'],tube_max_cells=1)
    assert long['status']=='unresolved'
    low_lim,high_lim=np.array(g.limits.lower),np.array(g.limits.upper)
    escape=None
    for site in np.random.default_rng(29).uniform(0.,1.,(512,4)):
        z=q.copy();lower=np.maximum(low_lim[ids],lo[ids]-.6);upper=np.minimum(high_lim[ids],hi[ids]+.6)
        z[ids]=lower+(upper-lower)*site
        pad=g._geometry(z)[2][1]
        if not pad_on_key(pad,g.keyboard[71],g.keyboard):
            escape=dict(q=z.tolist(),pad=pad.tolist(),owns=False);break
    assert escape is not None
    # A definitely wrong onset endpoint must be rejected by contact, not counted
    # as a successful timing trajectory.
    far=q.copy();far[ids]=low_lim[ids]
    bad=classify(far,far,far,query['time'],query['onset'])
    assert bad['status']=='certified_infeasible'
    assert all(x['reason'].startswith('no_onset_contact:')for x in bad['leaves'])
    invalid=[]
    cases=[]
    cases.append(('reversed_time',q,lo,hi,query['onset'],query['time'],{}))
    unlocklo,unlockhi=lo.copy(),hi.copy();unlocklo[0]-=.0001
    cases.append(('unlocked_wrist',q,unlocklo,unlockhi,query['time'],query['onset'],{}))
    nonfinite=lo.copy();nonfinite[7]=np.nan
    cases.append(('nonfinite',q,nonfinite,hi,query['time'],query['onset'],{}))
    cases.append(('zero_tube_budget',q,lo,hi,query['time'],query['onset'],dict(tube_max_cells=0)))
    reversedlo,reversedhi=lo.copy(),hi.copy();reversedlo[7]=hi[7]+.1
    cases.append(('reversed_domain',q,reversedlo,reversedhi,query['time'],query['onset'],{}))
    for name,x,l,u,t,onset,kw in cases:
        try:classify(x,l,u,t,onset,**kw)
        except ValueError:invalid.append(name)
        else:raise AssertionError(name+' was not rejected')
    # The review's sub-binary64-width trap: a nonzero interval must not select
    # an earlier singleton or duplicate its parent; exact cuts remain interior.
    cell=[ci.s(v)for v in q]
    tiny=ci.iv.mpf([0.,np.nextafter(0.,1.)]);cell[8]=tiny
    split=ci._split_coordinate(cell,list(ids));assert split is not None
    j,cut,left,right=split
    assert j==8 and tiny.a<cut<tiny.b and left[j].b==right[j].a
    a.out.mkdir(parents=True,exist_ok=False)
    put(a.out/'BUDGET.json',budget);put(a.out/'LONG_LEAD.json',long)
    put(a.out/'WRONG_ONSET.json',bad);put(a.out/'ESCAPE.json',escape)
    result=dict(status='reported',one_cell_budget_grade=budget['status'],long_lead_grade=long['status'],
        earlier_ownership_escape_sample_found=True,escape_is_feasible_trajectory=False,
        wrong_onset_grade=bad['status'],invalid_inputs_rejected=invalid,
        strict_split_of_sub_binary64_width_checked=True,performance_accepted=False)
    put(a.out/'SUMMARY.json',result);archive(a.out,[proto,qfile,Path(__file__)])
    print('TIMING_REGION_CONTROLS',json.dumps(result),flush=True)


if __name__=='__main__':main()

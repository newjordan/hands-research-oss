"""Opt-in no-early-half-depth proxy guard, distinct from permission/safety grades.

A user-specified guard cutoff before score onset is a diagnostic alternative
contract, NOT the instrument's physical note-on model. Calls the existing exact-
real QA pad half-depth predicate; never changes the saved safety result or timing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout.rig.interval_depression import DepressionIntervals
from lab.piano_handoff_trial import put,archive
from lab.piano_pose_slack_trial import graph_from_protocol


def classify(g,c,lead_guard,max_cells=255):
    if not np.isfinite(lead_guard) or lead_guard<=0:
        raise ValueError('positive finite explicitly chosen guard before onset required')
    ci=DepressionIntervals(g.rig,g.rotation,g.keyboard)
    ts=np.asarray(c['times']);q,v,a=(np.asarray(c[k])for k in('coordinates','velocities','accelerations'))
    results=[]
    for source,finger in c['roles']:
        duty=g.by_id[source];end=duty.start-lead_guard
        start=max(float(ts[0]),duty.start-g.spec.attack_lead)
        pieces=[]
        if start<end:
            for i,h in enumerate(np.diff(ts)):
                lo,hi=max(float(ts[i]),start),min(float(ts[i+1]),end)
                if lo>=hi:continue
                original=ci.bernstein(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],float(h))
                sub=ci.restrict_time(original,float(ts[i]),float(ts[i+1]),lo,hi)
                r=ci.classify(sub,finger,set(g.keyboard)-{duty.pitch},max_cells=max_cells,max_depth=18)
                pieces.append(dict(segment=i,start=lo,end=hi,result=r))
        statuses=[p['result']['status']for p in pieces]
        state=('witnessed_violation'if'witnessed_violation'in statuses else
            'unresolved'if not statuses or'unresolved'in statuses else'certified')
        results.append(dict(source=source,finger=finger,pitch=duty.pitch,score_onset=duty.start,
            guard_end=end,status=state,pieces=pieces))
    statuses=[r['status']for r in results]
    return dict(schema='optional-early-qa-half-depth-guard/v1',status='reported',
        proxy_grade='witnessed_violation'if'witnessed_violation'in statuses else'unresolved'if not statuses or'unresolved'in statuses else'certified',
        lead_guard_seconds=lead_guard,checks=results,threshold_acoustically_calibrated=False,
        modifies_native_permission_contract=False,physical_note_on_certified=False,performance_accepted=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--lead-guard',type=float,default=.001)
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_')or k in('HAND_MODEL','PIANO_OVR')for k in os.environ):raise ValueError('frozen scale/no overrides')
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(proto.read_text()));c=json.loads(a.candidate.read_text())
    r=classify(g,c,a.lead_guard);r['candidate_sha256']=hashlib.sha256(a.candidate.read_bytes()).hexdigest()
    a.out.mkdir(parents=True,exist_ok=False);put(a.out/'RESULT.json',r)
    archive(a.out,[proto,a.candidate,Path(__file__)])
    print('OPTIONAL_ONSET_PROXY_GUARD',r['proxy_grade'],[(q['source'],q['status'])for q in r['checks']],flush=True)


if __name__=='__main__':main()

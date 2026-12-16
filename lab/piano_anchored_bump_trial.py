"""Endpoint-anchored C2 pose bumps; separate diagnostic copies only."""
import argparse
import json
from pathlib import Path
import time

import numpy as np

from lab.piano_pose_slack_trial import graph_from_protocol, grade
from lab.piano_interval_contact_trial import digest


def run(seed, donor, offset_root, out):
    out.mkdir(parents=True, exist_ok=False)
    paths=[seed/'PATCH.json',seed/'PROTOCOL.json',donor/'PATCH.json',
           offset_root/'RESULT.json',Path(__file__),Path('lab/piano_pose_slack_trial.py')]
    hashes={str(p):digest(p) for p in paths};(out/'source_snapshot').mkdir()
    for p,h in hashes.items():(out/'source_snapshot'/h).write_bytes(Path(p).read_bytes())
    patch=json.loads((seed/'PATCH.json').read_text());proto=json.loads((seed/'PROTOCOL.json').read_text())
    jerk=json.loads((donor/'PATCH.json').read_text());prior=json.loads((offset_root/'RESULT.json').read_text())
    offset=np.array(prior['trials'][prior['selected_trial']]['offset'])
    graph=graph_from_protocol(proto)
    q,v,a,ts=[np.asarray(patch[k],float) for k in ('coordinates','velocities','accelerations','times')]
    jv,ja=[np.asarray(jerk[k],float) for k in ('velocities','accelerations')]
    T=ts[-1]-ts[0];x=(ts-ts[0])/T
    # Global degree-six bump has zero value, first and second derivatives at
    # each external endpoint. Save its jets at the original knots; actual
    # trajectory remains the native piecewise quintic Hermite interpolant.
    c=np.array([0.,0.,0.,64.,-192.,192.,-64.])
    w=np.polynomial.polynomial.polyval(x,c)
    dw=np.polynomial.polynomial.polyval(x,np.polynomial.polynomial.polyder(c))/T
    ddw=np.polynomial.polynomial.polyval(x,np.polynomial.polynomial.polyder(c,2))/T**2
    w[[0,-1]]=0.;dw[[0,-1]]=0.;ddw[[0,-1]]=0.
    roles=tuple(map(tuple,patch['roles']));baseline=grade(graph,q,v,a,ts,roles,samples=129)
    trials=[];candidates=[];start=time.perf_counter()
    for scale in (.25,.5,1.,2.):
        for alpha in (0.,.01,.02,.05):
            dq=scale*offset[None,:]
            cq=q+w[:,None]*dq;cv=v+dw[:,None]*dq+alpha*(jv-v);ca=a+ddw[:,None]*dq+alpha*(ja-a)
            # Enforce bit-identical external jets, not merely near-zero residuals.
            for candidate,original in ((cq,q),(cv,v),(ca,a)):
                candidate[[0,-1]]=original[[0,-1]]
                np.testing.assert_array_equal(candidate[[0,-1]],original[[0,-1]])
            result=grade(graph,cq,cv,ca,ts,roles,samples=129)
            result.update(scale=scale,alpha=alpha)
            trials.append(result);candidates.append((cq,cv,ca))
            print(scale,alpha,result['sampled_hard_gates_clear'],result['minimum_held_margin'],result['position_margin'],result['dimensionless_jerk'],result['failures'],flush=True)
    passing=[i for i,t in enumerate(trials) if t['sampled_hard_gates_clear'] and t['dimensionless_jerk']<baseline['dimensionless_jerk']]
    result=dict(schema='piano-anchored-bump-trial/v1',status='reported',baseline=baseline,trials=trials,input_hashes=hashes,offset=offset.tolist(),elapsed=time.perf_counter()-start,external_jets_unchanged=True,production_admitted=False,performance_accepted=False)
    if passing:
        index=min(passing,key=lambda i:trials[i]['dimensionless_jerk']);cq,cv,ca=candidates[index]
        selected=dict(patch);selected.update(coordinates=cq.tolist(),velocities=cv.tolist(),accelerations=ca.tolist())
        (out/'PATCH.json').write_text(json.dumps(selected,indent=2)+'\n');(out/'PROTOCOL.json').write_text(json.dumps(proto,indent=2)+'\n');result['selected_trial']=index
    assert all(digest(p)==h for p,h in hashes.items())
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print('selected',result.get('selected_trial'),'of',len(passing),'improving sampled-clear candidates',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=Path,default=Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits'))
    p.add_argument('--donor',type=Path,default=Path('artifacts/realism/piano_jerk_ablation_20261015_fixed_poses'))
    p.add_argument('--offset-root',type=Path,default=Path('artifacts/realism/piano_pose_slack_20261015_iteration18_refine'))
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.seed,a.donor,a.offset_root,a.out)

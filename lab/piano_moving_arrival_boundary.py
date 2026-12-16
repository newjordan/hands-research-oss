"""Moving jet synthesis with one-sided permission-boundary coverage.

A phase boundary changes discrete give/depth permission. Sampling the granted
boundary does NOT check its forbidden left limit. Include both one-sided pose
objectives; final classification is still the unchanged continuous verifier.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout.rig.interval_entry import certify_entry_path
from lab.piano_moving_arrival_smooth_give import SmoothIndex
from lab.piano_moving_arrival_refine import replay
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff,derivative,value
from lab.piano_handoff_trial import put,archive
from lab.piano_motion_grades import metrics


class BoundaryIndex(SmoothIndex):
    def residual(self,z,sites=21):
        q,v,a=self.unpack(z);res=[]
        for i,h in enumerate(np.diff(self.ts)):
            c=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            dc,ddc=derivative(c)/h,derivative(derivative(c))/h**2
            for u in np.linspace(0.,1.,sites):
                t=self.ts[i] if u==0 else self.ts[i+1] if u==1 else self.ts[i]+h*u
                x,vv,aa=(value(p,u) for p in (c,dc,ddc))
                # Continuous q at opening, but forbidden pre-opening left limit.
                if u==1. and self.ts[i+1]==self.edge:
                    t=float(np.nextafter(self.edge,-np.inf))
                res.extend(self.residual_pose(t,x)*5.)
                res.extend(np.maximum(abs(vv)-11.8,0.)*2.)
                res.extend(np.maximum(abs(aa)-193.,0.)/3.)
                res.extend(aa*.00001)
        return np.asarray(res)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resume',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--max-nfev',type=int,default=350)
    p.add_argument('--certify',action='store_true')
    a=p.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in ('HAND_MODEL','PIANO_OVR') for k in os.environ):raise ValueError('frozen scale/no overrides')
    if not 1<=a.max_nfev<=2000:raise ValueError('bounded optimization')
    a.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism');proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json';saved=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g=graph_from_protocol(json.loads(proto.read_text()));p=BoundaryIndex(g,json.loads(saved.read_text()))
    z=np.array(json.loads(a.resume.read_text())['proposal_vector'])
    bounds=(np.r_[np.tile(p.lo,4),np.full(32,-1.)],np.r_[np.tile(p.hi,4),np.full(32,1.)])
    opt=least_squares(p.residual,np.clip(z,bounds[0]+1e-9,bounds[1]-1e-9),bounds=bounds,
        max_nfev=a.max_nfev,ftol=1e-10,xtol=1e-10,gtol=1e-10,x_scale='jac',diff_step=1e-6)
    c=p.candidate(opt.x);put(a.out/'CANDIDATE.json',c);diag=replay(g,c)
    put(a.out/'OPTIMIZATION.json',dict(cost=float(opt.cost),nfev=int(opt.nfev),optimality=float(opt.optimality),
        scipy_status=int(opt.status),proposal_vector=opt.x.tolist(),native_replay=diag,
        performance_accepted=False,dense_replay_is_certificate=False))
    put(a.out/'MOTION_METRICS.json',metrics(c,np.array(g.limits.speed),np.array(g.limits.acceleration)))
    print('BOUNDARY_MOVING_NATIVE',opt.cost,opt.nfev,json.dumps(diag),flush=True)
    grade=None
    if a.certify:
        grade=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'])
        put(a.out/'RESULT.json',grade)
        print('BOUNDARY_MOVING_CONTINUOUS',grade['status'],grade['evaluated_cells'],flush=True)
    put(a.out/'SUMMARY.json',dict(status='reported',continuous_status=grade['status'] if grade else 'not_run',
        native_failure_count=sum(diag['failures'].values()),performance_accepted=False,
        physical_note_on_certified=False,full_handoff_certified=False))
    archive(a.out,[proto,saved,a.resume,Path(__file__),Path('lab/piano_moving_arrival_trial.py'),
        Path('lab/piano_moving_arrival_refine.py'),Path('lab/piano_moving_arrival_robust.py'),
        Path('lab/piano_moving_arrival_smooth_give.py'),Path('lab/piano_motion_grades.py')])


if __name__=='__main__':main()

"""Jerk-penalized proposal; safety admission remains the unchanged entry verifier.

Pairwise metrics are joint-specific SI diagnostics, not perceptual grace grades.
This experiment uses the original musical clocks, finger roles and physical limits.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout.rig.interval_entry import certify_entry_path
from lab.piano_moving_arrival_boundary import BoundaryIndex
from lab.piano_moving_arrival_refine import replay
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff,derivative,value
from lab.piano_motion_grades import metrics
from lab.piano_handoff_trial import put,archive


class JerkIndex(BoundaryIndex):
    def residual(self,z,sites=21):
        # Stronger PROPOSAL gate weights; final physical thresholds are unchanged.
        base=super().residual(z,sites)*2.
        q,v,a=self.unpack(z);jerks=[];ends=[]
        for i,h in enumerate(np.diff(self.ts)):
            p=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            d=derivative(derivative(derivative(p)))/h**3
            for u in np.linspace(0,1,sites):
                weight=.5 if u in(0.,1.)else 1.
                jerks.extend(value(d,u)*1e-5*np.sqrt(h*weight/(sites-1)))
            ends.append((value(d,0),value(d,1)))
        jumps=[(right[0]-left[1])*1e-6 for left,right in zip(ends,ends[1:])]
        return np.r_[base,np.asarray(jerks),np.asarray(jumps).ravel()]


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--max-nfev',type=int,default=300)
    a=ap.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_')or k in('HAND_MODEL','PIANO_OVR')for k in os.environ):raise ValueError('frozen scale/no overrides')
    if not 1<=a.max_nfev<=2000:raise ValueError('bounded optimization')
    a.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism');proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json';saved=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g=graph_from_protocol(json.loads(proto.read_text()));p=JerkIndex(g,json.loads(saved.read_text()))
    z=np.array(json.loads(a.resume.read_text())['proposal_vector'])
    bounds=(np.r_[np.tile(p.lo,4),np.full(32,-1.)],np.r_[np.tile(p.hi,4),np.full(32,1.)])
    opt=least_squares(p.residual,np.clip(z,bounds[0]+1e-9,bounds[1]-1e-9),bounds=bounds,max_nfev=a.max_nfev,
        ftol=1e-10,xtol=1e-10,gtol=1e-10,x_scale='jac',diff_step=1e-6)
    c=p.candidate(opt.x);put(a.out/'CANDIDATE.json',c);diag=replay(g,c)
    put(a.out/'OPTIMIZATION.json',dict(cost=float(opt.cost),nfev=int(opt.nfev),proposal_vector=opt.x.tolist(),
        native_replay=diag,scipy_status=int(opt.status),performance_accepted=False))
    m=metrics(c,np.array(g.limits.speed),np.array(g.limits.acceleration));put(a.out/'MOTION_METRICS.json',m)
    print('JERK_MOVING_NATIVE',opt.cost,opt.nfev,json.dumps(diag),flush=True)
    grade=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'])
    put(a.out/'RESULT.json',grade)
    print('JERK_MOVING_CONTINUOUS',grade['status'],grade['evaluated_cells'],flush=True)
    put(a.out/'SUMMARY.json',dict(status='reported',continuous_status=grade['status'],native_failure_count=sum(diag['failures'].values()),
        full_handoff_certified=False,physical_note_on_certified=False,grace_calibrated=False,performance_accepted=False))
    archive(a.out,[proto,saved,a.resume,Path(__file__),Path('lab/piano_moving_arrival_trial.py'),
        Path('lab/piano_moving_arrival_boundary.py'),Path('lab/piano_moving_arrival_smooth_give.py'),
        Path('lab/piano_moving_arrival_refine.py'),Path('lab/piano_motion_grades.py')])


if __name__=='__main__':main()

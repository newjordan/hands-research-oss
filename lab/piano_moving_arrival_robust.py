"""Continuous synthesis surrogate with exact gates reserved for real classification.

The optimizer's hypothetical key depth does NOT disappear on a discrete ownership
flip. This makes a proposal objective only; native ownership/emitter are unchanged.
All earlier experiment sources and outputs remain immutable.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig.interval_entry import certify_entry_path
from blockout.rig_qa import key_surface
from lab.piano_moving_arrival_refine import RefinedIndex, replay
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_handoff_trial import put, archive


class RobustIndex(RefinedIndex):
    def residual_pose(self,t,x):
        pad,ss=self.digit(x);key=self.key;allowed=t>=self.edge;active=t>=self.onset
        # Hypothetical permitted depression independent of ownership discontinuity.
        # Full native geometry and actual emitter may still reject any proposal.
        depth=float(np.clip((key['top']-pad[2])/(key['top']-key_surface(key,pad[1],1.)),0.,1.)) if allowed else 0.
        depths=dict(self.other_env)
        if depth:depths[71]=depth
        keys=[69,71 if allowed else None,None,None,None]
        env=piano._key_env(depths,[k is not None for k in keys],rig=self.g.rig,pressing_keys=keys)
        upper=np.array(env([[],ss,[],[],[]],self.g.rotation,self.base[:3]))
        res=list(np.maximum(upper-.00020,0.)/.00025)
        res.extend(np.maximum(self.lo+1e-7-x,0.)/.004)
        res.extend(np.maximum(x-self.hi+1e-7,0.)/.004)
        res.append(max(.00015-pad[2],0.)/.0003 if not allowed else 0.)
        if active:
            yl,yh=piano.hitpad(71,1,False)
            res.extend([max(abs(pad[0]-key['x'])-(key['w']/2-key['gap']-.0005),0.)/.0003,
                        max(yl+.0005-pad[1],0.)/.0003,max(pad[1]-(yh-.0005),0.)/.0003,
                        max(pad[2]-key_surface(key,pad[1],.82),0.)/.0003,
                        max(key_surface(key,pad[1],1.)-.0015-pad[2],0.)/.0003])
        else:res.extend([0.]*5)
        return np.array(res)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--resume',type=Path,required=True)
    ap.add_argument('--max-nfev',type=int,default=300)
    args=ap.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in ('HAND_MODEL','PIANO_OVR') for k in os.environ):raise ValueError('frozen scale/no overrides required')
    if not 1<=args.max_nfev<=2000:raise ValueError('bounded synthesis budget')
    args.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism');proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json';saved=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g=graph_from_protocol(json.loads(proto.read_text()));p=RobustIndex(g,json.loads(saved.read_text()))
    z=np.array(json.loads(args.resume.read_text())['proposal_vector'])
    bounds=(np.r_[np.tile(p.lo,4),np.full(32,-1.)],np.r_[np.tile(p.hi,4),np.full(32,1.)])
    opt=least_squares(p.residual,np.clip(z,bounds[0]+1e-9,bounds[1]-1e-9),bounds=bounds,
        max_nfev=args.max_nfev,ftol=1e-11,xtol=1e-11,gtol=1e-11,diff_step=1e-5,x_scale='jac')
    c=p.candidate(opt.x);put(args.out/'CANDIDATE.json',c)
    diag=replay(g,c)
    put(args.out/'OPTIMIZATION.json',dict(cost=float(opt.cost),nfev=int(opt.nfev),optimality=float(opt.optimality),
        scipy_status=int(opt.status),proposal_vector=opt.x.tolist(),native_replay=diag))
    print('ROBUST_MOVING_NATIVE',opt.cost,opt.nfev,json.dumps(diag),flush=True)
    # Budget is a classification bound, never an allowance. Small failed-proposal
    # diagnostic; a sampled survivor receives the original full budget.
    budget=8191 if not diag['failures'] else 63
    grade=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'],max_cells=budget)
    put(args.out/'RESULT.json',grade)
    put(args.out/'SUMMARY.json',dict(status='reported',continuous_status=grade['status'],
        continuous_max_cells_per_grade=budget,continuous_evaluated_cells=grade['evaluated_cells'],
        native_failure_count=sum(diag['failures'].values()),full_handoff_certified=False,
        performance_accepted=False,physical_note_on_certified=False))
    archive(args.out,[proto,saved,args.resume,Path(__file__),Path('lab/piano_moving_arrival_trial.py'),Path('lab/piano_moving_arrival_refine.py')])
    print('ROBUST_MOVING_CONTINUOUS',grade['status'],grade['evaluated_cells'],flush=True)


if __name__=='__main__':main()

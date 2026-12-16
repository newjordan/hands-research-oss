"""Continuous OWN_KEY_GIVE proposal fade; native contracts are not changed.

The native give is discontinuous at a section/key boundary. Replace it ONLY in
synthesis by a continuous fade bounded above by native give where permission is
present; final verification always uses actual original classifiers/emitter.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig_qa import key_surface
from lab.piano_moving_arrival_robust import RobustIndex
from lab.piano_moving_arrival_refine import replay
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_handoff_trial import put, archive


class SmoothIndex(RobustIndex):
    def residual_pose(self,t,x):
        pad,ss=self.digit(x);key=self.key;allowed=t>=self.edge;active=t>=self.onset
        depth=float(np.clip((key['top']-pad[2])/(key['top']-key_surface(key,pad[1],1.)),0.,1.)) if allowed else 0.
        depths=dict(self.other_env)
        if depth:depths[71]=depth
        DW,DB=piano._depth_arrays(depths)
        C=np.array([s[2] for s in ss]);low=np.array([s[3] for s in ss]);W=np.array([s[4] for s in ss])
        upper=piano.surface_under_soft_v(C[:,0],C[:,1],.8*W,DW,DB)-low
        # A positive ramp requires actual own-key section containment. It NEVER
        # adds give where native give is absent. Deliberately more conservative.
        margins=np.minimum(key['w']/2-key['gap']-abs(C[:,0]-key['x'])-.8*W,
                           np.minimum(C[:,1]-key['y0'],key['y0']+key['l']-C[:,1]))
        for pitch in (70,72):
            k=self.g.keyboard.get(pitch)
            if k and k['black']:
                lateral=abs(C[:,0]-k['x'])-k['w']/2-.8*W
                before=k['y0']-C[:,1]
                margins=np.minimum(margins,np.maximum(lateral,before))
        eligible=np.array([i==2 and u>=.5 for i,u,*_ in ss])
        give=piano.OWN_KEY_GIVE*np.clip(margins/.001,0.,1.)*eligible if allowed else np.zeros(len(ss))
        upper=np.where(low>.02,0.,np.maximum(upper-give,0.))
        floor=piano.surface_under_soft_v(C[:,0],C[:,1],.8*W,np.ones_like(DW),np.ones_like(DB))
        bed=np.sqrt(piano.KEYBED_STOP_W)*np.maximum(floor-low-piano.KEYBED_COMPLIANCE,0.)
        res=list(np.maximum(np.r_[upper,bed]-.00020,0.)/.00025)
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
    ap.add_argument('--resume',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--max-nfev',type=int,default=400)
    a=ap.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in ('HAND_MODEL','PIANO_OVR') for k in os.environ):raise ValueError('frozen scale/no overrides')
    if not 1<=a.max_nfev<=2000:raise ValueError('bounded optimization')
    a.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism');proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json';saved=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g=graph_from_protocol(json.loads(proto.read_text()));p=SmoothIndex(g,json.loads(saved.read_text()))
    z=np.array(json.loads(a.resume.read_text())['proposal_vector'])
    bounds=(np.r_[np.tile(p.lo,4),np.full(32,-1.)],np.r_[np.tile(p.hi,4),np.full(32,1.)])
    opt=least_squares(p.residual,np.clip(z,bounds[0]+1e-9,bounds[1]-1e-9),bounds=bounds,
        max_nfev=a.max_nfev,ftol=1e-10,xtol=1e-10,gtol=1e-10,x_scale='jac',diff_step=1e-6)
    c=p.candidate(opt.x);put(a.out/'CANDIDATE.json',c);diag=replay(g,c)
    put(a.out/'OPTIMIZATION.json',dict(cost=float(opt.cost),nfev=int(opt.nfev),optimality=float(opt.optimality),
        scipy_status=int(opt.status),proposal_vector=opt.x.tolist(),native_replay=diag,
        performance_accepted=False,dense_replay_is_certificate=False))
    archive(a.out,[proto,saved,a.resume,Path(__file__),Path('lab/piano_moving_arrival_trial.py'),
        Path('lab/piano_moving_arrival_refine.py'),Path('lab/piano_moving_arrival_robust.py')])
    print('SMOOTH_GIVE_NATIVE',opt.cost,opt.nfev,json.dumps(diag),flush=True)


if __name__=='__main__':main()

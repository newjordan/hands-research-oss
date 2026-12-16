"""Refine coupled onset/continuation jets; preserves the first experiment sources.

Explicit native geometry + actual gated emitter replay for all roles; candidate
admission ONLY by the existing complete continuous entry-path verifier.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig.interval_entry import certify_entry_path
from lab.piano_moving_arrival_trial import MovingIndex
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value, derivative
from lab.piano_thumb_feasibility_trial import native_margin
from lab.piano_handoff_trial import put, archive


class RefinedIndex(MovingIndex):
    def residual(self, z, sites=17):
        q,v,a=self.unpack(z)
        result=[]
        for i,h in enumerate(np.diff(self.ts)):
            c=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            dc,ddc=derivative(c)/h,derivative(derivative(c))/h**2
            for u in np.linspace(0.,1.,sites):
                t=self.ts[i] if u==0 else self.ts[i+1] if u==1 else self.ts[i]+h*u
                x,vv,aa=(value(p,u) for p in (c,dc,ddc))
                result.extend(self.residual_pose(t,x)*5.)
                result.extend(np.maximum(abs(vv)-11.8,0.)*2.)
                result.extend(np.maximum(abs(aa)-193.,0.)/3.)
                result.extend(aa*.00001)
        return np.asarray(result)


def replay(g,c,samples=257):
    """Independent full-hand native and actual emitter for BOTH original roles."""
    ts=np.array(c['times']);q,v,a=(np.array(c[k]) for k in ('coordinates','velocities','accelerations'))
    roles=tuple(map(tuple,c['roles']));failures=Counter();poses=0;peakv=peaka=0.
    minimum={str(s):1. for s,_ in roles};maxpre={str(s):0. for s,_ in roles}
    joins=[];jet=[]
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for i,h in enumerate(np.diff(ts)):
            p=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            dp,ddp=derivative(p)/h,derivative(derivative(p))/h**2
            jet.append(([value(net,0.) for net in (p,dp,ddp)],[value(net,1.) for net in (p,dp,ddp)]))
            events=[t for s,_ in roles for t in (g.by_id[s].start-g.spec.attack_lead,g.by_id[s].start,g.by_id[s].end,g.by_id[s].end+g.spec.release_tail)]
            sites=set(np.linspace(ts[i],ts[i+1],samples))
            sites|={float(x) for t in events for x in (np.nextafter(t,-np.inf),t,np.nextafter(t,np.inf)) if ts[i]<=x<=ts[i+1]}
            for t in sorted(sites):
                u=(t-ts[i])/h;pose=value(p,u);poses+=1
                active=tuple((s,f) for s,f in roles if g.by_id[s].start<=t<=g.by_id[s].end)
                failures.update(g.geometry_reasons(t,pose,active,roles))
                if native_margin(g,pose)<-1e-9:failures['thumb facing']+=1
                if np.any(pose<g.limits.lower) or np.any(pose>g.limits.upper):failures['position']+=1
                vv,aa=value(dp,u),value(ddp,u)
                peakv=max(peakv,float(max(abs(vv))));peaka=max(peaka,float(max(abs(aa))))
                if np.any(abs(vv)>g.limits.speed) or np.any(abs(aa)>g.limits.acceleration):failures['kinematics']+=1
                x=np.r_[pose[:3],np.zeros(3),pose[3:]]
                rr,rp,points=g.rig.points(x,g.rotation);pads=g.rig.effectors(points,g.rig._rots)
                act=[None]*5;permitted=[False]*5
                for s,f in roles:
                    d=g.by_id[s]
                    if d.start-g.spec.attack_lead<=t<=d.end+g.spec.release_tail:
                        act[f]=(d.pitch,g.keyboard[d.pitch]['x'],g.keyboard[d.pitch]['top']);permitted[f]=True
                hands={g.side:dict(act=[act])}
                solved={g.side:(x,rr,rp,points,permitted,pads,pose[:3],[0.]*5)}
                depths,_=piano._solved_key_depth(hands,0,solved,g.keyboard)
                allowed={g.by_id[s].pitch for s,f in roles if permitted[f]}
                if set(depths)-allowed:failures['unpermitted gated emitted pitch']+=1
                for s,f in roles:
                    d=g.by_id[s];depth=depths.get(d.pitch,0.)
                    if d.start<=t<=d.end:
                        minimum[str(s)]=min(minimum[str(s)],depth)
                        if depth<g.spec.minimum_hold_depth:failures[f'gated hold:{s}']+=1
                    elif t<d.start:maxpre[str(s)]=max(maxpre[str(s)],depth)
        for left,right in zip(jet,jet[1:]):
            joins.append(max(float(max(abs(a-b))) for a,b in zip(left[1],right[0])))
    return dict(poses=poses,failures=dict(failures),minimum_held_depths=minimum,
        maximum_pre_onset_depths=maxpre,peak_speed_sampled=peakv,peak_acceleration_sampled=peaka,
        maximum_power_join_jet_discrepancy=max(joins,default=0.),dense_replay_is_certificate=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--resume',type=Path,required=True)
    ap.add_argument('--attempt',type=int,default=1)
    ap.add_argument('--max-nfev',type=int,default=200)
    ap.add_argument('--certify',action='store_true')
    args=ap.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in ('HAND_MODEL','PIANO_OVR') for k in os.environ):raise ValueError('frozen scale/no overrides required')
    args.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism');proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json';saved=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    g=graph_from_protocol(json.loads(proto.read_text()));p=RefinedIndex(g,json.loads(saved.read_text()))
    previous=args.resume/f'ATTEMPT_{args.attempt}.json'
    z=np.array(json.loads(previous.read_text())['proposal_vector'])
    bounds=(np.r_[np.tile(p.lo,4),np.full(32,-1.)],np.r_[np.tile(p.hi,4),np.full(32,1.)])
    opt=least_squares(p.residual,np.clip(z,bounds[0]+1e-9,bounds[1]-1e-9),bounds=bounds,
        max_nfev=args.max_nfev,ftol=1e-11,xtol=1e-11,gtol=1e-11,x_scale='jac',verbose=0)
    c=p.candidate(opt.x);put(args.out/'CANDIDATE.json',c)
    diag=replay(g,c)
    put(args.out/'REFINEMENT.json',dict(cost=float(opt.cost),nfev=int(opt.nfev),optimality=float(opt.optimality),
        scipy_status=int(opt.status),proposal_vector=opt.x.tolist(),native_replay=diag))
    print('MOVING_REFINED_NATIVE',opt.cost,opt.nfev,json.dumps(diag),flush=True)
    grade=None
    if args.certify:
        # Even a sampled failure is measured with the real verifier, not hidden.
        grade=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'])
        put(args.out/'RESULT.json',grade)
        print('MOVING_REFINED_CONTINUOUS',grade['status'],grade['evaluated_cells'],flush=True)
    put(args.out/'SUMMARY.json',dict(status='reported',continuous_status=grade['status'] if grade else 'not_run',
        native_failure_count=sum(diag['failures'].values()),full_handoff_certified=False,
        performance_accepted=False,physical_note_on_certified=False))
    archive(args.out,[proto,saved,previous,Path(__file__),Path('lab/piano_moving_arrival_trial.py'),Path('lab/piano_thumb_entry_trial.py')])


if __name__=='__main__':main()

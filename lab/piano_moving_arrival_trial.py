"""Coupled moving-onset and continuation proposal; no sample is an admission.

Only index coordinates vary; wrist/root fixed. Original note times, roles, limits
and tolerances remain unchanged. Uses actual native digit FK/section envelope for
proposal residuals and the existing complete entry-path interval verifier after
screening. Movable endpoint avoids repeatedly interpolating to a blocked target.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout import piano
from blockout.rig.interval_entry import certify_entry_path
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value, derivative
from lab.piano_handoff_trial import put, archive


class MovingIndex:
    """Proposal machinery only. All gates remain in the existing verifier."""
    def __init__(self, g, saved):
        self.g, self.saved = g, saved
        self.base = np.array(saved['coordinates'][-1])
        self.ids = np.arange(7, 11)
        self.lo, self.hi = np.array(g.limits.lower)[self.ids], np.array(g.limits.upper)[self.ids]
        self.start = saved['times'][0]
        self.edge = g.by_id[16].start-g.spec.attack_lead
        self.onset = g.by_id[16].start
        self.end = self.onset+.065
        assert self.end < g.by_id[17].start
        assert self.end < g.by_id[15].end+g.spec.release_tail
        self.ts = np.array([self.start, self.edge-.050, self.edge, self.onset, self.end])
        self.ch = g.rig.chains[1]
        self.rot, pos = g.rig.bases(g.rotation, np.zeros(3))[1]
        self.pos = pos+self.base[:3]
        self.key = g.keyboard[71]
        self.other_env = {69: self.depth(self.base, 0, 69)}

    def depth(self, pose, finger, pitch):
        pad = self.g._geometry(pose)[2][finger]
        return float(np.clip((self.g.keyboard[pitch]['top']-pad[2]) /
                 (self.g.keyboard[pitch]['top']-key_surface(self.g.keyboard[pitch], pad[1], 1.)), 0., 1.))

    def digit(self, x):
        points, rots = self.ch.fk(self.rot, self.pos, x)
        pad = np.array(self.ch.effector(points, rots))
        return pad, self.ch.samples(points, rots)

    def residual_pose(self, t, x):
        pad, ss = self.digit(x)
        key = self.key
        allowed = t >= self.edge
        active = t >= self.onset
        owns = pad_on_key(pad, key, self.g.keyboard)
        depth = float(np.clip((key['top']-pad[2]) /
                (key['top']-key_surface(key,pad[1],1.)), 0., 1.)) if allowed and owns else 0.
        depths = dict(self.other_env)
        if depth: depths[71] = depth
        keys = [69,71 if allowed and owns else None,None,None,None]
        env = piano._key_env(depths,[k is not None for k in keys],rig=self.g.rig,pressing_keys=keys)
        # This selected section predicate is only a synthesis residual; full-hand
        # self/pad/section tests are performed by independent native/interval gates.
        rr = self.g.rotation
        upper = np.array(env([[],ss,[],[],[]],rr,self.base[:3]))
        res = list(np.maximum(upper-.00020,0.)/.00025)
        res.extend(np.maximum(self.lo+1e-8-x,0.)/.004)
        res.extend(np.maximum(x-self.hi+1e-8,0.)/.004)
        if not allowed:
            # Strong smooth surrogate: clear any key top, not merely half-depth.
            res.append(max(.00015-pad[2],0.)/.0003)
        else:
            res.append(0.)
        if active:
            yl,yh = piano.hitpad(71,1,False)
            res.extend([max(abs(pad[0]-key['x'])-(key['w']/2-key['gap']-.00015),0.)/.0003,
                        max(yl+.0001-pad[1],0.)/.0003,
                        max(pad[1]-(yh-.0001),0.)/.0003,
                        max(pad[2]-key_surface(key,pad[1],.81),0.)/.0003,
                        max(key_surface(key,pad[1],1.)-.0018-pad[2],0.)/.0003])
        else:
            res.extend([0.]*5)
        return np.array(res)

    def unpack(self, z):
        z = np.asarray(z).reshape(3,4,4)
        q = np.vstack((self.base[self.ids], z[0]))
        v = np.vstack((np.zeros(4),z[1]*12.))
        a = np.vstack((np.zeros(4),z[2]*200.))
        return q,v,a

    def residual(self, z, sites=9):
        q,v,a = self.unpack(z)
        result = []
        for i,h in enumerate(np.diff(self.ts)):
            c=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            dc,ddc=derivative(c)/h,derivative(derivative(c))/h**2
            for u in np.linspace(0.,1.,sites):
                t = self.ts[i] if u==0 else self.ts[i+1] if u==1 else self.ts[i]+h*u
                x,vv,aa=(value(p,u) for p in (c,dc,ddc))
                result.extend(self.residual_pose(t,x))
                result.extend(np.maximum(abs(vv)-11.8,0.)/2.)
                result.extend(np.maximum(abs(aa)-195.,0.)/30.)
                # Soft regularization ranks proposals; does not replace gates.
                result.extend(aa*.00003)
        return np.asarray(result)

    def initial(self, target, fraction=.5):
        # Initial preparation proceeds well before permission. All event jets and
        # endpoint positions are jointly free in optimization, including the end.
        q=np.vstack((self.base[self.ids]+fraction*(target-self.base[self.ids]),
                     target+[0.,0.,.10,.06],target,target))
        q=np.clip(q,self.lo+1e-7,self.hi-1e-7)
        v=np.zeros((4,4));a=np.zeros((4,4))
        v[1]=(q[2]-q[1])/(self.onset-self.edge)*.5/12.
        v[2]=v[1]*.5
        return np.r_[q.ravel(),v.ravel(),a.ravel()]

    def candidate(self, z):
        q,v,a=self.unpack(z)
        # Preserve original thumb polynomials by evaluating their original
        # power-basis jets at the UNION of thumb and index knots, without fitting
        # event edges. This is a binary64 proposal: reclassify full reconstructed
        # path rather than claiming unchanged original thumb certificates.
        ts=sorted(set(self.saved['times'])|set(self.ts.tolist()))
        sq,sv,sa=(np.asarray(self.saved[k]) for k in ('coordinates','velocities','accelerations'))
        old=np.array(self.saved['times'])
        qs=[];vs=[];aas=[]
        for t in ts:
            if t in old:
                j=int(np.flatnonzero(old==t)[0]);pose=sq[j].copy();vel=sv[j].copy();acc=sa[j].copy()
            elif t>=old[-1]:pose=sq[-1].copy();vel=sv[-1].copy();acc=sa[-1].copy()
            else:
                j=max(0,min(len(old)-2,int(np.searchsorted(old,t,side='right')-1)))
                h=old[j+1]-old[j];p=power_coeff(sq[j],sv[j],sa[j],sq[j+1],sv[j+1],sa[j+1],h)
                dp,ddp=derivative(p)/h,derivative(derivative(p))/h**2
                u=(t-old[j])/h
                pose,vel,acc=(value(net,u) for net in (p,dp,ddp))
                pose[:3]=self.base[:3];vel[:3]=0.;acc[:3]=0.
            i=max(0,min(len(self.ts)-2,int(np.searchsorted(self.ts,t,side='right')-1)))
            h=self.ts[i+1]-self.ts[i];p=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            dp,ddp=derivative(p)/h,derivative(derivative(p))/h**2
            u=(t-self.ts[i])/h
            pose[self.ids],vel[self.ids],acc[self.ids]=(value(net,u) for net in (p,dp,ddp))
            qs.append(pose.tolist());vs.append(vel.tolist());aas.append(acc.tolist())
        return dict(schema='coupled-index-moving-arrival-proposal/v1',times=ts,roles=[[15,0],[16,1]],
                    coordinates=qs,velocities=vs,accelerations=aas,performance_accepted=False,
                    physical_note_on_certified=False,exterior_splice_certified=False)


def screen(g,c,samples=65):
    from lab.piano_thumb_entry_trial import replay
    # Existing independent power/native/gated-emitter replay understands arbitrary
    # roles, original event times and representable event neighbors.
    return replay(g,c,samples=samples)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--max-nfev',type=int,default=150)
    ap.add_argument('--seeds',type=int,default=3)
    ap.add_argument('--certify',action='store_true')
    args=ap.parse_args()
    if os.environ.get('HAND_SCALE')!='.7284' or any(k.startswith('RIG_') or k in ('HAND_MODEL','PIANO_OVR') for k in os.environ):
        raise ValueError('frozen hand scale and no overrides required')
    if not 1<=args.max_nfev<=1000 or not 1<=args.seeds<=8: raise ValueError('bounded proposal budgets required')
    args.out.mkdir(parents=True,exist_ok=False)
    root=Path('artifacts/realism')
    proto=root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    saved=root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    ep=root/'piano_handoff_20261015_iteration26_v3/ENDPOINT_SEARCH.json'
    g=graph_from_protocol(json.loads(proto.read_text()));p=MovingIndex(g,json.loads(saved.read_text()))
    endpoint=np.array(json.loads(ep.read_text())['survivors'][0]['q'])[p.ids]
    # Refuse a mismatch between direct digit FK and native full-hand geometry.
    native=g._geometry(p.base)[2][1]
    direct=p.digit(p.base[p.ids])[0]
    assert np.max(abs(native-direct))<1e-12,(native,direct)
    bounds=(np.r_[np.tile(p.lo,4),np.full(32,-1.)],np.r_[np.tile(p.hi,4),np.full(32,1.)])
    records=[];best=None
    for seed in range(args.seeds):
        z=p.initial(endpoint,.35+.2*seed)
        z=np.clip(z,bounds[0]+1e-8,bounds[1]-1e-8)
        opt=least_squares(p.residual,z,bounds=bounds,max_nfev=args.max_nfev,
                ftol=1e-8,xtol=1e-8,gtol=1e-8,diff_step=1e-5,verbose=0)
        c=p.candidate(opt.x);diag=screen(g,c)
        rec=dict(seed=seed,nfev=int(opt.nfev),cost=float(opt.cost),optimality=float(opt.optimality),
                 scipy_status=int(opt.status),native_screen=diag,proposal_vector=opt.x.tolist())
        records.append(rec)
        put(args.out/f'ATTEMPT_{seed}.json',rec)
        print('MOVING_ARRIVAL_SCREEN',seed,'cost',opt.cost,'native_failures',diag['failures'],flush=True)
        score=sum(diag['failures'].values())
        if best is None or (score,opt.cost)<best[0]:best=((score,opt.cost),c)
        if not diag['failures']:
            put(args.out/'CANDIDATE.json',c)
            if args.certify:
                grade=certify_entry_path(g,c['times'],c['roles'],c['coordinates'],c['velocities'],c['accelerations'])
                put(args.out/'RESULT.json',grade)
                print('MOVING_ARRIVAL_CONTINUOUS',grade['status'],grade['evaluated_cells'],flush=True)
            break
    put(args.out/'BEST_PROPOSAL.json',best[1])
    put(args.out/'SUMMARY.json',dict(status='reported',attempts=len(records),best_sampled_failure_count=best[0][0],
        full_handoff_certified=False,performance_accepted=False))
    archive(args.out,[proto,saved,ep,Path(__file__),Path('lab/piano_thumb_entry_trial.py')])


if __name__=='__main__':main()

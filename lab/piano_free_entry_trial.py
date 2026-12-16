"""Free entry and moving-onset C2 thumb proposals, not performance admission.

Angles have two quintic spans, ending in coordinate rest during the held duty.
Pad depth has a FREE onset velocity/acceleration, followed by a C2 brake before
keybed. Wrist XYZ is the exact nominal pad compensation, not an independent fit.
All optimization sites are diagnostic; hard limits remain native and unchanged.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from blockout.rig.thumb_compensation import thumb_pad_jets
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import PRIOR, save


def coeff(q0,v0,a0,q1,v1,a1,h):
    c0=q0;c1=h*v0;c2=h*h*a0/2
    D=q1-c0-c1-c2;V=h*v1-c1-2*c2;A=h*h*a1-2*c2
    return np.array([c0,c1,c2,10*D-4*V+A/2,-15*D+7*V-A,6*D-3*V+A/2])


def eval_poly(c,u,h):
    u=np.asarray(u)
    return tuple(sum(c[i]*u[:,None]**(i-k)*np.prod(np.arange(i-k+1,i+1))/h**k
                     for i in range(k,6)) for k in range(3))


class Family:
    def __init__(self,g,reference,brake=.030,nodes=41):
        self.g=g;self.reference=reference;self.T=g.spec.attack_lead
        self.H=g.by_id[15].end-g.by_id[15].start;self.B=brake
        if not 0<brake<self.H:raise ValueError('brake must end inside held duty')
        self.u=np.linspace(0,1,nodes);self.N=nodes
        p=thumb_pad_jets(g.rig,g.rotation,reference[None,3:7],np.zeros((1,4)),np.zeros((1,4)))[0][0]
        self.xy=reference[:2]+p[:2];self.key=g.keyboard[g.by_id[15].pitch]
        self.travel=.010*(self.key['y0']+self.key['l']-self.xy[1])/self.key['l']
        self.stroke=.80001*self.travel
        self.times=np.r_[self.u*self.T,self.T+self.u[1:]*brake,self.T+self.H]

    def unpack(self,x):
        q0=x[:4];v0=x[4:8]*6;a0=x[8:12]*100
        q1=x[12:16];v1=x[16:20]*6;a1=x[20:24]*100;q2=x[24:28]
        normal_v=x[28]*.2;normal_a=x[29]*15;end_depth=x[30]
        z=np.zeros(4)
        angular=[coeff(q0,v0,a0,q1,v1,a1,self.T),coeff(q1,v1,a1,q2,z,z,self.B)]
        depth=[coeff(np.array([0.]),np.array([0.]),np.array([0.]),np.array([self.stroke]),np.array([normal_v]),np.array([normal_a]),self.T),
               coeff(np.array([self.stroke]),np.array([normal_v]),np.array([normal_a]),np.array([end_depth*self.travel]),np.array([0.]),np.array([0.]),self.B)]
        return angular,depth

    def path(self,x):
        angular,depth=self.unpack(x)
        qs=[eval_poly(c,self.u,h) for c,h in zip(angular,(self.T,self.B))]
        ds=[eval_poly(c,self.u,h) for c,h in zip(depth,(self.T,self.B))]
        Q,V,A=[np.r_[qs[0][k],qs[1][k][1:],qs[1][k][-1:]] for k in range(3)]
        D,DV,DA=[np.r_[ds[0][k],ds[1][k][1:],ds[1][k][-1:]] for k in range(3)]
        P,PV,PA=thumb_pad_jets(self.g.rig,self.g.rotation,Q,V,A)
        target=np.tile(np.r_[self.xy,self.key['top']],(len(Q),1));target[:,2]-=D[:,0]
        vel=np.zeros_like(target);vel[:,2]=-DV[:,0]
        acc=np.zeros_like(target);acc[:,2]=-DA[:,0]
        return Q,V,A,target-P,vel-PV,acc-PA,D[:,0],DV[:,0]

    def entry_geometry(self,q):
        ch=self.g.rig.chains[0];R,H=self.g.rig.bases(self.g.rotation,np.zeros(3))[0]
        P,W=ch.fk(R,H,q);pad=ch.effector(P,W)
        gap=pad[2]-min(s[3] for s in ch.samples(P,W) if s[0]==2)
        return gap,ch.pad_down_margin(W)

    def slack(self,x):
        Q,V,A,W,WV,WA,D,DV=self.path(x);ch=self.g.rig.chains[0]
        gap,facing=self.entry_geometry(Q[0])
        # Inward proposal buffers do not alter any subsequent hard grade.
        return np.r_[((Q-ch.lo-1e-5)/.1).ravel(),((ch.hi-Q-1e-5)/.1).ravel(),
            ((11.99-np.abs(V))/12).ravel(),((199.9-np.abs(A))/200).ravel(),
            .999-np.linalg.norm(WV,axis=1),(14.99-np.linalg.norm(WA,axis=1))/15,
            (W-np.array(self.g.limits.lower[:3])).ravel(),(np.array(self.g.limits.upper[:3])-W).ravel(),
            (self.g.spec.environment_tolerance-gap-1e-6)/.001,(facing-1e-5),
            D/self.travel,(.99999*self.travel-D)/self.travel,
            (D[self.N-1:]-self.stroke)/self.travel]


def run(out,brake=.030,seeds=3,maxiter=240):
    if type(seeds) is not int or seeds<1 or type(maxiter) is not int or maxiter<1:
        raise ValueError('positive seed and iteration budgets required')
    if not np.isfinite(brake) or not 0<brake<.098684:
        raise ValueError('finite braking horizon inside held duty required')
    out.mkdir(parents=True,exist_ok=False)
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()));qref=np.array(json.loads(PRIOR.read_text())['coordinates'])
    f=Family(g,qref,brake);ch=g.rig.chains[0];rows=[]
    bounds=(list(zip(ch.lo+1e-5,ch.hi-1e-5))+[(-2,2)]*4+[(-2,2)]*4+
            list(zip(ch.lo+1e-5,ch.hi-1e-5))+[(-2,2)]*4+[(-2,2)]*4+
            list(zip(ch.lo+1e-5,ch.hi-1e-5))+[(0,3),(-3,3),(.80001,.9999)]+[(-10,.01)])
    save(out/'INPUT.json',dict(reference=qref.tolist(),T=f.T,B=f.B,H=f.H,times=f.times.tolist(),pad_xy=f.xy.tolist(),travel=f.travel,stroke=f.stroke,entry_free=True,entry_normal_velocity=0.,entry_normal_acceleration=0.,held_onset_coordinate_rest_required=False,brake_endpoint_coordinate_rest=True,normal_depth_free_during_hold=True,performance_accepted=False))
    for seed in range(seeds):
        rng=np.random.default_rng(seed+4100)
        q0=np.clip(qref[3:7]+rng.normal(0,.02,4),ch.lo+1e-4,ch.hi-1e-4)
        x=np.r_[q0,np.zeros(4),np.zeros(4),q0,np.zeros(4),np.zeros(4),q0,1.5,-1.,.98]
        z=np.r_[x,min(f.slack(x))]
        r=minimize(lambda z:-z[-1]+1e-7*np.dot(z[:31],z[:31]),z,method='SLSQP',bounds=bounds,
            constraints=[dict(type='ineq',fun=lambda z:f.slack(z[:-1])-z[-1])],options=dict(maxiter=maxiter,ftol=2e-9))
        x=r.x[:-1];Q,V,A,W,WV,WA,D,DV=f.path(x)
        diagnostics=dict(position_margin=float(np.minimum(Q-ch.lo,ch.hi-Q).min()),speed_max=float(abs(V).max()),acceleration_max=float(abs(A).max()),wrist_speed_max=float(np.linalg.norm(WV,axis=1).max()),wrist_acceleration_max=float(np.linalg.norm(WA,axis=1).max()),entry_gap=f.entry_geometry(Q[0])[0],entry_facing=f.entry_geometry(Q[0])[1],depth_min_hold=float(D[f.N-1:].min()/f.travel),depth_max=float(D.max()/f.travel),normal_onset_speed=float(DV[f.N-1]))
        # Entire native hand diagnostic, including permission's left limit.
        fail=Counter();witnesses=[]
        for i,t in enumerate(f.times):
            pose=qref.copy();pose[:3]=W[i];pose[3:7]=Q[i]
            absolute=g.by_id[15].start-g.spec.attack_lead+t
            reasons=g.geometry_reasons(absolute,pose,[(15,0)] if t>=f.T else [],[(15,0)])
            if i==0:reasons+=g.geometry_reasons(np.nextafter(absolute,-np.inf),pose,[])
            fail.update(reasons)
            if reasons:witnesses.append(dict(time=float(absolute),reasons=list(reasons),coordinates=pose.tolist()))
        angular,depth=f.unpack(x)
        row=dict(seed=seed,solver_success=bool(r.success),solver_message=str(r.message),iterations=int(r.nit),minimum_normalized_slack=float(min(f.slack(x))),parameters=x.tolist(),angular_coefficients=[c.tolist() for c in angular],depth_coefficients=[c.tolist() for c in depth],diagnostic=diagnostics,geometry_failures=dict(fail),geometry_sites=len(f.times),geometry_witnesses=witnesses,continuous_kinematics_certified=False,continuous_geometry_certified=False,performance_accepted=False)
        save(out/f'PROPOSAL_{seed}.json',row);rows.append({k:v for k,v in row.items() if k!='geometry_witnesses'})
        print(seed,dict(solver_success=bool(r.success),minimum_normalized_slack=row['minimum_normalized_slack'],diagnostic=diagnostics,geometry_failures=dict(fail)),flush=True)
    paths=set(Path('blockout').rglob('*.py'))|{Path(__file__).relative_to(Path.cwd()),Path('lab/piano_pose_slack_trial.py'),Path('lab/piano_contact_pose_trial.py'),Path('lab/piano_tangent_landing_trial.py'),PRIOR,PROTOCOL}
    paths|={Path('blockout/hand_model')/n for n in ('mpfb_hands.json','skeleton.json','skin_bind.npz','mpfb_hands.blend')}
    (out/'sources').mkdir();sources={}
    for p in sorted(paths):
        data=p.read_bytes();h=hashlib.sha256(data).hexdigest();sources[str(p)]=h
        if not (out/'sources'/h).exists():(out/'sources'/h).write_bytes(data)
    save(out/'SOURCES.json',sources);save(out/'RESULT.json',dict(schema='free-entry-c2-proposals/v1',rows=rows,source_bindings=len(sources),performance_accepted=False,production_motion_changed=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--brake',type=float,default=.03);p.add_argument('--seeds',type=int,default=3);p.add_argument('--maxiter',type=int,default=240)
    a=p.parse_args();run(a.out,a.brake,a.seeds,a.maxiter)

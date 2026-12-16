"""Four-knot C2 free-entry proposal. Opt-in only; samples are NOT certificates."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import minimize
from blockout.rig.thumb_compensation import thumb_pad_jets
from lab.piano_free_entry_trial import Family,coeff,eval_poly
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import PRIOR,save


class MultiFamily(Family):
    def __init__(self,g,reference,brake=.013,nodes=25,split=.012):
        super().__init__(g,reference,brake,nodes)
        if not 0<split<self.T:raise ValueError('interior approach knot required')
        self.knots=np.array([0.,split,self.T,self.T+brake])
        self.steps=np.diff(self.knots)
        self.times=np.r_[np.concatenate([self.knots[i]+self.u*h if i==0 else (self.knots[i]+self.u*h)[1:] for i,h in enumerate(self.steps)]),self.T+self.H]
        self.onset_index=2*(nodes-1)

    def unpack(self,x):
        Q=x[:16].reshape(4,4)
        V=np.r_[x[16:28].reshape(3,4)*6,np.zeros((1,4))]
        A=np.r_[x[28:40].reshape(3,4)*100,np.zeros((1,4))]
        # All scalar depth coordinates use metres; normalized optimization units.
        d=np.array([0,x[40],.80001,x[41]])*self.travel
        v=np.array([0,x[42],x[43],0])*.2
        a=np.array([0,x[44],x[45],0])*15
        angular=[coeff(Q[i],V[i],A[i],Q[i+1],V[i+1],A[i+1],h) for i,h in enumerate(self.steps)]
        depth=[coeff(d[i:i+1],v[i:i+1],a[i:i+1],d[i+1:i+2],v[i+1:i+2],a[i+1:i+2],h) for i,h in enumerate(self.steps)]
        return angular,depth

    def path(self,x):
        angular,depth=self.unpack(x)
        qs=[eval_poly(c,self.u,h) for c,h in zip(angular,self.steps)]
        ds=[eval_poly(c,self.u,h) for c,h in zip(depth,self.steps)]
        def join(a,k):return np.r_[a[0][k],a[1][k][1:],a[2][k][1:],a[2][k][-1:]]
        Q,V,A=[join(qs,k) for k in range(3)];D,DV,DA=[join(ds,k) for k in range(3)]
        P,PV,PA=thumb_pad_jets(self.g.rig,self.g.rotation,Q,V,A)
        target=np.tile(np.r_[self.xy,self.key['top']],(len(Q),1));target[:,2]-=D[:,0]
        vel=np.zeros_like(target);vel[:,2]=-DV[:,0]
        acc=np.zeros_like(target);acc[:,2]=-DA[:,0]
        return Q,V,A,target-P,vel-PV,acc-PA,D[:,0],DV[:,0]

    def slack(self,x):
        Q,V,A,W,WV,WA,D,DV=self.path(x);ch=self.g.rig.chains[0]
        gap,facing=self.entry_geometry(Q[0])
        return np.r_[((Q-ch.lo-1e-5)/.1).ravel(),((ch.hi-Q-1e-5)/.1).ravel(),
            ((11.99-np.abs(V))/12).ravel(),((199.9-np.abs(A))/200).ravel(),
            .999-np.linalg.norm(WV,axis=1),(14.99-np.linalg.norm(WA,axis=1))/15,
            (W-np.array(self.g.limits.lower[:3])).ravel(),(np.array(self.g.limits.upper[:3])-W).ravel(),
            (self.g.spec.environment_tolerance-gap-1e-6)/.001,(facing-1e-5),
            D/self.travel,(.99999*self.travel-D)/self.travel,
            (D[self.onset_index:]-self.stroke)/self.travel]


def run(out,seeds=2,maxiter=300,brake=.013,split=.012):
    if seeds<1 or maxiter<1 or not np.isfinite([brake,split]).all():raise ValueError('finite parameters and positive budgets required')
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()));qref=np.array(json.loads(PRIOR.read_text())['coordinates'])
    f=MultiFamily(g,qref,brake,25,split);ch=g.rig.chains[0]
    out.mkdir(parents=True,exist_ok=False)
    save(out/'INPUT.json',dict(reference=qref.tolist(),knots=f.knots.tolist(),T=f.T,B=f.B,H=f.H,travel=f.travel,stroke=f.stroke,pad_xy=f.xy.tolist(),brake_endpoint_coordinate_rest=True,performance_accepted=False))
    bounds=list(zip(ch.lo+1e-5,ch.hi-1e-5))*4+[(-2,2)]*12+[(-2,2)]*12+[(.01,.7),(.80001,.9999),(0,3),(0,3),(-3,3),(-3,3)]+[(-10,.01)]
    rows=[]
    for seed in range(seeds):
        rng=np.random.default_rng(4110+seed)
        q=np.clip(qref[3:7]+rng.normal(0,.06,4),ch.lo+1e-4,ch.hi-1e-4)
        x=np.r_[np.tile(q,4),np.zeros(12),np.zeros(12),.22,.98,1.7,1.0,1.,-1.]
        z=np.r_[x,min(f.slack(x))]
        r=minimize(lambda z:-z[-1]+1e-8*np.dot(z[:-1],z[:-1]),z,method='SLSQP',bounds=bounds,
            constraints=[dict(type='ineq',fun=lambda z:f.slack(z[:-1])-z[-1])],options=dict(maxiter=maxiter,ftol=3e-9))
        x=r.x[:-1];Q,V,A,W,WV,WA,D,DV=f.path(x)
        diagnostic=dict(position_margin=float(np.minimum(Q-ch.lo,ch.hi-Q).min()),speed_max=float(abs(V).max()),acceleration_max=float(abs(A).max()),wrist_speed_max=float(np.linalg.norm(WV,axis=1).max()),wrist_acceleration_max=float(np.linalg.norm(WA,axis=1).max()),entry_gap=float(f.entry_geometry(Q[0])[0]),entry_facing=float(f.entry_geometry(Q[0])[1]),depth_min_hold=float(D[f.onset_index:].min()/f.travel),depth_max=float(D.max()/f.travel),normal_onset_speed=float(DV[f.onset_index]))
        fail=Counter();witnesses=[]
        for i,t in enumerate(f.times):
            pose=qref.copy();pose[:3]=W[i];pose[3:7]=Q[i];absolute=g.by_id[15].start-f.T+t
            reasons=g.geometry_reasons(absolute,pose,[(15,0)] if t>=f.T else [],[(15,0)])
            if i==0:reasons+=g.geometry_reasons(np.nextafter(absolute,-np.inf),pose,[])
            fail.update(reasons)
            if reasons:witnesses.append(dict(time=float(absolute),reasons=list(reasons),coordinates=pose.tolist()))
        ac,dc=f.unpack(x)
        row=dict(seed=seed,solver_success=bool(r.success),solver_message=str(r.message),iterations=int(r.nit),parameters=x.tolist(),minimum_normalized_slack=float(min(f.slack(x))),diagnostic=diagnostic,angular_coefficients=[c.tolist() for c in ac],depth_coefficients=[c.tolist() for c in dc],geometry_sites=len(f.times),geometry_failures=dict(fail),geometry_witnesses=witnesses,continuous_kinematics_certified=False,continuous_geometry_certified=False,performance_accepted=False)
        save(out/f'PROPOSAL_{seed}.json',row);rows.append({k:v for k,v in row.items() if k!='geometry_witnesses'})
        print(seed,dict(minimum_normalized_slack=row['minimum_normalized_slack'],diagnostic=diagnostic,geometry_failures=dict(fail)),flush=True)
    prior=Path('artifacts/realism/piano_free_entry_20261016_iteration41_v1/SOURCES.json')
    paths=set(json.loads(prior.read_text()))|{Path(__file__).relative_to(Path.cwd()),Path('lab/piano_free_entry_trial.py')}
    (out/'sources').mkdir();sources={}
    for p in sorted(map(Path,paths)):
        data=p.read_bytes();h=hashlib.sha256(data).hexdigest();sources[str(p)]=h
        if not (out/'sources'/h).exists():(out/'sources'/h).write_bytes(data)
    save(out/'SOURCES.json',sources);save(out/'RESULT.json',dict(schema='multispan-free-entry-c2-proposals/v1',rows=rows,source_bindings=len(sources),performance_accepted=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--seeds',type=int,default=2);p.add_argument('--maxiter',type=int,default=300);p.add_argument('--brake',type=float,default=.013);p.add_argument('--split',type=float,default=.012)
    a=p.parse_args();run(a.out,a.seeds,a.maxiter,a.brake,a.split)

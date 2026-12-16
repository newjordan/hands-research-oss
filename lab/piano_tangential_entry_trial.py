"""Research: free tangential pad travel, CONSTANT wrist XY, variable-key lever.

This family removes exact fixed pad XY without freeing wrist rotation or limits.
All samples retain the real white-key footprint and active thumb hitpad bounds.
Depth is dimensionless and multiplied by the ACTUAL moving y lever. Native pad
jets provide analytic z compensation; target derivatives include lever products.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from blockout.rig.thumb_compensation import thumb_pad_jets
from lab.piano_free_entry_trial import eval_poly
from lab.piano_ramp_entry_trial import RampFamily
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import PRIOR,save


class TangentialFamily(RampFamily):
    def path(self,x):
        ac,dc=self.unpack(x)
        qs=[eval_poly(c,self.u,h) for c,h in zip(ac,self.steps)];ds=[eval_poly(c,self.u,h) for c,h in zip(dc,self.steps)]
        def join(a,k):return np.concatenate([a[0][k]]+[a[i][k][1:] for i in range(1,4)]+[a[-1][k][-1:]])
        Q,V,A=[join(qs,k) for k in range(3)];D,DV,DA=[join(ds,k)[:,0]/self.travel for k in range(3)]
        P,PV,PA=thumb_pad_jets(self.g.rig,self.g.rotation,Q,V,A)
        W=np.zeros_like(P);W[:,:2]=self.xy-P[0,:2]
        y=P[:,1]+W[:,1];lever=.010*(self.key['y0']+self.key['l']-y)/self.key['l'];ly=.010/self.key['l']
        W[:,2]=self.key['top']-D*lever-P[:,2]
        WV=np.zeros_like(P);WA=np.zeros_like(P)
        WV[:,2]=-DV*lever+D*ly*PV[:,1]-PV[:,2]
        WA[:,2]=-DA*lever+2*DV*ly*PV[:,1]+D*ly*PA[:,1]-PA[:,2]
        return Q,V,A,W,WV,WA,D*self.travel,DV*self.travel

    def slack(self,x):
        base=super().slack(x);Q,V,A,W,_,_,_,_=self.path(x)
        P=thumb_pad_jets(self.g.rig,self.g.rotation,Q,V,A)[0]+W
        radius=self.key['w']/2-self.key['gap'];hit=self.g.piano.hitpad(69,0,False)
        return np.r_[base,(radius-1e-5-abs(P[:,0]-self.key['x']))/.01,
                     (P[:,1]-hit[0]-1e-5)/.01,(hit[1]-1e-5-P[:,1])/.01]


def run(out,seeds=2,maxiter=500):
    if seeds<1 or maxiter<1:raise ValueError('positive budgets required')
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()));qref=np.array(json.loads(PRIOR.read_text())['coordinates']);f=TangentialFamily(g,qref,.013,25,.002,.020);ch=g.rig.chains[0]
    out.mkdir(parents=True,exist_ok=False)
    warm=Path('artifacts/realism/piano_ramp_entry_20261016_iteration41_v1/PROPOSAL_0.json')
    save(out/'INPUT.json',dict(reference=qref.tolist(),knots=f.knots.tolist(),T=f.T,B=f.B,H=f.H,travel=f.travel,stroke=f.stroke,pad_xy=f.xy.tolist(),depth_model='dimensionless_depth_times_actual_y_lever',wrist_xy_model='constant_xy_from_entry_pad_offset',entry_free=True,brake_endpoint_coordinate_rest=True,performance_accepted=False))
    bounds=list(zip(ch.lo+1e-5,ch.hi-1e-5))*5+[(-2,2)]*16+[(-2,2)]*16+[(0,.2),(.1,.8),(.80001,.9999)]+[(0,3)]*3+[(-3,3)]*3+[(-10,.01)]
    rows=[]
    for seed in range(seeds):
        x=np.array(json.loads(warm.read_text())['parameters']);x[:20]+=np.random.default_rng(4130+seed).normal(0,.003,(20,));x=np.clip(x,np.array(bounds[:-1])[:,0],np.array(bounds[:-1])[:,1])
        z=np.r_[x,min(f.slack(x))]
        r=minimize(lambda z:-z[-1]+1e-8*np.dot(z[:-1],z[:-1]),z,method='SLSQP',bounds=bounds,
            constraints=[dict(type='ineq',fun=lambda z:f.slack(z[:-1])-z[-1])],options=dict(maxiter=maxiter,ftol=3e-9))
        x=r.x[:-1];Q,V,A,W,WV,WA,D,DV=f.path(x);P=thumb_pad_jets(g.rig,g.rotation,Q,V,A)[0]+W
        diagnostic=dict(position_margin=float(np.minimum(Q-ch.lo,ch.hi-Q).min()),speed_max=float(abs(V).max()),acceleration_max=float(abs(A).max()),wrist_speed_max=float(np.linalg.norm(WV,axis=1).max()),wrist_acceleration_max=float(np.linalg.norm(WA,axis=1).max()),entry_gap=float(f.entry_geometry(Q[0])[0]),entry_facing=float(f.entry_geometry(Q[0])[1]),depth_min_hold=float(D[f.onset_index:].min()/f.travel),depth_max=float(D.max()/f.travel),pad_x_range_m=[float(P[:,0].min()),float(P[:,0].max())],pad_y_range_m=[float(P[:,1].min()),float(P[:,1].max())])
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
        print(seed,dict(solver_success=bool(r.success),minimum_normalized_slack=row['minimum_normalized_slack'],diagnostic=diagnostic,geometry_failures=dict(fail)),flush=True)
    prior=Path('artifacts/realism/piano_ramp_entry_20261016_iteration41_v1/SOURCES.json')
    paths=set(json.loads(prior.read_text()))|{Path(__file__).relative_to(Path.cwd()),warm}
    (out/'sources').mkdir();sources={}
    for p in sorted(map(Path,paths)):
        data=p.read_bytes();h=hashlib.sha256(data).hexdigest();sources[str(p)]=h
        if not (out/'sources'/h).exists():(out/'sources'/h).write_bytes(data)
    save(out/'SOURCES.json',sources);save(out/'RESULT.json',dict(schema='tangential-entry-c2-proposals/v1',rows=rows,source_bindings=len(sources),performance_accepted=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--seeds',type=int,default=2);p.add_argument('--maxiter',type=int,default=500);a=p.parse_args();run(a.out,a.seeds,a.maxiter)

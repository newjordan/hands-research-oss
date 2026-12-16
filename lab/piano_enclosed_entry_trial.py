"""Research: conservative whole-span angular acceleration search constraints.

Cubic physical acceleration Bernstein hulls are split twice. Requiring every
control ordinate inside +/-199.5 is sufficient in exact arithmetic, but this
optimizer uses binary64; independent rational replay remains authoritative.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from blockout.rig.thumb_compensation import thumb_pad_jets
from lab.piano_flexible_entry_trial import FlexibleFamily
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import PRIOR,save


def split(b):
    levels=[b]
    while len(levels[-1])>1:levels.append((levels[-1][1:]+levels[-1][:-1])/2)
    return np.array([a[0] for a in levels]),np.array([a[-1] for a in levels[::-1]])


class EnclosedFamily(FlexibleFamily):
    def slack(self,x):
        base=super().slack(x);ac,_=self.unpack(x);nets=[]
        for c,h in zip(ac,self.steps):
            a=c[2:]*np.array([2,6,12,20])[:,None]/h**2
            b=np.array([sum(a[k]*math.comb(i,k)/math.comb(3,k) for k in range(i+1)) for i in range(4)])
            stack=[b]
            for _ in range(2):stack=[part for net in stack for part in split(net)]
            nets.extend(stack)
        return np.r_[base,((199.5-abs(np.array(nets)))/200).ravel()]


def run(out,maxiter=500):
    if maxiter<1:raise ValueError('positive budget required')
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()));qref=np.array(json.loads(PRIOR.read_text())['coordinates']);f=EnclosedFamily(g,qref,.013,25,.002,.020);ch=g.rig.chains[0]
    out.mkdir(parents=True,exist_ok=False)
    warm=Path('artifacts/realism/piano_flexible_entry_20261016_iteration41_v1/PROPOSAL_0.json')
    bounds=list(zip(ch.lo+1e-5,ch.hi-1e-5))*5+[(-2,2)]*16+[(-2,2)]*16+[(0,.2),(.1,.8),(.80001,.9999)]+[(0,3)]*3+[(-3,3)]*3+[(.501,1.199),(.1,3),(.4,1.4)]+[(-10,.01)]
    x=np.array(json.loads(warm.read_text())['parameters']);z=np.r_[x,min(f.slack(x))]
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
    save(out/'INPUT.json',dict(reference=qref.tolist(),knots=f.knots.tolist(),T=f.T,B=f.B,H=f.H,travel=f.travel,stroke=f.stroke,pad_xy=f.xy.tolist(),depth_model='dimensionless_depth_times_actual_y_lever',wrist_xy_model='constant_xy_from_entry_pad_offset',entry_free=True,brake_endpoint_coordinate_rest=True,performance_accepted=False))
    row=dict(seed=0,solver_success=bool(r.success),solver_message=str(r.message),iterations=int(r.nit),parameters=x.tolist(),minimum_normalized_slack=float(min(f.slack(x))),diagnostic=diagnostic,angular_coefficients=[c.tolist() for c in ac],depth_coefficients=[c.tolist() for c in dc],geometry_sites=len(f.times),geometry_failures=dict(fail),geometry_witnesses=witnesses,continuous_kinematics_certified=False,continuous_geometry_certified=False,performance_accepted=False)
    save(out/'PROPOSAL_0.json',row)
    print(dict(solver_success=bool(r.success),minimum_normalized_slack=row['minimum_normalized_slack'],knots=f.knots.tolist(),entry_y_m=float(f.xy[1]),diagnostic=diagnostic,geometry_failures=dict(fail)),flush=True)
    prior=Path('artifacts/realism/piano_flexible_entry_20261016_iteration41_v1/SOURCES.json')
    paths=set(json.loads(prior.read_text()))|{Path(__file__).relative_to(Path.cwd()),warm}
    (out/'sources').mkdir();sources={}
    for p in sorted(map(Path,paths)):
        data=p.read_bytes();h=hashlib.sha256(data).hexdigest();sources[str(p)]=h
        if not (out/'sources'/h).exists():(out/'sources'/h).write_bytes(data)
    save(out/'SOURCES.json',sources);save(out/'RESULT.json',dict(schema='enclosed-tangential-entry-proposal/v1',rows=[{k:v for k,v in row.items() if k!='geometry_witnesses'}],source_bindings=len(sources),performance_accepted=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--maxiter',type=int,default=500);a=p.parse_args();run(a.out,a.maxiter)

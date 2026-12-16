"""Diagnostic coupled moving-joint path: exact native pad-height compensation.

Angles are cubic through endpoint angle/rate jets. Wrist height cancels native
pad variation and follows a C2 normal quintic stroke, then a held dwell.
Optimization sampling is proposal evidence ONLY, never all-time acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from blockout.rig.thumb_compensation import thumb_pad_jets
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import PRIOR,save


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    q0=np.array(json.loads(PRIOR.read_text())['coordinates']);duty=g.by_id[15]
    T=np.nextafter(g.spec.attack_lead,np.inf);H=duty.end-duty.start
    ch=g.rig.chains[0];N=81;u=np.linspace(0,1,N);times=u*T
    tau=np.r_[times,T+np.linspace(0,H,81)[1:]]
    p0=thumb_pad_jets(g.rig,g.rotation,q0[None,3:7],np.zeros((1,4)),np.zeros((1,4)))[0][0]
    y=q0[1]+p0[1];d=.8*.010*(1-y/.15)+1e-8
    # After onset, linear joint continuation with independently optimized rate
    # slope; wrist cancels both horizontal pad drift and height drift.
    def path(x):
        v0=x[:4]*6;q1=x[4:8];v1=x[8:12]*6
        c=np.array([q0[3:7],v0*T,3*(q1-q0[3:7])-T*(2*v0+v1),2*(q0[3:7]-q1)+T*(v0+v1)])
        Q=sum(u[:,None]**i*c[i] for i in range(4));V=sum(i*u[:,None]**(i-1)*c[i]/T for i in range(1,4));A=sum(i*(i-1)*u[:,None]**(i-2)*c[i]/T**2 for i in range(2,4))
        # C2 joint continuity: dwell acceleration copies approach terminal acceleration.
        h=tau[N:]-T;af=2*c[2]/T**2+6*c[3]/T**2
        Q=np.r_[Q,q1+h[:,None]*v1+.5*h[:,None]**2*af];V=np.r_[V,v1+h[:,None]*af];A=np.r_[A,np.broadcast_to(af,(len(h),4))]
        p,v,a=thumb_pad_jets(g.rig,g.rotation,Q,V,A)
        S=10*u**3-15*u**4+6*u**5;S1=(30*u**2-60*u**3+30*u**4)/T;S2=(60*u-180*u**2+120*u**3)/T**2
        pad=np.tile(p0+q0[:3],(len(tau),1));pad[:,2]-=np.r_[d*S,np.full(len(h),d)]
        pv=np.zeros_like(pad);pa=np.zeros_like(pad);pv[:N,2]=-d*S1;pa[:N,2]=-d*S2
        wrist=pad-p;wv=pv-v;wa=pa-a
        return Q,V,A,wrist,wv,wa
    def slack(x):
        Q,V,A,W,WV,WA=path(x)
        return np.r_[((Q-ch.lo)/.02).ravel(),((ch.hi-Q)/.02).ravel(),(12-np.abs(V)).ravel()/12,(200-np.abs(A)).ravel()/200,
                     (1-np.linalg.norm(WV,axis=1)),(15-np.linalg.norm(WA,axis=1))/15,
                     (W-np.array(g.limits.lower[:3])).ravel(),(np.array(g.limits.upper[:3])-W).ravel()]
    # Epigraph max-min, normalized safety margins; inward constraints proposed.
    def cons(y):return slack(y[:-1])-y[-1]
    bounds=[(-2,2)]*4+list(zip(ch.lo,ch.hi))+[(-2,2)]*4+[(-20,.1)]
    rows=[]
    for seed in (0,1,2):
        rng=np.random.default_rng(seed);x=np.r_[rng.normal(0,.1,4),np.clip(q0[3:7]+rng.normal(0,.01,4),ch.lo,ch.hi),np.zeros(4)]
        initial=np.r_[x,min(slack(x))]
        r=minimize(lambda z:-z[-1]+1e-5*np.dot(z[:12],z[:12]),initial,method='SLSQP',bounds=bounds,
                   constraints=[dict(type='ineq',fun=cons)],options=dict(maxiter=160,ftol=1e-9))
        Q,V,A,W,WV,WA=path(r.x[:-1]);dense=dict(angle_position_min=float(np.min(np.minimum(Q-ch.lo,ch.hi-Q))),angle_speed_max=float(np.max(abs(V))),angle_acceleration_max=float(np.max(abs(A))),root_speed_max=float(np.max(np.linalg.norm(WV,axis=1))),root_acceleration_max=float(np.max(np.linalg.norm(WA,axis=1))))
        candidate=dict(seed=seed,solver_success=bool(r.success),solver_message=str(r.message),minimum_normalized_slack=float(min(slack(r.x[:-1]))),parameters=r.x[:-1].tolist(),diagnostic=dense,kinematics_certified=False,geometry_certified=False,performance_accepted=False)
        save(out/f'PROPOSAL_{seed}.json',candidate);rows.append(candidate);print(seed,candidate['minimum_normalized_slack'],dense,flush=True)
    save(out/'INPUT.json',dict(reference=q0.tolist(),T=T,hold=H,depth_stroke=d,times=tau.tolist(),family='cubic angular approach, quadratic angular dwell, exact wrist compensation of C2 normal stroke',accelerations_may_jump_at_onset=False))
    src={}
    for p in [Path(__file__).relative_to(Path.cwd()),Path('blockout/rig/thumb_compensation.py'),PRIOR,PROTOCOL]:
        h=hashlib.sha256(p.read_bytes()).hexdigest();src[str(p)]=h
    save(out/'RESULT.json',dict(schema='thumb-compensation-proposals/v1',rows=rows,sources=src,performance_accepted=False,all_time_graded=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);run(p.parse_args().out)

"""Independent point witnesses for saved rejected compensation proposals."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_tangent_landing_trial import save


def run(bundle,out):
    out.mkdir(parents=True,exist_ok=False)
    data=json.loads((bundle/'INPUT.json').read_text())
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci=PadAccelerationIntervals(g.rig,g.rotation,g.keyboard,dps=70)
    q0=np.array(data['reference']);T=data['T'];N=81
    times=np.array(data['times']);results=[]
    for seed in range(3):
        candidate=json.loads((bundle/f'PROPOSAL_{seed}.json').read_text())
        x=np.array(candidate['parameters']);v0=x[:4]*6;q1=x[4:8];v1=x[8:12]*6
        c=np.array([q0[3:7],T*v0,3*(q1-q0[3:7])-T*(2*v0+v1),2*(q0[3:7]-q1)+T*(v0+v1)])
        Q=[];V=[];A=[]
        for t in times:
            if t<=T:
                u=t/T
                Q.append(sum(c[i]*u**i for i in range(4)))
                V.append(sum(i*c[i]*u**(i-1)/T for i in range(1,4)))
                A.append(sum(i*(i-1)*c[i]*u**(i-2)/T**2 for i in range(2,4)))
            else:
                h=t-T;af=(2*c[2]+6*c[3])/T**2
                Q.append(q1+h*v1+h*h*af/2);V.append(v1+h*af);A.append(af)
        Q,V,A=map(np.array,(Q,V,A));ch=g.rig.chains[0]
        margin=np.minimum(Q-ch.lo,ch.hi-Q);i,j=np.unravel_index(margin.argmin(),margin.shape)
        results.append(dict(seed=seed,witness_time_s=float(times[i]),coordinate=int(j+3),position_margin_rad=float(margin[i,j]),joint_acceleration_max=float(abs(A).max()),joint_speed_max=float(abs(V).max())))
    s=ci.s
    native0=ci.pad_jet(*[[s(z) for z in q]for q in(q0,np.zeros(len(q0)),np.zeros(len(q0)))],0)
    derivative_checks=[]
    from blockout.rig.thumb_compensation import thumb_pad_jets
    for j in range(4):
        q=q0.copy();v=np.zeros(len(q));v[j+3]=1;a=np.zeros(len(q))
        expected=ci.pad_jet(*[[s(z)for z in arr]for arr in(q,v,a)],0)
        actual=thumb_pad_jets(g.rig,g.rotation,q[None,3:7],v[None,3:7],a[None,3:7])
        for order in range(3):
            for k in range(3):
                reference=[expected[k].x,expected[k].v,expected[k].a][order]
                midpoint=(float(reference.a)+float(reference.b))/2
                difference=abs(actual[order][0,k]+(q[k]if order==0 else 0)-midpoint)
                if difference>1e-10:raise ValueError('native jet point mismatch')
                derivative_checks.append(difference)
    witnesses=[]
    for seed in range(3):
        candidate=json.loads((bundle/f'PROPOSAL_{seed}.json').read_text())
        x=np.array(candidate['parameters']);v0=x[:4]*6;q1=x[4:8];v1=x[8:12]*6
        c=np.array([q0[3:7],T*v0,3*(q1-q0[3:7])-T*(2*v0+v1),2*(q0[3:7]-q1)+T*(v0+v1)])
        for t in (T/2,T,T+data['hold']):
            u=t/T
            if t<=T:
                Q=sum(c[i]*u**i for i in range(4));V=sum(i*c[i]*u**(i-1)/T for i in range(1,4));A=sum(i*(i-1)*c[i]*u**(i-2)/T**2 for i in range(2,4))
            else:
                h=t-T;A=(2*c[2]+6*c[3])/T**2;Q=q1+h*v1+h*h*A/2;V=v1+h*A
            actual=thumb_pad_jets(g.rig,g.rotation,Q[None],V[None],A[None])
            q=q0.copy();q[3:7]=Q;v=np.zeros(len(q));v[3:7]=V;a=np.zeros(len(q));a[3:7]=A
            expected=ci.pad_jet(*[[s(z)for z in arr]for arr in(q,v,a)],0)
            for order in range(3):
                for k in range(3):
                    ref=[expected[k].x,expected[k].v,expected[k].a][order]
                    midpoint=(float(ref.a)+float(ref.b))/2
                    difference=abs(actual[order][0,k]+(q[k]if order==0 else 0)-midpoint)
                    if difference>1e-9:raise ValueError('candidate mixed jet mismatch')
                    derivative_checks.append(difference)
            witnesses.append(dict(seed=seed,time_s=t,coordinate_values=Q.tolist(),coordinate_speeds=V.tolist(),coordinate_accelerations=A.tolist()))
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in [*bundle.glob('*.json'),Path(__file__).relative_to(Path.cwd()),Path('blockout/rig/thumb_compensation.py')]}
    save(out/'AUDIT.json',dict(results=results,performance_accepted=False,point_jet_checks=len(derivative_checks),maximum_point_jet_difference=max(derivative_checks),mixed_jet_witnesses=witnesses,sources=sources))
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.out)

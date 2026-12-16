"""Fixed-pose smoothing continuation: physical gates before jerk score.

This finite line search does not produce a new pose or permit note/time changes.
It searches one derivative line from the sampled-clear source toward the unique
minimum-jerk derivatives. Binary search is ONLY a bounded heuristic, not proof
of monotonic feasibility or optimality. Saved physical audit is independent.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout.rig.hand_c2_preparation import quintic_controls, bernstein
from lab.piano_context_preparation_audit import scalar_extrema, differentiate, value, vector_peak
from lab.piano_velocity_preparation_trial import load_frozen


def run(root, source, target, samples, rounds):
    if (root/'PROTOCOL.json').exists():
        raise ValueError('Refusing overwrite')
    root.mkdir(parents=True, exist_ok=True)
    src = json.loads((source/'PATCH.json').read_text()); dst = json.loads((target/'PATCH.json').read_text())
    proto = json.loads((source/'PROTOCOL.json').read_text())
    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    for name, h in proto['input_hashes'].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == h
    graph, _ = load_frozen(Path(proto['frozen']))
    q, v0, a0, ts = (np.array(src[k]) for k in ('coordinates','velocities','accelerations','times'))
    v1,a1=np.array(dst['velocities']),np.array(dst['accelerations'])
    np.testing.assert_array_equal(q,dst['coordinates']); np.testing.assert_array_equal(ts,dst['times'])
    roles=tuple(map(tuple,src['roles']))
    proto.update(schema='piano-smoothing-continuation/v1',times=ts.tolist(),derivative_line_sources=[str(source),str(target)],
        interpolation_rule='v/a(alpha)=(1-alpha)*source+alpha*minimum_jerk',rounds=rounds,samples_per_segment=samples)
    proto['input_hashes']=dict(proto['input_hashes'])
    for path in (source/'PATCH.json',target/'PATCH.json',target/'RESULT.json',Path(__file__),Path('lab/piano_context_preparation_audit.py')):
        proto['input_hashes'][str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    (root/'PROTOCOL.json').write_text(json.dumps(proto,indent=2)+'\n')
    speed,acc=np.array(graph.limits.speed),np.array(graph.limits.acceleration)
    lo,hi=np.array(graph.limits.lower),np.array(graph.limits.upper)
    history=[]
    def check(alpha):
        v=(1-alpha)*v0+alpha*v1;a=(1-alpha)*a0+alpha*a1
        b,d,dd,j=quintic_controls(q,v,a,ts)
        counts={}; position_margin=float('inf'); maxspeed=maxacc=0.
        for k,h in enumerate(np.diff(ts)):
            c=np.zeros((6,len(lo)));c[0],c[1],c[2]=q[k],h*v[k],h*h*a[k]/2
            c[3:]=np.linalg.solve([[1,1,1],[3,4,5],[6,12,20]],np.array([q[k+1]-c[0]-c[1]-c[2],h*v[k+1]-c[1]-2*c[2],h*h*a[k+1]-2*c[2]]))
            qlo,qhi,_=scalar_extrema(c)
            position_margin=min(position_margin,float(np.min(np.minimum(qlo-lo,hi-qhi))))
            vlo,vhi,_=scalar_extrema(differentiate(c)/h);alo,ahi,_=scalar_extrema(differentiate(c,2)/h**2)
            sr=max(float(np.max(np.maximum(abs(vlo),abs(vhi))/speed)),vector_peak(differentiate(c)[:,:3]/h)/graph.limits.root_speed)
            ar=max(float(np.max(np.maximum(abs(alo),abs(ahi))/acc)),vector_peak(differentiate(c,2)[:,:3]/h**2)/graph.limits.root_acceleration)
            maxspeed=max(maxspeed,sr);maxacc=max(maxacc,ar)
            for u in np.linspace(0,1,samples):
                t=ts[k] if u==0 else ts[k+1] if u==1 else ts[k]+u*h
                pose=bernstein(b[k],u)
                active=tuple((sid,f) for sid,f in roles if graph.by_id[sid].start<=t<graph.by_id[sid].end)
                reasons=graph.geometry_reasons(t,pose,active,roles)
                for r in reasons:counts[r]=counts.get(r,0)+1
                # Keep the proposal's closed departing-contact condition as well.
                departing=tuple((sid,f) for sid,f in roles if t==graph.by_id[sid].end)
                if departing:
                    for r in graph.geometry_reasons(t,pose,departing,roles):counts[r]=counts.get(r,0)+1
        physical=not counts and maxspeed<=1+1e-10 and maxacc<=1+1e-10 and position_margin>=-1e-10
        row=dict(alpha=alpha,physical_sampled_clear=physical,reason_counts=counts,actual_speed_utilization=maxspeed,actual_acceleration_utilization=maxacc,exact_polynomial_position_margin=position_margin)
        history.append(row);print(row,flush=True)
        return physical
    assert check(0), 'Original patch no longer sampled clear'
    lower,upper=0.,1.
    start=time.monotonic()
    for _ in range(rounds):
        mid=(lower+upper)/2
        if check(mid):lower=mid
        else:upper=mid
    alpha=lower;v=(1-alpha)*v0+alpha*v1;a=(1-alpha)*a0+alpha*a1
    b,d,dd,j=quintic_controls(q,v,a,ts)
    G=np.array([[1/5,1/10,1/30],[1/10,2/15,1/10],[1/30,1/10,1/5]])
    def cost(j):
        z=j/(hi-lo);return float((ts[-1]-ts[0])**5*np.einsum('s,sin,ij,sjn->',np.diff(ts),z,G,z))
    original=cost(quintic_controls(q,v0,a0,ts)[3]);new=cost(j)
    result=dict(schema='piano-smoothing-continuation-result/v1',optimizer='finite_line_search',optimizer_success=False,
        locked_coordinates=[],alpha=alpha,rejected_upper=upper,history=history,wall_seconds=time.monotonic()-start,
        dimensionless_integrated_squared_jerk=new,original_dimensionless_integrated_squared_jerk=original,
        relative_jerk_cost_reduction=1-new/original,control_speed_utilization=float(np.max(abs(d)/speed)),
        control_acceleration_utilization=float(np.max(abs(dd)/acc)),sampled_line_search_feasible=True,
        nonlinear_geometry_all_time_certified=False,global_optimum_claimed=False,grace_validated=False,performance_accepted=False)
    patch=dict(times=ts.tolist(),coordinates=q.tolist(),velocities=v.tolist(),accelerations=a.tolist(),roles=roles)
    (root/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');(root/'PATCH.json').write_text(json.dumps(patch,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits'))
    p.add_argument('--target',type=Path,default=Path('artifacts/realism/piano_jerk_ablation_20261015_fixed_poses'))
    p.add_argument('--out',type=Path,required=True);p.add_argument('--samples',type=int,default=257);p.add_argument('--rounds',type=int,default=12)
    args=p.parse_args()
    if not 33<=args.samples<=4097 or not 1<=args.rounds<=20:p.error('Bounded line search required')
    run(args.out,args.source,args.target,args.samples,args.rounds)

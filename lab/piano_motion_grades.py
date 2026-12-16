"""Transparent research motion metrics; no uncalibrated scalar 'grace' score.

Read knot jets of a C2 piecewise-quintic candidate. This emits descriptive
kinematic metrics only: it cannot waive any geometric, musical, permission or
physical-onset contract. Floating polynomial calculations are diagnostics, not
outward interval certificates. All coordinate units are retained explicitly.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from lab.piano_handoff_trial import put
from lab.piano_thumb_path_evidence import power_coeff, derivative, value


def _real_unit_roots(coefficient):
    """Interior roots for floating diagnostic extremum evaluation."""
    c=np.trim_zeros(np.asarray(coefficient, float), 'b')
    if len(c)<2:return []
    return sorted(float(r.real) for r in np.polynomial.polynomial.polyroots(c)
                  if abs(r.imag)<1e-7 and 0.<r.real<1.)


def metrics(candidate, speed_limits=None, acceleration_limits=None):
    ts=np.asarray(candidate['times'], float)
    q,v,a=(np.asarray(candidate[k],float) for k in ('coordinates','velocities','accelerations'))
    if (ts.ndim!=1 or len(ts)<2 or not np.isfinite(ts).all() or np.any(np.diff(ts)<=0)
            or q.ndim!=2 or q.shape!=v.shape or q.shape!=a.shape or len(q)!=len(ts)
            or not all(np.isfinite(x).all() for x in (q,v,a))):
        raise ValueError('finite complete knot jets and increasing times required')
    n=q.shape[1]
    if n<4:raise ValueError('three root coordinates followed by digit joints required')
    for limits in (speed_limits,acceleration_limits):
        if limits is not None and (np.shape(limits)!=(n,) or not np.isfinite(limits).all() or np.any(np.asarray(limits)<=0)):
            raise ValueError('complete finite positive metric limits required')
    peak={k:np.zeros(n) for k in ('speed','acceleration','jerk')}
    square_jerk=np.zeros(n); joins=[]; jerk_jumps=[]; last=None; per_segment=[]
    for i,h in enumerate(np.diff(ts)):
        c=power_coeff(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
        dc=derivative(c)/h;ddc=derivative(dc)/h;dddc=derivative(ddc)/h
        nets=(c,dc,ddc,dddc)
        starts=[value(x,0.) for x in nets];ends=[value(x,1.) for x in nets]
        if last is not None:
            joins.append([float(np.max(abs(x-y))) for x,y in zip(last[:3],starts[:3])])
            jerk_jumps.append(abs(last[3]-starts[3]))
        last=ends
        local={}
        for name,net in zip(('speed','acceleration','jerk'),nets[1:]):
            values=[]
            for j in range(n):
                sites=[0.,1.]+_real_unit_roots(derivative(net[:,j,None])[:,0])
                values.append(max(abs(float(value(net[:,j,None],u)[0])) for u in sites))
            local[name]=np.asarray(values);peak[name]=np.maximum(peak[name],local[name])
        for j in range(n):
            # u is dimensionless; dt=h*du. Jerk has already been scaled by h^-3.
            square=np.polynomial.polynomial.polymul(dddc[:,j],dddc[:,j])
            square_jerk[j]+=h*sum(float(x)/(k+1) for k,x in enumerate(square))
        per_segment.append(dict(index=i,start=float(ts[i]),end=float(ts[i+1]),
                                peak_joint_jerk=float(max(local['jerk'][3:]))))
    result=dict(schema='piano-motion-metrics/v1',status='reported',duration=float(ts[-1]-ts[0]),
        diagnostic_only=True,continuous_certificate=False,grace_calibrated=False,
        performance_accepted=False,physical_note_on_certified=False,
        units=dict(root_position='m',joint_position='rad',speed='coordinate/s',
                   acceleration='coordinate/s^2',jerk='coordinate/s^3',
                   integrated_squared_jerk='coordinate^2/s^5'),
        peaks={k:x.tolist() for k,x in peak.items()},integrated_squared_jerk=square_jerk.tolist(),
        maximum_join_jet_discrepancy_by_order=np.max(joins,axis=0).tolist() if joins else [0.,0.,0.],
        maximum_jerk_jump_by_coordinate=np.max(jerk_jumps,axis=0).tolist() if jerk_jumps else [0.]*n,
        shared_knot_jets_c2_claim=True,jerk_continuous_claim=False,segments=per_segment,
        aggregation_policy='No combined scalar grade; retain hard gates separately from smoothness metrics.')
    for name,limits in (('speed',speed_limits),('acceleration',acceleration_limits)):
        if limits is not None:
            result[name+'_limit_ratio_by_coordinate']=(peak[name]/np.asarray(limits)).tolist()
            result['maximum_'+name+'_limit_ratio']=float(max(peak[name]/np.asarray(limits)))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    c=json.loads(args.candidate.read_text());m=metrics(c)
    m['candidate_source']=str(args.candidate)
    put(args.out,m)
    print('MOTION_METRICS_REPORTED',json.dumps({k:m[k] for k in ('duration','grace_calibrated','maximum_join_jet_discrepancy_by_order')}))


if __name__=='__main__':main()

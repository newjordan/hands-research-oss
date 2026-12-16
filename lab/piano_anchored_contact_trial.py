"""Held-onset anchored normal-contact spline search (research only).

The old contact POSE is reused, but event time and tangential jets are free.
After the exact original held-onset knot the original curve is evaluated without
refitting. Solver feasibility and near-zero equalities NEVER certify contact.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from blockout.rig.hand_potential import Limits
from blockout.rig.interval_key_boundary import KeyBoundaryIntervals
from blockout.rig.interval_kinematics import KinematicIntervals
from blockout.rig.normal_contact import overlay
from lab.piano_normal_contact_trial import (sha, put, nets, evaluate, pose_at,
                                           interval_pair, midpoint, bounds)
from lab.piano_pose_slack_trial import graph_from_protocol


PROTOCOL = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')


def sample_matrix(h, u):
    """Linear map [q0,v0,a0,q1,v1,a1] -> q,v,a at all normalized sites."""
    from math import comb
    T = np.array([[1,0,0,0,0,0], [1,h/5,0,0,0,0],
                  [1,2*h/5,h*h/20,0,0,0], [0,0,0,1,-2*h/5,h*h/20],
                  [0,0,0,1,-h/5,0], [0,0,0,1,0,0]], float)
    mats = []
    for k in range(3):
        n = 5-k
        E = np.array([[comb(n,j)*x**j*(1-x)**(n-j) for j in range(n+1)] for x in u])
        mats.append(E@T)
        T = n*np.diff(T, axis=0)/h
    return mats


def solve_jet(left, middle_q, right, h0, h1, J, H, limits, initial):
    """Finite constraint proposal only. Final interval grader is independent."""
    u = np.linspace(0., 1., 49)
    M0, M1 = sample_matrix(h0,u), sample_matrix(h1,u)
    low, high, speed, acceleration = limits
    def values(x):
        v,a = x[:4],x[4:]
        return [[M@np.array([*left,middle_q,v,a]) for M in M0],
                [M@np.array([middle_q,v,a,*right]) for M in M1]]
    def slack(x):
        return np.concatenate([z.ravel() for q,v,a in values(x)
            for z in (q-low, high-q, (speed-v)/speed, (speed+v)/speed,
                      (acceleration-a)/acceleration, (acceleration+a)/acceleration)])
    def equality(x):
        return np.array([J@x[:4], (J@x[4:]+x[:4]@H@x[:4])/100.]) / np.linalg.norm(J)
    # Dimensionless quadrature approximation is an optimization objective only.
    def objective(x):
        total=0.
        for h,jets in ((h0,np.array([*left,middle_q,x[:4],x[4:]])),
                       (h1,np.array([middle_q,x[:4],x[4:],*right]))):
            # Position power coefficients in normalized time; acceleration-difference
            # regularizer is used only for choosing proposals, not a grace grade.
            vv=sample_matrix(h,np.linspace(0,1,17))[2]@jets
            total += float(np.sum(np.diff(vv,axis=0)**2)/(h*16*200**2))
        return total
    result=minimize(objective, initial, method='SLSQP',
        bounds=[(-float(s),float(s)) for s in speed]+[(-float(a),float(a)) for a in acceleration],
        constraints=[dict(type='eq',fun=equality),dict(type='ineq',fun=slack)],
        options=dict(maxiter=240,ftol=1e-10))
    return result, float(min(slack(result.x))), equality(result.x).tolist(), objective(result.x)


def run(prior_bundle, out):
    out.mkdir(parents=True, exist_ok=False)
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci=KeyBoundaryIntervals(g.rig,g.rotation,g.keyboard)
    prior_cases=json.loads((prior_bundle/'CASES.json').read_text())
    sources={str(PROTOCOL):sha(PROTOCOL)}
    for fn in ('CASES.json','SUMMARY.json','SOURCES.json'):
        p=prior_bundle/fn; sources[str(p)]=sha(p)
    prior_sources=json.loads((prior_bundle/'SOURCES.json').read_text())
    for p,h in prior_sources.items():
        assert sha(Path(p))==sha(prior_bundle/'sources'/h)==h,p
    sources.update(prior_sources)
    rows=[]; cases=[]
    for case in prior_cases:
        b=Path(case['bundle']);cp=b/'CANDIDATE.json';sources[str(cp)]=sha(cp)
        c=json.loads(cp.read_text());bn=nets(c);sid=case['source'];f=case['finger'];ids=case['indices']
        assert len(ids)==4 and np.all(np.asarray(c['coordinates'])[:,:3]==np.asarray(c['coordinates'])[0,:3])
        assert not np.any(np.asarray(c['velocities'])[:,:3]) and not np.any(np.asarray(c['accelerations'])[:,:3])
        duty=g.by_id[sid];anchor=next(i for i,t in enumerate(c['times']) if t==duty.start)
        q=evaluate(c,bn,case['event_time_s'])[0]
        left=[np.asarray(c[k])[0,ids] for k in ('coordinates','velocities','accelerations')]
        right=[np.asarray(c[k])[anchor,ids] for k in ('coordinates','velocities','accelerations')]
        def gradient(qq):
            ans=[]
            for j in ids:
                d=np.zeros(len(q));d[j]=1.
                ans.append(midpoint(interval_pair(ci,qq,d,f)[1][2]))
            return np.asarray(ans)
        J=gradient(q);Hs=[]
        for eps in (2e-5,1e-5):
            H=np.zeros((4,4))
            for k,j in enumerate(ids):
                dq=np.zeros(len(q));dq[j]=eps
                H[:,k]=(gradient(q+dq)-gradient(q-dq))/(2*eps)
            Hs.append((H+H.T)/2)
        H=Hs[-1]
        subids=[0,1,2]+ids
        limits=Limits(*[tuple(np.asarray(getattr(g.limits,k))[subids]) for k in ('lower','upper','speed','acceleration')],g.limits.root_speed,g.limits.root_acceleration)
        kin=KinematicIntervals(limits)
        lim=[np.asarray(getattr(g.limits,k))[ids] for k in ('lower','upper','speed','acceleration')]
        cases.append(dict(case=case['case'],source=sid,finger=f,indices=ids,base_candidate=str(cp),base_sha256=sha(cp),
            old_event_s=case['event_time_s'],contact_pose=q.tolist(),gradient=J.tolist(),hessian_estimate=H.tolist(),
            hessian_step_sizes_rad=[2e-5,1e-5],hessian_step_disagreement=float(np.max(abs(Hs[1]-Hs[0]))),
            hessian_is_enclosure=False,held_anchor_knot=anchor,held_anchor_s=duty.start,
            interval_surface_at_proposed_knot_m=bounds(ci.s(g.keyboard[duty.pitch]['top'])-ci.pad([ci.s(x) for x in q],f)[2])))
        initial=np.r_[case['projected_digit_velocity'],case['projected_digit_acceleration']]
        # Eleven declared event times. Include the old event, but never infer its
        # original root certificate applies to these changed splines.
        events=sorted(set(np.linspace(c['times'][0]+.035,duty.start-.020,10).tolist()+[case['event_time_s']]))
        for n,t in enumerate(events):
            result,slack,eq,obj=solve_jet(left,q[ids],right,t-c['times'][0],duty.start-t,J,H,lim,initial)
            v,a=result.x[:4],result.x[4:]
            ov=overlay(c,ids,c['times'][0],t,duty.start,left,[q[ids],v,a],right)
            ov.update(base_candidate=str(cp),base_sha256=sha(cp),source=sid,finger=f,
                      held_anchor_knot=anchor,event_time_is_numerical=True)
            name=f'{b.name}_s{sid}_e{n:02d}';d=out/name;d.mkdir();put(d/'OVERLAY.json',ov)
            grades=[]
            for part in range(2):
                def jet(k,i):return np.r_[q[:3] if k=='coordinates' else np.zeros(3),ov[k][i]]
                h=ov['times'][part+1]-ov['times'][part]
                B=kin.bernstein(jet('coordinates',part),jet('velocities',part),jet('accelerations',part),jet('coordinates',part+1),jet('velocities',part+1),jet('accelerations',part+1),h)
                grades.append(dict(part=part,start=ov['times'][part],end=ov['times'][part+1],**kin.classify(B,h,max_depth=18,max_cells=2047)))
            put(d/'KINEMATICS.json',grades)
            status=('witnessed_violation' if any(x['status']=='witnessed_violation' for x in grades) else
                    'unresolved' if any(x['status']=='unresolved' for x in grades) else 'certified')
            dn=nets(ov); failures=Counter()
            grid=set(np.linspace(ov['times'][0],ov['times'][-1],65))|{t,duty.start}
            grid|={float(z) for duty0 in g.duties for z in (duty0.start,duty0.end,duty0.start-g.spec.attack_lead) if ov['times'][0]<=z<=ov['times'][-1]}
            for z in sorted(grid):
                qq=pose_at(c,bn,ov,dn,z)
                active=tuple((s,j) for s,j in c['roles'] if g.by_id[s].start<=z<=g.by_id[s].end)
                failures.update(g.geometry_reasons(z,qq,active,tuple(map(tuple,c['roles']))))
            row=dict(name=name,case=case['case'],source=sid,finger=f,event_time_s=t,left_knot=0,right_knot=anchor,
                digit_kinematic_status=status,kinematic_cells=sum(x['evaluated_cells'] for x in grades),
                solver_success=bool(result.success),solver_message=str(result.message),solver_iterations=int(result.nit),
                sampled_solver_slack=slack,scaled_normal_equality_residual=eq,diagnostic_objective=obj,
                diagnostic_geometry_sites=len(grid),diagnostic_geometry_failures=dict(failures),
                held_suffix_original_without_refit=True,contact_grade='unresolved',performance_accepted=False)
            put(d/'DIAGNOSTICS.json',row);rows.append(row)
            print(json.dumps({k:row[k] for k in ('name','event_time_s','solver_success','digit_kinematic_status','diagnostic_geometry_failures')}),flush=True)
    for root in ('blockout','lab'):
        for p in Path(root).rglob('*.py'):sources[str(p)]=sha(p)
    # New implementation snapshots supersede no earlier file: all old sources are
    # checked above, then current files are bound in this new immutable bundle.
    put(out/'CASES.json',cases);put(out/'ROWS.json',rows);put(out/'SOURCES.json',sources)
    (out/'sources').mkdir()
    for p,h in sources.items():
        blob=out/'sources'/h
        if not blob.exists():blob.write_bytes(Path(p).read_bytes())
        assert sha(blob)==sha(Path(p))==h
    summary=dict(schema='held-anchored-normal-contact-trial/v1',status='reported',rows=len(rows),cases=len(cases),
        source_bindings=len(sources),digit_kinematic_counts=dict(Counter(r['digit_kinematic_status'] for r in rows)),
        geometry_diagnostic_clear=sum(not r['diagnostic_geometry_failures'] for r in rows),
        kinematic_certified_and_geometry_diagnostic_clear=sum(r['digit_kinematic_status']=='certified' and not r['diagnostic_geometry_failures'] for r in rows),
        exact_contact_certified=False,full_safety_certified=False,native_roundoff_certified=False,
        grace_calibrated=False,performance_accepted=False,production_motion_changed=False)
    put(out/'SUMMARY.json',summary);print(json.dumps(summary),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior-bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.prior_bundle,a.out)

"""New contact-pose-and-jet proposals with fixed wrist and exact held anchors.

Optimization and geometry samples are diagnostics, never admission. The contact
pose is a variable, unlike iteration36. No prior certificate covers changed arcs.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil

import numpy as np
from scipy.optimize import minimize

from blockout.rig.hand_potential import Limits
from blockout.rig.interval_kinematics import KinematicIntervals
from blockout.rig.interval_pad_acceleration import PadAccelerationIntervals
from lab.piano_anchored_contact_trial import sample_matrix
from lab.piano_normal_contact_trial import (sha, put, nets, evaluate, pose_at,
    bounds, midpoint)
from lab.piano_pose_slack_trial import graph_from_protocol

PROTOCOL = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')


def pad_function(g, template, finger, ids):
    ch = g.rig.chains[finger]
    base = g.rig.bases(g.rotation, template[:3])[finger]
    def pad(x):
        pts, rots = ch.fk(*base, x)
        return np.asarray(ch.effector(pts, rots), float)
    return pad


def differential(pad, x):
    # Proposal derivatives only; final interval second jet is independent.
    eps, n = 2e-4, len(x)
    eye = np.eye(n)*eps
    z = pad(x)[2]
    plus = [pad(x+d)[2] for d in eye]
    minus = [pad(x-d)[2] for d in eye]
    J = (np.array(plus)-minus)/(2*eps)
    H = np.diag((np.array(plus)-2*z+minus)/eps**2)
    for i in range(n):
        for j in range(i):
            h = (pad(x+eye[i]+eye[j])[2]-pad(x+eye[i]-eye[j])[2]
                 -pad(x-eye[i]+eye[j])[2]+pad(x-eye[i]-eye[j])[2])/(4*eps**2)
            H[i,j] = H[j,i] = h
    return z, J, H


def solve(left, right, h0, h1, pad, top, limits, qinit, vinit, ainit, stop_order):
    low, high, speed, acceleration = limits
    # Proposal-only inward buffer after interval grading exposed between-grid
    # extrema. Acceptance still uses the unchanged original hard limits.
    proposal_speed, proposal_acceleration = .99*speed, .99*acceleration
    scale = np.r_[np.ones(4), speed, acceleration]
    u=np.linspace(0,1,65)
    m0, m1 = [sample_matrix(h,u) for h in (h0,h1)]
    jm0, jm1 = [sample_matrix(h,np.linspace(0,1,25)) for h in (h0,h1)]
    def values(y):
        x = y*scale; q,v,a=x[:4],x[4:8],x[8:]
        return [[M@np.array([*left,q,v,a]) for M in m0],
                [M@np.array([q,v,a,*right]) for M in m1]]
    # Vanishes at copied outer anchors (which may sit on an exact limit).
    position_buffer=(1e-7*4*u*(1-u))[:,None]
    def slack(y):
        return np.concatenate([z.ravel() for q,v,a in values(y)
            for z in (q-low-position_buffer,high-q-position_buffer,(proposal_speed-v)/speed,(proposal_speed+v)/speed,
                      (proposal_acceleration-a)/acceleration,(proposal_acceleration+a)/acceleration)])
    def eq(y):
        x=y*scale;q,v,a=x[:4],x[4:8],x[8:]
        z,J,H=differential(pad,q)
        r=[(z-top)/.01]
        if stop_order>=1:r.append(J@v)
        if stop_order>=2:r.append((J@a+v@H@v)/100.)
        return np.array(r)
    def objective(y):
        x=y*scale;q,v,a=x[:4],x[4:8],x[8:]
        value=0.
        for h,M,jet in ((h0,jm0,np.array([*left,q,v,a])),
                         (h1,jm1,np.array([q,v,a,*right]))):
            acc=M[2]@jet
            value+=np.sum(np.diff(acc,axis=0)**2)/(h*24*200**2)
        return value
    initial=np.r_[qinit,vinit,ainit]/scale
    r=minimize(objective,initial,method='SLSQP',bounds=list(zip(
        np.r_[low,-speed,-acceleration]/scale,
        np.r_[high,speed,acceleration]/scale)),
        constraints=[dict(type='eq',fun=eq),dict(type='ineq',fun=slack)],
        options=dict(maxiter=160,ftol=1e-9))
    return r, r.x*scale, float(min(slack(r.x))), eq(r.x).tolist(), float(objective(r.x))


def run(prior, out):
    out.mkdir(parents=True,exist_ok=False)
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci=PadAccelerationIntervals(g.rig,g.rotation,g.keyboard)
    cases=json.loads((prior/'CASES.json').read_text())
    sources={str(PROTOCOL):sha(PROTOCOL),str(prior/'CASES.json'):sha(prior/'CASES.json')}
    rows=[]
    for case in cases:
        cp=Path(case['base_candidate']);sources[str(cp)]=sha(cp)
        c=json.loads(cp.read_text());bn=nets(c);f=case['finger'];ids=case['indices']
        j=case['held_anchor_knot'];t0=c['times'][0];t1=c['times'][j];duty=g.by_id[case['source']]
        qfull=np.array(c['coordinates'][j]);pad=pad_function(g,qfull,f,ids)
        # The already-saved native point must agree with the represented interval model.
        actual=pad(qfull[ids]);point=ci.pad([ci.s(x) for x in qfull],f)
        assert max(abs(actual[k]-midpoint(point[k])) for k in range(3))<1e-12
        lim=[np.array(getattr(g.limits,k))[ids] for k in ('lower','upper','speed','acceleration')]
        subids=[0,1,2]+ids
        kin=KinematicIntervals(Limits(*[tuple(np.array(getattr(g.limits,k))[subids])for k in ('lower','upper','speed','acceleration')],g.limits.root_speed,g.limits.root_acceleration))
        left=[np.array(c[k])[0,ids]for k in ('coordinates','velocities','accelerations')]
        right=[np.array(c[k])[j,ids]for k in ('coordinates','velocities','accelerations')]
        # Free-pose only at legal event times. Order0 is a transverse diagnostic
        # control; only order2 attempts a C2 clamped-depth acquisition.
        for duration in (.03,.025):
            event=t1-duration
            if not t0<event<t1:raise ValueError('invalid approach window')
            for order in (0,2):
                initial=evaluate(c,bn,event)
                r,x,slack,eq,obj=solve(left,right,event-t0,duration,pad,g.keyboard[duty.pitch]['top'],lim,
                    *[z[ids]for z in initial],order)
                name=cp.parent.name+f'_s{case["source"]}_d{round(duration*1000)}_o{order}'
                dest=out/name;dest.mkdir()
                ov=dict(schema='native-digit-overlay/v1',base_candidate=str(cp),base_sha256=sha(cp),
                    source=case['source'],finger=f,indices=ids,times=[t0,event,t1],
                    coordinates=[left[0].tolist(),x[:4].tolist(),right[0].tolist()],
                    velocities=[left[1].tolist(),x[4:8].tolist(),right[1].tolist()],
                    accelerations=[left[2].tolist(),x[8:].tolist(),right[2].tolist()],
                    production_motion_changed=False)
                put(dest/'OVERLAY.json',ov);dn=nets(ov)
                grades=[]
                for k in range(2):
                    jets=[]
                    for field in ('coordinates','velocities','accelerations'):
                        arr=np.zeros((2,7));arr[:,3:]=np.array(ov[field])[k:k+2]
                        if field=='coordinates':arr[:,:3]=qfull[:3]
                        jets.append(arr)
                    B=kin.bernstein(jets[0][0],jets[1][0],jets[2][0],jets[0][1],jets[1][1],jets[2][1],ov['times'][k+1]-ov['times'][k])
                    grades.append(kin.classify(B,ov['times'][k+1]-ov['times'][k],max_depth=20,max_cells=4095))
                status=('witnessed_violation' if any(z['status']=='witnessed_violation'for z in grades)
                    else 'unresolved' if any(z['status']=='unresolved'for z in grades) else 'certified')
                put(dest/'KINEMATICS.json',grades)
                q,v,a=evaluate(c,bn,event)
                q[ids]=x[:4];v[ids]=x[4:8];a[ids]=x[8:]
                jet=ci.pad_jet(*[[ci.s(t) for t in z]for z in(q,v,a)],f)
                geometry=Counter();heldfail=0;sites=[]
                # Retain whole-curve native safety gates at original density or greater.
                times=sorted(set(np.linspace(t0,t1,161).tolist()+[event,t1-.03,t1]))
                for t in times:
                    p=pose_at(c,bn,ov,dn,t)
                    active=tuple((s,k) for s,k in c['roles'] if g.by_id[s].start<=t<=g.by_id[s].end)
                    reasons=list(g.geometry_reasons(float(t),p,active,tuple(map(tuple,c['roles']))))
                    geometry.update(reasons)
                    sites.append(dict(time_s=float(t),failures=reasons,pad_z=float(pad(p[ids])[2])))
                    if t==t1:heldfail=sum('contact' in str(z).lower() for z in reasons)
                put(dest/'GEOMETRY_DIAGNOSTICS.json',sites)
                row=dict(name=name,case=case['case'],source=case['source'],finger=f,held_knot=j,
                    stop_order=order,event_time_s=event,duration_s=duration,solver_success=bool(r.success),
                    solver_message=str(r.message),solver_iterations=int(r.nit),proposal_min_slack=slack,
                    proposal_equalities=eq,proposal_jerk_objective=obj,digit_kinematic_status=status,
                    diagnostic_geometry_failures=dict(geometry),diagnostic_sites=len(sites),
                    contact_height_interval_m=bounds(jet[2].x),normal_rate_interval_m_s=bounds(jet[2].v),
                    normal_acceleration_interval_m_s2=bounds(jet[2].a),
                    exact_contact_certified=False,performance_accepted=False)
                rows.append(row);put(dest/'ROW.json',row)
                print(json.dumps(row),flush=True)
    put(out/'ROWS.json',rows)
    summary=dict(schema='contact-pose-trial/v1',proposals=len(rows),
        kinematic_status_counts=dict(Counter(r['digit_kinematic_status']for r in rows)),
        kinematic_certified_geometry_clear=sum(r['digit_kinematic_status']=='certified' and not r['diagnostic_geometry_failures']for r in rows),
        exact_contact_certified=False,full_safety_certified=False,performance_accepted=False)
    put(out/'SUMMARY.json',summary)
    for p in ('lab/piano_contact_pose_trial.py','blockout/rig/interval_pad_acceleration.py'):
        sources[p]=sha(Path(p))
    put(out/'SOURCES.json',sources);(out/'sources').mkdir()
    for p,h in sources.items():
        target=out/'sources'/h
        if not target.exists():shutil.copyfile(p,target)
    print(json.dumps(summary),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.prior,a.out)

"""Independent binary64/de Casteljau replay + interval receipt coverage audit.

Diagnostic replay does not become a continuous proof. The continuous result is
from the existing entry checker; this audits coverage and saved source identity.
"""
import argparse
from collections import Counter
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_feasibility_trial import native_margin
from lab.piano_handoff_trial import put
from lab.piano_motion_grades import metrics


def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def D(x):return Decimal.from_float(float(x))


def coverage(check):
    assert check['status']=='certified',check['name']
    cells=sorted(check['cells'],key=lambda c:c['start'])
    assert cells and cells[0]['start']==0. and cells[-1]['end']==1.
    edge=0.
    for c in cells:
        assert c['status']=='certified' and 0.<=c['start']<=edge and c['start']<c['end']<=1.
        edge=max(edge,c['end'])
    assert edge==1.
    assert check['partition_fraction']=={'certified':1.,'witnessed_violation':0,'unresolved':0}


def bezier(q0,v0,a0,q1,v1,a1,h):
    # Derivation from endpoint derivatives; independent of power_coeff solve.
    B=np.array([q0,q0+h*v0/5,q0+2*h*v0/5+h*h*a0/20,
                q1-2*h*v1/5+h*h*a1/20,q1-h*v1/5,q1])
    Bv=5*np.diff(B,axis=0)/h;Ba=4*np.diff(Bv,axis=0)/h
    return B,Bv,Ba


def casteljau(B,u):
    B=B.copy()
    # Constant-preserving affine interpolation: exact constant coordinates at a
    # joint limit must not acquire fake two-ULP violations from weight addition.
    # No tolerance or clipping: nonconstant coordinates are evaluated normally.
    for n in range(len(B)-1,0,-1):B=B[:n]+u*(B[1:n+1]-B[:n])
    return B[0]


def audit(candidate,samples):
    b=candidate;c=load(b/'CANDIDATE.json');grade=load(b/'RESULT.json');source=load(b/'SOURCES.json')
    assert grade['status']=='certified' and not grade['performance_accepted']
    assert grade['c2_by_shared_knot_jets'] and not grade['physical_note_on_certified']
    for name,digest in source.items():
        assert sha(Path(name))==digest,name
        assert sha(b/'sources'/digest)==digest,name
    proto=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(load(proto));roles=tuple(map(tuple,c['roles']))
    assert roles==((15,0),(16,1)) and grade['roles']==c['roles']
    ts=np.array(c['times']);q,v,a=(np.array(c[k])for k in('coordinates','velocities','accelerations'))
    # Recreate temporal policies independently from original duty clocks.
    edges={float(ts[0]),float(ts[-1])}
    for s,f in roles:
        d=g.by_id[s]
        edges.update(t for t in (d.start-g.spec.attack_lead,d.start,d.end,d.end+g.spec.release_tail) if ts[0]<t<ts[-1])
    edges=sorted(edges)
    def policy(l,r):
        allowed=[None]*5;active=[]
        for s,f in roles:
            d=g.by_id[s]
            if d.start-g.spec.attack_lead<=l and r<=d.end+g.spec.release_tail:allowed[f]=d.pitch
            if d.start<=l and r<=d.end:active.append([s,f])
        return dict(allowed=allowed,active=active)
    expect=dict(cells=[dict(start=l,end=r,**policy(l,r)) for l,r in zip(edges,edges[1:])],
                boundaries=[dict(time=t,**policy(t,t))for t in edges])
    assert expect==grade['schedule']
    assert len(grade['segments'])==len(ts)-1
    checks=Counter();leafs=0
    def allchecks(item):
        nonlocal leafs
        for chk in item['checks']:
            coverage(chk);checks[chk['name']]+=1;leafs+=len(chk['cells'])
        required={'thumb'}|{f'{kind}:{j}'for kind in('upper','bed','depression')for j in range(5)}
        required|={f'self:{j}'for j in range(len(g.rig._skin_pairs))}
        required|={f'{kind}:{s}:{f}'for s,f in item['active']for kind in('contact','ownership')}
        assert set(x['name']for x in item['checks'])==required
    for i,s in enumerate(grade['segments']):
        assert s['start']==ts[i] and s['end']==ts[i+1] and s['status']=='certified'
        coverage(s['kinematics']);checks['kinematics']+=1;leafs+=len(s['kinematics']['cells'])
        expected=[]
        for cell in expect['cells']:
            l,r=max(ts[i],cell['start']),min(ts[i+1],cell['end'])
            if l<r:expected.append(dict(start=float(l),end=float(r),allowed=cell['allowed'],active=cell['active']))
        assert [{k:x[k]for k in('start','end','allowed','active')}for x in s['cells']]==expected
        for x in s['cells']:allchecks(x)
        # Existing verifier additionally checks every polynomial join singleton,
        # not only the global musical policy edges. Reconstruct that superset.
        segment_edges=sorted({float(ts[i]),float(ts[i+1])}|{x['time']for x in expect['boundaries']if ts[i]<=x['time']<=ts[i+1]})
        expected_b=[dict(time=t,**policy(t,t))for t in segment_edges]
        assert [{k:x[k]for k in('time','allowed','active')}for x in s['boundaries']]==expected_b
        for x in s['boundaries']:allchecks(x)
    failures=Counter();poses=0;peakv=peaka=0.;minimum={str(s):1. for s,_ in roles}
    edges=[t for s,f in roles for t in(g.by_id[s].start-g.spec.attack_lead,g.by_id[s].start,g.by_id[s].end,g.by_id[s].end+g.spec.release_tail)]
    endjets=[]
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        for i,h in enumerate(np.diff(ts)):
            B,Bv,Ba=bezier(q[i],v[i],a[i],q[i+1],v[i+1],a[i+1],h)
            endjets.append([[casteljau(B,k),casteljau(Bv,k),casteljau(Ba,k)]for k in(0.,1.)])
            sites=set(np.linspace(ts[i],ts[i+1],samples))
            sites|={float(z)for t in edges for z in(np.nextafter(t,-np.inf),t,np.nextafter(t,np.inf))if ts[i]<=z<=ts[i+1]}
            for t in sorted(sites):
                u=(t-ts[i])/h;pose=casteljau(B,u);vv=casteljau(Bv,u);aa=casteljau(Ba,u);poses+=1
                active=tuple((s,f)for s,f in roles if g.by_id[s].start<=t<=g.by_id[s].end)
                failures.update(g.geometry_reasons(t,pose,active,roles))
                if native_margin(g,pose)<-1e-9:failures['thumb facing']+=1
                if np.any(pose<g.limits.lower)or np.any(pose>g.limits.upper):failures['position']+=1
                if np.any(abs(vv)>g.limits.speed)or np.any(abs(aa)>g.limits.acceleration):failures['kinematics']+=1
                peakv=max(peakv,float(max(abs(vv[3:]))));peaka=max(peaka,float(max(abs(aa[3:]))))
                x=np.r_[pose[:3],np.zeros(3),pose[3:]];rr,rp,pts=g.rig.points(x,g.rotation);pads=g.rig.effectors(pts,g.rig._rots)
                act=[None]*5;permitted=[False]*5
                for s,f in roles:
                    d=g.by_id[s]
                    if d.start-g.spec.attack_lead<=t<=d.end+g.spec.release_tail:act[f]=(d.pitch,g.keyboard[d.pitch]['x'],g.keyboard[d.pitch]['top']);permitted[f]=True
                depths,_=piano._solved_key_depth({g.side:dict(act=[act])},0,{g.side:(x,rr,rp,pts,permitted,pads,pose[:3],[0.]*5)},g.keyboard)
                allowed={g.by_id[s].pitch for s,f in roles if permitted[f]}
                if set(depths)-allowed:failures['forbidden emitted pitch']+=1
                for s,f in active:
                    depth=depths.get(g.by_id[s].pitch,0.);minimum[str(s)]=min(minimum[str(s)],depth)
                    if depth<g.spec.minimum_hold_depth:failures[f'held depth:{s}']+=1
    assert not failures,dict(failures)
    # Exact-rational/integer-partition facts are checked, not merely float counts.
    with localcontext() as ctx:
        ctx.prec=90
        assert all(D(ts[i+1])-D(ts[i])>0 for i in range(len(ts)-1))
    joins=np.array([[np.max(abs(L[1][k]-R[0][k]))for k in range(3)]for L,R in zip(endjets,endjets[1:])])
    # Keep root and joint dimensional diagnostics separate in the new audit.
    root_join=np.zeros(3);joint_join=np.zeros(3)
    for L,R in zip(endjets,endjets[1:]):
        for k in range(3):
            root_join[k]=max(root_join[k],max(abs(L[1][k][:3]-R[0][k][:3])))
            joint_join[k]=max(joint_join[k],max(abs(L[1][k][3:]-R[0][k][3:])))
    m=metrics(c,np.array(g.limits.speed),np.array(g.limits.acceleration))
    result=dict(status='reported',independent_method='endpoint Bernstein controls and de Casteljau',
        native_emitter_pose_evaluations=poses,failures=dict(failures),minimum_held_depths=minimum,
        peak_joint_speed_sampled=peakv,peak_joint_acceleration_sampled=peaka,
        checked_subgrades=sum(checks.values()),continuous_certificate_leafs=leafs,
        source_hashes_checked=len(source),result_sha256=sha(b/'RESULT.json'),candidate_sha256=sha(b/'CANDIDATE.json'),
        sources_sha256=sha(b/'SOURCES.json'),audit_source_sha256=sha(Path(__file__)),
        root_join_discrepancy_by_order=root_join.tolist(),joint_join_discrepancy_by_order=joint_join.tolist(),
        nominal_proxy_horizon=[float(ts[0]),float(ts[-1])],dense_replay_is_certificate=False,
        grace_calibrated=False,full_handoff_certified=False,physical_note_on_certified=False,performance_accepted=False)
    return result,m


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--samples',type=int,default=1025)
    a=p.parse_args()
    if not 257<=a.samples<=4097:raise ValueError('bounded replay density')
    result,m=audit(a.candidate,a.samples)
    a.out.mkdir(parents=True,exist_ok=False);put(a.out/'AUDIT.json',result);put(a.out/'MOTION_METRICS.json',m)
    put(a.out/'AUDIT_SOURCE.json',dict(source=Path(__file__).read_text(),sha256=sha(Path(__file__))))
    print('MOVING_ARRIVAL_INDEPENDENT_AUDIT',json.dumps(result),flush=True)


if __name__=='__main__':main()

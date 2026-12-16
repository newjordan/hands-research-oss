"""Independent exact-Fraction receipt replay and composed-curve hold witnesses.

Does not call the projection or overlay constructor. This audits saved serialized
motions, covers every saved kinematic leaf, and encloses the actual curve at
specific failing duty times (not a constant rounded sample pose).
"""
import argparse
from collections import Counter
from fractions import Fraction as F
import json
from pathlib import Path

import numpy as np

from blockout.rig.interval_contact import ContactIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import sha, put, bounds


def Q(x):
    return F.from_float(float(x))


def controls(c, part, indices):
    h = Q(c['times'][part+1]-c['times'][part])
    out = []
    for j in indices:
        q0,q1,v0,v1,a0,a1=[Q(c[k][i][j]) for k,i in
                         [('coordinates',part),('coordinates',part+1),('velocities',part),
                          ('velocities',part+1),('accelerations',part),('accelerations',part+1)]]
        out.append([q0,q0+h*v0/5,q0+2*h*v0/5+h*h*a0/20,
                    q1-2*h*v1/5+h*h*a1/20,q1-h*v1/5,q1])
    return out,h


def split(row, u):
    levels=[row]
    while len(levels[-1])>1:
        levels.append([(1-u)*a+u*b for a,b in zip(levels[-1],levels[-1][1:])])
    return [x[0] for x in levels],[x[-1] for x in levels[::-1]]


def restrict(row, l, r):
    if l:
        row=split(row,l)[1]
    return split(row,(r-l)/(1-l))[0] if r<1 else row


def diff(row,h):
    return [(len(row)-1)*(b-a)/h for a,b in zip(row,row[1:])]


def margins(q,v,a,limits,j):
    return {f'position_lower:{j}':q-Q(limits[0]), f'position_upper:{j}':Q(limits[1])-q,
            f'speed_lower:{j}':Q(limits[2])+v, f'speed_upper:{j}':Q(limits[2])-v,
            f'acceleration_lower:{j}':Q(limits[3])+a, f'acceleration_upper:{j}':Q(limits[3])-a}


def interval_eval(ci,c,t):
    i=min(len(c['times'])-2,max(0,int(np.searchsorted(c['times'],t,side='right')-1)))
    args=[np.asarray(c[k])[j] for j in (i,i+1) for k in ('coordinates','velocities','accelerations')]
    B=ci.bernstein(*args,c['times'][i+1]-c['times'][i])
    u=(ci.s(t)-ci.s(c['times'][i]))/ci.s(c['times'][i+1]-c['times'][i])
    return [point(ci,row,u) for row in B]


def point(ci,row,u):
    while len(row)>1:
        row=[(1-u)*a+u*b for a,b in zip(row,row[1:])]
    return row[0]


def audit(bundle):
    sources=json.loads((bundle/'SOURCES.json').read_text())
    for p,h in sources.items():
        assert sha(Path(p))==sha(bundle/'sources'/h)==h,p
    protocol=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')
    g=graph_from_protocol(json.loads(protocol.read_text()))
    ci=ContactIntervals(g.rig,g.rotation,g.keyboard)
    rows=json.loads((bundle/'ROWS.json').read_text())
    assert len({r['name'] for r in rows})==len(rows)
    leaves=certleaves=witnessleaves=sites=0
    witnesses=[]; derived=[]; basemotions=set(); unique_digit_proposals=set()
    for row in rows:
        d=bundle/row['name']
        ov=json.loads((d/'OVERLAY.json').read_text())
        basepath=Path(ov['base_candidate'])
        assert sha(basepath)==ov['base_sha256']
        base=json.loads(basepath.read_text()); basemotions.add(ov['base_sha256'])
        unique_digit_proposals.add(json.dumps({k:ov[k]for k in ('indices','times','coordinates','velocities','accelerations')},sort_keys=True))
        assert ov['indices']==list(range(3+g.rig.sl[ov['finger']],3+g.rig.sl[ov['finger']+1]))
        assert ov['times'][0]==base['times'][row['left_knot']]
        assert ov['times'][-1]==base['times'][row['right_knot']]
        for kk,k in ((0,'coordinates'),(1,'velocities'),(2,'accelerations')):
            assert ov[k][0]==[base[k][row['left_knot']][j] for j in ov['indices']]
            assert ov[k][-1]==[base[k][row['right_knot']][j] for j in ov['indices']]
        grades=json.loads((d/'KINEMATICS.json').read_text())
        for part,gr in enumerate(grades):
            B,h=controls(ov,part,range(len(ov['indices'])))
            edge=F(0);counts=Counter()
            for leaf in gr['cells']:
                l,r=Q(leaf['start']),Q(leaf['end'])
                assert l==edge and r>l;edge=r;leaves+=1;counts[leaf['status']]+=r-l
                nets=[]
                for j,b in enumerate(B):
                    b=restrict(b,l,r);v=diff(b,h*(r-l));a=diff(v,h*(r-l))
                    nets.append((b,v,a))
                if leaf['status']=='certified':
                    certleaves+=1
                    for j,(b,v,a) in enumerate(nets):
                        idx=ov['indices'][j]
                        assert min(b)>=Q(g.limits.lower[idx]) and max(b)<=Q(g.limits.upper[idx])
                        assert max(map(abs,v))<=Q(g.limits.speed[idx])
                        assert max(map(abs,a))<=Q(g.limits.acceleration[idx])
                elif leaf['status']=='witnessed_violation':
                    witnessleaves+=1
                    values={}
                    for j,(b,v,a) in enumerate(nets):
                        idx=ov['indices'][j]
                        limits=[getattr(g.limits,k)[idx]for k in ('lower','upper','speed','acceleration')]
                        values.update(margins(*(split(x,F(1,2))[0][-1] for x in (b,v,a)),limits,j+3))
                    assert leaf['failing_margins']
                    for k,bb in leaf['failing_margins'].items():
                        assert Q(bb[0])<=values[k]<=Q(bb[1])<0,(row['name'],k)
                else:
                    assert leaf['status']=='unresolved'
            assert edge==1
            for k in ('certified','witnessed_violation','unresolved'):
                assert counts[k]==Q(gr['partition_fraction'][k])
            assert gr['status']==('witnessed_violation' if counts['witnessed_violation'] else 'unresolved' if counts['unresolved'] else 'certified')
        status='witnessed_violation' if any(x['status']=='witnessed_violation'for x in grades) else 'unresolved' if any(x['status']=='unresolved'for x in grades) else 'certified'
        assert status==row['digit_kinematic_status']
        derived.append(status)
        if status!='certified':
            continue
        # Exact-real interval evaluation of composed overlay, at duty sample times.
        grid=set(np.linspace(ov['times'][0],ov['times'][-1],33))|{ov['times'][1]}
        grid|={float(t)for duty in g.duties for t in (duty.start,duty.end)if ov['times'][0]<=t<=ov['times'][-1]}
        found=False
        for t in sorted(grid):
            active=[(s,f)for s,f in base['roles']if g.by_id[s].start<=t<=g.by_id[s].end]
            if not active:
                continue
            q=interval_eval(ci,base,t); digit=interval_eval(ci,ov,t)
            for j,x in zip(ov['indices'],digit):q[j]=x
            near_black=any(g.piano.is_black(g.by_id[s].pitch)for s,_ in active)
            for sid,f in active:
                pitch=g.by_id[sid].pitch
                pad=ci.pad(q,f)
                mm,_=ci.margins(pad,pitch,g.piano.hitpad(pitch,f,near_black),g.spec.minimum_hold_depth,g.spec.contact_tolerance)
                failing={k:bounds(v)for k,v in mm.items()if v.b<0}
                sites+=1
                if failing:
                    witnesses.append(dict(name=row['name'],time_s=float(t),source=sid,finger=f,
                        status='witnessed_violation',failing_contact_margins_m=failing,
                        scope='exact-real composed polynomial at specified time, no rounded-pose substitution'))
                    found=True;break
            if found:break
        assert found,row['name']
    assert len(derived)==64 and Counter(derived)==Counter(r['digit_kinematic_status']for r in rows)
    assert len(witnesses)==derived.count('certified')
    summary=dict(schema='normal-contact-overlay-independent-audit/v1',status='reported',
        source_bindings=len(sources),source_mismatches=0,rows=len(rows),base_motion_hashes=len(basemotions),
        distinct_serialized_digit_overlays=len(unique_digit_proposals),
        audited_leaves=leaves,certified_leaves_exact_convex_hull_checked=certleaves,
        violating_leaves_exact_witness_checked=witnessleaves,coverage_gaps=0,arithmetic_mismatches=0,
        kinematic_counts=dict(Counter(derived)),held_contact_witness_sites_checked=sites,
        kinematically_certified_rows_rejected_by_interval_contact_witness=len(witnesses),
        interval_contact_witnesses=witnesses,all_64_saved_candidates_rejected=True,
        rejected_family_is_global_impossibility_proof=False,exact_contact_certified=False,
        full_safety_certified=False,performance_accepted=False)
    put(bundle/'INDEPENDENT_AUDIT.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True)
    audit(p.parse_args().bundle)

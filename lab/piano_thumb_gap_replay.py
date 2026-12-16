"""Independent static-gap and pinned-endpoint replay; no optimizer/admission.

Gap arithmetic is rebuilt from absolute local heights with fresh 75-digit
interval operations, rather than ThumbGapIntervals or its centred formula.
Pinned-endpoint speed exclusions use Fraction on serialized binary64 inputs.
UpperKeyIntervals is re-executed, not claimed as an independent surface proof.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from mpmath.ctx_iv import MPIntervalContext

from blockout.rig.interval_upper import UpperKeyIntervals
from blockout.rig.interval_thumb import ThumbIntervals
from lab.piano_pose_slack_trial import graph_from_protocol


PROTOCOL = Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json')


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run(bundle, out):
    if out.exists():
        raise FileExistsError(out)
    sources = json.loads((bundle/'SOURCES.json').read_text())
    for p,h in sources.items():
        if digest(Path(p)) != h or digest(bundle/'sources'/h) != h:
            raise ValueError(f'stale binding: {p}')
    c,r,grades = [json.loads((bundle/p).read_text()) for p in (
        'CANDIDATE.json','RESULT.json','GAP_GRADES.json')]
    base = json.loads(Path(c['source_base']).read_text())
    ov = json.loads(Path(c['source_overlay']).read_text())
    g = graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ch = g.rig.chains[0]
    iv = MPIntervalContext(); iv.dps=75
    s = lambda x:iv.mpf(float(x))
    array = lambda x:iv.matrix(np.asarray(x,float).tolist())
    R,H = g.rig.bases(g.rotation,np.zeros(3))[0]

    def reconstructed_gap(q):
        W=array(R); k=0
        for i,bone in enumerate(ch.bones):
            W=W*array(ch.rel[i])
            for d in [d for d in ch.dofs if d[0]==bone]:
                x,y,z=map(float,d[2]); K=array([[0,-z,y],[z,0,-x],[-y,x,0]])
                W=W*(iv.eye(3)+iv.sin(s(q[k]))*K+(1-iv.cos(s(q[k])))*(K*K))
                k+=1
        # Deliberately use absolute heights, unlike the trial's vector-centred
        # softmean. Scalar exponential shifting is an exact identity.
        Z=[]
        angles=np.linspace(-math.acos(.15),math.acos(.15),9)
        for u in (.55,.7,.85,1.):
            w,zp,zm=map(s,ch._sect_at(2,min(u,.95)))
            for sn,cs in zip(np.sin(angles),np.cos(angles)):
                Z.append(W[2,1]*s(ch.L[2])*s(u)+W[2,2]*(zp-zm)/2
                    +W[2,0]*s(sn)*w+W[2,2]*s(cs)*(zp+zm)/2*s(ch.palm_sign[2]))
        shift=min(z.a for z in Z)
        weights=[iv.exp(-(z-shift)/s(.0015)) for z in Z]
        pad=sum(w*z for w,z in zip(weights,Z))/sum(weights)
        lows=[]
        for u in (.2,.5,.8,1.):
            w,zp,zm=map(s,ch._sect_at(2,min(u,.95)))
            lows.append(W[2,1]*s(ch.L[2])*s(u)+W[2,2]*(zp-zm)/2
                -iv.sqrt((W[2,0]*w)**2+(W[2,2]*(zp+zm)/2)**2))
        return pad-iv.mpf([min(x.a for x in lows),min(x.b for x in lows)])

    def contains(bounds,value):
        return s(bounds[0]).b <= value.a and value.b <= s(bounds[1]).a

    q=np.asarray(c['coordinates'],float)
    old=np.asarray(ov['coordinates'][1],float)
    new=q[ov['indices']]
    for angles,name in ((old,'old_gap_m'),(new,'new_gap_m')):
        if not contains(r[name],reconstructed_gap(angles)):
            raise ValueError('gap containment mismatch: '+name)
    if not r['old_gap_m'][0] > g.spec.environment_tolerance > r['new_gap_m'][1]:
        raise ValueError('no gap counterexample')
    if grades['original_pose_box']['status']!='certified' or grades['new_pose_box']['status']!='unresolved':
        raise ValueError('unresolved grade was relabeled')

    # Native implementation parity is diagnostic; exact interval containment is
    # not required for differently rounded native code. Record errors explicitly.
    native_errors=[]
    for angles,reference in ((old,r['old_gap_m']),(new,r['new_gap_m'])):
        P,W=ch.fk(R,H,angles)
        v=ch.effector(P,W)[2]-min(z[3] for z in ch.samples(P,W) if z[0]==2)
        native_errors.append(float(v-(reference[0]+reference[1])/2))

    ci=UpperKeyIntervals(g.rig,g.rotation,g.keyboard,g.piano,dps=75)
    coords=[ci.s(x) for x in q]
    coords[2]=ci.iv.mpf(c['wrist_height_bracket_m'])
    ci.allowed=(None,)*5
    margins=ci.margins(coords,0,g.spec.environment_tolerance)
    if set(margins)!=set(r['no_permission_thumb_envelope_margins_m']):
        raise ValueError('section coverage mismatch')
    for name,value in margins.items():
        if value.a<=0 or not contains(r['no_permission_thumb_envelope_margins_m'][name],value):
            raise ValueError('section margin mismatch: '+name)
    signs=[]
    for z in c['wrist_height_bracket_m']:
        p=[ci.s(x) for x in q];p[2]=ci.s(z)
        signs.append(ci.pad(p,0)[2])
    if not signs[0].b < 0 < signs[1].a:
        raise ValueError('missing height-root signs')
    # Reversing a bracket must fail the oriented sign gate.
    reversed_rejected=not (signs[1].b<0<signs[0].a)
    facing=ThumbIntervals(g.rig,g.rotation,g.keyboard,dps=75).margin(coords)
    if facing.a<=0 or not contains(r['facing_margin'],facing):
        raise ValueError('facing mismatch')
    if not all(lo<=x<=hi for lo,x,hi in zip(g.limits.lower,q,g.limits.upper)):
        raise ValueError('illegal static coordinate')

    # Exact endpoint exclusion, independent of every interval/trajectory helper.
    F=Fraction.from_float
    held=np.asarray(base['coordinates'][2],float)
    dt=F(float(base['times'][2]))-F(float(ov['times'][1]))
    if dt<=0:raise ValueError('nonpositive endpoint clock')
    rate=[abs(F(float(b))-F(float(a)))/dt for a,b in zip(q,held)]
    expected={i for i,(v,lim) in enumerate(zip(rate,g.limits.speed)) if v>F(float(lim))}
    got={x['channel'] for x in r['held_endpoint_speed_violations']}
    if got!=expected or len(got)!=len(r['held_endpoint_speed_violations']):
        raise ValueError('missing/duplicate endpoint exclusions')
    for row in r['held_endpoint_speed_violations']:
        lo,hi=map(F,row['minimum_required_mean_speed'])
        if not lo<=rate[row['channel']]<=hi:raise ValueError('speed arithmetic mismatch')
    minimum=max(abs(F(float(b))-F(float(a)))/F(float(lim)) for a,b,lim in zip(q,held,g.limits.speed))
    lo,hi=map(F,r['held_endpoint_minimum_duration_from_speed_s'])
    if not lo<=minimum<=hi or not expected:raise ValueError('duration mismatch')

    rr,rp,pads,samples,clear=g._geometry(q)
    native=np.asarray(g.piano._key_env({},[False]*5,rig=g.rig,pressing_keys=[None]*5)(samples,rr,rp))
    reasons=g.geometry_reasons(np.nextafter(ov['times'][1],-np.inf),q,[])
    if reasons or native.max()>g.spec.environment_tolerance:
        raise ValueError('native static diagnostic rejected')
    result=dict(schema='static-thumb-gap-replay/v1',status='reported',
        source_bindings_checked=2*len(sources),source_mismatches=0,
        independently_reconstructed_point_gaps=2,gap_containment_mismatches=0,
        native_gap_minus_exact_interval_midpoint_m=native_errors,
        upper_surface_reexecuted_section_margins=len(margins),section_containment_mismatches=0,
        height_signs_checked=2,reversed_bracket_controls_rejected=int(reversed_rejected),
        exact_fraction_endpoint_exclusions=len(expected),endpoint_arithmetic_mismatches=0,
        native_static_geometry_reasons=list(reasons),native_whole_envelope_residual_m=float(native.max()),
        production_changes=False,trajectory_safety_certified=False,performance_accepted=False)
    out.mkdir(parents=True)
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    inputs=[Path(__file__),bundle/'SOURCES.json',bundle/'CANDIDATE.json',bundle/'RESULT.json',bundle/'GAP_GRADES.json']
    (out/'SOURCES.json').write_text(json.dumps({str(p):digest(p) for p in inputs},indent=2)+'\n')
    (out/'sources').mkdir()
    for p in inputs:(out/'sources'/digest(p)).write_bytes(p.read_bytes())
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();run(a.bundle,a.out)

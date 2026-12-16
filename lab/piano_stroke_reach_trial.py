"""Measured conditional rest-entry stroke reachability; emits NO accepted motion."""
import argparse
from dataclasses import asdict
from fractions import Fraction
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from blockout.rig.interval_stroke_reach import StrokeReachIntervals
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_normal_contact_trial import put, sha, bounds

PRIOR=Path('artifacts/realism/piano_thumb_gap_20261016_iteration39_v3')


def run(out):
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    sources=json.loads((PRIOR/'SOURCES.json').read_text())
    for p,h in sources.items():
        if sha(Path(p))!=h or sha(PRIOR/'sources'/h)!=h:
            raise ValueError('stale prior source: '+p)
    c=json.loads((PRIOR/'CANDIDATE.json').read_text())
    q=np.array(c['coordinates'],float)
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    ci=StrokeReachIntervals(g.rig,g.rotation,g.keyboard,dps=55)
    duty=g.by_id[15]
    permission=float(duty.start-g.spec.attack_lead)
    # This rounded-up duration encloses the exact difference of represented
    # permission/onset times, so excluding its larger tube excludes the actual one.
    exact=Fraction(duty.start)-Fraction(permission)
    horizon=math.nextafter(float(exact),math.inf)
    hitpad=g.piano.hitpad(duty.pitch,0,False)
    policy=dict(pitch=duty.pitch,hitpad=hitpad,minimum_depth=g.spec.minimum_hold_depth,
                contact_tolerance=g.spec.contact_tolerance)
    put(out/'INPUT.json',dict(prior=str(PRIOR),reference=q.tolist(),limits=asdict(g.limits),
        policy=policy,onset=duty.start,permission=permission,horizon=horizon,
        exact_horizon=[exact.numerator,exact.denominator],rotation=g.rotation.tolist(),
        initial_velocity_zero_is_hypothesis_not_established=True))
    grades={}
    for name,T,end_rest,cells,depth in (
            ('actual_rest_rest',horizon,True,8191,36),
            ('rest_rest_36ms',.036,True,8191,36),
            ('rest_rest_40ms',.040,True,511,22),
            ('actual_rest_free',horizon,False,511,22)):
        grade=ci.classify(q,T,limits=g.limits,end_rest=end_rest,
                         max_cells=cells,max_depth=depth,**policy)
        grades[name]=grade
        put(out/(name+'.json'),grade)
        print(name,grade['status'],grade['evaluated_cells'],grade['excluded_leaves'],
              grade['unresolved_leaves'],flush=True)
    # A coupled endpoint optimizer is a proposal generator, never the exclusion
    # oracle. It helps separate kinematic capacity from geometric contact.
    ch=g.rig.chains[0];R,H=g.rig.bases(g.rotation,np.zeros(3))[0]
    def pad(angles):
        return ch.effector(*ch.fk(R,H,angles))+q[:3]
    proposals=[]
    for name,T,end_rest in [('actual_rest_rest',horizon,True),
                            ('rest_rest_40ms',.040,True),
                            ('actual_rest_free',horizon,False)]:
        rad=[float(ci.displacement(g.limits.speed[j],g.limits.acceleration[j],T,end_rest).b)
             for j in range(7)]
        lo=np.maximum(ch.lo,q[3:7]-rad[3:]);hi=np.minimum(ch.hi,q[3:7]+rad[3:])
        def f(a):
            p=pad(a)
            k=g.keyboard[duty.pitch];slope=g.spec.minimum_hold_depth*.01/k['l']
            return p[2]+g.spec.minimum_hold_depth*.01*(k['y0']+k['l']-p[1])/k['l']-rad[2]*math.hypot(1,slope)
        opt=minimize(f,q[3:7],method='SLSQP',bounds=list(zip(lo,hi)),
                     options=dict(ftol=1e-14,maxiter=200))
        # Minimal required wrist offset is in the z/y contact plane. The root
        # tube's sphere is respected by this displacement. All channels use the
        # same scalar profile; acceleration-jump paths are not grace claims.
        a=opt.x;p=pad(a);k=g.keyboard[duty.pitch]
        slope=g.spec.minimum_hold_depth*.01/k['l']
        required=p[2]+g.spec.minimum_hold_depth*.01*(k['y0']+k['l']-p[1])/k['l']
        delta=np.array([0.,slope,-1.])*required/(1+slope*slope)
        target=q.copy();target[3:7]=a;target[:3]+=delta
        native_pad=pad(a)+delta
        m,oc=ci.margins(ci.pad([ci.s(x) for x in target],0),**policy)
        proposals.append(dict(name=name,duration=T,end_rest=end_rest,
            optimizer_success=bool(opt.success),optimizer_necessary_residual_m=float(opt.fun),
            angles=a.tolist(),target_coordinates=target.tolist(),wrist_delta_m=delta.tolist(),
            root_displacement_m=float(np.linalg.norm(delta)),root_capacity_m=rad[2],
            native_pad_m=native_pad.tolist(),endpoint_margins_m={k:bounds(v) for k,v in m.items()},
            endpoint_occlusion_disjoint=[bool(x) for x,_ in oc],
            native_geometry=g.geometry_reasons(duty.start,target,[(15,0)],[(15,0)]),
            diagnostic_only=True,trajectory_certified=False))
    put(out/'PROPOSALS.json',proposals)
    # Bind prior snapshots, current implementation and every model source. This
    # is a current frozen-model binding, not retrospective host-state identity.
    paths=set(sources)
    paths.update([str(PROTOCOL),str(PRIOR/'CANDIDATE.json'),str(PRIOR/'RESULT.json')])
    paths.update(str(p) for p in Path('blockout').rglob('*.py') if p.is_file())
    paths.update(str(p) for p in Path('blockout/hand_model').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    paths.update(str(p) for p in Path('lab').glob('piano_*.py'))
    paths.add(__file__ if not Path(__file__).is_absolute() else str(Path(__file__).relative_to(Path.cwd())))
    (out/'sources').mkdir()
    manifest={}
    for name in sorted(paths):
        p=Path(name);h=sha(p);manifest[name]=h
        dest=out/'sources'/h
        if not dest.exists():dest.write_bytes(p.read_bytes())
    put(out/'SOURCES.json',manifest)
    result=dict(schema='thumb-stroke-reach-research/v1',
        grades={name:dict(status=x['status'],evaluated_cells=x['evaluated_cells'],
            excluded_leaves=x['excluded_leaves'],unresolved_leaves=x['unresolved_leaves'])
            for name,x in grades.items()},
        permission=permission,onset=duty.start,horizon_upper_s=horizon,
        source_bindings=len(manifest),new_held_pose_permitted=True,
        static_entry_velocity_not_observed=True,performance_accepted=False,
        conditional_infeasibility_only=True)
    put(out/'RESULT.json',result)
    print(json.dumps(result,indent=2),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True)
    run(ap.parse_args().out)

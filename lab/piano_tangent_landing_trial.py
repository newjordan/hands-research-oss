"""Source-bound tangent-entry/coordinate-rest endpoint exclusion experiment."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

from blockout.rig.interval_tangent_landing import TangentLandingIntervals
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_contact_pose_trial import PROTOCOL
from lab.piano_normal_contact_trial import bounds

PRIOR=Path('artifacts/realism/piano_thumb_gap_20261016_iteration39_v3/CANDIDATE.json')

def save(p,d):
    p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')

def run(out):
    out.mkdir(parents=True,exist_ok=False)
    g=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    prior=json.loads(PRIOR.read_text());q=np.array(prior['coordinates'])
    duty=g.by_id[15];permission=duty.start-g.spec.attack_lead
    horizon=np.nextafter(duty.start-permission,np.inf)
    ci=TangentLandingIntervals(g.rig,g.rotation,g.keyboard,dps=55)
    policy=dict(pitch=duty.pitch,hitpad=g.piano.hitpad(duty.pitch,0,False),minimum_depth=g.spec.minimum_hold_depth)
    save(out/'INPUT.json',dict(prior=str(PRIOR),reference=q.tolist(),rotation=np.asarray(g.rotation).tolist(),
         policy=policy,onset=duty.start,permission=permission,horizon=horizon,
         limits={k:list(getattr(g.limits,k)) for k in ('lower','upper','speed','acceleration')},
         root_acceleration=g.limits.root_acceleration,zero_initial_normal_speed_is_hypothesis=True,
         incoming_coordinate_velocity_is_free=True,terminal_coordinate_rest_is_hypothesis=True))
    grades={}
    for name,T,cap,budget in [('actual30_tangent_rest',horizon,1e-10,4095),
                              ('actual30_normal_speed_100mms',horizon,.1,255),
                              ('counterfactual40_tangent_rest',.04,1e-10,255)]:
        d=ci.classify_tangent_rest(q,T,**policy,limits=g.limits,
                 normal_speed_cap=cap,max_cells=budget,max_depth=28)
        d.update(duration=T,policy=policy,limits_from='INPUT.json')
        save(out/(name+'.json'),d)
        grades[name]={k:d[k] for k in ('status','evaluated_cells','excluded_leaves','unresolved_leaves')}
        print(name,grades[name],flush=True)
    # Diagnostic-only global-search proposal for the nonlinear remainder, not
    # accepted proof of an optimum. Use fixed native Chain.effector exactly.
    actual=json.loads((out/'actual30_tangent_rest.json').read_text())
    ch=g.rig.chains[0];R,H=g.rig.bases(g.rotation,q[:3])[0]
    pad=lambda a:ch.effector(*ch.fk(R,H,a))[2]
    J=np.array([sum(bounds(ci.iv.make_mpf(tuple(map(tuple,x)))))/2 for x in actual['gradient_exact']])
    lo=np.maximum(ch.lo,q[3:7]-.5*200*horizon*horizon)
    hi=np.minimum(ch.hi,q[3:7]+.5*200*horizon*horizon)
    remainder=lambda a:pad(q[3:7])+J@(a-q[3:7])-pad(a)
    opt=differential_evolution(lambda a:-remainder(a),list(zip(lo,hi)),seed=40,
                  popsize=8,maxiter=60,tol=1e-8,polish=True,workers=1)
    save(out/'DIAGNOSTIC.json',dict(remainder_m=float(remainder(opt.x)),angles=opt.x.tolist(),
           optimizer_success=bool(opt.success),proof=False))
    paths=set(Path('blockout').rglob('*.py'))|set(Path('lab').glob('*.py'))
    paths|={Path('blockout/hand_model')/n for n in ('mpfb_hands.json','skeleton.json','skin_bind.npz','mpfb_hands.blend')}
    paths|={PRIOR,PROTOCOL}
    sources={};(out/'sources').mkdir()
    for p in sorted(paths):
        if not p.is_file():continue
        data=p.read_bytes();h=hashlib.sha256(data).hexdigest();sources[str(p)]=h
        blob=out/'sources'/h
        if not blob.exists():blob.write_bytes(data)
    save(out/'SOURCES.json',sources)
    save(out/'RESULT.json',dict(schema='tangent-rest-research/v1',grades=grades,
              source_bindings=len(sources),incoming_coordinate_rest_required=False,
              endpoint_coordinate_rest_required=True,performance_accepted=False))
    print(json.dumps(grades),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    run(p.parse_args().out)

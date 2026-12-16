"""Bounded pose-slack/smoothing homotopy, diagnostic proposals only.

Open joint-bound slack by moving near-bound coordinates into their anatomical
box at every knot, then mix internal derivatives toward fixed-pose minimum jerk.
Optional constant wrist y/z translations. Original trajectory is never edited.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Duty, Limits
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig_qa import key_surface, pad_on_key
from lab.piano_context_preparation_audit import value, differentiate, scalar_extrema, vector_peak
from lab.piano_interval_contact_trial import coefficients, digest


def graph_from_protocol(proto):
    if os.environ.get('HAND_SCALE') != proto['hand_scale']:
        raise ValueError('frozen scale required')
    g = NativeMatrix.__new__(NativeMatrix)
    g.piano, g.spec, g.side = piano, NativeSpec(**proto['spec']), proto['side']
    g.rig = HandRig(g.side)
    g.keyboard = {k['pitch']: k for k in piano.keyboard()}
    frame = piano.hand_frame_from_plan(1 if g.side == 'R' else -1, 0., 0., 0.)
    g.rotation, _ = g.rig.root_from_hand_frame(frame, np.zeros(3))
    g.duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                     for r in proto['source_records'] if r['source_id'] in proto['selected_source_ids'])
    g.by_id = {d.source_id: d for d in g.duties}
    n = len(g.rig.lo)
    g.limits = Limits(tuple(np.r_[[-1., -.25, -.03], g.rig.lo]),
        tuple(np.r_[[1.5, .10, .18], g.rig.hi]),
        (g.spec.wrist_speed,)*3+(g.spec.joint_speed,)*n,
        (g.spec.wrist_acceleration,)*3+(g.spec.joint_acceleration,)*n,
        g.spec.wrist_speed, g.spec.wrist_acceleration)
    return g


def grade(g, q, v, a, ts, roles, samples):
    """Independent power extrema plus finite native geometry, no all-time admission."""
    lo, hi = np.asarray(g.limits.lower), np.asarray(g.limits.upper)
    speed, acc = np.asarray(g.limits.speed), np.asarray(g.limits.acceleration)
    result = dict(position_margin=float('inf'), speed_utilization=0., acceleration_utilization=0.,
                  wrist_speed_utilization=0., wrist_acceleration_utilization=0.,
                  minimum_held_margin=float('inf'), minimum_bed_margin=float('inf'),
                  maximum_environment_residual=0., failures={}, dimensionless_jerk=0., sites=0)
    detail, failures = [], Counter()
    duration = ts[-1]-ts[0]
    for s, h in enumerate(np.diff(ts)):
        c = coefficients(q[s], v[s], a[s], q[s+1], v[s+1], a[s+1], h)
        low, high, _ = scalar_extrema(c)
        result['position_margin'] = min(result['position_margin'], float(np.min(np.minimum(low-lo, hi-high))))
        for k, limit, name in ((1, speed, 'speed'), (2, acc, 'acceleration')):
            d = differentiate(c, k)/h**k
            low, high, _ = scalar_extrema(d)
            result[name+'_utilization'] = max(result[name+'_utilization'], float(np.max(np.maximum(abs(low), abs(high))/limit)))
            vector_limit = g.limits.root_speed if k == 1 else g.limits.root_acceleration
            result['wrist_'+name+'_utilization'] = max(result['wrist_'+name+'_utilization'], vector_peak(d)/vector_limit)
        jerk = differentiate(c, 3)/h**3
        nodes, weights = np.polynomial.legendre.leggauss(3)
        for u, w in zip((nodes+1)/2, weights/2):
            result['dimensionless_jerk'] += float(w*h*duration**5*np.sum((value(jerk, u)/(hi-lo))**2))
        events = [z for d in g.duties for t in (d.start, d.end, d.start-g.spec.attack_lead, d.end+g.spec.release_tail)
                  for z in (np.nextafter(t, -np.inf), t, np.nextafter(t, np.inf))]
        fractions = sorted(set(np.linspace(0., 1., samples)) | {(t-ts[s])/h for t in events if ts[s] < t < ts[s+1]})
        minheld = dict(value=float('inf'))
        for u in fractions:
            t = ts[s] if u == 0 else ts[s+1] if u == 1 else ts[s]+u*h
            pose = value(c, u)
            active = tuple((sid, f) for sid, f in roles if g.by_id[sid].start <= t < g.by_id[sid].end)
            reasons = g.geometry_reasons(t, pose, active, roles)
            failures.update(reasons)
            rr, rp, pads, sections, _ = g._geometry(pose)
            allowed = {f: [g.by_id[sid].pitch for sid, j in roles if j == f and
                       g.by_id[sid].start-g.spec.attack_lead <= t <= g.by_id[sid].end+g.spec.release_tail] for f in range(5)}
            depth, keys = {}, [None]*5
            for f, pad in enumerate(pads):
                own = [p for p in allowed[f] if pad_on_key(pad, g.keyboard[p], g.keyboard)]
                if own:
                    p = min(own, key=lambda p: abs(pad[0]-g.keyboard[p]['x']))
                    k = g.keyboard[p]
                    depth[p] = float(np.clip((k['top']-pad[2])/max(k['top']-key_surface(k,pad[1],1.),1e-9),0,1))
                    keys[f] = p
            residual = np.asarray(piano._key_env(depth, [p is not None for p in keys], rig=g.rig, pressing_keys=keys)(sections,rr,rp))
            result['maximum_environment_residual'] = max(result['maximum_environment_residual'],float(max(residual)))
            for sid, f in roles:
                d = g.by_id[sid]
                # Closed end tests departing contact as a separate left-limit duty.
                if d.start <= t <= d.end:
                    pad, k = pads[f], g.keyboard[d.pitch]
                    ylo, yhi = piano.hitpad(d.pitch, f, False)
                    margins = [k['w']/2-k['gap']-abs(pad[0]-k['x'])+.00001,
                        pad[1]-ylo, yhi-pad[1],
                        pad[2]-(key_surface(k,pad[1],1.)-g.spec.contact_tolerance),
                        key_surface(k,pad[1],g.spec.minimum_hold_depth)-pad[2]]
                    m = float(min(margins))
                    if m < minheld['value']:minheld=dict(value=m, time=float(t), source=sid, digit=f, component=int(np.argmin(margins)))
                    result['minimum_held_margin']=min(result['minimum_held_margin'],m)
            result['sites'] += 1
        detail.append(dict(segment=s,minimum_contact=minheld))
    result['failures']=dict(failures)
    result['segments']=detail
    result.pop('minimum_bed_margin')
    result['sampled_hard_gates_clear'] = bool(not failures and result['minimum_held_margin']>=0. and result['position_margin']>=-1e-10 and
        max(result[k] for k in ('speed_utilization','acceleration_utilization','wrist_speed_utilization','wrist_acceleration_utilization'))<=1.+1e-10)
    result['continuous_geometry_certified']=False
    return result


def run(seed, jerk_root, out, stage='initial'):
    out.mkdir(parents=True,exist_ok=False)
    proto=json.loads((seed/'PROTOCOL.json').read_text());patch=json.loads((seed/'PATCH.json').read_text())
    jpatch=json.loads((jerk_root/'PATCH.json').read_text())
    g=graph_from_protocol(proto)
    q,v,a,ts=[np.asarray(patch[k],float) for k in ('coordinates','velocities','accelerations','times')]
    jv,ja=[np.asarray(jpatch[k],float) for k in ('velocities','accelerations')]
    np.testing.assert_array_equal(q,jpatch['coordinates']);np.testing.assert_array_equal(ts,jpatch['times'])
    roles=tuple(map(tuple,patch['roles']))
    sources=[seed/'PATCH.json',seed/'PROTOCOL.json',jerk_root/'PATCH.json',Path(__file__),
             Path('lab/piano_context_preparation_audit.py'),Path('blockout/rig/piano_potential.py'),
             Path('blockout/rig/hand.py'),Path('blockout/piano.py'),Path('blockout/rig_qa.py')]
    hashes={str(p):digest(p) for p in sources}
    (out/'source_snapshot').mkdir()
    for p,h in hashes.items():(out/'source_snapshot'/h).write_bytes(Path(p).read_bytes())
    baseline=grade(g,q,v,a,ts,roles,65)
    lo,hi=np.asarray(g.limits.lower),np.asarray(g.limits.upper)
    near_lower=np.min(q-lo,axis=0)<1e-6;near_upper=np.min(hi-q,axis=0)<1e-6
    near_lower[:3]=False;near_upper[:3]=False
    trials=[];started=time.perf_counter()
    # Pose-aware interior moves are separate from fixed-pose derivative continuation.
    choices = [(0.,0.,0.,0.),(1e-4,0.,0.,0.),(1e-4,0.,2e-5,0.),
               (1e-4,1e-5,2e-5,0.),(1e-4,-1e-5,2e-5,0.),
               (1e-4,0.,2e-5,.001),(1e-3,0.,2e-5,.01),
               (1e-3,1e-4,2e-5,.01),(1e-3,-1e-4,2e-5,.01)]
    if stage == 'refine':
        choices = [(slack,-.1*slack,dz,alpha)
                   for slack,dz in ((.001,.00002),(.001,.00005),(.003,.00005),(.005,.00005))
                   for alpha in (.02,.05,.1)]
    for slack,dy,dz,alpha in choices:
        offset=slack*(near_lower.astype(float)-near_upper.astype(float));offset[1:3]=dy,dz
        qq=q+offset;vv=v+alpha*(jv-v);aa=a+alpha*(ja-a)
        trial=grade(g,qq,vv,aa,ts,roles,65)
        trial.update(slack=slack,wrist_y=dy,wrist_z=dz,alpha=alpha,offset=offset.tolist())
        trials.append(trial)
        print({k:trial[k] for k in ('slack','wrist_y','wrist_z','alpha','sampled_hard_gates_clear','position_margin','minimum_held_margin','maximum_environment_residual','failures')},flush=True)
    result=dict(schema='piano-pose-slack-trial/v1',status='reported',baseline=baseline,trials=trials,
                input_hashes=hashes,near_lower=np.flatnonzero(near_lower).tolist(),near_upper=np.flatnonzero(near_upper).tolist(),
                elapsed=time.perf_counter()-started,performance_accepted=False,production_motion_changed=False)
    passing=[t for t in trials if t['sampled_hard_gates_clear']]
    if passing:
        chosen=min(passing,key=lambda t:t['dimensionless_jerk'])
        copy=dict(patch)
        copy.update(coordinates=(q+np.asarray(chosen['offset'])).tolist(),
                    velocities=(v+chosen['alpha']*(jv-v)).tolist(),
                    accelerations=(a+chosen['alpha']*(ja-a)).tolist())
        (out/'PATCH.json').write_text(json.dumps(copy,indent=2)+'\n')
        (out/'PROTOCOL.json').write_text(json.dumps(proto,indent=2)+'\n')
        result['selected_trial']=trials.index(chosen)
    assert all(digest(p)==h for p,h in hashes.items())
    (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',type=Path,default=Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits'))
    p.add_argument('--jerk-root',type=Path,default=Path('artifacts/realism/piano_jerk_ablation_20261015_fixed_poses'))
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--stage',choices=('initial','refine'),default='initial')
    args=p.parse_args();run(args.seed,args.jerk_root,args.out,args.stage)

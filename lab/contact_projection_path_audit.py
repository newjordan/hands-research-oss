"""Reconnect projected knots without altering endpoints or the wrist path.

Compare linear anatomical predictor, quadratic bubble corrections, and C2
sextic bubble corrections. None is a continuous collision/comfort certificate.
The original note gates/owners, real timestamps and normal anatomy are retained.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_frame
from blockout.rig.skin_contact import pose_vector
from blockout.skin import Skin
from blockout.skin_action import skin_key_action
from blockout.skin_contacts import triangle_key_support
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.mesh_self import quad_self_intersections
from lab.skin_audit import hand_audit, quad_triangles
from lab.skin_action_trial import original_duties, original_releases
from lab.contact_feasibility_trial import save, sha
from lab.root_contact_trial import encode


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--initial', type=Path, required=True)
    p.add_argument('--projection', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--mode', choices=['linear', 'quadratic', 'sextic'], required=True)
    p.add_argument('--substeps', type=int, default=8)
    args = p.parse_args()
    if args.substeps < 2 or args.substeps % 2:
        p.error('Even substeps >=2 required for exact midpoints')
    source = json.loads(args.source.read_text())
    initial = json.loads(args.initial.read_text())
    for k in ('hand_scale', 'start', 'speed', 'fps', 'keyboard', 'key_action_ledger'):
        if source.get(k) != initial.get(k):
            raise ValueError(f'Frozen source mismatch: {k}')
    args.out.mkdir(parents=True, exist_ok=False)
    rig = HandRig('R'); skin = Skin('R', scale=.7284)
    if initial['hand_scale'] != .7284:
        raise ValueError('Normal anatomy required')
    op, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    diagonals = [np.concatenate([faces[:, [0,1,2]], faces[:, [0,2,3]]]),
                 np.concatenate([faces[:, [0,1,3]], faces[:, [1,2,3]]])]
    weights = np.asarray(op @ skin.weights)
    distal = {d: np.flatnonzero(weights[:, skin.bone_index[f'finger{d}-3']] > .2) for d in range(1,6)}
    local = {}
    for d, ids in distal.items():
        mapping = np.full(len(weights), -1, dtype=int); mapping[ids] = np.arange(len(ids))
        local[d] = mapping[np.concatenate([t[np.isin(t,ids).all(1)] for t in diagonals])]
    projected = json.loads((args.projection/'report.json').read_text())
    if [r['pair'] for r in projected['records']] != [[41,42],[42,43],[43,44]]:
        raise ValueError('This lab-only reconnection is defined only for frozen pairs41-43')
    if any(r['fraction']!=.5 for r in projected['records']):
        raise ValueError('Exact midpoint corrections required')
    corrections = {}
    for record in projected['records']:
        i = record['pair'][0]
        if not record['accepted']:
            raise ValueError('Do not reconnect rejected knots')
        knot = json.loads((args.projection/f'pair{i}.frame.json').read_text())
        predictor = interpolate_frame(initial['frames'][i], initial['frames'][i+1], .5, {'R':rig})
        if knot['hands']['R']['root'] != predictor['hands']['R']['root']:
            raise ValueError('Knot changed fixed root')
        corrections[i] = pose_vector(rig,knot['hands']['R'])[6:] - pose_vector(rig,predictor['hands']['R'])[6:]
    frames=[]; rows=[]; provenance={str(f):sha(f) for f in [args.source,args.initial,
        args.projection/'report.json',Path(__file__)]}
    sites=[(i,j/args.substeps) for i in range(40,45) for j in range(args.substeps)]+[(45,0.)]
    for i,fraction in sites:
        if fraction == 0.:
            frame=copy.deepcopy(initial['frames'][i])
        else:
            a,b=initial['frames'][i:i+2]
            frame=interpolate_frame(a,b,fraction,{'R':rig})
            if args.mode != 'linear' and i in corrections:
                factor = 4*fraction*(1-fraction) if args.mode=='quadratic' else 64*fraction**3*(1-fraction)**3
                hand=frame['hands']['R'];x=pose_vector(rig,hand)
                x[6:] += factor*corrections[i]
                if np.any(x[6:]<rig.lo-1e-8) or np.any(x[6:]>rig.hi+1e-8):
                    raise ValueError('Correction leaves anatomical bounds')
                root=copy.deepcopy(hand['root'])
                frame['hands']['R']=encode(rig,x,np.asarray(root['rot']),hand,
                    np.asarray(frame['body']['shoulders']['R']),np.asarray(hand['elbow']))
                if frame['hands']['R']['root'] != root:
                    raise ValueError('Correction changed fixed root')
        hand=frame['hands']['R'];vertices=op@skin.from_frame(hand)
        duties=original_duties(source,frame,'R');releases=original_releases(source,frame,'R')
        depths={int(k):v for k,v in frame['keys'].items()}; actions={};stable=False
        release_pitches={d['pitch'] for d in releases}
        assigned={int(p):d for d,p in enumerate(hand['assigned_keys'],1) if p is not None}
        for _ in range(4):
            old=depths.copy()
            for pitch in sorted(set(assigned)|release_pitches):
                full=pitch in release_pitches
                ids=vertices if full else vertices[distal[assigned[pitch]]]
                triangles=np.concatenate(diagonals) if full else local[assigned[pitch]]
                action=skin_key_action(ids,lambda depth,p=pitch:scene_from_animation(initial,
                    dict(frame,keys={str(k):v for k,v in {**depths,p:depth}.items()}),music_desk=True),
                    pitch,triangles=triangles)
                depths[pitch]=action.depth;actions[pitch]=action
            if max((abs(v-old.get(k,0.))for k,v in depths.items()),default=0.)<1e-8:
                stable=True;break
        frame['keys']={str(k):v for k,v in depths.items()}
        scene=scene_from_animation(initial,frame,music_desk=True)
        instrument=hand_audit(vertices,quad_triangles(faces),scene)
        self_audit=quad_self_intersections(vertices,faces)
        obligations=[]
        for role,records in [('held',duties),('release',releases)]:
            for d in records:
                act=actions.get(d['pitch']);owned=d['assigned'] if role=='held' else d['digit'] in range(1,6)
                support=[triangle_key_support(vertices,t,distal[d['digit']],d['pitch'],scene)['supported']
                    for t in diagonals] if owned else [False,False]
                fulfilled=bool(owned and act is not None and ((act.supported and all(support) and act.depth>=.9)
                    if role=='held' else (act.depth<=.1 and act.reason in ('released','rest contact',
                        'outside finite exposed top','skin-derived contact'))))
                obligations.append(dict(role=role,**d,depth=None if act is None else act.depth,
                    reason=None if act is None else act.reason,supported_both=all(support),fulfilled=fulfilled))
        clear=bool(obligations and stable and all(d['fulfilled']for d in obligations) and
            instrument['instrument_clear'] and self_audit['surface_intersection_clear'] and
            all(a.reason!='overtravel below key stop'for a in actions.values()))
        rows.append(dict(native_index=i,fraction=fraction,t=frame['t'],sampled_action_clear=clear,
            hinge_fixed_point_stable=stable,instrument=instrument,
            self_intersections=self_audit['unexpected_surface_intersections'],obligations=obligations))
        frames.append(frame)
        print(json.dumps(dict(native_index=i,fraction=fraction,clear=clear,
            penetration_mm=instrument['maximum_penetration_mm'],triangles=instrument['triangle_intersections'])),flush=True)
    q=np.array([pose_vector(rig,f['hands']['R'])for f in frames]);dt=np.diff([f['t']for f in frames])
    if not np.allclose(dt,dt[0],rtol=0,atol=1e-12):raise ValueError('Uniform real sample clock required')
    joint=q[:,6:];wrist=q[:,:3];motion={}
    for field,values in [('joint',joint),('wrist',wrist)]:
        for order,label in [(1,'speed'),(2,'acceleration'),(3,'jerk')]:
            derivative=np.diff(values,n=order,axis=0)/dt[0]**order
            magnitude=np.max(np.abs(derivative)) if field=='joint' else np.max(np.linalg.norm(derivative,axis=1))
            motion[f'{field}_{label}_maximum']=float(magnitude)
    summary=lambda selected:dict(samples=len(selected),clear=sum(r['sampled_action_clear']for r in selected),
        maximum_penetration_mm=max((r['instrument']['maximum_penetration_mm']for r in selected),default=0.),
        maximum_self_intersections=max((r['self_intersections']for r in selected),default=0),
        held_total=sum(d['role']=='held'for r in selected for d in r['obligations']),
        held_fulfilled=sum(d['role']=='held'and d['fulfilled']for r in selected for d in r['obligations']))
    result=dict(status='reported',input_sha256=provenance,mode=args.mode,substeps=args.substeps,
        records=rows,summary=summary(rows),native=summary([r for r in rows if r['fraction']==0]),
        quarter_sites=summary([r for r in rows if r['fraction']in(.25,.5,.75)]),
        new_eighth_sites=summary([r for r in rows if r['fraction']in(.125,.375,.625,.875)]),
        motion=motion,continuous_time_certified=False,comfort_validated=False,interhand_audited=False,
        performance_accepted=False,rig_promoted=False)
    animation=copy.deepcopy(initial);animation['frames']=frames
    animation['contact_projection_path_diagnostic']=dict(mode=args.mode,physical_sample_hz=24*args.substeps,
        performance_accepted=False,rig_promoted=False,note='Oversampled fixed native-time diagnostic, not a full performance')
    save(args.out/'diagnostic.anim.json',animation);save(args.out/'report.json',result)
    print('PATH_SAMPLES_CLEAR'if all(r['sampled_action_clear']for r in rows)else'PATH_SAMPLES_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if all(r['sampled_action_clear']for r in rows)else 2)


if __name__=='__main__':main()

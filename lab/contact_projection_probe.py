"""Fixed-root all-digit projection probe; never a promoted controller.

A native anatomical interpolation is only a predictor. Project all bounded
finger joints while preserving its wrist/arm path, original duties and time.
The two-sided joint speed bounds use actual equal half-interval times here.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_frame
from blockout.rig.skin_contact import restore_key_action_pose, pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties, original_releases
from lab.contact_feasibility_trial import save, sha
from lab.root_contact_trial import encode


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--initial', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--pairs', default='41,42,43')
    p.add_argument('--lock-inactive', action='store_true', help='Matched ablation: freeze digits 3-5 at predictor joints')
    p.add_argument('--iterations', type=int, default=60)
    p.add_argument('--passes', type=int, default=4)
    p.add_argument('--feasibility-iterations', type=int, default=30)
    args=p.parse_args()
    try:
        pairs=[int(i) for i in args.pairs.split(',')]
    except ValueError:
        p.error('Pairs must be a nonempty comma-separated list of native indices')
    if len(set(pairs))!=len(pairs) or any(i<0 for i in pairs):
        p.error('Distinct nonnegative native indices required')
    if min(args.iterations,args.passes)<=0 or args.feasibility_iterations<0:
        p.error('Positive solve budgets and nonnegative feasibility budget required')
    source=json.loads(args.source.read_text());initial=json.loads(args.initial.read_text())
    for k in ('hand_scale','start','speed','fps','keyboard','key_action_ledger'):
        if source.get(k)!=initial.get(k): raise ValueError(f'Immutable source mismatch: {k}')
    if source['hand_scale']!=.7284: raise ValueError('Normal anatomy required')
    if any(i+1>=len(initial['frames']) for i in pairs):
        p.error('Every selected pair needs two original frames')
    args.out.mkdir(parents=True,exist_ok=False)
    skin=Skin('R',scale=.7284)
    surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    manifest=dict(status='reported',source=str(args.source),source_sha256=sha(args.source),
        initial=str(args.initial),initial_sha256=sha(args.initial),pairs=args.pairs,
        fixed_root=True,all_digits_free=not args.lock_inactive,inactive_joints_locked=args.lock_inactive,solver_budget=vars(args)|{},
        performance_accepted=False,rig_promoted=False)
    manifest['solver_budget']={k:v for k,v in vars(args).items() if isinstance(v,int)}
    manifest['code_sha256']={str(f.relative_to(ROOT)):sha(f) for f in
        [Path(__file__),ROOT/'blockout/rig/skin_contact.py',ROOT/'blockout/rig/motion.py']}
    save(args.out/'manifest.json',manifest)
    rows=[];frames=[]
    for index in pairs:
        started=time.monotonic()
        rig=HandRig('R')  # fresh bounds per sample; no leaked ablation state
        a,b=initial['frames'][index:index+2]
        frame=interpolate_frame(a,b,.5,{'R':rig});hand=frame['hands']['R']
        if args.lock_inactive:
            # Exact equality bounds for middle/ring/pinky. All other solver inputs,
            # root, held contacts, original clock and budget remain identical.
            q=pose_vector(rig,hand)[6:]
            inactive_start=sum(len(c.dofs) for c in rig.chains[:2])
            rig.lo[inactive_start:]=q[inactive_start:]
            rig.hi[inactive_start:]=q[inactive_start:]
        duties=original_duties(source,frame,'R');releases=original_releases(source,frame,'R')
        if any(not d['assigned'] for d in duties+releases): raise ValueError('Original ownership lost')
        contacts=sorted({(d['digit'],d['pitch'])for d in duties})
        released=sorted({(d['digit'],d['pitch'])for d in releases})
        if not contacts:
            raise ValueError('Ineligible midpoint: no original mature held duty; never a vacuous pass')
        def scene(depths):
            return scene_from_animation(initial,dict(frame,keys={str(k):v for k,v in depths.items()}),music_desk=True)
        report,candidate,depths=restore_key_action_pose(rig,skin,surface,hand,scene,frame['keys'],
            frame['body']['shoulders']['R'],pose_vector(rig,a['hands']['R']),pose_vector(rig,b['hands']['R']),
            (b['t']-a['t'])/2,contacts,release_contacts=released,proposed_depth=.95,minimum_depth=.9,
            maximum_release_depth=.1,allow_wrist=False,max_joint_speed=12.,max_wrist_speed=.5,
            iterations=args.iterations,passes=args.passes,feasibility_iterations=args.feasibility_iterations,
            skin_pair_mode='complete_interior')
        diagnostic=copy.deepcopy(frame)
        if report['accepted']:
            assert candidate['root']==hand['root'] and candidate['wrist']==hand['wrist']
            diagnostic['hands']['R']=candidate;diagnostic['keys']={str(k):v for k,v in depths.items()}
        elif 'numerical_iterate' in report:
            z=np.asarray(report['numerical_iterate']['solver_coordinates'])
            x=np.r_[np.asarray(hand['root']['pos'])+z[:3]/1000.,z[3:]]
            diagnostic['hands']['R']=encode(rig,x,np.asarray(hand['root']['rot']),hand,
                np.asarray(frame['body']['shoulders']['R']),np.asarray(hand['elbow']))
            diagnostic['keys'].update({str(p):.95 for _,p in contacts})
            diagnostic['keys'].update({str(p):0. for _,p in released})
        if diagnostic['hands']['R']['root']!=hand['root'] or diagnostic['hands']['R']['wrist']!=hand['wrist']:
            raise ValueError('Fixed-root diagnostic invariant violated, including rejected iterates')
        row=dict(pair=[index,index+1],fraction=.5,t=frame['t'],original_duties=duties,
            original_releases=releases,restoration=report,accepted=report['accepted'],
            seconds=time.monotonic()-started)
        rows.append(row);frames.append(diagnostic)
        save(args.out/f'pair{index}.json',row)
        save(args.out/f'pair{index}.frame.json',diagnostic)
        print(json.dumps(dict(pair=index,accepted=row['accepted'],seconds=row['seconds'],
            key_action=report.get('key_action'),instrument=report.get('triangle_intersections'),
            self_crossings=report.get('mesh_self',{}).get('unexpected_surface_intersections'),
            reason=report.get('reason'))),flush=True)
    animation=copy.deepcopy(initial);animation['frames']=frames
    animation['contact_projection_diagnostic']=dict(performance_accepted=False,rig_promoted=False,
        note=f'{len(frames)} real midpoint samples, not a connected trajectory')
    save(args.out/'diagnostic.anim.json',animation)
    save(args.out/'report.json',dict(**manifest,records=rows,continuous_time_certified=False,
        comfort_validated=False,interhand_audited=False))
    print('MIDPOINTS_CLEAR' if all(r['accepted'] for r in rows) else 'MIDPOINTS_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if all(r['accepted'] for r in rows) else 2)


if __name__=='__main__':main()

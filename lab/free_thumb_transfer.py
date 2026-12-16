"""Measured duty-guarded thumb relaxation in the fresh normal-size Chopin excerpt.

Unlike the idle-hand trial this retains other fingers' playing duties. It is an
opt-in diagnostic path, not a production change. Source/controller QA is removed
from emitted candidate to avoid inherited acceptance claims.
"""
import argparse
import copy
import json
import os
import sys
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from blockout.rig.free_digit import relax_free_digit_seed
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.native_joint_path_trial import publish,sha
from lab.native_joint_path_audit import evaluate_vertices,summarize
SOURCE=ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013/excerpt.anim.json'
FOLDER=ROOT/'artifacts/realism/free_thumb_transfer_20261014'


def protected(animation,frame,side):
    """Protect full original gates with 120ms approach and 150ms release.

    All scheduled source-owner digits are retained; absent/ambiguous ownership
    fails closed. This extends, never replaces, original hold/release checkpoints.
    """
    t=animation['start']+frame['t']*animation.get('speed',1.)
    duties=[]
    for row in animation['key_action_ledger']['records']:
        src=row['source']
        if row['hand']!=side or not src['start']-.12<=t<=src['end']+.15:continue
        owners={int(a['finger'])+1 for a in row['scheduled_actions'] if a.get('finger') is not None}
        if not owners or any(a.get('finger') is None for a in row['scheduled_actions']):owners={None}
        duties.extend(dict(digit=d,source_id=src['source_id']) for d in owners)
    return duties


def windows(animation,side):
    free=[]
    for i,f in enumerate(animation['frames']):
        h=f['hands'][side]
        if h['activation'][0]==0 and h['assigned_keys'][0] is None and not any(d['digit'] in (None,1) for d in protected(animation,f,side)):
            free.append(i)
    groups=[]
    for i in free:
        if not groups or i!=groups[-1][-1]+1:groups.append([])
        groups[-1].append(i)
    # Short gaps are excluded a priori: avoid snap-like pulses. .4s is an
    # experimental floor, not a measured physiological/naturalness threshold.
    return [g for g in groups if animation['frames'][g[-1]]['t']-animation['frames'][g[0]]['t']>=.4]


def at(animation,time,amplitude,rigs):
    times=np.asarray([f['t'] for f in animation['frames']])
    exact=np.flatnonzero(abs(times-time)<1e-12)
    if len(exact):f=copy.deepcopy(animation['frames'][int(exact[0])])
    else:
        i=min(int(np.searchsorted(times,time,side='right')-1),len(times)-2)
        f=interpolate_complete_frame(*animation['frames'][i:i+2],float((time-times[i])/(times[i+1]-times[i])),rigs)
    if amplitude==0:return f,0.
    for group in windows(animation,'L'):
        begin,end=times[group[0]],times[group[-1]]
        if begin<time<end:
            u=(time-begin)/(end-begin);alpha=amplitude*64*u**3*(1-u)**3
            f=relax_free_digit_seed(rigs['L'],f,digit=1,alpha=float(alpha),protected_duties=protected(animation,f,'L'))
            return f,float(alpha)
    return f,0.


def emit(animation,amplitude,rigs):
    c=copy.deepcopy(animation);c.pop('qa',None)
    c['frames']=[at(animation,f['t'],amplitude,rigs)[0] for f in animation['frames']]
    c['review_scope']=dict(status='reported',hand_scale=.7284,free_thumb_amplitude=amplitude,
        root_unchanged=True,other_digit_angles_unchanged=True,key_commands_unchanged=True,
        correction='64*u^3*(1-u)^3 inside full-source guarded free intervals >=.4s',
        total_path_C2=False,continuous_clearance_certified=False,playing_accepted=False,rig_promoted=False)
    return c


def init(animation):
    global WORKER
    rigs={s:HandRig(s) for s in 'LR'};skin=Skin('L',scale=.7284)
    WORKER=(animation,rigs,skin,catmull_clark(len(skin.vertices),skin.faces,2,limit=True))


def measure(task):
    amplitude,site=task;a,rigs,skin,surface=WORKER
    path=FOLDER/'sites'/f'amp{amplitude:g}_site{site:g}.json'
    if path.exists():return json.loads(path.read_text())
    t=float(site/a['fps']);f,alpha=at(a,t,amplitude,rigs);original,_=at(a,t,0.,rigs)
    h=f['hands']['L'];o=original['hands']['L']
    invariant=(f['hands']['R']==original['hands']['R'] and f['body']==original['body']
        and f['keys']==original['keys'] and h['root']==o['root'] and h['wrist']==o['wrist']
        and all(h['angles'][b]==q for b,q in o['angles'].items() if not b.startswith('finger1-')))
    if not invariant:raise AssertionError('Non-thumb physical state changed')
    vertices=np.asarray(surface[0]@skin.from_frame(h))
    row=dict(amplitude=amplitude,site=site,time=t,alpha=alpha,invariants_exact=True,
        **evaluate_vertices(a,f,'L',vertices,skin,surface))
    publish(path,row)
    print(json.dumps(dict(amplitude=amplitude,site=site,self=row['self_intersections'],penetration_mm=row['instrument']['maximum_penetration_mm'],geometry_clear=row['geometry_clear'],action_clear=row['sampled_action_clear'])),flush=True)
    return row


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase',choices=['pilot','dense'],default='pilot');args=p.parse_args()
    FOLDER.mkdir(exist_ok=True);(FOLDER/'sites').mkdir(exist_ok=True)
    a=json.loads(SOURCE.read_text());rigs={s:HandRig(s) for s in 'LR'}
    if a['hand_scale']!=.7284 or a['fps']!=24:raise ValueError('Wrong original anatomy/clock')
    group=windows(a,'L')
    if group!=[list(range(61,74))]:raise ValueError(f'Unexpected predeclared guarded interval {group}')
    pins={q.relative_to(ROOT).as_posix():sha(q) for q in [SOURCE,Path(__file__),ROOT/'blockout/rig/free_digit.py',ROOT/'blockout/rig/motion.py',ROOT/'blockout/rig/hand.py',ROOT/'blockout/mesh_self.py',ROOT/'blockout/rig/comfort_mediapipe.json']}
    if args.phase=='pilot':
        publish(FOLDER/'PROTOCOL.json',dict(status='reported',source=SOURCE.relative_to(ROOT).as_posix(),input_sha256=pins,amplitudes=[0.,.5,1.],pilot_sites=[61.,64.,67.,70.,73.],dense_sites='60..74 step.25; same source-context interpolation',side='L',digit=1,interval=group[0],approach_guard_seconds=.12,release_guard_seconds=.15,minimum_interval_seconds=.4,selection='Pilot amplitudes .5/1; choose lower amplitude only if dense improvement and no sampled contact/instrument/motion regression',performance_accepted=False))
        for amp in (.5,1.):publish(FOLDER/f'amp{amp:g}.anim.json',emit(a,amp,rigs))
    else:
        proto=json.loads((FOLDER/'PROTOCOL.json').read_text())
        if pins!=proto['input_sha256']:raise ValueError('Producer/source changed since pilot')
    sites=([61.,64.,67.,70.,73.] if args.phase=='pilot' else np.arange(60.,74.001,.25).tolist())
    from concurrent.futures import ProcessPoolExecutor
    tasks=[(amp,i) for amp in (0.,.5,1.) for i in sites]
    with ProcessPoolExecutor(max_workers=3,initializer=init,initargs=(a,)) as pool:rows=list(pool.map(measure,tasks))
    if any(sha(ROOT/p)!=h for p,h in pins.items()):raise ValueError('Pinned inputs changed')
    result=dict(status='reported',schema='guarded-free-thumb-transfer/v1',phase=args.phase,input_sha256=pins,records=rows,summary={str(amp):summarize([r for r in rows if r['amplitude']==amp]) for amp in (0.,.5,1.)},scope='Declared left-hand samples only; playing other digits retained, no whole-performance/interhand/continuous geometry or naturalness acceptance',rig_promoted=False,performance_accepted=False)
    publish(FOLDER/f'{args.phase.upper()}_RESULT.json',result)
    print(json.dumps(result['summary'],indent=2));print('FREE_THUMB_TRANSFER_MEASURED; PERFORMANCE_NOT_ACCEPTED')
if __name__=='__main__':main()

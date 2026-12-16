"""Diagnostic continuation of original LH bass via actual skin-driven actuation.

Bounded static continuation proposals at native64..70. Not a connected path or
natural playing claim. Root/wrist/source ownership untouched, no note omitted.
"""
import copy,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_key_action_pose,pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.free_thumb_transfer import SOURCE
from lab.skin_action_trial import original_duties,original_releases
from lab.native_joint_path_trial import publish,sha
from lab.coordinated_free_trial import OUT
FOLDER=OUT/'bass_continuation'

def branch(sites):
    source=json.loads(SOURCE.read_text());native=json.loads((OUT/'coordinated/native.anim.json').read_text())
    seed=json.loads((OUT/'bass_scope/accepted_static.frame.json').read_text())['hands']['L']
    rig=HandRig('L');skin=Skin('L',scale=.7284);surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    rows=[];previous=seed
    for site in sites:
        frame=copy.deepcopy(source['frames'][site]);hand=native['frames'][site]['hands']['L'];duties=original_duties(source,frame,'L');releases=original_releases(source,frame,'L')
        if len(duties)!=1 or (duties[0]['digit'],duties[0]['pitch'])!=(5,44) or releases:raise ValueError('Bass-only original obligation expected')
        def scene(depths):return scene_from_animation(source,dict(frame,keys={str(p):d for p,d in depths.items()}),music_desk=True)
        # A source-relative warm start, not an accepted exported/clamped state.
        warm=pose_vector(rig,hand);warm[6:]=pose_vector(rig,previous)[6:]
        started=time.monotonic()
        report,candidate,depths=restore_key_action_pose(rig,skin,surface,hand,scene,frame['keys'],frame['body']['shoulders']['L'],None,None,1/24,[(5,44)],proposed_depth=.95,minimum_depth=.9,maximum_release_depth=.1,allow_wrist=False,iterations=60,passes=4,feasibility_iterations=30,skin_pair_mode='complete_interior',initial_seed=np.r_[np.zeros(6),warm[6:]])
        row=dict(status='reported',site=site,seconds=time.monotonic()-started,restoration=report,exported_depths=depths,original_duties=duties,accepted=report['accepted'],scope='Static continuation seed only; no imposed interpose speed/connected motion acceptance',performance_accepted=False)
        publish(FOLDER/f'site{site}.json',row);rows.append(row)
        if report['accepted']:
            f=copy.deepcopy(frame);f['hands']['L']=candidate;f['keys']={str(k):v for k,v in depths.items()};publish(FOLDER/f'site{site}.frame.json',f);previous=candidate
        print('BASS_CONTINUATION_STATIC',json.dumps(dict(site=site,accepted=report['accepted'],seconds=row['seconds'],reason=report.get('reason'))),flush=True)
    return rows

def main():
    FOLDER.mkdir(exist_ok=True)
    pins={str(q.relative_to(ROOT)):sha(q) for q in (SOURCE,OUT/'coordinated/native.anim.json',OUT/'bass_scope/accepted_static.frame.json',Path(__file__),ROOT/'blockout/rig/skin_contact.py')}
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',sites=[64,65,66,68,69,70],static_seed_site=67,input_sha256=pins,branches=[[66,65,64],[68,69,70]],iterations=60,passes=4,feasibility_iterations=30,minimum_depth=.9,proposed_depth=.95,fixed_wrist=True,performance_accepted=False,scope='Six static continuation proposals, not connected movement; later interpolant must be independently audited'))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=2) as pool:rows=sum(list(pool.map(branch,[[66,65,64],[68,69,70]])),[])
    if any(sha(ROOT/k)!=v for k,v in pins.items()):raise ValueError('Producer changed')
    publish(FOLDER/'RESULT.json',dict(status='reported',records=rows,accepted_static=sum(r['accepted'] for r in rows),total=len(rows),performance_accepted=False))
    print('STATIC_CONTINUATION_MEASURED; NO_MOTION_ACCEPTANCE',flush=True)
if __name__=='__main__':main()

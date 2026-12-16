"""Restore native bass neighbours with level wrist, full skin and original gates.

Static seed family, NOT an interpolation/exported playing path. Each arm/root
remains unchanged. Only finger articulation/key-derived depth can move.
"""
import copy,json,os,sys,time,multiprocessing
from pathlib import Path
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_key_action_pose,pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties,original_releases
from lab.native_joint_path_audit import evaluate_vertices
from lab.native_joint_path_trial import publish,sha
from lab.palm_inward_repair import OUT,BASE

FOLDER=OUT/'level_bass_seeds_v1'
STATE=None


def one(site):
    source,candidate,seedframe=STATE
    frame=copy.deepcopy(candidate['frames'][site]);hand=frame['hands']['L']
    duties=original_duties(source,frame,'L')
    if len(duties)!=1 or (duties[0]['digit'],duties[0]['pitch'])!=(5,44) or original_releases(source,frame,'L'):
        raise ValueError('Unchanged single held bass44 source duty required')
    rig=HandRig('L');skin=Skin('L',scale=.7284);surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    previous=pose_vector(rig,candidate['frames'][site-1]['hands']['L'])
    following=pose_vector(rig,candidate['frames'][site+1]['hands']['L'])
    seed=np.r_[np.zeros(6),pose_vector(rig,seedframe['hands']['L'])[6:]]
    def scene(depths):
        return scene_from_animation(source,dict(frame,keys={str(k):v for k,v in depths.items()}),music_desk=True)
    tick=time.monotonic()
    report,restored,depths=restore_key_action_pose(rig,skin,surface,hand,scene,frame['keys'],
        frame['body']['shoulders']['L'],previous,following,1/24.,[(5,44)],proposed_depth=.95,
        minimum_depth=.9,maximum_release_depth=.1,allow_wrist=False,
        iterations=60,passes=4,feasibility_iterations=30,skin_pair_mode='complete_interior',initial_seed=seed)
    publish(FOLDER/f'site{site}.RESTORATION.json',dict(status='reported',site=site,
        seconds=time.monotonic()-tick,restoration=report,performance_accepted=False))
    clear=False
    if report['accepted']:
        frame['hands']['L']=restored;frame['keys']={str(k):v for k,v in depths.items()}
        errors=[np.max(abs(np.asarray(restored['root'][k])-np.asarray(hand['root'][k]))) for k in ('pos','rot')]
        errors.append(np.max(abs(np.asarray(restored['elbow'])-np.asarray(hand['elbow']))))
        if max(errors)>1e-12:raise ValueError('Native fixed context changed')
        record=evaluate_vertices(source,frame,'L',surface[0]@skin.from_frame(restored),skin,surface)
        clear=record['sampled_action_clear']
        publish(FOLDER/f'site{site}.AUDIT.json',dict(status='reported',record=record,
            maximum_context_error=float(max(errors)),performance_accepted=False))
        if clear:publish(FOLDER/f'site{site}.frame.json',frame)
    print('LEVEL_NATIVE_SEED',site,clear,round(time.monotonic()-tick,3),flush=True)
    return dict(site=site,clear=clear,static_only=True,performance_accepted=False)


def main():
    global STATE
    FOLDER.mkdir()
    source=json.loads(BASE.read_text());candidate=json.loads((OUT/'candidate.anim.json').read_text())
    seedfile=OUT/'static_level_bass_v2/accepted_static.frame.json';seed=json.loads(seedfile.read_text())
    tasks=[64,65,67,68,69,70]
    pins={str(p.relative_to(ROOT)):sha(p) for p in (BASE,OUT/'candidate.anim.json',seedfile,Path(__file__),ROOT/'blockout/rig/skin_contact.py')}
    publish(FOLDER/'PROTOCOL.json',dict(status='reported',sites=tasks,inputs_sha256=pins,
        root_rotation_and_position_unchanged=True,original_holds=True,static_only=True,
        connected_path_exported=False,performance_accepted=False))
    publish(FOLDER/'site66.frame.json',seed)
    STATE=(source,candidate,seed)
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('fork')) as pool:
        rows=list(pool.map(one,tasks))
    if any(sha(ROOT/p)!=h for p,h in pins.items()):raise ValueError('Producer/input changed')
    publish(FOLDER/'RESULT.json',dict(status='reported',rows=rows,native_static_clear=sum(r['clear'] for r in rows)+1,
        sites=7,connected_path_exported=False,performance_accepted=False))


if __name__=='__main__':main()

"""Static scope followup: restore original bass with skin-derived, not fake command.

A fixed-root all-joint pose experiment, NOT connected playing or controller.
Source guard/ownership remain original. Depressed key is a boundary proposal;
only independently inferred achieved depth can be exported as an action.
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

def main():
    out=OUT/'bass_scope';out.mkdir(parents=True,exist_ok=True)
    source=json.loads(SOURCE.read_text());site=67;frame=copy.deepcopy(source['frames'][site])
    proposal=json.loads((OUT/'coordinated/native.anim.json').read_text())['frames'][site]
    hand=proposal['hands']['L'];rig=HandRig('L');skin=Skin('L',scale=.7284)
    surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    duties=original_duties(source,frame,'L');release=original_releases(source,frame,'L')
    if len(duties)!=1 or (duties[0]['digit'],duties[0]['pitch'])!=(5,44) or release:raise ValueError('Original bass-only witness expected')
    pins={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,Path(__file__),OUT/'coordinated/native.anim.json',ROOT/'blockout/rig/skin_contact.py')}
    publish(out/'PROTOCOL.json',dict(status='reported',site=site,input_sha256=pins,fixed_wrist=True,source_owned_bass=[5,44],proposal_depth=.95,minimum_depth=.9,iterations=60,passes=4,feasibility_iterations=30,
        hypothesis='Fixed original command is impossible; measure whether independent actual key travel can restore bass after coordinated clearance, without increasing wrist roll',performance_accepted=False))
    def scene(depths):return scene_from_animation(source,dict(frame,keys={str(p):d for p,d in depths.items()}),music_desk=True)
    t=time.monotonic()
    report,candidate,depths=restore_key_action_pose(rig,skin,surface,hand,scene,frame['keys'],frame['body']['shoulders']['L'],None,None,1/24,[(5,44)],
        proposed_depth=.95,minimum_depth=.9,maximum_release_depth=.1,allow_wrist=False,iterations=60,passes=4,feasibility_iterations=30,skin_pair_mode='complete_interior')
    # Rejected optimizer iterates may be logged, never substituted as achieved.
    if candidate['root']!=hand['root'] or candidate['wrist']!=hand['wrist']:raise AssertionError('Wrist moved')
    publish(out/'RESULT.json',dict(status='reported',elapsed_seconds=time.monotonic()-t,restoration=report,returned_source_pose=not report['accepted'],independent_exported_depths=depths,source_owned_duties=duties,scope='One static pose, no force/source transition/comfort/continuous acceptance',performance_accepted=False,rig_promoted=False))
    if report['accepted']:
        f=copy.deepcopy(frame);f['hands']['L']=candidate;f['keys']={str(p):d for p,d in depths.items()};publish(out/'accepted_static.frame.json',f)
    if any(sha(ROOT/p)!=h for p,h in pins.items()):raise ValueError('Pinned input changed')
    print('STATIC_BASS_SCOPE_RESULT',json.dumps(dict(accepted=report['accepted'],reason=report.get('reason'),seconds=time.monotonic()-t,key_action=report.get('key_action'))),flush=True)
    raise SystemExit(0 if report['accepted'] else 2)
if __name__=='__main__':main()

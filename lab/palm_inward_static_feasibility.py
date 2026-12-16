"""Feasibility probe: restore held bass under the new level hand, never roll.

Static seed only. Not spliced into playback. Original neighbours determine rate
bounds; source-owned bass44 must independently actuate. Both hand duties and
surface context remain separate blockers. Fixed-wrist trial cannot hide a reach
failure behind a rotated or translated root.
"""
import copy,json,os,sys,time
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_key_action_pose,pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_action_trial import original_duties,original_releases
from lab.native_joint_path_audit import evaluate_vertices
from lab.native_joint_path_trial import publish,sha
from lab.palm_inward_repair import OUT,BASE
from lab.coordinated_bass_motion_trial import FOLDER


def main():
    folder=OUT/'static_level_bass_v2';folder.mkdir()
    source=json.loads(BASE.read_text());candidate=json.loads((OUT/'candidate.anim.json').read_text())
    site=66;frame=copy.deepcopy(candidate['frames'][site]);hand=frame['hands']['L']
    duties=original_duties(source,frame,'L');releases=original_releases(source,frame,'L')
    if len(duties)!=1 or (duties[0]['digit'],duties[0]['pitch'])!=(5,44) or releases:
        raise ValueError('Explicit unchanged single original held bass expected')
    rig=HandRig('L');skin=Skin('L',scale=.7284);surface=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    previous=pose_vector(rig,candidate['frames'][site-1]['hands']['L'])
    following=pose_vector(rig,candidate['frames'][site+1]['hands']['L'])
    seedpath=FOLDER/'site66.frame.json';oldseed=json.loads(seedpath.read_text())['hands']['L']
    pins={str(p.relative_to(ROOT)):sha(p) for p in [BASE,OUT/'candidate.anim.json',seedpath,Path(__file__),ROOT/'blockout/rig/skin_contact.py']}
    publish(folder/'PROTOCOL.json',dict(status='reported',site=site,inputs_sha256=pins,
        original_duties=duties,static_only=True,fixed_root_rotation_and_translation=True,
        joint_rate_limit_rad_s=12.,dt=1/24.,seed='Previously clear original-roll bass angles, NOT a rotated exported pose',
        iterations=60,passes=4,feasibility_iterations=30,performance_accepted=False))
    seed=np.r_[np.zeros(6),pose_vector(rig,oldseed)[6:]]
    def scene(depths):
        return scene_from_animation(source,dict(frame,keys={str(k):v for k,v in depths.items()}),music_desk=True)
    tick=time.monotonic()
    report,restored,depths=restore_key_action_pose(rig,skin,surface,hand,scene,frame['keys'],
        frame['body']['shoulders']['L'],previous,following,1/24.,[(5,44)],
        proposed_depth=.95,minimum_depth=.9,maximum_release_depth=.1,allow_wrist=False,
        iterations=60,passes=4,feasibility_iterations=30,skin_pair_mode='complete_interior',
        initial_seed=seed)
    publish(folder/'RESTORATION.json',dict(status='reported',seconds=time.monotonic()-tick,
        restoration=report,accepted_static=report['accepted'],performance_accepted=False))
    if report['accepted']:
        frame['hands']['L']=restored;frame['keys']={str(k):v for k,v in depths.items()}
        # continuous_elbow projects onto the same arm-length circle; a native
        # fixed elbow can change by ~3e-17m from that projection's roundoff.
        # Measure it, never waive a real arm/root alteration or post-rotate.
        changes={k:float(np.max(np.abs(np.asarray(restored['root'][k])-np.asarray(hand['root'][k]))))
                 for k in ('pos','rot')}
        changes['elbow']=float(np.max(np.abs(np.asarray(restored['elbow'])-np.asarray(hand['elbow']))))
        publish(folder/'FIXED_CONTEXT.json',dict(status='reported',maximum_absolute_deltas=changes,
            comparison_tolerance=1e-12,performance_accepted=False))
        publish(folder/'restored_static.frame.json',frame)
        if max(changes.values())>1e-12:
            raise ValueError('Fixed root or source elbow changed')
        fresh=evaluate_vertices(source,frame,'L',surface[0]@skin.from_frame(restored),skin,surface)
        publish(folder/'INDEPENDENT.json',dict(status='reported',record=fresh,performance_accepted=False))
        if not fresh['sampled_action_clear']:raise ValueError('Independent held bass/collision audit rejected restoration')
        publish(folder/'accepted_static.frame.json',frame)
    if any(sha(ROOT/p)!=h for p,h in pins.items()):raise ValueError('Producer changed')
    print('LEVEL_BASS_STATIC_RESTORATION',report['accepted'],'SECONDS',time.monotonic()-tick,flush=True)
    print('NOT_CONNECTED_MOTION_OR_PLAYING_ACCEPTANCE',flush=True)


if __name__=='__main__':main()

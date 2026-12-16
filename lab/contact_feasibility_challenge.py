"""Fixed challenge12 static audit; keep original held-note and assignment failures.

No challenge redraw, changed key commands, finger reassignment or trajectory claim.
"""
import argparse
import copy
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skeleton import hand_scale
from blockout.rig.skin_contact import restore_pose
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.root_contact_trial import sha, dump, pose, encode
from lab.rendered_pad_pilot import measurements


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--notes', type=Path, required=True)
    p.add_argument('--challenge', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frames', default='42')
    args = p.parse_args()
    for key in ('source','notes','challenge','out'):
        setattr(args, key, getattr(args,key).resolve())
    args.out.mkdir(parents=True, exist_ok=False)
    animation = json.loads(args.source.read_text()); notes = json.loads(args.notes.read_text())
    challenge = json.loads(args.challenge.read_text())
    if (animation['hand_scale'] != .7284 or hand_scale() != .7284
            or challenge['candidate_index'] not in (12,15)):
        raise ValueError('Use explicit normal-size frozen challenge12/15, without redraw')
    manifest = dict(schema='hard-contact-challenge/v1',
        source=str(args.source.relative_to(ROOT)), source_sha256=sha(args.source),
        notes=str(args.notes.relative_to(ROOT)), notes_sha256=sha(args.notes),
        challenge=str(args.challenge.relative_to(ROOT)), challenge_sha256=sha(args.challenge),
        frames=[int(f) for f in args.frames.split(',')], iterations=60, passes=3,
        feasibility_iterations=30, motion_limits_not_human_measurements=True,
        original_key_commands_preserved=True, original_duties_preserved=True,
        code_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),
            ROOT/'blockout/rig/skin_contact.py',ROOT/'blockout/rig/skin_envelope.py']})
    dump(args.out/'manifest.json',manifest)
    diagnostic = copy.deepcopy(animation); records=[]; start=time.monotonic()
    for index in manifest['frames']:
        frame=animation['frames'][index]; scene=scene_from_animation(animation,frame,music_desk=True)
        for side in ('L','R'):
            rig=HandRig(side); skin=Skin(side,scale=.7284)
            op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
            hand=frame['hands'][side]; x=pose(rig,hand)
            duties=[(d+1,pitch) for d,pitch in enumerate(hand['assigned_keys'])
                if pitch is not None and float(frame['keys'].get(str(pitch),0.)) >= .8
                and float(hand['activation'][d]) >= .5]
            shoulder=np.asarray(frame['body']['shoulders'][side])
            before=measurements(animation,notes,frame,side,rig,skin,op,faces,scene,hand,x,x,None,None)
            r,h=restore_pose(rig,skin,(op,faces),hand,scene,shoulder,None,None,1./animation['fps'],
                anchors=[],rolling_contacts=duties,triangle_mode='sat',skin_pair_mode='complete_interior',
                wrist_range=.012,max_joint_speed=12.,max_wrist_speed=.5,gap=1e-5,
                iterations=60,passes=3,feasibility_iterations=30)
            # Encode rejected states only into explicitly diagnostic animation.
            if not r['accepted']:
                z=np.asarray(r['numerical_iterate']['solver_coordinates'])
                h=encode(rig,np.r_[x[:3]+z[:3]/1000.,z[3:]],np.asarray(hand['root']['rot']),
                    hand,shoulder,np.asarray(hand['elbow']))
            after=measurements(animation,notes,frame,side,rig,skin,op,faces,scene,h,pose(rig,h),x,None,None)
            record=dict(frame=index,side=side,rolling_contacts=duties,restoration=r,before=before,after=after)
            records.append(record);dump(args.out/f'frame{index}.{side}.json',record)
            diagnostic['frames'][index]['hands'][side]=h
            diagnostic['frames'][index]['body']['elbows'][side]=h['elbow']
            print(json.dumps(dict(frame=index,side=side,accepted=r['accepted'],
                required=before['original_held_complete'],after=after['original_held_complete'],
                penetration_mm=r['final_penetration_mm'],triangles=r['triangle_intersections'],
                self_intersections=r['mesh_self']['unexpected_surface_intersections'])),flush=True)
    diagnostic['hard_contact_diagnostic']=dict(mode='static',performance_accepted=False,rig_promoted=False)
    dump(args.out/'diagnostic.anim.json',diagnostic)
    dump(args.out/'report.json',dict(schema='hard-contact-challenge-result/v1',status='reported',
        records=records,seconds=time.monotonic()-start,performance_accepted=False,rig_promoted=False))


if __name__ == '__main__':
    main()

"""Hard finite rolling-contact restoration, on frozen normal-size diagnostic poses.

A rejected iterate is kept only in its report for independent reconstruction.
Continuation stops at first rejection: it must not skip frames and restart from
an easier pose. Input commands are conditional geometry, NOT key actuation.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['HAND_SCALE'] = '.7284'

import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_pose, pose_vector, continuous_elbow
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.skin_audit import hand_audit, quad_triangles
from blockout.mesh_self import quad_self_intersections
from lab.root_contact_trial import encode, metrics


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x') as f:
        json.dump(d, f, indent=2, allow_nan=False)
        f.write('\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--duties', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frames', default='33,38')
    p.add_argument('--side', choices=('L', 'R'), default='R')
    p.add_argument('--mode', choices=('static', 'continue'), default='static')
    p.add_argument('--iterations', type=int, default=60)
    p.add_argument('--passes', type=int, default=3)
    p.add_argument('--feasibility-iterations', type=int, default=30)
    args = p.parse_args()
    args.source = args.source.resolve(); args.duties = args.duties.resolve()
    args.out = args.out.resolve()
    if args.out.exists():
        raise FileExistsError('Immutable result directory already exists')
    frames = [int(f) for f in args.frames.split(',')]
    if len(frames) != len(set(frames)) or not frames:
        raise ValueError('Nonempty unique frames required')
    if args.mode == 'continue' and any(b != a + 1 for a, b in zip(frames, frames[1:])):
        raise ValueError('Continuation must visit every chronological frame')
    source = json.loads(args.source.read_text()); duties = json.loads(args.duties.read_text())['events']
    if source['hand_scale'] != .7284:
        raise ValueError('Normal-size input required; never resize an old animation')
    rig = HandRig(args.side); skin = Skin(args.side, scale=.7284)
    op, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    provenance = dict(source=str(args.source.relative_to(ROOT)), source_sha256=sha(args.source),
        duties=str(args.duties.relative_to(ROOT)), duties_sha256=sha(args.duties),
        code_sha256={str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),
            ROOT/'blockout/rig/skin_contact.py', ROOT/'blockout/rig/skin_envelope.py',
            ROOT/'blockout/skin_contacts.py', ROOT/'blockout/piano_geometry.py',
            ROOT/'blockout/rig/skin_pair_constraints.py']})
    args.out.mkdir(parents=True)
    records = []; previous_hand = None; prior_wrist = None; stopped = None
    for index in frames:
        started = time.monotonic()
        original_frame = source['frames'][index]; original = original_frame['hands'][args.side]
        obligations = [e for e in duties if e['start'] + .04 <= original_frame['t'] < e['end'] - .02]
        contacts = [(int(e['suggested_finger']), int(e['pitch'])) for e in obligations]
        # Reject duplicate/conflicting and missing source allocations rather than
        # silently dropping a held note. All frozen duties remain in the report.
        if len({f for f, _ in contacts}) != len(contacts):
            raise ValueError('Conflicting source digit duties')
        if any(original['assigned_keys'][f-1] != pitch for f, pitch in contacts):
            raise ValueError('Frozen source duty not assigned to original digit')
        scene = scene_from_animation(source, original_frame, music_desk=True)
        shoulder = original_frame['body']['shoulders'][args.side]
        before = metrics(source, original_frame, args.side, skin, op, faces, duties)
        seed = None
        previous = None if previous_hand is None else pose_vector(rig, previous_hand)
        if previous_hand is not None:
            from scipy.spatial.transform import Rotation
            seed = np.r_[1000.*(np.array(previous_hand['wrist'])-original['wrist']),
                Rotation.from_matrix(np.asarray(previous_hand['root']['rot']) @ np.asarray(original['root']['rot']).T).as_rotvec(),
                previous[6:]]
        report, candidate = restore_pose(rig, skin, (op, faces), original, scene, shoulder,
            previous, None, 1./source['fps'], rolling_contacts=contacts,
            previous_hand=previous_hand, preceding_wrist=prior_wrist,
            max_joint_speed=12., max_wrist_speed=.5, max_wrist_acceleration=10.,
            wrist_range=.035, iterations=args.iterations, passes=args.passes, gap=1e-5,
            feasibility_iterations=args.feasibility_iterations, initial_seed=seed,
            skin_pair_mode='complete_interior')
        # Even a rejected numerical state is measurable. Never export it as the
        # replacement hand returned by restore_pose, or hide failed measurements.
        z = np.array(report['numerical_iterate']['solver_coordinates'])
        x = np.r_[np.asarray(original['root']['pos']) + z[:3]/1000., z[3:]]
        numerical = encode(rig, x, np.asarray(original['root']['rot']), original,
            np.asarray(shoulder), np.asarray(original['elbow']))
        numerical_frame = copy.deepcopy(original_frame)
        numerical_frame['hands'][args.side] = numerical
        after = metrics(source, numerical_frame, args.side, skin, op, faces, duties)
        row = dict(frame=index, original_duties=obligations, before=before, after=after,
            restoration=report, seconds=time.monotonic()-started,
            source_key_commands_unchanged=True, accepted=report['accepted'])
        records.append(row)
        save(args.out/f'frame{index}.json', row)
        print(json.dumps(dict(frame=index, accepted=report['accepted'], seconds=row['seconds'],
            before=before, after=after, triangles=report['triangle_intersections'],
            self_crossings=report['mesh_self']['unexpected_surface_intersections'],
            history=report['history']), indent=2), flush=True)
        if report['accepted']:
            save(args.out/f'frame{index}.hand.json', candidate)
        if args.mode == 'continue':
            if not report['accepted']:
                stopped = index; break
            prior_wrist = None if previous_hand is None else np.array(previous_hand['wrist'])
            previous_hand = candidate
    result = dict(schema='piano-hard-contact-feasibility/v1', status='reported',
        mode=args.mode, side=args.side, hand_scale=.7284, **provenance,
        requested_frames=frames, attempted_frames=[r['frame'] for r in records],
        stopped_at_first_rejection=stopped,
        iterations=args.iterations, passes=args.passes, feasibility_iterations=args.feasibility_iterations,
        all_attempted_poses_accepted=all(r['accepted'] for r in records),
        all_requested_frames_attempted=len(records)==len(frames),
        original_note_gates_assignments_key_commands_unchanged=True,
        interpretation='conditional geometric feasibility; no skin-derived actuation, force, comfort or continuous-time claim',
        performance_accepted=False, rig_promoted=False, records=records)
    save(args.out/'report.json', result)
    print('RESEARCH_RESULT_REPORTED; performance_accepted=false; rig_promoted=false', flush=True)


if __name__ == '__main__':
    main()

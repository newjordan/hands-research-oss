"""Immutable normal-size original-note/skin-derived-key feasibility experiment.

Source-note obligations are read from the original ownership ledger, never from
incoming key depth or activation. Rejected numerical states stay diagnostic.
No trial is permission to change the production default or to claim comfort.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['HAND_SCALE'] = '.7284'

import numpy as np
from scipy.spatial.transform import Rotation
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import restore_key_action_pose, pose_vector
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.contact_feasibility_trial import save, sha
from lab.root_contact_trial import encode


def original_duties(animation, frame, side):
    ledger = animation['key_action_ledger']
    absolute = animation['start'] + frame['t'] * animation.get('speed', 1.)
    duties = []
    for row in ledger['records']:
        src = row['source']
        if row['hand'] != side or not src['start'] + .04 <= absolute < src['end'] - .02:
            continue
        # A missing assignment stays an unsatisfied duty, not an absent duty.
        actions = row['scheduled_actions']
        owned = [a for a in actions if a['pitch'] == src['pitch']
                 and a['start'] <= absolute < a['end']]
        digits = {int(a['finger']) + 1 for a in owned}
        digit = next(iter(digits)) if len(digits) == 1 else None
        duties.append(dict(source_id=src['source_id'], start=src['start'], end=src['end'],
            pitch=int(src['pitch']), digit=digit, absolute_time=absolute,
            assigned=bool(digit is not None and frame['hands'][side]['assigned_keys'][digit-1] == src['pitch']),
            incoming_depth=float(frame['keys'].get(str(src['pitch']), 0.))))
    return duties


def original_releases(animation, frame, side):
    """Ended ledger gates at the unchanged +40..150 ms release checkpoints.

    Retain the last owned digit as an obligation even if current assignment was
    lost (fail closed on missing ownership, do not drop the duty). A same-pitch
    reattack suspends the old release obligation. This is an
    explicit kinematic deadline, not a pedal/damper/force model.
    """
    ledger = animation['key_action_ledger']['records']
    absolute = animation['start'] + frame['t'] * animation.get('speed', 1.)
    releases = []
    for row in ledger:
        src = row['source']
        if row['hand'] != side or not src['end'] + .04 <= absolute <= src['end'] + .15:
            continue
        reheld = any(e['hand'] == side and e['source']['pitch'] == src['pitch']
                     and e['source']['start'] <= absolute < e['source']['end'] for e in ledger)
        if reheld:
            continue
        actions = [a for a in row['scheduled_actions'] if a['pitch'] == src['pitch']
                   and a['start'] < src['end'] and a['end'] >= src['end'] - .02]
        digits = {int(a['finger']) + 1 for a in actions}
        digit = next(iter(digits)) if len(digits) == 1 else None
        releases.append(dict(source_id=src['source_id'], source_end=src['end'],
            pitch=int(src['pitch']), digit=digit, absolute_time=absolute,
            assigned=bool(digit is not None and frame['hands'][side]['assigned_keys'][digit-1] == src['pitch']),
            incoming_depth=float(frame['keys'].get(str(src['pitch']), 0.))))
    return releases


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frames', default='42')
    p.add_argument('--side', choices=['L', 'R'], required=True)
    p.add_argument('--continue', dest='continuation', action='store_true')
    p.add_argument('--iterations', type=int, default=60)
    p.add_argument('--passes', type=int, default=7)
    p.add_argument('--feasibility-iterations', type=int, default=30)
    p.add_argument('--proposed-depth', type=float, default=.85)
    p.add_argument('--minimum-depth', type=float, default=.8)
    p.add_argument('--release-duties', action='store_true')
    p.add_argument('--maximum-release-depth', type=float, default=.1)
    p.add_argument('--max-wrist-jerk', type=float)
    p.add_argument('--wrist-jerk-weight', type=float, default=0.)
    args = p.parse_args()
    args.source, args.out = args.source.resolve(), args.out.resolve()
    if args.out.exists():
        raise FileExistsError('Immutable trial result already exists')
    indices = [int(i) for i in args.frames.split(',')]
    if not indices or len(set(indices)) != len(indices):
        raise ValueError('Nonempty unique frames required')
    if args.continuation and any(b != a+1 for a,b in zip(indices, indices[1:])):
        raise ValueError('Continuation must attempt every chronological frame')
    if args.max_wrist_jerk is not None and (not args.continuation
            or not np.isfinite(args.max_wrist_jerk) or args.max_wrist_jerk <= 0):
        raise ValueError('A finite positive jerk bound requires chronological continuation')
    if (not np.isfinite(args.wrist_jerk_weight) or args.wrist_jerk_weight < 0
            or (args.wrist_jerk_weight and args.max_wrist_jerk is None)):
        raise ValueError('A nonnegative jerk weight requires a jerk bound')
    source = json.loads(args.source.read_text())
    if source['hand_scale'] != .7284:
        raise ValueError('Normal-size source required; never resize an existing solve')
    if not source.get('key_action_ledger'):
        raise ValueError('Original note ownership ledger required')
    rig, skin = HandRig(args.side), Skin(args.side, scale=.7284)
    surface = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    args.out.mkdir(parents=True)
    records = []
    previous_hand = prior_wrist = earlier_wrist = None
    diagnostic = copy.deepcopy(source)
    diagnostic['key_action_experiment'] = dict(scope='sampled hinge only; default controller unchanged',
        performance_accepted=False, rig_promoted=False)
    provenance = dict(source=str(args.source.relative_to(ROOT)), source_sha256=sha(args.source),
        original_ledger_scope=source['key_action_ledger']['input_scope'],
        code_sha256={str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),
            ROOT/'blockout/skin_action.py', ROOT/'blockout/rig/skin_contact.py',
            ROOT/'blockout/rig/skin_envelope.py', ROOT/'blockout/skin_contacts.py',
            ROOT/'blockout/piano_geometry.py']})
    for index in indices:
        started = time.monotonic()
        frame = source['frames'][index]
        hand = frame['hands'][args.side]
        duties = original_duties(source, frame, args.side)
        releases = original_releases(source, frame, args.side) if args.release_duties else []
        contacts = sorted({(d['digit'],d['pitch']) for d in duties if d['assigned']})
        release_contacts = sorted({(d['digit'],d['pitch']) for d in releases if d['assigned']})
        obligations = duties + releases
        if not obligations or any(not d['assigned'] for d in obligations):
            records.append(dict(frame=index, original_duties=duties, original_releases=releases, accepted=False,
                reason='Missing original-duty assignment' if obligations else 'No eligible original duties'))
            if args.continuation:
                break
            continue
        def scene_at_depths(depths):
            state = dict(frame, keys={str(p):d for p,d in depths.items()})
            return scene_from_animation(source, state, music_desk=True)
        previous = None if previous_hand is None else pose_vector(rig, previous_hand)
        seed = None if previous_hand is None else np.r_[
            1000.*(np.asarray(previous_hand['wrist'])-hand['wrist']),
            Rotation.from_matrix(np.asarray(previous_hand['root']['rot']) @ np.asarray(hand['root']['rot']).T).as_rotvec(),
            previous[6:]]
        report, candidate, depths = restore_key_action_pose(rig, skin, surface, hand,
            scene_at_depths, frame['keys'], frame['body']['shoulders'][args.side],
            previous, None, 1./source['fps'], contacts,
            proposed_depth=args.proposed_depth, minimum_depth=args.minimum_depth,
            release_contacts=release_contacts, maximum_release_depth=args.maximum_release_depth,
            previous_hand=previous_hand, preceding_wrist=prior_wrist,
            earlier_wrist=earlier_wrist,
            max_wrist_jerk=args.max_wrist_jerk if earlier_wrist is not None else None,
            wrist_jerk_weight=args.wrist_jerk_weight if earlier_wrist is not None else 0.,
            max_joint_speed=12., max_wrist_speed=.5, max_wrist_acceleration=10.,
            wrist_range=.035, iterations=args.iterations, passes=args.passes, gap=1e-5,
            feasibility_iterations=args.feasibility_iterations, initial_seed=seed,
            skin_pair_mode='complete_interior')
        if report['accepted']:
            diagnostic['frames'][index]['hands'][args.side] = candidate
            diagnostic['frames'][index]['keys'] = {str(p):d for p,d in depths.items()}
            save(args.out/f'frame{index}.hand.json', candidate)
        elif 'numerical_iterate' in report:
            # Preserve numerical evidence without treating it as exported control.
            z = np.asarray(report['numerical_iterate']['solver_coordinates'])
            x = np.r_[np.asarray(hand['root']['pos'])+z[:3]/1000., z[3:]]
            numerical = encode(rig, x, np.asarray(hand['root']['rot']), hand,
                np.asarray(frame['body']['shoulders'][args.side]), np.asarray(hand['elbow']))
            diagnostic['frames'][index]['hands'][args.side] = numerical
            proposed = dict(frame['keys'])
            proposed.update({str(p): args.proposed_depth for _,p in contacts})
            proposed.update({str(p): 0. for _,p in release_contacts})
            diagnostic['frames'][index]['keys'] = proposed
        row = dict(frame=index, original_duties=duties, original_releases=releases, accepted=report['accepted'],
            restoration=report, seconds=time.monotonic()-started,
            jerk_enforced=bool(args.max_wrist_jerk is not None and earlier_wrist is not None),
            diagnostic_key_states=('achieved_skin_depth' if report['accepted'] else
                'unaccepted_proposal' if 'numerical_iterate' in report else 'unchanged_failed_source'))
        records.append(row)
        save(args.out/f'frame{index}.json', row)
        print(json.dumps(dict(frame=index, accepted=row['accepted'], seconds=row['seconds'],
            original_duties=duties, key_action=report['key_action'],
            instrument=report.get('triangle_intersections'),
            self_crossings=report.get('mesh_self', {}).get('unexpected_surface_intersections'),
            reason=report.get('reason'))), flush=True)
        if args.continuation:
            if not report['accepted']:
                break
            earlier_wrist = prior_wrist
            prior_wrist = None if previous_hand is None else np.array(previous_hand['wrist'])
            previous_hand = candidate
    result = dict(schema='piano-skin-key-action-trial/v1', status='reported', side=args.side,
        hand_scale=.7284, **provenance, requested_frames=indices,
        attempted_frames=[r['frame'] for r in records], continuation=args.continuation,
        all_requested_frames_attempted=len(records)==len(indices),
        all_original_duties_actuated=bool(records) and len(records)==len(indices) and all(r['accepted'] for r in records),
        geometry_proposal_is_not_achieved_actuation=True,
        protocol=dict(proposed_depth=args.proposed_depth, minimum_depth=args.minimum_depth, iterations=args.iterations,
            passes=args.passes, feasibility_iterations=args.feasibility_iterations,
            release_duties=args.release_duties, maximum_release_depth=args.maximum_release_depth,
            maximum_wrist_jerk_m_s3=args.max_wrist_jerk, wrist_jerk_weight=args.wrist_jerk_weight,
            jerk_history='three accepted native wrists; first three frames have no jerk constraint'),
        records=records, performance_accepted=False, rig_promoted=False)
    save(args.out/'report.json', result)
    save(args.out/'diagnostic.anim.json', diagnostic)
    print('SAMPLED_ACTION_REPORTED; PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED', flush=True)


if __name__ == '__main__':
    main()

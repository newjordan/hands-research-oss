"""Pinned single-boundary feasibility restoration, not chronological playback.

Retains the current short-hand source, physical note owners, finite contact
regions, locked wrist attitude and original following-frame speed bounds.
Rejected coordinates are reconstructed ONLY for labelled diagnostic auditing.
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
from blockout import midi, piano
from blockout.piano_geometry import scene_from_animation
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import restore_pose, pose_vector, continuous_elbow
from blockout.skin import Skin
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_playing_audit import physical_gate_view

from lab.skin_action_trial import original_duties

SOURCE = ROOT/'artifacts/realism/short_hand_front_keys_v1'
SEED = ROOT/'artifacts/realism/short_hand_front_keys_skin_three_passes_v2/RESULT.json'


def bounded_ring_seed(rig, hand, following, dt, fraction):
    """Change initialization only, inside the unchanged joint/rate interval."""
    if not np.isfinite(fraction) or not 0 <= fraction <= 1:
        raise ValueError('Ring PIP fraction must lie in [0,1]')
    initial, neighbor = pose_vector(rig, hand), pose_vector(rig, following)
    lower = np.maximum(rig.lo, neighbor[6:] - 12. * dt)
    upper = np.minimum(rig.hi, neighbor[6:] + 12. * dt)
    if np.any(lower > upper):
        raise ValueError('Original following-frame bounds have no intersection')
    dofs = [(bone, dof) for chain in rig.chains for bone, dof, *_ in chain.dofs]
    index = dofs.index(('finger4-2', 'flex'))
    seed = np.r_[np.zeros(6), np.clip(initial[6:], lower, upper)]
    seed[6 + index] = lower[index] + fraction * (upper[index] - lower[index])
    return seed, dict(joint='finger4-2.flex', fraction=fraction,
                     lower_rad=float(lower[index]), upper_rad=float(upper[index]),
                     source_rad=float(initial[6 + index]), seed_rad=float(seed[6 + index]))


def reconstruct_boundary(animation, report, rig, proposed):
    """Side-aware rejected iterate export, never accepted playback."""
    if report['accepted']:
        raise ValueError('Only rejected iterates may be reconstructed')
    frame = copy.deepcopy(proposed)
    hand = frame['hands'][rig.side]
    z = np.asarray(report['numerical_iterate']['solver_coordinates'], float)
    if z.shape != (len(rig.lo) + 6,) or not np.isfinite(z).all() or np.any(z[3:6] != 0):
        raise ValueError('Finite locked-rotation numeric state required')
    x = z.copy()
    x[:3] = np.asarray(hand['root']['pos']) + z[:3] / 1000.
    rotation, root, points = rig.points(x, np.asarray(hand['root']['rot']))
    elbow = continuous_elbow(frame['body']['shoulders'][rig.side], root, hand['elbow'])
    hand.update(wrist=root.tolist(), angles=rig.angles(x), fingers=np.asarray(points).tolist(),
                pads=np.asarray(rig.effectors(points, rig._rots)).tolist(), elbow=elbow.tolist())
    hand['root'].update(pos=root.tolist(), rot=rotation.tolist())
    frame['body']['elbows'][rig.side] = elbow.tolist()
    if hand['root']['rot'] != animation['frames'][0]['hands'][rig.side]['root']['rot']:
        raise AssertionError('Locked wrist rotation changed')
    return frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--seed', choices=('source', 'three_pass'), required=True)
    parser.add_argument('--side', choices=('L', 'R'), default='L')
    parser.add_argument('--ring-pip-fraction', type=float,
                        help='Source-seed branch experiment within original anatomical/rate bounds')
    parser.add_argument('--feasibility', type=int, default=100)
    parser.add_argument('--iterations', type=int, default=50)
    parser.add_argument('--passes', type=int, default=4)
    args = parser.parse_args()
    if args.feasibility < 1 or args.iterations < 1 or args.passes < 1:
        parser.error('Positive budgets required')
    if args.seed == 'three_pass' and args.side != 'L':
        parser.error('The historical three-pass seed is left-hand only')
    if args.ring_pip_fraction is not None and (args.seed != 'source'
            or not np.isfinite(args.ring_pip_fraction) or not 0 <= args.ring_pip_fraction <= 1):
        parser.error('--ring-pip-fraction requires source seed and a finite value in [0,1]')
    out = args.out.resolve()
    a = json.loads((SOURCE/'performance.anim.json').read_text())
    require_current_hand_model(a)
    seed_result = json.loads(SEED.read_text())
    if seed_result['protocol']['source_sha256'] != sha(SOURCE/'performance.anim.json'):
        raise ValueError('Seed and original source differ')
    if seed_result['first_failure']['frame'] != 0 or seed_result['first_failure']['side'] != 'L':
        raise ValueError('The seed must be the paired frame0 left-hand failure')
    seed = (np.asarray(seed_result['first_failure']['report']['numerical_iterate']['solver_coordinates'])
            if args.seed == 'three_pass' else None)
    notes = [midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    view = physical_gate_view(a, notes)
    require_current_hand_model(view)
    f = copy.deepcopy(a['frames'][0])
    duties = {s: [(d['digit'], d['pitch']) for d in original_duties(view, f, s)] for s in ('L', 'R')}
    if any(d is None for values in duties.values() for d, _ in values):
        raise ValueError('Ambiguous original duty')
    for values in duties.values():
        for d, pitch in values:
            f['keys'][str(pitch)] = 1.
    side = args.side
    rig, skin = HandRig(side), Skin(side, scale=.7284)
    surface, _ = surface_geometry(skin)
    following = a['frames'][1]['hands'][side]
    branch = None
    if args.ring_pip_fraction is not None:
        seed, branch = bounded_ring_seed(rig, f['hands'][side], following,
                                         1. / a['fps'], args.ring_pip_fraction)
    files = [SOURCE/'performance.anim.json', SOURCE/'notes.json', SOURCE/'KEY_PLAN.json', SEED,
             Path(__file__), ROOT/'blockout/rig/skin_contact.py',
             ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/hand_model/skeleton.json']
    out.mkdir(parents=True, exist_ok=False)
    protocol = dict(schema='short-hand-boundary-feasibility/v1', status='reported', seed=args.seed,
        source_sha256={str(p.relative_to(ROOT)): sha(p) for p in files},
        frame=0, side=side, physical_time=a['start']+f['t'], initialization_branch=branch,
        hand_model_id=a['hand_model_id'], scale=.7284, wrist_attitude_locked=True,
        original_following_frame=True, prior_frame_available=False,
        feasibility_iterations=args.feasibility, iterations=args.iterations, passes=args.passes,
        hard_rates=dict(joints_rad_s=12., wrist_m_s=.8, wrist_rad_s=4., elbow_rad_s=4.),
        performance_accepted=False, continuous_time_certified=False, naturalness_validated=False)
    publish(out/'PROTOCOL.json', protocol)
    start = time.monotonic()
    report, hand = restore_pose(rig, skin, surface, f['hands'][side],
        scene_from_animation(a, f, music_desk=True), f['body']['shoulders'][side],
        None, pose_vector(rig, following), 1./a['fps'], allow_wrist=True, allow_rotation=False,
        max_joint_speed=12., max_wrist_speed=.8, wrist_range=.035,
        iterations=args.iterations, passes=args.passes, feasibility_iterations=args.feasibility,
        following_hand=following, max_root_speed=4., max_elbow_speed=4., triangle_mode='sat',
        rolling_contacts=duties[side], skin_pair_mode='complete_interior', initial_seed=seed,
        rolling_depth_ranges={d: piano.contact_depth_ranges(f['hands'][side], a['contact_depth_policy'])[d]
                              for d, _ in duties[side]})
    if report['accepted']:
        f['hands'][side] = hand
        f['body']['elbows'][side] = hand['elbow']
    else:
        f = reconstruct_boundary(a, report, rig, f)
    vertices = surface[0] @ skin.from_frame(f['hands'][side])
    audit = evaluate_vertices(view, f, side, vertices, skin, surface)
    # Export one labelled static research site. It must never be played as a
    # replacement for the 96-frame source or called a source-connected motion.
    display = copy.deepcopy(view)
    display.pop('qa', None)
    display.update(frames=[f], diagnostic_only=True,
        diagnostic_scope='One static feasibility boundary; no playback or chronological certificate',
        performance_accepted=False)
    publish(out/'display.anim.json', display)
    publish(out/'duty_source.anim.json', view)
    result = dict(status='reported', protocol=protocol, report=report, independent_cpu=audit,
        seconds=time.monotonic()-start, performance_accepted=False, rig_promoted=False)
    publish(out/'RESULT.json', result)
    print(json.dumps(dict(seed=args.seed, accepted=report['accepted'],
        sampled_action_clear=audit['sampled_action_clear'], penetration_mm=report['final_penetration_mm'],
        proxy_clearance_mm=report['proxy_self_clearance_mm'], speed=report['maximum_joint_speed_rad_s'],
        history=report['history'])), flush=True)
    print('BOUNDARY_CPU_PASS' if report['accepted'] and audit['sampled_action_clear'] else
          'BOUNDARY_CPU_FAIL; PERFORMANCE_NOT_ACCEPTED', flush=True)
    raise SystemExit(0 if report['accepted'] and audit['sampled_action_clear'] else 2)


if __name__ == '__main__':
    main()

"""Sample a lab-only middle-joint curve over the existing wrist/ring corridor.

Only middle coordinates come from the two trial animations. Their wrists and
other digits are NOT transplanted. Exports an explicitly right-hand-only,
skin-derived keyboard diagnostic, never a full performance or production rig.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial

from blockout.mesh_self import quad_self_intersections
from blockout.rig.skin_contact import pose_vector
from blockout.rig.pose_io import require_current_hand_model
from blockout.skin import Skin
from lab.piano_axial_skin import AxialSkin
from lab.piano_phase_skin_refit import evaluate, export_hand
from lab.piano_preparation_curve import PHASE, extrema
from lab.short_hand_continuous_skin_repair import surface_geometry


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sites', type=int, default=33)
    parser.add_argument('--reuse-measurements', type=Path,
                        help='Repackage identical earlier samples; independent audit still required')
    args = parser.parse_args()
    if args.sites < 2:
        raise ValueError('At least two source-time samples required')
    args.out.mkdir(parents=True, exist_ok=False)
    data = json.loads((args.trial/'curve.json').read_bytes())
    spec = importlib.util.spec_from_file_location('axial_curve_source', args.trial/'solver.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    curve = module.Curve(data['source'], data['first'], data['second'])
    require_current_hand_model(curve.source)
    controls = np.asarray(data['controls'])
    first = json.loads(args.first.read_bytes())
    second = json.loads(args.second.read_bytes())
    for endpoint in (first, second):
        require_current_hand_model(endpoint)
        if endpoint['hand_scale'] != curve.source['hand_scale']:
            raise ValueError('Endpoint scale differs')
    a = first['frames'][15]['hands']['R']
    b = second['frames'][18]['hands']['R']
    q0 = pose_vector(curve.rig, a)[14:18]
    q1 = pose_vector(curve.rig, b)[14:18]
    skin = AxialSkin('R', scale=curve.source['hand_scale'])
    surface, distal = surface_geometry(skin)
    prior = old_frames = None
    if args.reuse_measurements:
        prior = json.loads((args.reuse_measurements/'RESULT.json').read_bytes())['rows']
        old_frames = json.loads((args.reuse_measurements/'samples.anim.json').read_bytes())['frames']
        if len(prior) != args.sites or len(old_frames) != args.sites:
            raise ValueError('Reuse requires exact same sample count')
    rows, frames = [], []
    for i, u in enumerate(np.linspace(0, 1, args.sites)):
        frame = curve.frame(float(u), controls)
        hand = frame['hands']['R']
        q = pose_vector(curve.rig, hand)
        q[14:18] = (1-PHASE(u))*q0+PHASE(u)*q1
        hand = export_hand(curve.rig, hand, q, np.asarray(hand['root']['rot']),
                           frame['body']['shoulders']['R'])
        frame['hands']['R'] = hand
        if prior is not None:
            if frame != old_frames[i] or abs(prior[i]['u']-u) > 1e-12:
                raise ValueError('Reused measurement does not match exact generated frame')
            row = copy.deepcopy(prior[i])
        else:
            ss = quad_self_intersections(surface[0]@skin.from_frame(hand), surface[1])
            action = evaluate(curve.source, frame, 'R', hand, skin, surface, distal)
            held = next((r for r in action['per_digit']
                         if r['digit'] == 1 and r['pitch'] == 69), None)
            angles = pose_vector(curve.rig, hand)[6:]
            row = dict(u=float(u), crossings=ss['unexpected_surface_intersections'],
                       self_clear=ss['surface_intersection_clear'],
                       degenerate=ss['degenerate_triangles'], contacts=action,
                       wrong_half={k: v for k, v in action['actions'].items()
                                   if k != '69' and v >= .5},
                       held_ok=bool(held and held['depth'] >= .8 and held['supported']),
                       bounds_ok=bool(np.all(angles >= curve.rig.lo-1e-8)
                                      and np.all(angles <= curve.rig.hi+1e-8)))
        row['index'] = i
        row['score_time'] = curve.source['start']+frame['t']
        frame['source_key_commands'] = copy.deepcopy(frame['keys'])
        frame['keys'] = copy.deepcopy(row['contacts']['actions'])
        for key in ('qa', 'validation', 'performance_accepted'):
            frame.pop(key, None)
        rows.append(row)
        frames.append(frame)
        print('AXIAL_CURVE_SITE', i, u, row['crossings'],
              row['contacts']['achieved_scene']['triangle_box_pairs'], flush=True)
    joint, _ = curve.polynomials(controls)
    for j in range(4):
        joint[8+j] = Polynomial([q0[j]])+PHASE*(q1[j]-q0[j])
    analytic = curve.analytic(controls)
    for order, label in ((1, 'speed'), (2, 'acceleration'), (3, 'jerk')):
        analytic[label] = max(max(abs(x) for x in extrema(poly.deriv(order)))
                              / curve.duration**order for poly in joint)
    limits = np.array([extrema(poly) for poly in joint])
    analytic['joint_extrema_rad'] = limits.tolist()
    analytic['max_bound_excess_rad'] = float(max(0., np.max(curve.rig.lo-limits[:, 0]),
                                                np.max(limits[:, 1]-curve.rig.hi)))
    analytic['minimum_duration_for_12_rad_s'] = analytic['speed']*curve.duration/12
    animation = copy.deepcopy(curve.source)
    for key in ('qa', 'validation', 'performance_accepted'):
        animation.pop(key, None)
    animation['frames'] = frames
    animation['fps'] = (args.sites-1)/curve.duration
    animation['lab_diagnostic'] = dict(scope='Right-hand achieved-key scene only',
                                      production=False, source_joins_validated=False,
                                      other_hand_unvalidated=True, duties_unchanged=True)
    path = args.out/'samples.anim.json'
    path.write_text(json.dumps(animation))
    files = [args.trial/'curve.json', args.trial/'solver.py', args.first, args.second,
             Path(__file__), Path(__file__).with_name('piano_axial_skin.py'),
             Path(__file__).with_name('piano_preparation_curve.py')]

    report = dict(status='reported', rows=rows, analytic=analytic,
                  samples_sha256=sha(path), inputs={str(p.resolve()): sha(p) for p in files},
                  skin_policy=skin.lab_policy, duration_s=curve.duration,
                  middle_endpoint_degrees=np.rad2deg([q0, q1]).tolist(),
                  endpoint_scope='Only middle DOFs transferred, not trial wrist or ring',
                  reused_measurements_from=str(args.reuse_measurements) if prior is not None else None,
                  promoted=False, naturalness_accepted=False, continuous_clearance_proven=False,
                  source_joins_validated=False)
    (args.out/'RESULT.json').write_text(json.dumps(report, indent=2))
    skins = {s: Skin(s, scale=curve.source['hand_scale']) for s in 'LR'}
    checks = []
    for i, frame in enumerate(frames):
        total = sum(len(s.vertex_ids) for s in skins.values())
        base = np.empty((total, 3))
        for side, sk in skins.items():
            base[sk.vertex_ids] = sk.from_frame(frame['hands'][side])
        changed = base.copy()
        changed[skins['R'].vertex_ids] = skin.from_frame(frame['hands']['R'])
        np.savez_compressed(args.out/f'BASE_f{i}.npz', original=base, corrected=changed)
        checks.append(dict(frame=i, achieved_actions=frame['keys']))
    (args.out/'RENDER_CHECKS.json').write_text(json.dumps(dict(
        status='reported', source_sha256=sha(path), rows=checks)))


if __name__ == '__main__':
    main()

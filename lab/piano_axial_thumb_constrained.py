"""Test hard achieved-key constraints during thumb-reference optimization.

These weak, pooled MediaPipe angle bands are not a matched performance reference
or anatomical ground truth. Native zero is not geometric straightness. Every
export is freshly checked; optimization success never admits an experiment.
"""
import argparse
import copy
import hashlib
import json
import multiprocessing
from pathlib import Path

import numpy as np
from scipy.optimize import minimize, OptimizeResult

from blockout.skin_action import skin_key_action
from blockout.piano_geometry import scene_from_animation

from blockout import human_score as hs
from blockout.mesh_self import quad_self_intersections
from blockout.rig.playing_posture import audit_playing_posture
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector
from blockout.skin import ASSET
from lab import piano_phase_skin_refit as refit
from lab.piano_axial_level_curve import sha
from lab.piano_axial_skin import AxialSkin
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry

KEYS = ('thumb_mcp_flex', 'thumb_ip_flex', 'thumb_tip_pitch', 'thumb_abd')
_STATE = None


def thumb_measures(hand):
    values = hs.measures(hs.anim_points(hand), 'R')
    return np.array([values[k] for k in KEYS])


def measure(job):
    label, strength = job
    source, index, reference, budget = _STATE
    frame = copy.deepcopy(source['frames'][index])
    before = copy.deepcopy(frame['hands']['R'])
    rig = piano._rig('R')
    vector = pose_vector(rig, before)
    rotation = np.asarray(before['root']['rot'])
    shoulder = frame['body']['shoulders']['R']
    target = np.array([reference['measures'][k]['pooled']['p50'] for k in KEYS])
    # Marginal bands, not a joint distribution or a proposed hard anatomical box.
    sigma = np.array([max(5., (reference['measures'][k]['pooled']['p75']
                            - reference['measures'][k]['pooled']['p25']) / 1.35)
                      for k in KEYS])
    lower = np.array([reference['measures'][k]['pooled']['p5'] for k in KEYS])
    upper = np.array([reference['measures'][k]['pooled']['p95'] for k in KEYS])
    support_skin = AxialSkin('R', scale=source['hand_scale'])
    support_surface, support_distal = surface_geometry(support_skin)
    thumb_ids, thumb_triangles = support_distal[1]
    depth_cache = {}

    def key_depths(part):
        key = tuple(part)
        if key not in depth_cache:
            q = vector.copy()
            q[6:10] = part
            hand = refit.export_hand(rig, before, q, rotation, shoulder)
            points = (support_surface[0] @ support_skin.from_frame(hand))[thumb_ids]
            depths = []
            for pitch in (69, 70, 71):
                action = skin_key_action(points, lambda d, p=pitch: scene_from_animation(source,
                    dict(frame, keys={**frame['keys'], str(p): d})), pitch, triangles=thumb_triangles)
                depths.append(action.depth if action.supported or action.depth == 0. else 2.)
            depth_cache[key] = np.array(depths)
        return depth_cache[key]

    original_fit, original_skin = refit.least_squares, refit.Skin

    def augmented(fun, x0, **kwargs):
        if len(x0) != 4:
            raise ValueError('Reference experiment requires only four free thumb DOFs')

        def residual(part):
            q = vector.copy()
            q[6:10] = part
            hand = refit.export_hand(rig, before, q, rotation, shoulder)
            geometric = thumb_measures(hand)
            envelope = (np.maximum(lower-geometric, 0.) + np.minimum(upper-geometric, 0.)) / sigma
            return np.r_[fun(part), strength * envelope]

        def constraints(part):
            depths = key_depths(part)
            return np.r_[depths[0]-.81, .98-depths[0], .49-depths[1:]]

        bounds = list(zip(*kwargs['bounds']))
        fit = minimize(lambda part: float(residual(part) @ residual(part)), x0,
            method='SLSQP', bounds=bounds, constraints=[dict(type='ineq', fun=constraints)],
            options=dict(maxiter=budget, ftol=1e-8, eps=1e-5))
        return OptimizeResult(x=fit.x, success=fit.success, nfev=fit.nfev,
            cost=float(fit.fun)/2., message=fit.message,
            hard_key_constraints=constraints(fit.x).tolist())

    try:
        refit.Skin, refit.least_squares = AxialSkin, augmented
        info, candidate = refit.solve_site(copy.deepcopy(source), index, 'R',
            max_nfev=budget, self_rounds=2, initial_hand=copy.deepcopy(before),
            free_digits=[0], free_root=False, guard_triangle_pitches=[70, 73, 75])
    finally:
        refit.Skin, refit.least_squares = original_skin, original_fit
    # Transfer only the selected thumb; re-evaluate this precise serialized pose.
    hand = frame['hands']['R']
    for bone in ('finger1-1', 'finger1-2', 'finger1-3'):
        hand['angles'][bone] = candidate['angles'][bone]
    for field in ('fingers', 'pads'):
        hand[field][0] = candidate[field][0]
    frozen_before, frozen_after = copy.deepcopy(before), copy.deepcopy(hand)
    for h in (frozen_before, frozen_after):
        for bone in ('finger1-1', 'finger1-2', 'finger1-3'):
            h['angles'].pop(bone)
        for field in ('fingers', 'pads'):
            h[field] = h[field][1:]
    if frozen_before != frozen_after:
        raise ValueError('A nonselected serialized field changed')
    skin = AxialSkin('R', scale=source['hand_scale'])
    surface, distal = surface_geometry(skin)
    vertices = surface[0] @ skin.from_frame(hand)
    prior_vertices = surface[0] @ skin.from_frame(before)
    if not all(np.array_equal(vertices[distal[d][0]], prior_vertices[distal[d][0]])
               for d in (2, 3, 4, 5)):
        raise ValueError('Nonthumb supporting skin changed')
    action = refit.evaluate(source, frame, 'R', hand, skin, surface, distal)
    frame['source_key_commands'] = copy.deepcopy(frame['keys'])
    frame['keys'] = action['actions']
    self_audit = quad_self_intersections(vertices, surface[1])
    obligations = refit.duties(source, source['start']+frame['t'], 'R')
    if obligations != [(0, 69)]:
        raise ValueError('Only the original thumb A4 hold is in this experiment')
    held = any(r['digit'] == 1 and r['pitch'] == 69 and r['supported']
               and r['depth'] >= .8 for r in action['per_digit'])
    wrong = {k:v for k,v in action['actions'].items() if k != '69' and v >= .5}
    posture = audit_playing_posture(dict(source, frames=[frame]))
    q = pose_vector(rig, hand)[6:]
    gates = dict(held_support=held, no_wrong_half=not wrong,
        self_clear=self_audit['surface_intersection_clear'],
        no_degenerate=self_audit['degenerate_triangles'] == 0,
        instrument_clear=action['achieved_scene']['triangle_box_pairs'] == 0
            and action['achieved_scene']['max_penetration_mm'] <= .01,
        native_bounds=bool(np.isfinite(q).all() and np.all(q >= rig.lo-1e-7)
                           and np.all(q <= rig.hi+1e-7)),
        right_posture=not any(r['side'] == 'R' for r in posture['failures']))
    geometric = thumb_measures(hand)
    row = dict(label=label, strength=strength, gates=gates,
        all_static_gates=all(gates.values()),
        native_thumb_degrees=np.rad2deg(q[:4]).tolist(),
        geometric_thumb_degrees=dict(zip(KEYS, geometric.tolist())),
        prior_geometric_thumb_degrees=dict(zip(KEYS, thumb_measures(before).tolist())),
        pooled_targets_degrees=dict(zip(KEYS, target.tolist())),
        reference_sigma_degrees=dict(zip(KEYS, sigma.tolist())),
        normalized_reference_residual=float(np.linalg.norm((geometric-target)/sigma)),
        contacts=action, self=self_audit, posture=posture, wrong_half=wrong,
        optimizer=info, nonthumb_serialized_exact=True, nonthumb_distal_exact=True)
    print('CONSTRAINED_THUMB_SITE', label, row['geometric_thumb_degrees'], gates, flush=True)
    return row, frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--index', type=int, default=16)
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--nfev', type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.workers <= 3 or args.nfev < 1:
        raise ValueError('1..3 workers, positive solve budget required')
    sample_path, report_path = args.directory/'samples.anim.json', args.directory/'RESULT.json'
    samples_raw, report_raw = sample_path.read_bytes(), report_path.read_bytes()
    source, parent_report = json.loads(samples_raw), json.loads(report_raw)
    if hashlib.sha256(samples_raw).hexdigest() != parent_report['samples_sha256']:
        raise ValueError('Source samples not bound to parent report')
    require_current_hand_model(source)
    if abs(piano._rig('R').sk.scale-source['hand_scale']) > 1e-8:
        raise ValueError('Source/solver scale mismatch')
    if not 0 <= args.index < len(source['frames']):
        raise ValueError('Frame index outside source')
    files = [sample_path, report_path, Path(__file__), Path(refit.__file__), Path(hs.__file__),
             Path(hs.REF), ASSET, Path(__file__).with_name('piano_axial_skin.py'),
             Path(__file__).parents[1]/'blockout/hand_model/skeleton.json']
    inputs = {str(p.resolve()): sha(p) for p in files}
    if inputs[str(sample_path.resolve())] != hashlib.sha256(samples_raw).hexdigest() or inputs[str(report_path.resolve())] != hashlib.sha256(report_raw).hexdigest():
        raise ValueError('Parsed inputs changed')
    reference = json.loads(Path(hs.REF).read_bytes())
    if sha(hs.REF) != inputs[str(Path(hs.REF).resolve())]:
        raise ValueError('Reference changed while parsing')
    args.out.mkdir(parents=True, exist_ok=False)
    global _STATE
    _STATE = source, args.index, reference, args.nfev
    with multiprocessing.get_context('fork').Pool(args.workers) as pool:
        results = pool.map(measure, [('firm', 32.), ('strong', 128.), ('strongest', 512.)])
    outputs = {}
    for row, frame in results:
        candidate = copy.deepcopy(source)
        candidate['frames'] = [frame]
        for key in ('qa', 'validation', 'performance_accepted'):
            candidate.pop(key, None)
        candidate['lab_diagnostic'] = dict(production=False, static_only=True,
            source_joins_validated=False, naturalness_accepted=False,
            reference='Pooled MediaPipe marginals only, not matched motion or anatomical truth')
        p = args.out/(row['label']+'.anim.json')
        p.write_text(json.dumps(candidate, allow_nan=False))
        outputs[row['label']] = dict(path=str(p.resolve()), sha256=sha(p))
    if inputs != {str(p.resolve()): sha(p) for p in files}:
        raise ValueError('Input changed during reference search')
    with (args.out/'RESULT.json').open('x') as f:
        json.dump(dict(status='reported', rows=[row for row, _ in results], inputs=inputs,
            candidate_outputs=outputs,
            scope='Frozen-wrist soft human-reference envelopes plus hard achieved-key depth constraints; independent gates still required',
            reference_limitations=reference['method']['reliability'],
            continuous_clearance_proven=False, naturalness_accepted=False,
            trajectory_accepted=False, promoted=False), f, indent=2, allow_nan=False)
    print('CONSTRAINED_THUMB_REPORTED', [(row['label'], row['all_static_gates']) for row, _ in results], flush=True)


if __name__ == '__main__':
    main()

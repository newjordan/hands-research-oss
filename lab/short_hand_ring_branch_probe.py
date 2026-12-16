"""Measure a bounded free-ring initialization branch, not a repaired hand.

The complete independent source-duty audit is retained. Pair constraints are
frozen at original witness discovery so derivatives and branches are comparable.
No production pose, collision gate, note, model or animation is modified.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout import midi
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_feasibility_trial import SOURCE, bounded_ring_seed, reconstruct_boundary
from lab.short_hand_playing_audit import physical_gate_view
from lab.skin_action_trial import original_duties


def probe(out):
    animation = json.loads((SOURCE/'performance.anim.json').read_text())
    require_current_hand_model(animation)
    notes = [midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    view = physical_gate_view(animation, notes)
    proposed = copy.deepcopy(animation['frames'][0])
    for side in ('L', 'R'):
        for duty in original_duties(view, proposed, side):
            proposed['keys'][str(duty['pitch'])] = 1.
    rig, skin = HandRig('R'), Skin('R', scale=.7284)
    surface, _ = surface_geometry(skin)
    hand, following = proposed['hands']['R'], animation['frames'][1]['hands']['R']
    if any(d['digit'] == 4 for d in original_duties(view, proposed, 'R')):
        raise ValueError('This probe requires a free ring finger')
    dt = 1. / animation['fps']
    control = np.r_[np.zeros(6), pose_vector(rig, hand)[6:]]
    seed, branch = bounded_ring_seed(rig, hand, following, dt, .5)
    dofs = [(bone, dof) for chain in rig.chains for bone, dof, *_ in chain.dofs]
    lower = np.maximum(rig.lo, pose_vector(rig, following)[6:] - 12. * dt)
    upper = np.minimum(rig.hi, pose_vector(rig, following)[6:] + 12. * dt)
    control[6:] = np.clip(control[6:], lower, upper)
    coordinate = 6 + dofs.index(('finger4-2', 'flex'))

    def geometry(z):
        frame = reconstruct_boundary(animation, dict(accepted=False,
            numerical_iterate=dict(solver_coordinates=z.tolist())), rig, proposed)
        base = skin.from_frame(frame['hands']['R'])
        return frame, base, np.asarray(surface[0] @ base)

    _, base, vertices = geometry(control)
    pairs = SkinPairConstraints(*surface, 1e-5, 'complete_interior')
    source_self = pairs.update(vertices)
    pairs.build()
    keys = sorted(pairs.pairs)
    target = (1, 17565, 45680)
    if target not in pairs.pairs:
        raise ValueError('Previously identified source ring pair did not reproduce')
    target_index = keys.index(target)
    epsilon = 1e-4
    jacobian = []
    for index in range(6, len(control)):
        plus, minus = control.copy(), control.copy()
        plus[index] += epsilon
        minus[index] -= epsilon
        jacobian.append(float((pairs.evaluate(geometry(plus)[1])[target_index]
                               - pairs.evaluate(geometry(minus)[1])[target_index])
                              * 1000. / (2. * epsilon)))
    source_slack = float(pairs.evaluate(base)[target_index] * 1000.)
    derivative = jacobian[coordinate - 6]
    rows = []
    for fraction in (None, 0., .125, .25, .5, .75, 1.):
        z, description = ((control, dict(source_clamped=True)) if fraction is None else
            bounded_ring_seed(rig, hand, following, dt, fraction))
        frame, base, vertices = geometry(z)
        slack = pairs.evaluate(base) * 1000.
        audit = evaluate_vertices(view, frame, 'R', vertices, skin, surface)
        row = dict(fraction=fraction, branch=description, frozen_pair_minimum_mm=float(slack.min()),
                   frozen_violated_pairs=int(np.sum(slack < 0.)),
                   target_pair_slack_mm=float(slack[target_index]), audit=audit,
                   joint_rate_max_rad_s=float(np.abs(z[6:]-pose_vector(rig, following)[6:]).max()/dt),
                   anatomical_bounds_clear=bool(np.all(z[6:] >= rig.lo) and np.all(z[6:] <= rig.hi)),
                   original_duties=original_duties(view, frame, 'R'), performance_accepted=False)
        rows.append(row)
        print(json.dumps(dict(fraction=fraction, pair_slack_mm=row['target_pair_slack_mm'],
                              sampled_action_clear=audit['sampled_action_clear'])), flush=True)
    pins = [Path(__file__), ROOT/'lab/short_hand_feasibility_trial.py',
            SOURCE/'performance.anim.json', SOURCE/'notes.json', SOURCE/'KEY_PLAN.json',
            ROOT/'blockout/rig/skin_pair_constraints.py', ROOT/'blockout/triangle_contact.py',
            ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/hand_model/skeleton.json']
    result = dict(schema='short-hand-ring-branch-probe/v1', status='reported',
                  input_sha256={str(p.relative_to(ROOT)): sha(p) for p in pins},
                  hand_model_id=animation['hand_model_id'], hand_scale=.7284,
                  frame=0, side='R', target_pair=list(target),
                  source_pair_slack_mm=source_slack,
                  finite_difference_epsilon_rad=epsilon,
                  joint_derivatives_mm_per_rad=[dict(bone=b, dof=d, derivative=v)
                      for (b, d), v in zip(dofs, jacobian)],
                  linearized_required_ring_step_rad=-source_slack/derivative if derivative else None,
                  source_full_self=source_self, frozen_pair_summary=pairs.summary(), rows=rows,
                  all_branches_are_diagnostic_only=True, performance_accepted=False,
                  rig_promoted=False, continuous_time_certified=False, naturalness_validated=False)
    out.mkdir(parents=True, exist_ok=False)
    publish(out/'RESULT.json', result)
    print('BRANCH_MEASUREMENTS_REPORTED; PERFORMANCE_NOT_ACCEPTED', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    probe(args.out.resolve())

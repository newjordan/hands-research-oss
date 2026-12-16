"""Localize residual current-short-hand folds without replacing the full gate.

Export rejected states, rediscover all surface witnesses, and measure the deepest
SAT rows' gradients inside the unchanged temporal/anatomical box. A linear-program
bound is for a local linearization only, never a nonlinear feasibility certificate.
"""
import argparse
import copy
import json
import os
from collections import Counter
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.optimize import linprog
from blockout import midi
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_playing_audit import physical_gate_view


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    source = json.loads((SOURCE/'performance.anim.json').read_text())
    animation = json.loads((candidate/'display.anim.json').read_text())
    require_current_hand_model(source)
    require_current_hand_model(animation)
    if source['hand_model_id'] != animation['hand_model_id'] or source['hand_scale'] != .7284:
        raise ValueError('Immutable source anatomy required')
    rig, skin = HandRig('R'), Skin('R', scale=.7284)
    surface, _ = surface_geometry(skin)
    operator, faces = surface
    frame = animation['frames'][0]
    hand = frame['hands']['R']
    x = pose_vector(rig, hand)
    dt = 1./source['fps']
    neighbor = pose_vector(rig, source['frames'][1]['hands']['R'])
    lower = np.maximum(rig.lo, neighbor[6:]-12.*dt)
    upper = np.minimum(rig.hi, neighbor[6:]+12.*dt)
    dofs = [(bone, dof) for chain in rig.chains for bone, dof, *_ in chain.dofs]
    base = skin.from_frame(hand)
    vertices = operator @ base
    pairs = SkinPairConstraints(operator, faces, 1e-5, 'complete_interior')
    full_self = pairs.update(vertices)
    pairs.build()
    slack = pairs.evaluate(base)*1000.
    keys = sorted(pairs.pairs)
    indices = np.argsort(slack)[:min(12, len(slack))]
    gradients = []
    epsilon = 1e-4
    for i in range(6, len(x)):
        values = []
        for sign in (1., -1.):
            perturbed = x.copy()
            perturbed[i] += sign*epsilon
            posed = skin.pose(hand['root']['rot'], hand['root']['pos'],
                              rig.angles(perturbed), hand['elbow'])
            values.append(pairs.evaluate(posed)[indices]*1000.)
        gradients.append((values[0]-values[1])/(2*epsilon))
    jacobian = np.asarray(gradients).T
    rows = []
    for index, gradient in zip(indices, jacobian):
        support = [dict(bone=b, dof=d, derivative_mm_rad=float(g))
                   for (b,d),g in zip(dofs, gradient) if abs(g)>1e-4]
        # Maximize this row's local prediction over the entire legal joint box.
        best_delta = np.where(gradient >= 0, upper-x[6:], lower-x[6:])
        rows.append(dict(pair=list(keys[index]), incident=keys[index] in pairs.incident,
                         slack_mm=float(slack[index]), gradients=support,
                         best_linearized_slack_mm=float(slack[index]+gradient@best_delta)))
    # Maximize the common local minimum for these 12 rows. Root translation and
    # locked wrist rotation cannot change intrinsic hand self separation.
    objective = np.r_[np.zeros(len(dofs)), -1.]
    matrix = np.c_[-jacobian, np.ones(len(indices))]
    lp = linprog(objective, A_ub=matrix, b_ub=slack[indices],
                 bounds=list(zip(lower-x[6:], upper-x[6:]))+[(None,None)], method='highs')
    prediction = dict(success=bool(lp.success), message=lp.message,
                      scope='12 rediscovered SAT rows local linearization; not nonlinear feasibility')
    if lp.success:
        prediction.update(maximum_common_slack_mm=float(lp.x[-1]),
                          joint_step_rad=lp.x[:-1].tolist())
    notes = [midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    audit = evaluate_vertices(physical_gate_view(source, notes), frame, 'R', vertices, skin, surface)
    files = [Path(__file__), candidate/'display.anim.json', candidate/'RESULT.json',
             ROOT/'blockout/rig/skin_pair_constraints.py', ROOT/'blockout/triangle_contact.py',
             SOURCE/'performance.anim.json', ROOT/'blockout/hand_model/skin_bind.npz']
    result = dict(schema='short-hand-residual-folds/v1', status='reported', side='R', frame=0,
                  input_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},
                  complete_surface_audit=audit, pair_summary=pairs.summary(),
                  frozen_pair_minimum_mm=float(slack.min()) if len(slack) else None,
                  measured_deepest_rows=rows, local_linear_program=prediction,
                  finite_difference_epsilon_rad=epsilon, performance_accepted=False,
                  naturalness_validated=False, continuous_time_certified=False)
    args.out.mkdir(parents=True, exist_ok=False)
    publish(args.out/'RESULT.json', result)
    print(json.dumps(dict(rows=rows, local_linear_program=prediction)), flush=True)
    print('RESIDUAL_FOLDS_MEASURED; PERFORMANCE_NOT_ACCEPTED', flush=True)


if __name__ == '__main__':
    main()

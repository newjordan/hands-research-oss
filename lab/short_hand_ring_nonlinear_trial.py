"""Nonlinear ring-joint shape restoration on the unchanged current short hand.

This isolates intrinsic skin folding before any production motion substitution.
Coordinates are only the four ring DOFs inside the ORIGINAL next-frame/rate box;
wrist, non-ring joints, note ownership, skinning and anatomy stay fixed. Persistent
SAT witness residuals propose states; the complete independent gate decides them.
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
from scipy.optimize import differential_evolution, least_squares
from blockout import midi, piano
from blockout.piano_geometry import scene_from_animation
from blockout.rig.hand import HandRig
from blockout.rig.pose_io import require_current_hand_model
from blockout.rig.skin_contact import pose_vector
from blockout.rig.skin_envelope import RenderedContactEnvelope
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.skin import Skin
from lab.native_joint_path_trial import publish, sha
from lab.native_joint_path_audit import evaluate_vertices
from lab.short_hand_continuous_skin_repair import surface_geometry
from lab.short_hand_feasibility_trial import SOURCE
from lab.short_hand_playing_audit import physical_gate_view


def classify_pairs(pairs, weights, skin):
    # Dominant group labels are descriptive, never exemptions from the full gate.
    labels = []
    for name in skin.names:
        labels.append(name.split('-')[0] if name.startswith('finger') else name)
    counts, keys_by_group = Counter(), {}
    for key in sorted(pairs.pairs):
        diagonal, first, second = key
        ids = pairs.triangles[diagonal][[first, second]]
        groups = []
        for vertices in ids:
            means = weights[vertices].mean(0)
            groups.append(labels[int(means.argmax())])
        group = '/'.join(sorted(groups))
        counts[group] += 1
        keys_by_group.setdefault(group, []).append(key)
    return dict(counts), keys_by_group


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--generations', type=int, default=80)
    parser.add_argument('--seed', type=int, default=14)
    args = parser.parse_args()
    if args.generations < 1 or args.out.exists():
        parser.error('Positive generation budget and fresh output required')
    source = json.loads((SOURCE/'performance.anim.json').read_text())
    candidate = args.candidate.resolve()
    animation = json.loads((candidate/'display.anim.json').read_text())
    require_current_hand_model(source)
    require_current_hand_model(animation)
    if source['hand_scale'] != animation['hand_scale'] or animation['hand_scale'] != .7284:
        raise ValueError('Original anatomy and scale required')
    frame = copy.deepcopy(animation['frames'][0])
    hand = frame['hands']['R']
    rig, skin = HandRig('R'), Skin('R', scale=.7284)
    surface, _ = surface_geometry(skin)
    operator, faces = surface
    weights = np.asarray(operator @ skin.weights)
    x = pose_vector(rig, hand)
    neighbor = pose_vector(rig, source['frames'][1]['hands']['R'])
    lower = np.maximum(rig.lo, neighbor[6:] - 12./source['fps'])
    upper = np.minimum(rig.hi, neighbor[6:] + 12./source['fps'])
    if np.any(lower > upper) or np.any(x[6:] < lower-1e-10) or np.any(x[6:] > upper+1e-10):
        raise ValueError('Saved candidate outside original temporal/anatomical box')
    dofs = [(bone, dof) for chain in rig.chains for bone, dof, *_ in chain.dofs]
    indices = np.array([i+6 for i,(bone, _) in enumerate(dofs) if bone.startswith('finger4-')])
    bounds = list(zip(lower[indices-6], upper[indices-6]))
    base = skin.from_frame(hand)
    pairs = SkinPairConstraints(operator, faces, 1e-5, 'complete_interior')
    initial_self = pairs.update(operator @ base)
    pairs.build()
    groups, groups_keys = classify_pairs(pairs, weights, skin)
    keys = sorted(pairs.pairs)
    # Only ring intrinsic rows have meaningful control here. Every other row and
    # every original duty remains in the complete audit below.
    selected = np.array([i for i,key in enumerate(keys)
                         if key in set(groups_keys.get('finger4/finger4', []))], int)
    if not len(selected):
        raise ValueError('No intrinsic ring witnesses to restore')
    rows = (selected[:,None]*6 + np.arange(6)).ravel()
    stencil = pairs.stencil[rows]
    slacks = pairs.slacks[selected]
    pitches = [None]*5
    pitches[4] = 68
    depth_ranges = {5:piano.contact_depth_ranges(hand, source['contact_depth_policy'])[5]}
    envelope = RenderedContactEnvelope(skin, operator,
        scene_from_animation(source, frame, music_desk=True), pitches,
        hand['elbow'], frame['body']['shoulders']['R'], depth_ranges=depth_ranges)
    evaluations = 0

    def geometry(value):
        nonlocal evaluations
        evaluations += 1
        state = x.copy()
        state[indices] = value
        posed = skin.pose(hand['root']['rot'], hand['root']['pos'], rig.angles(state), hand['elbow'])
        return state, posed

    def residual(value):
        from blockout.triangle_contact import triangle_separation
        state, posed = geometry(value)
        triangles = (stencil @ posed).reshape(-1,2,3,3)
        slack = 1000.*(triangle_separation(triangles[:,0], triangles[:,1])-slacks)
        points = envelope.points(rig, state, np.asarray(hand['root']['rot']))[4]
        support = 1000.*envelope.tops[4].support_slack(points)
        # This contact envelope is an aid, not the independent duty certificate.
        return np.r_[np.minimum(slack,0), 5.*min(support,0)]

    def objective(value):
        r = residual(value)
        return float(r @ r)

    original_residual = residual(x[indices])
    args.out.mkdir(parents=True, exist_ok=False)
    protocol = dict(schema='short-hand-nonlinear-ring/v1', side='R', frame=0,
        source_anatomy=source['hand_model_id'], hand_scale=.7284,
        controlled_dofs=[dofs[i-6] for i in indices], original_bounds=bounds,
        initial_angles=x[indices].tolist(), fixed_nonring_and_wrist=True,
        note_ownership_unchanged=True, depth_commands=frame['keys'],
        optimizer='differential_evolution then bounded least_squares',
        generations=args.generations, random_seed=args.seed, popsize=10,
        initial_discovered_pair_groups=groups, intrinsic_ring_rows=len(selected),
        acceptance='unchanged independent complete hand geometry and original duty',
        input_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in
            [Path(__file__), candidate/'display.anim.json', candidate/'RESULT.json',
             SOURCE/'performance.anim.json', SOURCE/'KEY_PLAN.json',
             ROOT/'blockout/hand_model/skin_bind.npz', ROOT/'blockout/rig/skin_pair_constraints.py',
             ROOT/'blockout/triangle_contact.py', ROOT/'blockout/rig/skin_envelope.py']})
    publish(args.out/'PROTOCOL.json', protocol)
    progress = []
    def callback(value, convergence):
        entry = dict(generation=len(progress)+1, objective=objective(value),
                     angles=value.tolist(), convergence=float(convergence))
        progress.append(entry)
        if len(progress)%10 == 0:
            print(json.dumps(entry), flush=True)
        return False
    de = differential_evolution(objective, bounds, x0=x[indices], seed=args.seed,
        maxiter=args.generations, popsize=10, polish=False, tol=1e-8,
        callback=callback)
    ls = least_squares(residual, np.clip(de.x,np.array(bounds)[:,0],np.array(bounds)[:,1]),
                       bounds=np.array(bounds).T, max_nfev=100,
                       ftol=1e-10, xtol=1e-10, gtol=1e-10)
    state, posed = geometry(ls.x)
    after = copy.deepcopy(frame)
    h = after['hands']['R']
    _, _, points = rig.points(state, np.asarray(hand['root']['rot']))
    h.update(angles=rig.angles(state), fingers=np.asarray(points).tolist(),
             pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
    notes = [midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    view = physical_gate_view(source, notes)
    original_audit = evaluate_vertices(view, frame, 'R', operator @ base, skin, surface)
    audit = evaluate_vertices(view, after, 'R', operator @ posed, skin, surface)
    refreshed = SkinPairConstraints(operator, faces, 1e-5, 'complete_interior')
    final_self = refreshed.update(operator @ posed)
    final_groups, _ = classify_pairs(refreshed, weights, skin)
    assert h['root']==hand['root'] and h['elbow']==hand['elbow']
    assert all(h['angles'].get(bone)==hand['angles'].get(bone)
               for bone in h['angles'] if not bone.startswith('finger4-'))
    final_objective = objective(ls.x)
    result = dict(status='reported',protocol=protocol,evaluations=evaluations,
        search_progress=progress, de_success=bool(de.success),de_message=de.message,
        local_success=bool(ls.success),initial_objective=float(original_residual@original_residual),
        final_objective=final_objective, final_angles=ls.x.tolist(),
        initial_pair_groups=groups,final_pair_groups=final_groups,
        original_independent_cpu=original_audit,independent_cpu=audit,
        initial_self=initial_self, final_self=final_self,
        full_gate_pass=bool(audit['sampled_action_clear']),
        nonlinear_global_infeasibility_proven=False, performance_accepted=False,
        rig_promoted=False, continuous_time_certified=False)
    animation.update(frames=[after], diagnostic_only=True,performance_accepted=False,
        diagnostic_scope='Ring-only nonlinear shape experiment; not chronological playing')
    publish(args.out/'display.anim.json',animation)
    publish(args.out/'duty_source.anim.json',view)
    publish(args.out/'RESULT.json',result)
    print(json.dumps(dict(initial_groups=groups,final_groups=final_groups,
        evaluations=evaluations,independent_cpu=audit)),flush=True)
    print('BOUNDARY_CPU_PASS; PERFORMANCE_NOT_ACCEPTED' if audit['sampled_action_clear']
          else 'BOUNDARY_CPU_FAIL; PERFORMANCE_NOT_ACCEPTED',flush=True)
    return bool(audit['sampled_action_clear'])


if __name__ == '__main__':
    raise SystemExit(0 if main() else 2)

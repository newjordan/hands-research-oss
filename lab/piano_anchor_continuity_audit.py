"""Replay frozen piano candidates with necessary through-motion conditions.

Run from rig_realism with the recorded HAND_SCALE. No IK, candidate generation,
new smoothing primitive or geometry admission is performed. The only hashes
allowed to differ between the baseline and expanded protocols are the three
planner modules already identified by the preparation experiment; current
inputs must match the expanded protocol exactly. Outputs are created once.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout import midi
from blockout.key_actions import source_digest, source_records
from blockout.rig.hand import HandRig
from blockout.rig.hand_continuity import classify_continuity
from blockout.rig.hand_potential import Budget, Duty, Layer, Limits, State, solve_matrix
from blockout.rig.piano_potential import NativeSpec


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--expanded', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--speed-capped', action='store_true',
                        help='Also require shared speed-capped scalar endpoint velocities')
    parser.add_argument('--position-bounded-joints', action='store_true',
                        help='Require anatomical joint-limit viability (implies --speed-capped; excludes wrist search box)')
    args = parser.parse_args()
    if args.position_bounded_joints:
        args.speed_capped = True
    if args.out.exists():
        parser.error('Output must not exist; earlier measurements are immutable')
    roots = (args.baseline, args.expanded)
    frozen_paths = [r/name for r in roots for name in
                    ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'matrices.npz')]
    protocols = [json.loads((r/'PROTOCOL.json').read_text()) for r in roots]
    baseline, expanded = protocols
    for key in ('source_sha256', 'source_records', 'selected_source_ids', 'side', 'times',
                'spec', 'budget', 'samples', 'hand_scale', 'geometry', 'physical_releases'):
        if baseline[key] != expanded[key]:
            raise ValueError(f'Comparison condition changed: {key}')
    if os.environ.get('HAND_SCALE') != expanded['hand_scale']:
        raise ValueError('HAND_SCALE must exactly match the recorded experiment')
    current = {str(p): digest(p) for p in expanded['input_hashes']}
    if current != expanded['input_hashes']:
        raise ValueError('Expanded-run model/source/implementation has changed')
    allowed = {Path(p).resolve() for p in ('blockout/rig/hand_potential.py',
                                         'blockout/rig/piano_potential.py',
                                         'lab/piano_potential_matrix.py')}
    differences = {p: dict(baseline=h, expanded=expanded['input_hashes'].get(p))
                   for p, h in baseline['input_hashes'].items()
                   if h != expanded['input_hashes'].get(p)}
    if any(Path(p).resolve() not in allowed for p in differences):
        raise ValueError('Non-planner baseline model/source changed')
    midi_paths = [p for p in current if p.endswith('.mid')]
    if len(midi_paths) != 1:
        raise ValueError('Exactly one original MIDI source required')
    notes = midi.read(midi_paths[0])
    if source_records(notes) != expanded['source_records'] or source_digest(notes) != expanded['source_sha256']:
        raise ValueError('Actual MIDI source notes differ from recorded source')
    new_paths = [Path(__file__), Path('blockout/rig/hand_continuity.py')]
    paths = list(dict.fromkeys([*frozen_paths, *map(Path, current), *new_paths]))
    before = {str(p): digest(p) for p in paths}
    duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                   for r in expanded['source_records'] if r['source_id'] in expanded['selected_source_ids'])
    spec = NativeSpec(**expanded['spec'])
    rig = HandRig(expanded['side'])
    n = len(rig.lo)
    limits = Limits(tuple(np.r_[[-1., -.25, -.03], rig.lo]),
                    tuple(np.r_[[1.5, .10, .18], rig.hi]),
                    (spec.wrist_speed,)*3+(spec.joint_speed,)*n,
                    (spec.wrist_acceleration,)*3+(spec.joint_acceleration,)*n,
                    spec.wrist_speed, spec.wrist_acceleration)
    labels = ['wrist x', 'wrist y', 'wrist z']
    labels += [f'{bone} {kind}' for chain in rig.chains for bone, kind, *_ in chain.dofs]
    budget = Budget(**expanded['budget'])
    reports, candidate_rows = [], []
    for root, protocol in zip(roots, protocols):
        rows = json.loads((root/'candidates.json').read_text())
        candidate_rows.append(rows)
        layers = tuple(Layer(row['time'], tuple(State(**s) for s in row['states'])) for row in rows)
        if [l.time for l in layers] != protocol['times']:
            raise ValueError('Candidate clock differs from protocol')
        with np.load(root/'matrices.npz', allow_pickle=False) as saved:
            unary = tuple(saved[f'unary_{i:03d}'].copy() for i in range(len(layers)))
            transitions = tuple(saved[f'transition_{i:03d}'].copy() for i in range(len(layers)-1))
        # Separate unchanged-admission replay verifies every saved static cost and
        # every originally admitted primitive cost. It does NOT rerun geometry.
        names = {s.name for l, u in zip(layers, unary) for s, v in zip(l.states, u) if np.isfinite(v)}
        original = solve_matrix(layers, duties, limits, samples=protocol['samples'], budget=budget,
            state_gate=lambda layer, state, active: () if state.name in names else ('saved static rejection',))
        if not all(np.array_equal(a, b) for a, b in zip(unary, original.state_costs)):
            raise ValueError('Saved static costs did not reproduce')
        if not all(np.array_equal(old[np.isfinite(old)], now[np.isfinite(old)])
                   for old, now in zip(transitions, original.transitions)):
            raise ValueError('Originally admitted edge costs changed')
        report = classify_continuity(layers, duties, limits, unary, budget=budget,
                                     speed_capped=args.speed_capped,
                                     position_bounded_coordinates=(tuple(range(3, n+3))
                                         if args.position_bounded_joints else None))
        if args.position_bounded_joints:
            for centre in report['centres']:
                witness = centre['best_position_triple']
                if witness is not None:
                    ci = centre['centre_layer']
                    witness['coordinate_name'] = labels[witness['coordinate']]
                    witness['state_names'] = [layers[i].states[witness[key]].name for i, key in
                        ((ci-1, 'left_state'), (ci, 'middle_state'), (ci+1, 'right_state'))]
        if args.speed_capped:
            for centre in report['centres']:
                witness = centre['best_velocity_triple']
                if witness is not None:
                    ci = centre['centre_layer']
                    witness['coordinate_name'] = labels[witness['coordinate']]
                    witness['state_names'] = [layers[i].states[witness[key]].name for i, key in
                        ((ci-1, 'left_state'), (ci, 'middle_state'), (ci+1, 'right_state'))]
        for centre in report['centres']:
            witness = centre['best_triple']
            if witness is None:
                continue
            centre['time'] = layers[centre['centre_layer']].time
            ci = centre['centre_layer']
            witness['state_names'] = [layers[i].states[witness[key]].name for i, key in
                ((ci-1, 'left_state'), (ci, 'middle_state'), (ci+1, 'right_state'))]
            coordinate = witness['coordinate']
            witness['coordinate_name'] = labels[coordinate] if coordinate is not None else None
            vin, vout = np.array(witness['incoming_secant']), np.array(witness['outgoing_secant'])
            jump = vout-vin
            lower_bounds = abs(jump)/witness['half_span_seconds']
            witness['coordinates'] = sorted([dict(name=label, incoming_average_velocity=float(a),
                outgoing_average_velocity=float(b), acceleration_lower_bound=float(lower),
                acceleration_limit=float(limit), ratio=float(lower/limit))
                for label, a, b, lower, limit in zip(labels, vin, vout, lower_bounds, limits.acceleration)],
                key=lambda row: -row['ratio'])
        report['frozen_directory'] = str(root)
        report['saved_unary_costs_reproduced'] = True
        report['original_admitted_edge_costs_reproduced'] = True
        reports.append(report)
    for old, new in zip(*candidate_rows):
        if old['time'] != new['time'] or old['states'] != new['states'][:len(old['states'])]:
            raise ValueError('Original candidate prefix changed')
    output = dict(schema='piano-anchor-continuity-audit/v1', source_sha256=expanded['source_sha256'],
        selected_source_ids=expanded['selected_source_ids'], source_notes_unchanged=True,
        times_unchanged=True, limits=asdict(limits), limits_unchanged=True,
        original_candidate_prefix_unchanged=True, baseline_to_expanded_code_changes=differences,
        input_hashes=before, baseline=reports[0], expanded=reports[1],
        native_geometry_rerun=False, full_skin_checked=False, interhand_checked=False,
        arm_checked=False, naturalness_validated=False, performance_accepted=False)
    if args.position_bounded_joints:
        output.update(schema='piano-position-bounded-continuity-audit/v1',
                      position_bound_scope='anatomical joint coordinates only; wrist candidate-search box excluded')
    if {str(p): digest(p) for p in paths} != before:
        raise ValueError('Inputs changed during replay')
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'RESULT.json').write_text(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(output=str(args.out), source_notes_unchanged=True,
        baseline_first_disconnected_layer=reports[0]['first_disconnected_layer'],
        expanded_first_disconnected_layer=reports[1]['first_disconnected_layer'],
        expanded_centres=[{k: v for k, v in c.items() if k != 'best_triple'} for c in reports[1]['centres']],
        performance_accepted=False), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()

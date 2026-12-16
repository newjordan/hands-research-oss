"""Audit saved finite poses with interpolant-independent endpoint speed bounds.

Reuses the recorded unary mask; does not re-run native geometry or change any
candidate, source time, speed threshold or stored matrix. Native model/source
hashes must still match, except the intentionally edited hand_potential module.
The output is a necessary-condition diagnosis, NOT a new performance admission.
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
from blockout.rig.hand_potential import Duty, Layer, Limits, State, solve_matrix
from blockout.rig.piano_potential import NativeSpec


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    protocol_path = args.frozen/'PROTOCOL.json'
    protocol = json.loads(protocol_path.read_text())
    if os.environ.get('HAND_SCALE') != protocol['hand_scale']:
        parser.error('HAND_SCALE must exactly match the recorded native run')
    changed = {p: dict(recorded=h, current=digest(Path(p)))
               for p, h in protocol['input_hashes'].items() if digest(Path(p)) != h}
    if set(changed)-{'blockout/rig/hand_potential.py'}:
        raise RuntimeError(f'Unexpected model/source changes: {list(changed)}')
    # Verify source records against the actual MIDI, not just a copied digest.
    midi_paths = [Path(p) for p in protocol['input_hashes'] if p.endswith('.mid')]
    if len(midi_paths) != 1:
        raise ValueError('This replay requires exactly one recorded MIDI source')
    notes = midi.read(str(midi_paths[0]))
    if source_records(notes) != protocol['source_records'] or source_digest(notes) != protocol['source_sha256']:
        raise RuntimeError('Original source notes changed')
    frozen_paths = [args.frozen/p for p in ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'matrices.npz')]
    input_paths = list(dict.fromkeys([Path(__file__), *map(Path, protocol['input_hashes']), *frozen_paths]))
    input_hashes = {str(p): digest(p) for p in input_paths}
    rows = json.loads((args.frozen/'candidates.json').read_text())
    layers = tuple(Layer(row['time'], tuple(State(**s) for s in row['states'])) for row in rows)
    if [l.time for l in layers] != protocol['times']:
        raise RuntimeError('Frozen candidate clocks differ from protocol')
    ids = set(protocol['selected_source_ids'])
    duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                   for r in protocol['source_records'] if r['source_id'] in ids)
    spec = NativeSpec(**protocol['spec'])
    rig = HandRig(protocol['side'])
    n = len(rig.lo)
    limits = Limits(tuple(np.r_[[-1., -.25, -.03], rig.lo]),
                    tuple(np.r_[[1.5, .10, .18], rig.hi]),
                    (spec.wrist_speed,)*3+(spec.joint_speed,)*n,
                    (spec.wrist_acceleration,)*3+(spec.joint_acceleration,)*n,
                    spec.wrist_speed, spec.wrist_acceleration)
    with np.load(args.frozen/'matrices.npz', allow_pickle=False) as saved:
        unary = tuple(saved[f'unary_{i:03d}'] for i in range(len(layers)))
        transitions = tuple(saved[f'transition_{i:03d}'] for i in range(len(layers)-1))
    admitted_names = {s.name for l, u in zip(layers, unary) for s, cost in zip(l.states, u) if np.isfinite(cost)}
    result = solve_matrix(layers, duties, limits, samples=protocol['samples'],
                          state_gate=lambda l, s, active: () if s.name in admitted_names else ('recorded unary rejection',))
    if not all(np.array_equal(a, b) for a, b in zip(unary, result.state_costs)):
        raise RuntimeError('Recorded native unary costs/masks did not reproduce')
    # Geometry is not rerun: unchanged rest-quintic motion limits must at least
    # retain every originally admitted edge, with identical soft motion costs.
    for old, current in zip(transitions, result.transitions):
        admitted = np.isfinite(old)
        if not np.array_equal(old[admitted], current[admitted]):
            raise RuntimeError('Original admitted edge motion costs changed')
    labels = ['wrist x', 'wrist y', 'wrist z']
    labels += [f'{bone} {kind}' for ch in rig.chains for bone, kind, *_ in ch.dofs]
    report = result.reachability
    for row in report['boundaries']:
        witness = row['best_pair']
        if witness is not None and witness['coordinate'] is not None:
            witness['coordinate_name'] = labels[witness['coordinate']]
    old_result = json.loads((args.frozen/'RESULT.json').read_text())
    first = report['first_speed_disconnected_layer']
    detail = None
    if first is not None and first > 0:
        i = first-1
        witness = report['boundaries'][i]['best_pair']
        if witness is not None:
            a, b = (layers[j].states[witness[k]] for j, k in ((i, 'left_state'), (first, 'right_state')))
            qa, qb = np.asarray(a.q), np.asarray(b.q)
            dt = layers[first].time-layers[i].time
            detail = dict(left_time=layers[i].time, right_time=layers[first].time,
                          left_state=asdict(a), right_state=asdict(b),
                          coordinates=sorted([dict(name=label, displacement=float(abs(y-x)),
                                                   average_speed=float(abs(y-x)/dt), speed_limit=float(limit),
                                                   utilization=float(abs(y-x)/dt/limit))
                                              for label, x, y, limit in zip(labels, qa, qb, limits.speed)],
                                             key=lambda row: -row['utilization']))
    output = dict(schema='piano-speed-reachability-audit/v1', frozen_directory=str(args.frozen),
                  input_hashes=input_hashes, intentional_code_changes=changed,
                  source_sha256=protocol['source_sha256'], source_notes_unchanged=True,
                  clocks_unchanged=True, candidate_poses_unchanged=True,
                  recorded_unary_costs_reproduced=True, original_admitted_edge_costs_reproduced=True,
                  original_first_dead_layer=old_result['dead_layer'], original_status=old_result['status'],
                  original_static_gate_mask_reused=True, native_geometry_rerun=False,
                  speed_limits_unchanged=True, limits=asdict(limits),
                  reachability=report, first_disconnect_detail=detail,
                  full_skin_checked=False, interhand_checked=False, arm_checked=False,
                  naturalness_validated=False, performance_accepted=False)
    if {str(p): digest(p) for p in input_paths} != input_hashes:
        raise RuntimeError('Inputs changed during diagnostic replay')
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'RESULT.json').write_text(json.dumps(output, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(minimum_uniform_speed_scale_lower_bound=report['minimum_uniform_speed_scale_lower_bound'],
                          first_speed_disconnected_layer=first,
                          original_first_dead_layer=old_result['dead_layer'],
                          boundaries=report['boundaries'], performance_accepted=False), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()

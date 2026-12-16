"""Rebuild frozen native piano graphs and test rigid-wrist hover proposals.

Run with the recorded HAND_SCALE. Reuses existing source, limits, candidate
families and native gates; new proposals are additive. Outputs are immutable.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout import midi
from blockout.key_actions import source_digest, source_records
from blockout.rig.hand_approach import add_rigid_approaches
from blockout.rig.hand_continuity import classify_continuity
from blockout.rig.hand_potential import Budget, Duty
from blockout.rig.piano_potential import NativeMatrix, NativeSpec


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--expanded', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Output must not exist')
    roots = (args.baseline, args.expanded)
    protocols = [json.loads((r/'PROTOCOL.json').read_text()) for r in roots]
    base, expanded = protocols
    for key in ('source_sha256', 'source_records', 'selected_source_ids', 'side', 'times',
                'spec', 'budget', 'samples', 'hand_scale', 'geometry', 'physical_releases'):
        if base[key] != expanded[key]:
            raise ValueError(f'Frozen comparison differs: {key}')
    if os.environ.get('HAND_SCALE') != expanded['hand_scale']:
        raise ValueError('HAND_SCALE must exactly match frozen run')
    if {p: digest(p) for p in expanded['input_hashes']} != expanded['input_hashes']:
        raise ValueError('Frozen source/model/implementation changed')
    midi_paths = [p for p in expanded['input_hashes'] if p.endswith('.mid')]
    if len(midi_paths) != 1:
        raise ValueError('One actual source MIDI required')
    notes = midi.read(midi_paths[0])
    if source_records(notes) != expanded['source_records'] or source_digest(notes) != expanded['source_sha256']:
        raise ValueError('MIDI source changed')
    files = [r/n for r in roots for n in ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'matrices.npz')]
    files += [args.expanded/'preparations.json', Path(__file__), Path('blockout/rig/hand_approach.py'),
              Path('blockout/rig/hand_continuity.py')]
    files += list(map(Path, expanded['input_hashes']))
    hashes = {str(p): digest(p) for p in dict.fromkeys(files)}
    args.out.mkdir(parents=True, exist_ok=False)
    protocol = dict(expanded)
    protocol.update(schema='piano-rigid-approach-trial/v1', input_hashes=hashes,
                    frozen_baseline=str(args.baseline), frozen_expanded=str(args.expanded),
                    rigid_approach=dict(horizon=.16, hover_heights=[.002, .006],
                                        donor_family='original native contact states',
                                        targets='no physical holds, inclusive note-off'),
                    generation_order=['original', 'rigid approach', 'contact preparation'])
    (args.out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2, allow_nan=False)+'\n')
    started = time.monotonic()
    duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                   for r in expanded['source_records'] if r['source_id'] in expanded['selected_source_ids'])
    graph = NativeMatrix(duties, expanded['times'], expanded['side'],
                         spec=NativeSpec(**expanded['spec']), budget=Budget(**expanded['budget']))
    baseline_rows = json.loads((args.baseline/'candidates.json').read_text())
    actual = json.loads(json.dumps([dict(time=l.time, states=[asdict(s) for s in l.states]) for l in graph.layers]))
    if actual != baseline_rows:
        raise ValueError('Native reconstruction did not exactly reproduce original candidates')
    rigid = add_rigid_approaches(graph)
    prep = graph.add_contact_preparations(**expanded['contact_preparation'])
    old_rows = json.loads((args.expanded/'candidates.json').read_text())
    indices = []
    for old, layer in zip(old_rows, graph.layers):
        by_name = {s.name: i for i, s in enumerate(layer.states)}
        if len(by_name) != len(layer.states):
            raise ValueError('Duplicate candidate name')
        row = []
        for state in old['states']:
            k = by_name[state['name']]
            if json.loads(json.dumps(asdict(layer.states[k]))) != state:
                raise ValueError('Previously expanded candidate/features changed')
            row.append(k)
        indices.append(row)
    print(json.dumps(dict(stage='candidate_generation', elapsed=time.monotonic()-started,
                          rigid_requested=rigid['requested'], rigid_added=rigid['added'],
                          native_solves=graph.solve_count, existing_candidates_reproduced=True)), flush=True)
    result = graph.solve(samples=expanded['samples'])
    with np.load(args.expanded/'matrices.npz', allow_pickle=False) as old:
        for i, ids in enumerate(indices):
            if not np.array_equal(old[f'unary_{i:03d}'], result.state_costs[i][ids]):
                raise ValueError('Existing unary costs/masks changed')
        for i, (left, right) in enumerate(zip(indices, indices[1:])):
            if not np.array_equal(old[f'transition_{i:03d}'], result.transitions[i][np.ix_(left, right)]):
                raise ValueError('Existing transition costs/masks changed')
    arrays = {f'unary_{i:03d}': a for i, a in enumerate(result.state_costs)}
    arrays.update({f'transition_{i:03d}': a for i, a in enumerate(result.transitions)})
    np.savez_compressed(args.out/'matrices.npz', **arrays)
    (args.out/'candidates.json').write_text(json.dumps([dict(time=l.time, states=[asdict(s) for s in l.states])
                                                     for l in graph.layers], indent=1, allow_nan=False)+'\n')
    (args.out/'approaches.json').write_text(json.dumps(rigid, indent=2, allow_nan=False)+'\n')
    (args.out/'preparations.json').write_text(json.dumps(prep, indent=2, allow_nan=False)+'\n')
    continuity = classify_continuity(graph.layers, graph.duties, graph.limits, result.state_costs,
                                     budget=graph.budget, speed_capped=True,
                                     position_bounded_coordinates=tuple(range(3, len(graph.limits.speed))))
    (args.out/'CONTINUITY.json').write_text(json.dumps(continuity, indent=2, allow_nan=False)+'\n')
    summary = {k: v for k, v in vars(result).items() if k not in ('state_costs', 'transitions')}
    summary.update(schema='piano-rigid-approach-result/v1', elapsed_seconds=time.monotonic()-started,
                   native_solves=graph.solve_count, rigid_requested=rigid['requested'], rigid_added=rigid['added'],
                   finite_states_by_layer=[int(np.isfinite(a).sum()) for a in result.state_costs],
                   finite_edges_by_transition=[int(np.isfinite(a).sum()) for a in result.transitions],
                   existing_candidates_reproduced=True, existing_unary_and_edges_identical=True,
                   prior_expanded_indices=indices, source_notes_unchanged=True, limits_unchanged=True,
                   full_skin_checked=False, interhand_checked=False, arm_checked=False,
                   naturalness_validated=False, continuous_geometry_certified=False,
                   necessary_continuity_first_dead=continuity['first_disconnected_layer'])
    if {p: digest(p) for p in hashes} != hashes:
        raise ValueError('Inputs changed during measurement')
    summary['input_hashes_unchanged'] = True
    (args.out/'RESULT.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    print(json.dumps({k: v for k, v in summary.items() if k != 'prior_expanded_indices'}, indent=2,
                     allow_nan=False), flush=True)


if __name__ == '__main__':
    main()

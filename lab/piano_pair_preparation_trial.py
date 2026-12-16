"""Frozen native replay and bounded first-handoff candidate experiment."""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout.rig.hand_potential import Budget, Duty
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig.hand_approach import add_rigid_approaches
from blockout.rig.hand_pair_preparation import add_pair_preparations
from blockout.rig.hand_continuity import classify_continuity


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Output must not exist')
    proto = json.loads((args.frozen/'PROTOCOL.json').read_text())
    if os.environ.get('HAND_SCALE') != proto['hand_scale']:
        raise ValueError('HAND_SCALE must exactly match frozen run')
    if {p: digest(p) for p in proto['input_hashes']} != proto['input_hashes']:
        raise ValueError('Frozen source/model/implementation changed')
    paths = list(map(Path, proto['input_hashes']))
    paths += [args.frozen/n for n in ('PROTOCOL.json', 'RESULT.json', 'matrices.npz', 'candidates.json')]
    paths += [Path(__file__), Path('blockout/rig/hand_pair_preparation.py')]
    hashes = {str(p): digest(p) for p in dict.fromkeys(paths)}
    args.out.mkdir(parents=True, exist_ok=False)
    parameters = dict(horizon=.16, hover_heights=[.002, .006], source_pairs=[[15, 16]])
    protocol = dict(proto)
    protocol.update(schema='piano-paired-preparation-trial/v1', frozen=str(args.frozen),
                    input_hashes=hashes, pair_preparation=parameters,
                    generation_order=['original', 'rigid approach', 'contact preparation', 'pair preparation'])
    (args.out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2)+'\n')
    started = time.monotonic()
    duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                   for r in proto['source_records'] if r['source_id'] in proto['selected_source_ids'])
    graph = NativeMatrix(duties, proto['times'], proto['side'], spec=NativeSpec(**proto['spec']),
                         budget=Budget(**proto['budget']))
    add_rigid_approaches(graph)
    graph.add_contact_preparations(**proto['contact_preparation'])
    before = json.loads((args.frozen/'candidates.json').read_text())
    actual = json.loads(json.dumps([dict(time=l.time, states=[asdict(s) for s in l.states]) for l in graph.layers]))
    if before != actual:
        raise ValueError('Frozen candidate replay differs')
    old_counts = [len(l.states) for l in graph.layers]
    print(json.dumps(dict(stage='frozen_replay', elapsed=time.monotonic()-started,
                          native_solves=graph.solve_count, old_counts=old_counts)), flush=True)
    paired = add_pair_preparations(graph, **parameters)
    (args.out/'pairs.json').write_text(json.dumps(paired, indent=2, allow_nan=False)+'\n')
    (args.out/'candidates.json').write_text(json.dumps([dict(time=l.time, states=[asdict(s) for s in l.states])
                                                      for l in graph.layers], indent=1, allow_nan=False)+'\n')
    (args.out/'roles.json').write_text(json.dumps(graph.roles, indent=1)+'\n')
    print(json.dumps(dict(stage='paired_generation', requested=paired['requested'], added=paired['added'],
                          native_solves=graph.solve_count, elapsed=time.monotonic()-started)), flush=True)
    result = graph.solve(samples=proto['samples'])
    with np.load(args.frozen/'matrices.npz', allow_pickle=False) as old:
        for i, n in enumerate(old_counts):
            if not np.array_equal(old[f'unary_{i:03d}'], result.state_costs[i][:n]):
                raise ValueError('Old unary costs changed')
        for i, (a, b) in enumerate(zip(old_counts, old_counts[1:])):
            if not np.array_equal(old[f'transition_{i:03d}'], result.transitions[i][:a, :b]):
                raise ValueError('Old transition costs changed')
    arrays = {f'unary_{i:03d}': a for i, a in enumerate(result.state_costs)}
    arrays.update({f'transition_{i:03d}': a for i, a in enumerate(result.transitions)})
    np.savez_compressed(args.out/'matrices.npz', **arrays)
    continuity = classify_continuity(graph.layers, graph.duties, graph.limits, result.state_costs,
                                    budget=graph.budget, speed_capped=True,
                                    position_bounded_coordinates=tuple(range(3, len(graph.limits.speed))))
    (args.out/'CONTINUITY.json').write_text(json.dumps(continuity, indent=2, allow_nan=False)+'\n')
    summary = {k: v for k, v in vars(result).items() if k not in ('state_costs', 'transitions')}
    summary.update(schema='piano-paired-preparation-result/v1', elapsed=time.monotonic()-started,
                   native_solves=graph.solve_count, pair_requested=paired['requested'], pair_added=paired['added'],
                   prior_counts=old_counts, original_candidates_reproduced=True,
                   prior_unary_and_edges_identical=True,
                   finite_states_by_layer=[int(np.isfinite(a).sum()) for a in result.state_costs],
                   added_finite_states_by_layer=[int(np.isfinite(a[n:]).sum()) for a, n in zip(result.state_costs, old_counts)],
                   finite_edges_by_transition=[int(np.isfinite(a).sum()) for a in result.transitions],
                   necessary_continuity_first_dead=continuity['first_disconnected_layer'],
                   source_notes_unchanged=True, limits_unchanged=True, performance_accepted=False,
                   full_skin_checked=False, interhand_checked=False, arm_checked=False,
                   naturalness_validated=False)
    if {p: digest(p) for p in hashes} != hashes:
        raise ValueError('Inputs changed during measurement')
    summary['input_hashes_unchanged'] = True
    (args.out/'RESULT.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    print(json.dumps(summary, indent=2, allow_nan=False), flush=True)


if __name__ == '__main__':
    main()

"""Bounded all-digit native-clearance C2 experiment; no production graph edit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout.rig.hand_clearance_preparation import clearance_c2_patch
from lab.piano_velocity_preparation_trial import load_frozen


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(seed_root, out, max_iterations, collocation_samples, static_iterations):
    if out.exists():
        raise ValueError('Fresh output required; prior evidence is immutable')
    proto = json.loads((seed_root/'PROTOCOL.json').read_text())
    patch = json.loads((seed_root/'PATCH.json').read_text())
    if not all(digest(p) == h for p, h in proto['input_hashes'].items()):
        raise ValueError('Seed inputs drifted')
    frozen = Path(proto['frozen'])
    graph, parent = load_frozen(frozen)
    before = np.array([s.q for layer in graph.layers for s in layer.states])
    roles = tuple(map(tuple, patch['roles']))
    if roles != tuple(map(tuple, proto['roles'])):
        raise ValueError('Seed role mismatch')
    source = proto['seed']
    files = [seed_root/n for n in ('PROTOCOL.json', 'PATCH.json', 'RESULT.json', 'INDEPENDENT_AUDIT.json')]
    files += [frozen/n for n in ('PROTOCOL.json', 'optimization.json', 'candidates.json', 'roles.json', 'matrices.npz')]
    files += [Path(__file__), Path('blockout/rig/hand_clearance_preparation.py'),
              Path('blockout/rig/hand_c2_preparation.py'), Path('blockout/rig/piano_potential.py'),
              Path('blockout/rig/hand.py'), Path('blockout/piano.py'), Path('blockout/rig_qa.py'),
              Path('lab/piano_velocity_preparation_trial.py'), Path('lab/piano_c2_preparation_audit.py')]
    hashes = {str(p): digest(p) for p in dict.fromkeys(files)}
    protocol = dict(proto)
    protocol.update(schema='piano-clearance-preparation-protocol/v1', seed_root=str(seed_root),
        scope='all_digits_wrist_native_clearance', max_iterations=max_iterations,
        collocation_samples=collocation_samples, static_iterations=static_iterations,
        input_hashes=hashes, retiming=False, collision_gates_relaxed=False, production_graph_edited=False)
    out.mkdir(parents=True, exist_ok=False)
    (out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2)+'\n')
    start = time.perf_counter()
    q, v, a, result = clearance_c2_patch(graph, patch['coordinates'], patch['velocities'], patch['accelerations'],
        roles=roles, old_source=source['old_source'], new_source=source['new_source'], times=patch['times'],
        hover_height=source['hover_height'], max_iterations=max_iterations,
        collocation_samples=collocation_samples, static_iterations=static_iterations)
    output = dict(schema='piano-c2-patch/v1', times=patch['times'], coordinates=q.tolist(), velocities=v.tolist(),
                  accelerations=a.tolist(), roles=roles)
    (out/'PATCH.json').write_text(json.dumps(output, indent=2)+'\n')
    np.testing.assert_array_equal(before, np.array([s.q for layer in graph.layers for s in layer.states]))
    result.update(elapsed=time.perf_counter()-start, source_clock_and_limits_unchanged=True,
        old_candidates_and_costs_unchanged=True, input_hashes_unchanged=all(digest(p) == h for p, h in hashes.items()),
        naturalness_validated=False, full_skin_checked=False, interhand_checked=False, arm_checked=False,
        performance_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed', type=Path, default=Path('artifacts/realism/piano_c2_preparation_20261015_coordinated_v3'))
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-iterations', type=int, default=180)
    p.add_argument('--collocation-samples', type=int, default=9)
    p.add_argument('--static-iterations', type=int, default=80)
    args = p.parse_args()
    run(args.seed, args.out, args.max_iterations, args.collocation_samples, args.static_iterations)

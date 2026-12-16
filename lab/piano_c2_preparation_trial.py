"""Bounded opt-in C2 collocation experiment. Does not edit the native graph."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout.rig.hand_c2_preparation import contact_c2_patch
from lab.piano_velocity_preparation_trial import load_frozen


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(frozen, out, trial, coordinated, max_iterations, collocation_samples, contact_inset):
    out.mkdir(parents=True, exist_ok=False)
    graph, proto = load_frozen(frozen)
    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    row = json.loads((frozen/'optimization.json').read_text())['trials'][trial]
    seed = row['seed_provenance']
    source = next(s for layer in graph.layers for s in layer.states if s.name == row['seed_contact'])
    roles = graph.roles[source.name]
    inputs = [frozen/n for n in ('PROTOCOL.json', 'RESULT.json', 'optimization.json', 'candidates.json', 'roles.json', 'matrices.npz')]
    inputs += [Path(__file__), Path('blockout/rig/hand_c2_preparation.py'),
               Path('blockout/rig/piano_potential.py'), Path('blockout/rig/hand.py'),
               Path('blockout/piano.py'), Path('blockout/rig_qa.py'),
               Path('lab/piano_velocity_preparation_trial.py')]
    hashes = {str(p): digest(p) for p in inputs}
    protocol = dict(schema='piano-c2-preparation-protocol/v1', frozen=str(frozen),
        trial=trial, seed=seed, seed_name=row['seed_contact'], roles=roles,
        scope='coordinated' if coordinated else 'single_digit_ablation',
        max_iterations=max_iterations, collocation_samples=collocation_samples,
        contact_inset=contact_inset, hand_scale=os.environ['HAND_SCALE'],
        spec=proto['spec'], side=proto['side'], budget=proto['budget'],
        selected_source_ids=proto['selected_source_ids'], source_records=proto['source_records'],
        input_hashes=hashes, retiming=False, collision_gates_relaxed=False,
        production_graph_edited=False, jerk_limit_invented=False)
    (out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2)+'\n')
    start = time.perf_counter()
    q, v, a, result = contact_c2_patch(graph, row['coordinates'], row['velocities'],
        roles=roles, old_source=seed['old_source'], new_source=seed['new_source'],
        times=row['times'], hover_height=seed['hover_height'],
        coordinated=coordinated, max_iterations=max_iterations,
        collocation_samples=collocation_samples, contact_inset=contact_inset)
    patch = dict(schema='piano-c2-patch/v1', times=row['times'], coordinates=q.tolist(),
        velocities=v.tolist(), accelerations=a.tolist(), roles=roles)
    (out/'PATCH.json').write_text(json.dumps(patch, indent=2)+'\n')
    result.update(elapsed=time.perf_counter()-start, trial=trial, seed=seed,
        source_clock_and_limits_unchanged=True, old_candidates_and_costs_unchanged=True,
        input_hashes_unchanged=all(digest(p) == h for p, h in hashes.items()),
        naturalness_validated=False, full_skin_checked=False, interhand_checked=False,
        arm_checked=False, performance_accepted=False)
    (out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--frozen', type=Path, default=Path('artifacts/realism/piano_velocity_preparation_20261015'))
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--trial', type=int, choices=range(6), default=0)
    p.add_argument('--single-digit', action='store_true')
    p.add_argument('--max-iterations', type=int, default=140)
    p.add_argument('--collocation-samples', type=int, default=9)
    p.add_argument('--contact-inset', type=float, default=.0001)
    args = p.parse_args()
    run(args.frozen, args.out, args.trial, not args.single_digit, args.max_iterations,
        args.collocation_samples, args.contact_inset)

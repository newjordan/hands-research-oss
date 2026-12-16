"""Bounded three-attack context experiment; frozen score, graph and limits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout.rig.hand_context_preparation import context_patch
from lab.piano_velocity_preparation_trial import load_frozen


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(args):
    if args.out.exists():
        raise ValueError('Fresh output required: earlier evidence is immutable')
    parent = json.loads((args.seed/'PROTOCOL.json').read_text())
    assert os.environ.get('HAND_SCALE') == parent['hand_scale']
    for p, h in parent['input_hashes'].items():
        assert digest(p) == h, f'Input drift: {p}'
    g, _ = load_frozen(Path(parent['frozen']))
    before = np.array([s.q for layer in g.layers for s in layer.states])
    # Source17/digit3 is the existing same-family next role, not a reassignment.
    roles = ((15, 1), (16, 2), (17, 3))
    assert any(g.roles[s.name] == roles for s in g.layers[5].states)
    layers = [0, 2, 3, 4, 5, 6, 8, 9]
    times = np.array([g.layers[i].time for i in layers])
    targets = [(15, 1, .002), (15, 1, .002), (15, 1, 0.), (16, 2, .002),
               (16, 2, 0.), (17, 3, .002), (17, 3, 0.), None]
    old = json.loads((args.seed/'PATCH.json').read_text())
    if args.warm is not None:
        warm = json.loads((args.warm/'PATCH.json').read_text())
        np.testing.assert_array_equal(times, warm['times'])
        assert tuple(map(tuple, warm['roles'])) == roles
        q, v, a = (np.array(warm[k]) for k in ('coordinates', 'velocities', 'accelerations'))
    else:
        qold = np.array(old['coordinates'])
        q = np.array([qold[0], qold[0], qold[0], qold[1], qold[2], qold[3], qold[3], qold[3]])
        v, a = np.zeros_like(q), np.zeros_like(q)
    files = [args.seed/n for n in ('PROTOCOL.json', 'PATCH.json', 'RESULT.json', 'INDEPENDENT_AUDIT.json')]
    files += [Path(parent['frozen'])/n for n in ('PROTOCOL.json', 'candidates.json', 'roles.json', 'matrices.npz', 'optimization.json')]
    files += [Path(__file__), Path('blockout/rig/hand_context_preparation.py'), Path('blockout/rig/hand_clearance_preparation.py'),
              Path('blockout/rig/hand_c2_preparation.py'), Path('blockout/rig/piano_potential.py'),
              Path('blockout/rig/hand.py'), Path('blockout/piano.py'), Path('blockout/rig_qa.py'),
              Path('lab/piano_velocity_preparation_trial.py'), Path('lab/piano_c2_preparation_audit.py'),
              Path('lab/piano_context_preparation_audit.py')]
    if args.warm is not None:
        files += [args.warm/n for n in ('PROTOCOL.json', 'PATCH.json', 'RESULT.json')]
    hashes = {str(p): digest(p) for p in dict.fromkeys(files)}
    proto = dict(parent)
    proto.update(schema='piano-context-preparation-protocol/v1', input_hashes=hashes, roles=roles,
        anchor_layers=layers, times=times.tolist(), targets=targets, selected_window_source_ids=[15, 16, 17],
        seed_root=str(args.seed), warm_root=str(args.warm) if args.warm else None,
        parameters=dict(max_iterations=args.max_iterations, collocation_samples=args.collocation_samples,
            static_iterations=args.static_iterations, c3=args.c3, jerk_weight=args.jerk_weight, epigraph_cap=args.epigraph_cap),
        source_clock_unchanged=True, production_graph_edited=False, collision_gates_relaxed=False,
        boundary_contract='zero outer v/a, free outer positions; global initialization and splice NOT admitted')
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out/'PROTOCOL.json').write_text(json.dumps(proto, indent=2)+'\n')
    start = time.perf_counter()
    def checkpoint(q, v, a, grade):
        saved = dict(schema='piano-context-partial/v1', times=times.tolist(), roles=roles,
            coordinates=q.tolist(), velocities=v.tolist(), accelerations=a.tolist(),
            progress=grade, candidate_accepted=False)
        temporary = args.out/'PARTIAL.json.tmp'
        temporary.write_text(json.dumps(saved, indent=2)+'\n')
        temporary.replace(args.out/'PARTIAL.json')
    q, v, a, result = context_patch(g, q, v, a, roles=roles, times=times, targets=targets,
        max_iterations=args.max_iterations, collocation_samples=args.collocation_samples,
        static_iterations=args.static_iterations, c3=args.c3, jerk_weight=args.jerk_weight,
        epigraph_cap=args.epigraph_cap, on_iteration=checkpoint)
    patch = dict(schema='piano-context-patch/v1', times=times.tolist(), coordinates=q.tolist(),
                 velocities=v.tolist(), accelerations=a.tolist(), roles=roles)
    (args.out/'PATCH.json').write_text(json.dumps(patch, indent=2)+'\n')
    np.testing.assert_array_equal(before, np.array([s.q for layer in g.layers for s in layer.states]))
    result.update(elapsed=time.perf_counter()-start, input_hashes_unchanged=all(digest(p) == h for p, h in hashes.items()),
        old_candidates_and_costs_unchanged=True, source_clock_and_limits_unchanged=True,
        full_skin_checked=False, interhand_checked=False, arm_checked=False, audio_checked=False)
    (args.out/'RESULT.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('history', 'static_prefit')}, indent=2), flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed', type=Path, default=Path('artifacts/realism/piano_clearance_preparation_20261015_all_digits'))
    p.add_argument('--warm', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--max-iterations', type=int, default=140)
    p.add_argument('--collocation-samples', type=int, default=7)
    p.add_argument('--static-iterations', type=int, default=80)
    p.add_argument('--c3', action='store_true')
    p.add_argument('--jerk-weight', type=float, default=0.)
    p.add_argument('--epigraph-cap', type=float)
    run(p.parse_args())

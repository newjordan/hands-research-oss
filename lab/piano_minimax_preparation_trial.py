"""Joint minimax digit proposal experiment from immutable saved native candidates."""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import time

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Budget, Duty, Layer, Limits, State, BudgetExceeded
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig.hand_continuity import classify_continuity
from blockout.rig.hand_minimax_preparation import minimax_digit_pair


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_frozen(root):
    """Restore exact q/roles, not an IK replay; endpoint costs are checked on solve."""
    proto = json.loads((root/'PROTOCOL.json').read_text())
    if os.environ.get('HAND_SCALE') != proto['hand_scale']:
        raise ValueError('HAND_SCALE must exactly match the frozen run')
    if any(digest(p) != h for p, h in proto['input_hashes'].items()):
        raise ValueError('Frozen inputs changed')
    rows = json.loads((root/'candidates.json').read_text())
    graph = NativeMatrix.__new__(NativeMatrix)
    graph.piano, graph.spec, graph.side = piano, NativeSpec(**proto['spec']), proto['side']
    graph.rig = HandRig(graph.side)
    graph.keyboard = {k['pitch']: k for k in piano.keyboard()}
    graph.frame = piano.hand_frame_from_plan(1 if graph.side == 'R' else -1, 0., 0., 0.)
    graph.rotation, _ = graph.rig.root_from_hand_frame(graph.frame, np.zeros(3))
    graph.duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                         for r in proto['source_records'] if r['source_id'] in proto['selected_source_ids'])
    graph.by_id = {d.source_id: d for d in graph.duties}
    n = len(graph.rig.lo)
    graph.limits = Limits(tuple(np.r_[[-1., -.25, -.03], graph.rig.lo]),
        tuple(np.r_[[1.5, .10, .18], graph.rig.hi]), (graph.spec.wrist_speed,)*3+(graph.spec.joint_speed,)*n,
        (graph.spec.wrist_acceleration,)*3+(graph.spec.joint_acceleration,)*n,
        graph.spec.wrist_speed, graph.spec.wrist_acceleration)
    graph.roles = {k: tuple(map(tuple, v)) for k, v in json.loads((root/'roles.json').read_text()).items()}
    graph.layers = tuple(Layer(r['time'], tuple(State(s['name'], tuple(s['q']), tuple(map(tuple, s['assignments'])),
                              s['comfort'], s['naturalness']) for s in r['states'])) for r in rows)
    graph.budget = Budget(**proto['budget'])
    graph.solve_count = json.loads((root/'RESULT.json').read_text())['native_solves']
    return graph, proto


def run(frozen, out):
    if out.exists():
        raise ValueError('Fresh output directory required')
    graph, proto = load_frozen(frozen)
    pairs = json.loads((frozen/'pairs.json').read_text())
    inputs = list(proto['input_hashes'])+[str(frozen/n) for n in
        ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'roles.json', 'pairs.json', 'matrices.npz', 'CONTINUITY.json')]
    inputs += [__file__, 'blockout/rig/hand_minimax_preparation.py']
    hashes = {p: digest(p) for p in dict.fromkeys(inputs)}
    out.mkdir(parents=True, exist_ok=False)
    protocol = dict(proto)
    protocol.update(schema='piano-minimax-preparation-protocol/v1', frozen=str(frozen), input_hashes=hashes,
                    parameters=dict(hover_layer=4, contact_layer=5, copy_hover_to_layers=[3, 4], max_iterations=120),
                    source_clock_unchanged=True, method='joint speed-normalized minimax digit endpoints')
    (out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2)+'\n')
    started = time.monotonic()
    before = graph.layers
    old_counts = [len(l.states) for l in before]
    additions, trials, proposals = [[] for _ in before], [], []
    seeds = [p for p in pairs['proposals'] if p['layer'] == 4 and p['phase'] == 'prepare']
    counts = old_counts.copy()
    for i in (3, 4, 5):
        counts[i] += len(seeds)
    if (any(c > graph.budget.max_states_per_layer for c in counts)
            or sum(a*b for a, b in zip(counts, counts[1:])) > graph.budget.max_edges):
        raise BudgetExceeded('Minimax candidates exceed fixed graph budget')
    for serial, p in enumerate(seeds):
        hp = next(s for s in before[4].states if s.name == p['name'])
        cp = next(x for x in pairs['proposals'] if x['request'] == p['request'] and x['phase'] == 'handoff')
        cs = next(s for s in before[5].states if s.name == cp['name'])
        duration = before[5].time-before[4].time
        qh, qc, grade = minimax_digit_pair(graph, hp.q, cs.q, digit=p['new_digit'],
            pitch=graph.by_id[p['new_source']].pitch, duration=duration, hover_height=p['hover_height'])
        grade.update(trial=serial, seed_prepare=hp.name, seed_contact=cs.name, seed_provenance=p)
        trials.append(grade)
        print(json.dumps(grade), flush=True)
        if not grade['feasible']:
            continue
        for i, q, seed in ((3, qh, hp), (4, qh, hp), (5, qc, cs)):
            roles = graph.roles[seed.name]
            assignments = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= before[i].time < graph.by_id[sid].end)
            gains = np.ones(len(graph.rig.lo))
            for _, f in roles:
                gains[graph.rig.sl[f]:graph.rig.sl[f+1]] = .15
            comfort = float(np.mean(gains*((q[3:]-graph.rig.q_rest)/np.maximum(graph.rig.rng, 1e-6))**2))
            coupling = [(q[3+a+ch.i_dip]-ch.k_dip*q[3+a+ch.i_pip])/.2
                        for ch, a in zip(graph.rig.chains, graph.rig.sl[:-1]) if ch.k_dip]
            naturalness = float(np.mean(np.square(coupling))) if coupling else 0.
            name = f'minimax-prep:{serial}:{i}'
            additions[i].append(State(name, tuple(q), assignments, comfort, naturalness))
            graph.roles[name] = roles
            proposals.append(dict(trial=serial, layer=i, name=name, seed=seed.name,
                                  hover_height=p['hover_height'] if i != 5 else None, moving_digit=p['new_digit']))
    graph.layers = tuple(Layer(l.time, l.states+tuple(a)) for l, a in zip(before, additions))
    (out/'optimization.json').write_text(json.dumps(dict(trials=trials, proposals=proposals), indent=2, allow_nan=False)+'\n')
    (out/'candidates.json').write_text(json.dumps([dict(time=l.time, states=[asdict(s) for s in l.states])
                                                for l in graph.layers], indent=1, allow_nan=False)+'\n')
    (out/'roles.json').write_text(json.dumps(graph.roles, indent=1)+'\n')
    result = graph.solve(samples=proto['samples'])
    with np.load(frozen/'matrices.npz', allow_pickle=False) as old:
        for i, n in enumerate(old_counts):
            np.testing.assert_array_equal(old[f'unary_{i:03d}'], result.state_costs[i][:n])
        for i, (a, b) in enumerate(zip(old_counts, old_counts[1:])):
            np.testing.assert_array_equal(old[f'transition_{i:03d}'], result.transitions[i][:a, :b])
    arrays = {f'unary_{i:03d}': a for i, a in enumerate(result.state_costs)}
    arrays.update({f'transition_{i:03d}': a for i, a in enumerate(result.transitions)})
    np.savez_compressed(out/'matrices.npz', **arrays)
    continuity = classify_continuity(graph.layers, graph.duties, graph.limits, result.state_costs,
        budget=graph.budget, speed_capped=True, position_bounded_coordinates=tuple(range(3, len(graph.limits.speed))))
    (out/'CONTINUITY.json').write_text(json.dumps(continuity, indent=2, allow_nan=False)+'\n')
    summary = {k: v for k, v in vars(result).items() if k not in ('state_costs', 'transitions')}
    summary.update(schema='piano-minimax-preparation-result/v1', elapsed=time.monotonic()-started,
        trials=len(trials), converged_feasible=sum(t['feasible'] for t in trials), added=len(proposals),
        geometry_evaluations=sum(t['geometry_evaluations'] for t in trials), prior_counts=old_counts,
        added_finite_states_by_layer=[int(np.isfinite(a[n:]).sum()) for a, n in zip(result.state_costs, old_counts)],
        old_candidates_and_costs_identical=True, source_clock_and_limits_unchanged=True,
        necessary_continuity_first_dead=continuity['first_disconnected_layer'],
        naturalness_validated=False, full_skin_checked=False, interhand_checked=False, arm_checked=False)
    if {p: digest(p) for p in hashes} != hashes:
        raise ValueError('Inputs changed during measurement')
    summary['input_hashes_unchanged'] = True
    (out/'RESULT.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    print(json.dumps(summary, indent=2, allow_nan=False), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    run(args.frozen, args.out)

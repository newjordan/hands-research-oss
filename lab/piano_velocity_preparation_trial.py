"""Frozen multi-anchor cubic proposal experiment, with unchanged native gates."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import numpy as np

from blockout.rig.hand_potential import Layer, State, BudgetExceeded
from blockout.rig.hand_continuity import classify_continuity
from blockout.rig.hand_velocity_preparation import velocity_digit_patch, cubic_controls
from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Duty, Limits, Budget
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
import hashlib
import os


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_frozen(root):
    """Restore exact saved poses; no donor IK or assumptions about parent counters."""
    proto = json.loads((root/'PROTOCOL.json').read_text())
    if os.environ.get('HAND_SCALE') != proto['hand_scale']:
        raise ValueError('HAND_SCALE must exactly match the frozen run')
    if any(digest(p) != h for p, h in proto['input_hashes'].items()):
        raise ValueError('Frozen inputs changed')
    rows = json.loads((root/'candidates.json').read_text())
    g = NativeMatrix.__new__(NativeMatrix)
    g.piano, g.spec, g.side = piano, NativeSpec(**proto['spec']), proto['side']
    g.rig = HandRig(g.side)
    g.keyboard = {k['pitch']: k for k in piano.keyboard()}
    g.frame = piano.hand_frame_from_plan(1 if g.side == 'R' else -1, 0., 0., 0.)
    g.rotation, _ = g.rig.root_from_hand_frame(g.frame, np.zeros(3))
    g.duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end'])
                     for r in proto['source_records'] if r['source_id'] in proto['selected_source_ids'])
    g.by_id = {d.source_id: d for d in g.duties}
    n = len(g.rig.lo)
    g.limits = Limits(tuple(np.r_[[-1., -.25, -.03], g.rig.lo]),
        tuple(np.r_[[1.5, .10, .18], g.rig.hi]), (g.spec.wrist_speed,)*3+(g.spec.joint_speed,)*n,
        (g.spec.wrist_acceleration,)*3+(g.spec.joint_acceleration,)*n,
        g.spec.wrist_speed, g.spec.wrist_acceleration)
    g.roles = {k: tuple(map(tuple, v)) for k, v in json.loads((root/'roles.json').read_text()).items()}
    g.layers = tuple(Layer(r['time'], tuple(State(s['name'], tuple(s['q']), tuple(map(tuple, s['assignments'])),
                                s['comfort'], s['naturalness']) for s in r['states'])) for r in rows)
    g.budget = Budget(**proto['budget'])
    g.solve_count = 0  # fresh donor IK solves in this replay; there are none
    return g, proto


def sample_patch(graph, q, v, times, roles, samples=33):
    """Finite native geometry diagnostics, NOT continuous geometry certification."""
    b, _, _ = cubic_controls(q, v, times)
    failures = []
    for i, controls in enumerate(b):
        for k, u in enumerate(np.linspace(0., 1., samples)):
            # Use exact anchor clocks at endpoints to preserve duty boundaries.
            t = times[i] if k == 0 else times[i+1] if k == samples-1 else times[i]+u*(times[i+1]-times[i])
            pose = (1-u)**3*controls[0]+3*(1-u)**2*u*controls[1]+3*(1-u)*u*u*controls[2]+u**3*controls[3]
            assignments = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= t < graph.by_id[sid].end)
            reasons = graph.geometry_reasons(t, pose, assignments, roles)
            if reasons:
                failures.append(dict(segment=i, fraction=float(u), time=float(t), reasons=reasons))
    return dict(samples_per_segment=samples, evaluated_sites=len(b)*samples, failures=failures,
                sampled_geometry_clear=not failures, continuous_geometry_certified=False)


def run(frozen, out):
    if out.exists():
        raise ValueError('Fresh output directory required')
    graph, proto = load_frozen(frozen)
    parent = json.loads((frozen/'optimization.json').read_text())
    inputs = list(proto['input_hashes'])+[str(frozen/n) for n in
        ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'roles.json', 'optimization.json', 'matrices.npz', 'CONTINUITY.json')]
    inputs += [__file__, 'blockout/rig/hand_velocity_preparation.py', 'lab/piano_minimax_preparation_trial.py']
    hashes = {p: digest(p) for p in dict.fromkeys(inputs)}
    before = graph.layers
    old_counts = [len(l.states) for l in before]
    seeds = parent['trials']
    if not seeds:
        raise ValueError('At least one saved trial seed required')
    counts = old_counts.copy()
    for i in (3, 4, 5, 6, 7):
        counts[i] += len(seeds)
    if (any(c > graph.budget.max_states_per_layer for c in counts)
            or sum(a*b for a, b in zip(counts, counts[1:])) > graph.budget.max_edges):
        raise BudgetExceeded('Velocity patch candidates exceed fixed graph budget')
    times = np.array([before[i].time for i in (3, 4, 5, 6)])
    out.mkdir(parents=True, exist_ok=False)
    protocol = dict(proto)
    protocol.update(schema='piano-velocity-preparation-protocol/v1', frozen=str(frozen), input_hashes=hashes,
        parameters=dict(anchor_layers=[3, 4, 5, 6], copy_zero_velocity_recovery_to_layer=7, max_iterations=200,
                        sampled_geometry_sites_per_segment=33),
        source_clock_unchanged=True, method='joint four-anchor C1 cubic with position/speed/acceleration control hulls')
    (out/'PROTOCOL.json').write_text(json.dumps(protocol, indent=2)+'\n')
    started = time.monotonic()
    additions, trials, proposals = [[] for _ in before], [], []
    for serial, seed in enumerate(seeds):
        p = seed['seed_provenance']
        hp = next(s for s in before[4].states if s.name == f"minimax-prep:{seed['trial']}:4")
        cs = next(s for s in before[5].states if s.name == f"minimax-prep:{seed['trial']}:5")
        q, v, grade = velocity_digit_patch(graph, hp.q, cs.q, digit=p['new_digit'],
            pitch=graph.by_id[p['new_source']].pitch, times=times, hover_height=p['hover_height'])
        roles = graph.roles[cs.name]
        grade.update(trial=serial, seed_prepare=hp.name, seed_contact=cs.name, seed_provenance=p,
                     coordinates=q.tolist(), velocities=v.tolist(), times=times.tolist(),
                     sampled_geometry=sample_patch(graph, q, v, times, roles))
        trials.append(grade)
        print(json.dumps({k: x for k, x in grade.items() if k not in ('coordinates', 'velocities', 'sampled_geometry')}), flush=True)
        if not grade['feasible']:
            continue
        for i, pose in zip((3, 4, 5, 6, 7), (q[0], q[1], q[2], q[3], q[3])):
            assignments = tuple((sid, f) for sid, f in roles if graph.by_id[sid].start <= before[i].time < graph.by_id[sid].end)
            gains = np.ones(len(graph.rig.lo))
            for _, f in roles:
                gains[graph.rig.sl[f]:graph.rig.sl[f+1]] = .15
            comfort = float(np.mean(gains*((pose[3:]-graph.rig.q_rest)/np.maximum(graph.rig.rng, 1e-6))**2))
            coupling = [(pose[3+a+ch.i_dip]-ch.k_dip*pose[3+a+ch.i_pip])/.2
                        for ch, a in zip(graph.rig.chains, graph.rig.sl[:-1]) if ch.k_dip]
            naturalness = float(np.mean(np.square(coupling))) if coupling else 0.
            name = f'velocity-prep:{serial}:{i}'
            additions[i].append(State(name, tuple(pose), assignments, comfort, naturalness))
            graph.roles[name] = roles
            proposals.append(dict(trial=serial, layer=i, name=name, seed=hp.name if i < 5 else cs.name,
                                  hover_height=p['hover_height'] if i < 5 else None, moving_digit=p['new_digit']))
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
    summary.update(schema='piano-velocity-preparation-result/v1', elapsed=time.monotonic()-started,
        trials=len(trials), converged_feasible=sum(t['feasible'] for t in trials), added=len(proposals),
        cubic_hull_dynamics_within_limits=sum(t['conservative_cubic_dynamics_within_limits'] for t in trials),
        prior_counts=old_counts,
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

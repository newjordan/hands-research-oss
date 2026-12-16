"""Independent power-fit/native-emitter replay; neither dense replay nor assertions prove interval soundness."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
from unittest.mock import patch

import numpy as np
from blockout import piano
from lab.piano_pose_slack_trial import graph_from_protocol


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--restoration', type=Path, required=True)
    p.add_argument('--bank', type=Path, default=Path('artifacts/realism/piano_potential_matrix_20261015_burgmuller_grid'))
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    load = lambda p: json.loads(p.read_text())
    c = load(args.candidate/'CANDIDATE.json')
    r = load(args.candidate/'RESULT.json')
    proto = load(args.bank/'PROTOCOL.json')
    g = graph_from_protocol(proto)
    count = 0
    def require(b):
        nonlocal count
        count += 1
        if not b:
            raise AssertionError(f'local evidence assertion {count}')
    roles = tuple(map(tuple, c['roles']))
    require(roles == ((15, 0),))
    require(c['start'] == proto['times'][3] and c['end'] == proto['times'][4])
    require(g.by_id[15].pitch == 69)
    qa, qb = np.array(c['q0']), np.array(c['q1'])
    require(qa[:3].tobytes() == qb[:3].tobytes())
    require(np.count_nonzero(qa != qb) == 1)
    require(np.all(qa >= g.limits.lower) and np.all(qb <= g.limits.upper))
    require(r['status'] == 'certified')
    require(r['performance_accepted'] is False and r['native_roundoff_certified'] is False)
    expected = {'contact:15:0', 'ownership:15:0', 'thumb', 'kinematics'}
    expected |= {f'{kind}:{i}' for kind in ('upper', 'bed', 'depression') for i in range(5)}
    expected |= {f'self:{i}' for i in range(len(g.rig._skin_pairs))}
    require({a['name'] for a in r['checks']} == expected)
    require(len(r['checks']) == len(expected) == 97)
    leaves = 0
    for check in r['checks']:
        cells = check['cells']
        require(cells[0]['start'] == 0 and cells[-1]['end'] == 1)
        require(all(a['end'] == b['start'] for a, b in zip(cells, cells[1:])))
        require(all(x['start'] < x['end'] for x in cells))
        require(check['status'] == 'certified' and all(x['status'] == 'certified' for x in cells))
        require(sum(check['partition_fraction'].values()) == 1.)
        leaves += len(cells)
    # A separate linear solve of endpoint constraints, not Bernstein helpers.
    n = len(qa)
    power = np.zeros((6, n))
    power[0] = qa
    power[3:] = np.linalg.solve(np.array([[1.,1.,1.],[3.,4.,5.],[6.,12.,20.]]),
                                np.array([qb-qa, np.zeros(n), np.zeros(n)]))
    def horner(coeff, u):
        y = np.zeros(n)
        for row in coeff[::-1]:
            y = y*u+row
        return y
    h = c['end']-c['start']
    speed = 1.875*np.abs(qb-qa)/h
    acc = (10/np.sqrt(3))*np.abs(qb-qa)/h**2
    require(np.all(speed <= g.limits.speed) and np.all(acc <= g.limits.acceleration))
    failures = Counter()
    min_facing = min_depth = min_self = float('inf')
    pad_ends = []
    sites = np.linspace(0., 1., 1025)
    with patch.object(piano, '_rig', return_value=g.rig), patch.object(piano, 'STRICT_KEY_CONTACT', True), patch.object(piano, 'PLAYING_POSTURE', True):
        for u in sites:
            q = horner(power, u)
            t = c['start']+h*u
            reasons = g.geometry_reasons(t, q, roles, roles)
            failures.update(reasons)
            require(not reasons)
            x = np.r_[q[:3], np.zeros(3), q[3:]]
            rr, rp, points = g.rig.points(x, g.rotation)
            rots = g.rig._rots
            pads = g.rig.effectors(points, rots)
            facing = g.rig.chains[0].pad_down_margin(rots[0])+1e-9
            min_facing = min(min_facing, facing)
            min_self = min(min_self, min(g.rig._skin_clearances(g.rig._skin_geometry(points, rots))))
            require(facing >= 0.)
            act = [(69, g.keyboard[69]['x'], g.keyboard[69]['top'])]+[None]*4
            hands = {g.side: dict(act=[act])}
            solved = {g.side: (x, rr, rp, points, [True]+[False]*4, pads, q[:3], [0.]*5)}
            depths, _ = piano._solved_key_depth(hands, 0, solved, g.keyboard)
            depth = depths.get(69, 0.)
            min_depth = min(min_depth, depth)
            require(depth >= g.spec.minimum_hold_depth)
            require(set(depths) <= {69})
            if u in (0., 1.):
                pad_ends.append(np.array(pads[0]))
    restore = load(args.restoration/'RESULT.json')
    # Explicit saved references must still match before native evidence is used.
    recorded = list(restore['input_hashes'].items())
    recorded += list(load(args.candidate/'INPUTS.json').items())
    for source, expected_hash in recorded:
        require(hashlib.sha256(Path(source).read_bytes()).hexdigest() == expected_hash)
    expected_active = {d.source_id for d in g.duties
                       if d.start <= c['end'] and d.end >= c['start']}
    require(expected_active == {sid for sid, _ in roles})
    require(all(np.count_nonzero(c[k]) == 0 for k in ('v0', 'v1', 'a0', 'a1')))
    # Independently replay the saved-bank inventory without the proposal helper.
    bank = load(args.bank/'candidates.json')
    observed_inventory = {}
    for i, layer in enumerate(bank):
        for j, state in enumerate(layer['states']):
            assigned = tuple(map(tuple, state['assignments']))
            if not any(f == 0 and g.by_id[sid].start <= layer['time'] < g.by_id[sid].end
                       for sid, f in assigned):
                continue
            q = np.array(state['q'])
            native = set(g.geometry_reasons(layer['time'], q, assigned, assigned))
            g.rig.points(np.r_[q[:3], np.zeros(3), q[3:]], g.rotation)
            if g.rig.chains[0].pad_down_margin(g.rig._rots[0])+1e-9 < 0:
                native.add('thumb facing')
            if np.any(q < g.limits.lower) or np.any(q > g.limits.upper):
                native.add('joint or wrist position')
            observed_inventory[i, j] = native
    require(set(observed_inventory) == {(a['layer'], a['state']) for a in restore['inventory']})
    for a in restore['inventory']:
        require(observed_inventory[a['layer'], a['state']] == set(a['reasons']))
    require(len(observed_inventory) == 192 and all(observed_inventory.values()))
    # Independently replay all claimed restored point verdicts.
    for attempt in restore['attempts']:
        q = np.array(attempt['q'])
        assigned = tuple(map(tuple, attempt['assignments']))
        native = set(g.geometry_reasons(attempt['time'], q, assigned, assigned))
        _, _, pts = g.rig.points(np.r_[q[:3], np.zeros(3), q[3:]], g.rotation)
        if g.rig.chains[0].pad_down_margin(g.rig._rots[0])+1e-9 < 0:
            native.add('thumb facing')
        if np.any(q < g.limits.lower) or np.any(q > g.limits.upper):
            native.add('joint or wrist position')
        require(native == set(attempt['grade']['reasons']))
    # Preserve every explicit local source/input needed by this result.
    paths = set(Path('blockout').rglob('*.py')) | set(Path('lab').glob('piano_*thumb*.py'))
    paths |= {Path('lab/piano_pose_slack_trial.py'), Path('lab/piano_interval_contact_trial.py'),
              Path('lab/piano_context_preparation_audit.py'), Path('requirements-interval-contact.txt')}
    paths |= set(Path('blockout/rig').glob('*.json'))
    paths |= {Path('blockout/human_ref.json')}
    paths |= {Path('blockout/hand_model/skeleton.json'), Path('blockout/rig/comfort.json'),
              Path('blockout/rig/furelise_cal.json'), Path('blockout/rig/scale.json'),
              Path('blockout/rig/tip_envelope.json')}
    for parent in (args.candidate, args.restoration, args.bank):
        paths |= set(parent.glob('*.json'))
    hashes = {}
    for source in sorted(paths):
        if not source.is_file():
            continue
        data = source.read_bytes()
        hashes[str(source)] = hashlib.sha256(data).hexdigest()
        dest = args.out/'sources'/source
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        require(hashlib.sha256(dest.read_bytes()).hexdigest() == hashes[str(source)])
    report = dict(schema='thumb-bundle-native-replay/v1', poses=len(sites), failures=dict(failures),
        minimum_native_facing=min_facing, minimum_gated_emitted_depth=min_depth,
        minimum_self_clearance=min_self, endpoint_thumb_pad_displacement=float(np.linalg.norm(pad_ends[1]-pad_ends[0])),
        peak_joint_speed=float(max(speed[3:])), peak_joint_acceleration=float(max(acc[3:])),
        integrated_squared_joint_jerk=float(720*np.sum((qb[3:]-qa[3:])**2)/h**5),
        partitions=len(r['checks']), leaves=leaves, local_evidence_assertions=count,
        sources=len(hashes), hashes=hashes, dense_replay_is_certificate=False,
        performance_accepted=False)
    (args.out/'AUDIT.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print('LOCAL_AUDIT', json.dumps({k:v for k,v in report.items() if k != 'hashes'}), flush=True)


if __name__ == '__main__':
    main()

"""Read-only independent audit of minimax saved poses and necessary continuity.

Never imports/calls the optimizer. Native FK checks endpoints; velocity projections
use the pre-existing independent integrated-envelope bisection implementation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Budget, Duty, Layer, Limits, State
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig_qa import key_surface
from lab.piano_pair_preparation_audit import independent_continuity, boundary_grades


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def audit(root):
    proto = json.loads((root/'PROTOCOL.json').read_text())
    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    assert all(digest(p) == h for p, h in proto['input_hashes'].items())
    frozen = Path(proto['frozen'])
    rows = json.loads((root/'candidates.json').read_text())
    old_rows = json.loads((frozen/'candidates.json').read_text())
    roles = json.loads((root/'roles.json').read_text())
    opt = json.loads((root/'optimization.json').read_text())
    saved = json.loads((root/'CONTINUITY.json').read_text())
    summary = json.loads((root/'RESULT.json').read_text())
    files = [root/n for n in ('PROTOCOL.json', 'RESULT.json', 'candidates.json', 'roles.json',
                             'optimization.json', 'CONTINUITY.json', 'matrices.npz')]
    files += [Path(__file__), Path('lab/piano_pair_preparation_audit.py')]
    hashes = {str(p): digest(p) for p in files}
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
    g.roles = {k: tuple(map(tuple, v)) for k, v in roles.items()}
    g.layers = tuple(Layer(r['time'], tuple(State(s['name'], tuple(s['q']), tuple(map(tuple, s['assignments'])),
                              s['comfort'], s['naturalness']) for s in r['states'])) for r in rows)
    g.budget = Budget(**proto['budget'])
    lower, upper = np.asarray(g.limits.lower), np.asarray(g.limits.upper)
    endpoints, trial_grades = [], []
    with np.load(root/'matrices.npz', allow_pickle=False) as arrays, np.load(frozen/'matrices.npz', allow_pickle=False) as old:
        unary = [arrays[f'unary_{i:03d}'] for i in range(len(rows))]
        old_unary = [old[f'unary_{i:03d}'] for i in range(len(rows))]
        for i, (a, b) in enumerate(zip(old_rows, rows)):
            count = len(a['states'])
            assert b['time'] == a['time'] and b['states'][:count] == a['states']
            for s in a['states']:
                assert roles[s['name']] == json.loads((frozen/'roles.json').read_text())[s['name']]
            np.testing.assert_array_equal(old_unary[i], unary[i][:count])
            if i+1 < len(rows):
                right = len(old_rows[i+1]['states'])
                np.testing.assert_array_equal(old[f'transition_{i:03d}'], arrays[f'transition_{i:03d}'][:count, :right])
        for p in opt['proposals']:
            i = p['layer']
            k = next(k for k, s in enumerate(g.layers[i].states) if s.name == p['name'])
            state = g.layers[i].states[k]
            seed = next(s for row in old_rows for s in row['states'] if s['name'] == p['seed'])
            q, seed_q = np.asarray(state.q), np.asarray(seed['q'])
            f = p['moving_digit']
            moving = np.arange(3+g.rig.sl[f], 3+g.rig.sl[f+1])
            locked = np.setdiff1d(np.arange(len(q)), moving)
            np.testing.assert_array_equal(q[locked], seed_q[locked])
            assert np.all(q >= lower) and np.all(q <= upper)
            assert set(state.assignments) == {(sid, finger) for sid, finger in g.roles[state.name]
                                             if g.by_id[sid].start <= rows[i]['time'] < g.by_id[sid].end}
            _, _, pads, _, _ = g._geometry(q)
            margin = None
            if p['hover_height'] is not None:
                trial = opt['trials'][p['trial']]
                sid = trial['seed_provenance']['new_source']
                key = g.keyboard[g.by_id[sid].pitch]
                margin = float(pads[f, 2]-key_surface(key, pads[f, 1], 0.)-p['hover_height'])
                assert margin >= -1e-10
            reasons = g.geometry_reasons(rows[i]['time'], q, state.assignments, g.roles[state.name])
            assert bool(np.isfinite(unary[i][k])) == (not reasons)
            endpoints.append(dict(name=state.name, layer=i, state=k, trial=p['trial'],
                                  admitted=not reasons, reasons=reasons, hover_margin=margin))
        dt = rows[5]['time']-rows[4]['time']
        for trial in opt['trials']:
            sid = trial['trial']
            h = next(s for s in rows[4]['states'] if s['name'] == f'minimax-prep:{sid}:4')
            c = next(s for s in rows[5]['states'] if s['name'] == f'minimax-prep:{sid}:5')
            ratio = float(np.max(abs(np.asarray(c['q'])-h['q'])/np.asarray(g.limits.speed)/dt))
            assert abs(ratio-trial['final_speed_ratio']) < 1e-12
            trial_grades.append(dict(trial=sid, initial_speed_ratio=trial['initial_speed_ratio'],
                                     optimized_speed_ratio=ratio, hover_height=trial['seed_provenance']['hover_height']))
        measured = independent_continuity(rows, unary, g.duties, g.limits)
        assert measured['first_disconnected_layer'] == saved['first_disconnected_layer']
        assert measured['boundaries'] == [v['speed_possible_pairs'] for v in saved['boundaries']]
        for a, b in zip(measured['centres'], saved['centres']):
            for key in ('speed_possible_triples', 'average_acceleration_possible_triples',
                        'velocity_supported_triples', 'position_supported_triples'):
                assert a[key] == b[key], (a['centre_layer'], key)
        grades = boundary_grades(rows, unary, g.limits, summary['prior_counts'])
        prior_grades = boundary_grades(old_rows, old_unary, g.limits, summary['prior_counts'])
        w = saved['centres'][3]['best_position_triple']
        a, b, c, j = w['left_state'], w['middle_state'], w['right_state'], w['coordinate']
        qm = np.asarray(rows[4]['states'][b]['q'])
        assert qm[j] == lower[j]
        hout = rows[5]['time']-rows[4]['time']
        displacement = rows[5]['states'][c]['q'][j]-qm[j]
        required_velocity = displacement/hout-g.limits.acceleration[j]*hout/2
        # No speed saturation occurs in this scalar outgoing projection.
        assert required_velocity+g.limits.acceleration[j]*hout < g.limits.speed[j]
        assert abs(required_velocity-w['shared_velocity_interval'][0]) < 1e-10
        excursion = required_velocity**2/(2*g.limits.acceleration[j])
        assert required_velocity/g.limits.acceleration[j] < rows[4]['time']-rows[3]['time']
        obstruction = dict(triple=[a, b, c], coordinate=j, position=float(qm[j]), lower_limit=float(lower[j]),
                           required_positive_velocity=required_velocity, available_position_velocity=[0., 0.],
                           forced_incoming_lower_limit_violation_rad=excursion,
                           connected_necessary_support=False)
    assert {p: digest(p) for p in hashes} == hashes
    assert all(digest(p) == h for p, h in proto['input_hashes'].items())
    return dict(schema='piano-minimax-preparation-audit/v1', endpoints=endpoints,
                all_old_candidates_roles_and_costs_identical=True, all_locks_bounds_and_hover_floors_checked=True,
                trial_grades=trial_grades, prior_boundary_grades=prior_grades, boundary_grades=grades,
                independent_continuity=measured, anatomical_limit_obstruction=obstruction,
                input_hashes=hashes, input_hashes_unchanged=True, performance_accepted=False,
                continuous_geometry_certified=False, naturalness_validated=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.root)
    with args.out.open('x') as stream:
        stream.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(endpoints_checked=len(result['endpoints']),
        admitted=sum(v['admitted'] for v in result['endpoints']),
        independent_first_dead=result['independent_continuity']['first_disconnected_layer'],
        obstruction=result['anatomical_limit_obstruction'], performance_accepted=False), indent=2))

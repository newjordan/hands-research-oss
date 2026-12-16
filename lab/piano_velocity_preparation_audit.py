"""Independent power-basis audit; no optimizer or cubic helper imports/calls.

Reconstruct Hermite polynomials, locate all scalar extrema analytically, sample
unchanged native geometry, and replay connected necessary conditions by the prior
independent integrated-envelope/bisection implementation. No motion admission.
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
from lab.piano_pair_preparation_audit import independent_continuity


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exact_extrema(q, v, times, lower, upper, speed, acceleration):
    """Power-basis extrema for each coordinate (float64, not interval arithmetic)."""
    q, v, times = np.asarray(q), np.asarray(v), np.asarray(times)
    segments, polys = [], []
    for i, h in enumerate(np.diff(times)):
        delta = q[i+1]-q[i]
        coeff = np.array([q[i], h*v[i], 3*delta-h*(2*v[i]+v[i+1]), -2*delta+h*(v[i]+v[i+1])])
        polys.append(coeff)
        poslo, poshi, maxv, maxa = [], [], [], []
        vwhere, awhere = [], []
        for j, (c0, c1, c2, c3) in enumerate(coeff.T):
            roots = np.roots(np.trim_zeros(np.array([3*c3, 2*c2, c1]), 'f')) if any((c3, c2, c1)) else []
            nodes = [0., 1.]+[float(r.real) for r in roots if abs(r.imag) < 1e-12 and 0. < r.real < 1.]
            values = [c0+u*(c1+u*(c2+u*c3)) for u in nodes]
            poslo.append(min(values)); poshi.append(max(values))
            nodes = [0., 1.]
            if c3 != 0. and 0. < -c2/(3*c3) < 1.:
                nodes.append(-c2/(3*c3))
            values = [abs((c1+u*(2*c2+3*c3*u))/h) for u in nodes]
            k = int(np.argmax(values)); maxv.append(values[k]); vwhere.append(nodes[k])
            values = [abs(2*c2/h**2), abs((2*c2+6*c3)/h**2)]
            k = int(np.argmax(values)); maxa.append(values[k]); awhere.append(float(k))
        sr, ar = np.asarray(maxv)/speed, np.asarray(maxa)/acceleration
        sj, aj = int(np.argmax(sr)), int(np.argmax(ar))
        margin = np.minimum(np.asarray(poslo)-lower, upper-np.asarray(poshi))
        segments.append(dict(segment=i, speed_utilization=float(sr[sj]), speed_coordinate=sj,
            speed_at_fraction=float(vwhere[sj]), acceleration_utilization=float(ar[aj]),
            acceleration_coordinate=aj, acceleration_at_fraction=float(awhere[aj]),
            position_margin=float(np.min(margin)), position_coordinate=int(np.argmin(margin)),
            peak_segment_jerk=float(np.max(abs(6*coeff[3]/h**3)))))
    jumps = []
    for i in range(1, len(polys)):
        left = (2*polys[i-1][2]+6*polys[i-1][3])/(times[i]-times[i-1])**2
        right = 2*polys[i][2]/(times[i+1]-times[i])**2
        jump = right-left
        j = int(np.argmax(abs(jump)))
        jumps.append(dict(anchor=i, coordinate=j, acceleration_jump=float(jump[j])))
    return polys, dict(segments=segments, acceleration_jumps=jumps,
        exact_polynomial_speed_utilization=max(s['speed_utilization'] for s in segments),
        exact_polynomial_acceleration_utilization=max(s['acceleration_utilization'] for s in segments),
        exact_polynomial_position_margin=min(s['position_margin'] for s in segments),
        all_time_native_geometry_certified=False, rigorous_roundoff_enclosures=False)


def audit(root):
    proto = json.loads((root/'PROTOCOL.json').read_text())
    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    assert all(digest(p) == h for p, h in proto['input_hashes'].items())
    frozen = Path(proto['frozen'])
    rows = json.loads((root/'candidates.json').read_text())
    old_rows = json.loads((frozen/'candidates.json').read_text())
    roles = json.loads((root/'roles.json').read_text())
    old_roles = json.loads((frozen/'roles.json').read_text())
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
    frame = piano.hand_frame_from_plan(1 if g.side == 'R' else -1, 0., 0., 0.)
    g.rotation, _ = g.rig.root_from_hand_frame(frame, np.zeros(3))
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
    low, high = np.asarray(g.limits.lower), np.asarray(g.limits.upper)
    speed, acc = np.asarray(g.limits.speed), np.asarray(g.limits.acceleration)
    endpoints, grades = [], []
    with np.load(root/'matrices.npz', allow_pickle=False) as arrays, np.load(frozen/'matrices.npz', allow_pickle=False) as old:
        unary = [arrays[f'unary_{i:03d}'] for i in range(len(rows))]
        for i, (a, b) in enumerate(zip(old_rows, rows)):
            count = len(a['states'])
            assert b['time'] == a['time'] and b['states'][:count] == a['states']
            for s in a['states']:
                assert roles[s['name']] == old_roles[s['name']]
            np.testing.assert_array_equal(old[f'unary_{i:03d}'], unary[i][:count])
            if i+1 < len(rows):
                right = len(old_rows[i+1]['states'])
                np.testing.assert_array_equal(old[f'transition_{i:03d}'], arrays[f'transition_{i:03d}'][:count, :right])
        for p in opt['proposals']:
            i = p['layer']
            k = next(k for k, s in enumerate(g.layers[i].states) if s.name == p['name'])
            state = g.layers[i].states[k]
            seed = next(s for row in old_rows for s in row['states'] if s['name'] == p['seed'])
            q, sq = np.asarray(state.q), np.asarray(seed['q'])
            f = p['moving_digit']
            moving = np.arange(3+g.rig.sl[f], 3+g.rig.sl[f+1])
            locked = np.setdiff1d(np.arange(len(q)), moving)
            np.testing.assert_array_equal(q[locked], sq[locked])
            assert np.all(q >= low) and np.all(q <= high)
            assert set(state.assignments) == {(sid, finger) for sid, finger in g.roles[state.name]
                                               if g.by_id[sid].start <= rows[i]['time'] < g.by_id[sid].end}
            if p['hover_height'] is not None:
                sid = opt['trials'][p['trial']]['seed_provenance']['new_source']
                key = g.keyboard[g.by_id[sid].pitch]
                _, _, pads, _, _ = g._geometry(q)
                assert pads[f, 2]-key_surface(key, pads[f, 1], 0.)-p['hover_height'] >= -1e-10
            reasons = g.geometry_reasons(rows[i]['time'], q, state.assignments, g.roles[state.name])
            assert bool(np.isfinite(unary[i][k])) == (not reasons)
            endpoints.append(dict(name=state.name, layer=i, state=k, trial=p['trial'], admitted=not reasons, reasons=reasons))
        for trial in opt['trials']:
            q, v, ts = np.asarray(trial['coordinates']), np.asarray(trial['velocities']), np.asarray(trial['times'])
            seed = next(s for row in old_rows for s in row['states'] if s['name'] == trial['seed_contact'])
            lock = trial['locked_coordinates']
            np.testing.assert_array_equal(q[:, lock], np.broadcast_to(np.asarray(seed['q'])[lock], (4, len(lock))))
            np.testing.assert_array_equal(v[:, lock], np.zeros((4, len(lock))))
            np.testing.assert_array_equal(v[[0, -1]], np.zeros((2, q.shape[1])))
            if trial['feasible']:
                for i, a in zip((3, 4, 5, 6, 7), (0, 1, 2, 3, 3)):
                    state = next(s for s in rows[i]['states'] if s['name'] == f"velocity-prep:{trial['trial']}:{i}")
                    np.testing.assert_array_equal(q[a], state['q'])
            polys, grade = exact_extrema(q, v, ts, low, high, speed, acc)
            # Acceleration is affine: control-hull magnitude equals true extremum.
            assert abs(grade['exact_polynomial_acceleration_utilization']-trial['control_acceleration_utilization']) < 1e-9
            assert grade['exact_polynomial_speed_utilization'] <= trial['control_speed_utilization']+1e-10
            failures, drifts, relations = [], [], []
            rs = g.roles[trial['seed_contact']]
            for i, coeff in enumerate(polys):
                h = ts[i+1]-ts[i]
                # Verify interpolation/derivative at both sides and shared velocity.
                np.testing.assert_allclose(coeff[0], q[i], rtol=0., atol=1e-13)
                np.testing.assert_allclose(coeff.sum(axis=0), q[i+1], rtol=0., atol=1e-13)
                np.testing.assert_allclose(coeff[1]/h, v[i], rtol=0., atol=1e-11)
                np.testing.assert_allclose((coeff[1]+2*coeff[2]+3*coeff[3])/h, v[i+1], rtol=0., atol=1e-10)
                segment_reasons = []
                for k, u in enumerate(np.linspace(0., 1., 33)):
                    time = ts[i] if k == 0 else ts[i+1] if k == 32 else ts[i]+u*h
                    pose = coeff[0]+u*(coeff[1]+u*(coeff[2]+u*coeff[3]))
                    assignments = tuple((sid, f) for sid, f in rs if g.by_id[sid].start <= time < g.by_id[sid].end)
                    reasons = g.geometry_reasons(time, pose, assignments, rs)
                    segment_reasons.append(reasons)
                    if reasons:
                        failures.append(dict(segment=i, fraction=float(u), time=float(time), reasons=list(reasons)))
                    if 'source hold contact' in reasons:
                        _, _, pads, _, _ = g._geometry(pose)
                        for sid, f in assignments:
                            key = g.keyboard[g.by_id[sid].pitch]
                            pad = pads[f]
                            drifts.append(dict(segment=i, fraction=float(u), time=float(time), source_id=sid,
                                height_above_max_hold=float(pad[2]-key_surface(key, pad[1], g.spec.minimum_hold_depth)),
                                depth_below_min_hold=float(key_surface(key, pad[1], 1.)-g.spec.contact_tolerance-pad[2])))
                relations.append(dict(segment=i, both_endpoints_geometry_clear=not segment_reasons[0] and not segment_reasons[-1],
                    interior_geometry_failures=sum(bool(x) for x in segment_reasons[1:-1]),
                    interior_hold_failures=sum('source hold contact' in x for x in segment_reasons[1:-1])))
            assert [(x['segment'], x['fraction'], x['reasons']) for x in failures] == [
                (x['segment'], x['fraction'], x['reasons']) for x in trial['sampled_geometry']['failures']]
            grade.update(trial=trial['trial'], geometry_sample_failures=len(failures),
                geometry_reasons=sorted({r for x in failures for r in x['reasons']}),
                endpoint_interior_relations=relations, contact_deviations=drifts,
                optimizer_convergence_not_dynamics_admission=True)
            grade['diagnostic_labels'] = []
            if grade['exact_polynomial_speed_utilization'] > 1.:
                grade['diagnostic_labels'].append('cubic_joint_speed_exceeded')
            if grade['exact_polynomial_acceleration_utilization'] > 1.:
                grade['diagnostic_labels'].append('cubic_joint_acceleration_exceeded')
            if failures:
                grade['diagnostic_labels'].append('sampled_native_geometry_rejected')
            if any(abs(x['acceleration_jump']) > 1e-7 for x in grade['acceleration_jumps']):
                grade['diagnostic_labels'].append('acceleration_discontinuous_no_bounded_jerk')
            grades.append(grade)
        measured = independent_continuity(rows, unary, g.duties, g.limits)
        assert measured['first_disconnected_layer'] == saved['first_disconnected_layer']
        assert measured['boundaries'] == [v['speed_possible_pairs'] for v in saved['boundaries']]
        for a, b in zip(measured['centres'], saved['centres']):
            for key in ('speed_possible_triples', 'average_acceleration_possible_triples',
                        'velocity_supported_triples', 'position_supported_triples'):
                assert a[key] == b[key], (a['centre_layer'], key)
    assert {p: digest(p) for p in hashes} == hashes
    assert all(digest(p) == h for p, h in proto['input_hashes'].items())
    return dict(schema='velocity-preparation-independent-audit/v1', input_hashes=hashes,
        input_hashes_unchanged=True, prior_candidates_costs_roles_unchanged=True,
        endpoints=endpoints, grades=grades, independent_continuity=measured,
        endpoint_admissions=sum(e['admitted'] for e in endpoints),
        saved_cubics_within_actual_dynamics=sum(t['exact_polynomial_speed_utilization'] <= 1.
            and t['exact_polynomial_acceleration_utilization'] <= 1. for t in grades),
        performance_accepted=False, global_infeasibility_proven=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError('Fresh audit output required')
    result = audit(a.root)
    with a.out.open('x') as f:
        f.write(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(endpoint_admissions=result['endpoint_admissions'],
        actual_dynamics_within_limits=result['saved_cubics_within_actual_dynamics'],
        independent_first_dead=result['independent_continuity']['first_disconnected_layer'],
        grades=[{k: t[k] for k in ('trial', 'exact_polynomial_speed_utilization',
             'exact_polynomial_acceleration_utilization', 'endpoint_interior_relations', 'diagnostic_labels')} for t in result['grades']],
        performance_accepted=False), indent=2))

"""Independent arbitrary-knot context audit: endpoint linear systems, power roots, native gates.

Does not import the proposal module or optimizer. Polynomial extrema use float64
roots, not rigorous interval enclosures. Finite native checks are not all-time
collision/contact certification, and neither result is performance acceptance.
"""
import argparse
import hashlib
import json
from math import comb
import os
from pathlib import Path

import numpy as np

from blockout import piano
from blockout.rig.hand import HandRig
from blockout.rig.hand_potential import Duty, Limits
from blockout.rig.piano_potential import NativeMatrix, NativeSpec
from blockout.rig_qa import key_surface, pad_on_key


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def differentiate(c, order=1):
    for _ in range(order):
        c = c[1:]*np.arange(1, len(c))[:, None]
    return c


def value(c, u):
    result = np.zeros(c.shape[1])
    for x in c[::-1]:
        result = result*u+x
    return result


def scalar_extrema(c):
    """Return minima/maxima of every coordinate on [0,1]."""
    lo, hi, where = [], [], []
    for j in range(c.shape[1]):
        derivative = c[1:, j]*np.arange(1, len(c))
        roots = np.polynomial.polynomial.polyroots(np.trim_zeros(derivative, 'b')) if np.any(derivative) else []
        nodes = [0., 1.]+[float(r.real) for r in roots if abs(r.imag) < 1e-9 and 0. < r.real < 1.]
        values = np.polynomial.polynomial.polyval(nodes, c[:, j])
        lo.append(float(min(values))); hi.append(float(max(values)))
        where.append(nodes[int(np.argmax(abs(values)))])
    return np.array(lo), np.array(hi), np.array(where)


def vector_peak(c):
    squared = np.zeros(2*len(c)-1)
    for j in range(3):
        product = np.polynomial.polynomial.polymul(c[:, j], c[:, j])
        squared[:len(product)] += product
    derivative = np.polynomial.polynomial.polyder(squared)
    roots = np.polynomial.polynomial.polyroots(np.trim_zeros(derivative, 'b')) if np.any(derivative) else []
    nodes = [0., 1.]+[float(r.real) for r in roots if abs(r.imag) < 1e-9 and 0. < r.real < 1.]
    return max(float(np.linalg.norm(value(c, u)[:3])) for u in nodes)


def extra_grades(g, roles, ts, q, coeffs, proto):
    from lab.piano_velocity_preparation_trial import load_frozen
    graph, _ = load_frozen(Path(proto['frozen']))
    speed, acc = np.asarray(graph.limits.speed), np.asarray(graph.limits.acceleration)
    boundaries = []
    for anchor, direction in ((0, -1), (len(ts)-1, 1)):
        layer = next(i for i, l in enumerate(graph.layers) if l.time == ts[anchor])
        neighbor = layer+direction
        if not 0 <= neighbor < len(graph.layers):
            boundaries.append(dict(anchor=anchor, layer=layer, status='outside_frozen_domain_UNVERIFIED'))
            continue
        h = abs(graph.layers[neighbor].time-ts[anchor])
        delta = abs(np.array([s.q for s in graph.layers[neighbor].states])-q[anchor])
        ratios = np.max(delta/(h*speed), axis=1)
        cap = np.where(speed/acc <= h, speed*h-speed**2/(2*acc), acc*h*h/2)
        stronger = np.max(delta/cap, axis=1)
        boundaries.append(dict(anchor=anchor, layer=layer, neighbor_layer=neighbor, duration=float(h),
            candidates=len(ratios), candidates_passing_speed_bound=int(np.sum(ratios <= 1.+1e-10)),
            best_speed_bound=float(min(ratios)), best_zero_velocity_bound=float(min(stronger)),
            status='REJECTED' if min(ratios) > 1.+1e-10 else 'necessary_only_NOT_ADMITTED'))
    attacks, left_limits = [], []
    for knot, t in enumerate(ts):
        if knot == len(ts)-1:
            c, u, dt = coeffs[-1], 1., ts[-1]-ts[-2]
        else:
            c, u, dt = coeffs[knot], 0., ts[knot+1]-ts[knot]
        pose = value(c, u)
        _, _, pads, _, _ = g._geometry(pose)
        for sid, f in roles:
            d = g.by_id[sid]
            if t == d.start:
                key, pad = g.keyboard[d.pitch], pads[f]
                travel = key['top']-key_surface(key, pad[1], 1.)
                depth = (key['top']-pad[2])/max(travel, 1e-9)
                target_z = key_surface(key, pad[1], g.spec.target_depth)
                attacks.append(dict(source_id=sid, digit=f, time=float(t), inferred_proxy_depth=float(depth),
                    target_z_error=float(pad[2]-target_z), target_within_10um=bool(abs(pad[2]-target_z) <= .000010001),
                    on_key=bool(pad_on_key(pad, key, g.keyboard))))
            if t == d.end:
                why = g.geometry_reasons(t, pose, ((sid, f),), roles)
                left_limits.append(dict(source_id=sid, time=float(t), reasons=why,
                    held_contact_clear='source hold contact' not in why))
    return dict(boundaries=boundaries, attacks=attacks, departing_contact_left_limits=left_limits,
        global_initialization_validated=False, context_accepted=False, grace_validated=False)


def audit(root, samples, source_snapshot=None, audit_name='INDEPENDENT_AUDIT.json'):
    proto = json.loads((root/'PROTOCOL.json').read_text())
    patch = json.loads((root/'PATCH.json').read_text())
    result = json.loads((root/'RESULT.json').read_text())
    assert os.environ.get('HAND_SCALE') == proto['hand_scale']
    replay_sources = {}
    for p, h in proto['input_hashes'].items():
        candidate = Path(p)
        if source_snapshot is not None and candidate.name in ('hand_c2_preparation.py', 'piano_c2_preparation_trial.py'):
            candidate = source_snapshot/candidate.name
        assert digest(candidate) == h, f'original input drift: {p}'
        replay_sources[p] = str(candidate)
    g = NativeMatrix.__new__(NativeMatrix)
    g.piano, g.spec, g.side = piano, NativeSpec(**proto['spec']), proto['side']
    g.rig = HandRig(g.side)
    g.keyboard = {k['pitch']: k for k in piano.keyboard()}
    frame = piano.hand_frame_from_plan(1 if g.side == 'R' else -1, 0., 0., 0.)
    g.rotation, _ = g.rig.root_from_hand_frame(frame, np.zeros(3))
    g.duties = tuple(Duty(r['source_id'], r['pitch'], r['start'], r['end']) for r in proto['source_records']
                     if r['source_id'] in proto['selected_source_ids'])
    g.by_id = {d.source_id: d for d in g.duties}
    n = len(g.rig.lo)
    g.limits = Limits(tuple(np.r_[[-1., -.25, -.03], g.rig.lo]),
        tuple(np.r_[[1.5, .10, .18], g.rig.hi]), (g.spec.wrist_speed,)*3+(g.spec.joint_speed,)*n,
        (g.spec.wrist_acceleration,)*3+(g.spec.joint_acceleration,)*n,
        g.spec.wrist_speed, g.spec.wrist_acceleration)
    lo, hi = np.asarray(g.limits.lower), np.asarray(g.limits.upper)
    speed, acc = np.asarray(g.limits.speed), np.asarray(g.limits.acceleration)
    q, v, a, ts = (np.asarray(patch[k]) for k in ('coordinates', 'velocities', 'accelerations', 'times'))
    assert all(np.isfinite(x).all() for x in (q, v, a, ts)) and np.all(np.diff(ts) > 0.)
    roles = tuple(map(tuple, patch['roles']))
    assert roles == tuple(map(tuple, proto['roles']))
    np.testing.assert_array_equal(ts, proto['times'])
    assert len(set(sid for sid, _ in roles)) == len(roles)
    assert all(sid in g.by_id and type(f) is int and 0 <= f < 5 for sid, f in roles)
    covered = {d.source_id for d in g.duties if d.start <= ts[-1] and d.end > ts[0]}
    assert covered <= {sid for sid, _ in roles}, 'Active source omitted from context audit'
    assert q.shape == v.shape == a.shape == (len(ts), len(speed))
    assert result['locked_coordinates'] == []
    np.testing.assert_array_equal(v[[0, -1]], np.zeros_like(v[[0, -1]]))
    np.testing.assert_array_equal(a[[0, -1]], np.zeros_like(a[[0, -1]]))
    coeffs, segments = [], []
    endpoint_residual = 0.
    for s, h in enumerate(np.diff(ts)):
        c = np.zeros((6, q.shape[1]))
        c[0], c[1], c[2] = q[s], h*v[s], h*h*a[s]/2.
        rhs = np.array([q[s+1]-c[0]-c[1]-c[2], h*v[s+1]-c[1]-2*c[2], h*h*a[s+1]-2*c[2]])
        c[3:] = np.linalg.solve(np.array([[1., 1., 1.], [3., 4., 5.], [6., 12., 20.]]), rhs)
        coeffs.append(c)
        for u, k in ((0., s), (1., s+1)):
            endpoint_residual = max(endpoint_residual, float(np.max(abs(value(c, u)-q[k]))),
                float(np.max(abs(value(differentiate(c), u)/h-v[k]))),
                float(np.max(abs(value(differentiate(c, 2), u)/h**2-a[k]))))
        qlo, qhi, _ = scalar_extrema(c)
        vlo, vhi, vw = scalar_extrema(differentiate(c)/h)
        alo, ahi, aw = scalar_extrema(differentiate(c, 2)/h**2)
        jlo, jhi, _ = scalar_extrema(differentiate(c, 3)/h**3)
        sr, ar = np.maximum(abs(vlo), abs(vhi))/speed, np.maximum(abs(alo), abs(ahi))/acc
        sj, aj = int(np.argmax(sr)), int(np.argmax(ar))
        endpoint_gates, failures, reason_counts, minimum_contact = [], [], {}, float('inf')
        unintended, max_environment_residual = {}, 0.
        # Exact event times and nextafter sites supplement the uniform grid.
        events = [z for duty in g.duties for t in (duty.start, duty.end, duty.start-g.spec.attack_lead, duty.end+g.spec.release_tail) for z in (np.nextafter(t, -np.inf), t, np.nextafter(t, np.inf))]
        fractions = sorted(set(np.linspace(0., 1., samples)) | {(t-ts[s])/h for t in events if ts[s] < t < ts[s+1]})
        for u in fractions:
            t = ts[s] if u == 0. else ts[s+1] if u == 1. else ts[s]+u*h
            pose = value(c, u)
            active = tuple((sid, f) for sid, f in roles if g.by_id[sid].start <= t < g.by_id[sid].end)
            reasons = g.geometry_reasons(t, pose, active, roles)
            if u in (0., 1.):
                endpoint_gates.append(list(reasons))
            if reasons:
                failures.append(dict(fraction=float(u), time=float(t), reasons=reasons))
            for reason in reasons:
                reason_counts[reason] = reason_counts.get(reason, 0)+1
            rr, rp, pads, sections, clearances = g._geometry(pose)
            allowed = {}
            for sid, digit in roles:
                duty = g.by_id[sid]
                if duty.start-g.spec.attack_lead <= t <= duty.end+g.spec.release_tail:
                    allowed.setdefault(digit, set()).add(duty.pitch)
            depth, keys = {}, [None]*5
            for digit, pad in enumerate(pads):
                own = [pitch for pitch in allowed.get(digit, ()) if pad_on_key(pad, g.keyboard[pitch], g.keyboard)]
                if own:
                    pitch = min(own, key=lambda pitch: abs(pad[0]-g.keyboard[pitch]['x']))
                    key = g.keyboard[pitch]
                    travel = key['top']-key_surface(key, pad[1], 1.)
                    depth[pitch] = max(depth.get(pitch, 0.), float(np.clip((key['top']-pad[2])/max(travel, 1e-9), 0., 1.)))
                    keys[digit] = pitch
                for pitch, key in g.keyboard.items():
                    if pitch not in allowed.get(digit, ()) and pad_on_key(pad, key, g.keyboard) and pad[2] < key_surface(key, pad[1], .5):
                        label = f'digit{digit}:pitch{pitch}'
                        unintended[label] = unintended.get(label, 0)+1
                        break
            residual = g.piano._key_env(depth, [key is not None for key in keys], rig=g.rig, pressing_keys=keys)(sections, rr, rp)
            max_environment_residual = max(max_environment_residual, float(np.max(residual, initial=0.)))
            for sid, f in active:
                p, key = pads[f], g.keyboard[g.by_id[sid].pitch]
                zmin = key_surface(key, p[1], 1.)-g.spec.contact_tolerance
                zmax = key_surface(key, p[1], g.spec.minimum_hold_depth)
                minimum_contact = min(minimum_contact, float(p[2]-zmin), float(zmax-p[2]))
                assert ('source hold contact' in reasons) or pad_on_key(p, key, g.keyboard)
        def stats(part):
            return dict(speed_utilization=float(max(sr[part])), acceleration_utilization=float(max(ar[part])),
                peak_jerk=float(max(np.maximum(abs(jlo[part]), abs(jhi[part])))))
        segments.append(dict(segment=s, duration=float(h), exact_polynomial_position_margin=float(min(np.minimum(qlo-lo, hi-qhi))),
            speed_coordinate=sj, speed_at_fraction=float(vw[sj]), acceleration_coordinate=aj, acceleration_at_fraction=float(aw[aj]),
            joints=stats(slice(3, None)), wrist=stats(slice(0, 3)), samples=samples,
            wrist_vector_speed_utilization=vector_peak(differentiate(c)/h)/g.limits.root_speed,
            wrist_vector_acceleration_utilization=vector_peak(differentiate(c, 2)/h**2)/g.limits.root_acceleration,
            unintended_key_identity_counts=unintended, maximum_native_environment_residual=max_environment_residual,
            endpoint_gate_reasons=endpoint_gates, native_geometry_failures=len(failures), native_reason_counts=reason_counts,
            minimum_sampled_hold_z_margin=minimum_contact, first_failures=failures[:4]))
    joins = []
    for k in range(1, len(coeffs)):
        jump = {}
        for order, label in ((0, 'position'), (1, 'velocity'), (2, 'acceleration'), (3, 'jerk')):
            lc, rc = differentiate(coeffs[k-1], order), differentiate(coeffs[k], order)
            left = value(lc, 1.)/(ts[k]-ts[k-1])**order
            right = value(rc, 0.)/(ts[k+1]-ts[k])**order
            jump[label] = float(max(abs(right-left)))
        joins.append(dict(anchor=k, jump=jump))
    exact_speed = max(max(s['joints']['speed_utilization'], s['wrist']['speed_utilization']) for s in segments)
    exact_acc = max(max(s['joints']['acceleration_utilization'], s['wrist']['acceleration_utilization']) for s in segments)
    position = min(s['exact_polynomial_position_margin'] for s in segments)
    # Inverse Bernstein transform independently reconstructs hull bounds.
    bs = []
    for c in coeffs:
        bs.append(np.array([sum(c[k]*comb(i, k)/comb(5, k) for k in range(i+1)) for i in range(6)]))
    b = np.array(bs)
    h = np.diff(ts)[:, None, None]
    d = 5*np.diff(b, axis=1)/h
    dd = 4*np.diff(d, axis=1)/h
    np.testing.assert_allclose(np.max(abs(d)/speed), result['control_speed_utilization'], rtol=1e-8, atol=1e-8)
    np.testing.assert_allclose(np.max(abs(dd)/acc), result['control_acceleration_utilization'], rtol=1e-8, atol=1e-8)
    assert endpoint_residual < 1e-7
    wrist_speed = max(s['wrist_vector_speed_utilization'] for s in segments)
    wrist_acc = max(s['wrist_vector_acceleration_utilization'] for s in segments)
    # Independent power-basis integration of squared normalized jerk.
    integrated = 0.
    for c, dt in zip(coeffs, np.diff(ts)):
        j = differentiate(c, 3)/dt**3/(hi-lo)
        for i in range(len(j)):
            for k in range(len(j)):
                integrated += float(np.sum(j[i]*j[k]))*dt/(i+k+1)
    integrated *= (ts[-1]-ts[0])**5
    np.testing.assert_allclose(integrated, result['dimensionless_integrated_squared_jerk'], rtol=1e-7, atol=1e-6)
    extra = extra_grades(g, roles, ts, q, coeffs, proto)
    out = dict(schema='piano-context-independent-audit/v1', dimensionless_integrated_squared_jerk=integrated, **extra, segments=segments, joins=joins,
        exact_polynomial_speed_utilization=exact_speed, exact_polynomial_acceleration_utilization=exact_acc,
        exact_polynomial_position_margin=position, endpoint_reconstruction_residual=endpoint_residual,
        all_time_scalar_dynamics_within_limits=bool(exact_speed <= 1.+1e-9 and exact_acc <= 1.+1e-9 and position >= -1e-10),
        wrist_vector_speed_utilization=wrist_speed, wrist_vector_acceleration_utilization=wrist_acc,
        all_time_position_speed_acceleration_within_limits=bool(max(exact_speed, exact_acc, wrist_speed, wrist_acc) <= 1.+1e-9 and position >= -1e-10),
        sampled_geometry_clear=all(s['native_geometry_failures'] == 0 for s in segments),
        sampled_hold_clear=all('source hold contact' not in s['native_reason_counts'] for s in segments),
        original_hashes_unchanged=all(digest(replay_sources[p]) == h for p, h in proto['input_hashes'].items()),
        roles_and_locked_coordinates_unchanged=True, all_time_native_geometry_certified=False,
        rigorous_roundoff_enclosures=False, jerk_limit_declared=False, performance_accepted=False, replay_source_paths=replay_sources,
        artifact_hashes={str(p): digest(p) for p in [root/'PROTOCOL.json', root/'PATCH.json', root/'RESULT.json', Path(__file__)]})
    (root/audit_name).write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--samples', type=int, default=401)
    p.add_argument('--source-snapshot', type=Path)
    p.add_argument('--audit-name', default='INDEPENDENT_AUDIT.json')
    args = p.parse_args()
    if not 3 <= args.samples <= 10001:
        p.error('Finite sample budget 3..10001 required')
    audit(args.root, args.samples, args.source_snapshot, args.audit_name)

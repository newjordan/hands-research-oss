"""Opt-in C2 contact-collocated proposals. Never trajectory admission.

Shared anchor position/velocity/acceleration defines quintic pieces. Bernstein
hulls give sufficient all-time scalar position/speed/acceleration bounds. Native
contact constraints are finite collocations only; native collision gates and
independent off-grid checks remain mandatory. There is no declared jerk cap.
"""
import math
from math import comb

import numpy as np


def quintic_controls(q, v, a, times):
    """Physical-time quintic Hermite -> Bezier controls and first 3 derivatives."""
    q, v, a, times = (np.asarray(x, float) for x in (q, v, a, times))
    if (q.ndim != 2 or q.shape != v.shape or q.shape != a.shape or len(q) < 2
            or q.shape[1] == 0 or times.shape != (len(q),)
            or not all(np.isfinite(x).all() for x in (q, v, a, times))
            or np.any(np.diff(times) <= 0.)):
        raise ValueError('Finite matching q/v/a matrices and increasing times required')
    h = np.diff(times)[:, None]
    with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
        b = np.stack((q[:-1], q[:-1]+h*v[:-1]/5.,
            q[:-1]+2*h*v[:-1]/5.+h*h*a[:-1]/20.,
            q[1:]-2*h*v[1:]/5.+h*h*a[1:]/20.,
            q[1:]-h*v[1:]/5., q[1:]), axis=1)
        d = 5*np.diff(b, axis=1)/h[:, None, :]
        dd = 4*np.diff(d, axis=1)/h[:, None, :]
        ddd = 3*np.diff(dd, axis=1)/h[:, None, :]
    if not all(np.isfinite(x).all() for x in (b, d, dd, ddd)):
        raise ValueError('Nonrepresentable quintic arithmetic')
    return b, d, dd, ddd


def bernstein(controls, u):
    """Evaluate one vector-valued Bezier piece on [0,1]."""
    b = np.asarray(controls, float)
    if b.ndim != 2 or not len(b) or not np.isfinite(b).all() or not math.isfinite(u) or not 0 <= u <= 1:
        raise ValueError('Finite control matrix and fraction in [0,1] required')
    n = len(b)-1
    w = np.array([comb(n, k)*u**k*(1-u)**(n-k) for k in range(n+1)])
    return w @ b


def contact_c2_patch(graph, seed_q, seed_v, *, roles, old_source, new_source,
                     times, hover_height, coordinated=True, max_iterations=140,
                     collocation_samples=9, contact_inset=.0001):
    """Minimize an *uncapped* physical utilization epigraph.

    Coordinated scope: wrist translation and the old/new digits. All other
    coordinates are bit-exact locks. Single-digit scope supplies an ablation.
    End velocities/accelerations are zero; internal derivatives are shared.
    Contact on held duties is checked at declared fractions per segment.
    Target attack and hover bands are no looser than the previous experiment.
    Solver success is not physical feasibility, collision admission, or grace.
    """
    from scipy.optimize import minimize
    from blockout.rig_qa import key_surface

    q0, v0, ts = (np.asarray(x, float) for x in (seed_q, seed_v, times))
    size = len(graph.limits.speed)
    roles = tuple(roles)
    mapping = dict(roles)
    if (q0.shape != (4, size) or v0.shape != q0.shape or ts.shape != (4,)
            or not all(np.isfinite(x).all() for x in (q0, v0, ts)) or np.any(np.diff(ts) <= 0.)
            or old_source not in mapping or new_source not in mapping
            or type(coordinated) is not bool or type(max_iterations) is not int
            or not 1 <= max_iterations <= 500 or not math.isfinite(hover_height)
            or not 0 < hover_height <= .03 or type(collocation_samples) is not int
            or not 5 <= collocation_samples <= 65 or not math.isfinite(contact_inset)
            or not 0 <= contact_inset <= .0005):
        raise ValueError('Valid frozen four-anchor seeds, roles, times, floor, and budget required')
    old, new = mapping[old_source], mapping[new_source]
    if old == new:
        raise ValueError('Distinct handoff digits required')
    ids = list(range(3)) if coordinated else []
    for f in sorted({old, new} if coordinated else {new}):
        ids += list(range(3+graph.rig.sl[f], 3+graph.rig.sl[f+1]))
    ids = np.array(ids)
    locked = np.setdiff1d(np.arange(size), ids)
    if not np.array_equal(q0[:, locked], np.broadcast_to(q0[0, locked], (4, len(locked)))):
        raise ValueError('Nonmoving coordinates must be identical at all anchors')
    lo, hi = np.asarray(graph.limits.lower), np.asarray(graph.limits.upper)
    if np.any(q0 < lo) or np.any(q0 > hi):
        raise ValueError('Seed positions must respect unchanged bounds')
    speed, acc = np.asarray(graph.limits.speed), np.asarray(graph.limits.acceleration)
    # Coordinate scaling prevents metres versus radians from biasing finite differences.
    scale = np.where(ids < 3, .05, 1.)
    n = len(ids)
    fractions = np.linspace(0., 1., collocation_samples)
    weights = np.array([[comb(5, k)*u**k*(1-u)**(5-k) for k in range(6)] for u in fractions])

    def unpack(x):
        q, v, a = q0.copy(), np.zeros_like(q0), np.zeros_like(q0)
        q[:, ids] = x[:4*n].reshape(4, n)*scale
        v[1:3, ids] = x[4*n:6*n].reshape(2, n)*speed[ids]
        a[1:3, ids] = x[6*n:8*n].reshape(2, n)*acc[ids]
        return q, v, a

    # Pad-only kinematics; full native envelope gates are measured separately.
    calls = 0
    def pads_at(pose):
        nonlocal calls
        calls += 1
        _, _, points = graph.rig.points(np.r_[pose[:3], np.zeros(3), pose[3:]], graph.rotation)
        return np.asarray(graph.rig.effectors(points, graph.rig._rots))

    def pad_bounds(p, sid, f, zlo, zhi, near_black):
        key = graph.keyboard[graph.by_id[sid].pitch]
        ymin, ymax = graph.piano.hitpad(key['pitch'], f, near_black)
        xroom = key['w']/2-key.get('gap', 0. if key['black'] else .0006)
        return np.array([xroom-abs(p[0]-key['x']), p[1]-ymin, ymax-p[1], p[2]-zlo, zhi-p[2]])/.01

    def margins(x):
        q, v, a = unpack(x)
        b, d, dd, _ = quintic_controls(q, v, a, ts)
        out = [((b[:, :, ids]-lo[ids])/(hi[ids]-lo[ids])).ravel(),
               ((hi[ids]-b[:, :, ids])/(hi[ids]-lo[ids])).ravel(),
               (x[-1]-d[:, :, ids]/speed[ids]).ravel(),
               (x[-1]+d[:, :, ids]/speed[ids]).ravel(),
               (x[-1]-dd[:, :, ids]/acc[ids]).ravel(),
               (x[-1]+dd[:, :, ids]/acc[ids]).ravel()]
        # Convex derivative-control norms bound the entire wrist vector.
        out.extend([(x[-1]-np.linalg.norm(d[:, :, :3], axis=2)/graph.limits.root_speed).ravel(),
                    (x[-1]-np.linalg.norm(dd[:, :, :3], axis=2)/graph.limits.root_acceleration).ravel()])
        for s, controls in enumerate(b):
            for k, pose in enumerate(weights @ controls):
                t = ts[s] if k == 0 else ts[s+1] if k == len(fractions)-1 else ts[s]+fractions[k]*(ts[s+1]-ts[s])
                pads = pads_at(pose)
                # Continuity also requires the left held limit at a handoff.
                active = [(sid, f) for sid, f in roles if graph.by_id[sid].start <= t <= graph.by_id[sid].end]
                near = any(graph.piano.is_black(graph.by_id[sid].pitch) for sid, _ in active)
                for sid, f in active:
                    p = pads[f]
                    key = graph.keyboard[graph.by_id[sid].pitch]
                    out.append(pad_bounds(p, sid, f,
                        key_surface(key, p[1], 1.)-graph.spec.contact_tolerance+contact_inset,
                        key_surface(key, p[1], graph.spec.minimum_hold_depth)-contact_inset, near))
                if (s == 0 and k in (0, len(fractions)-1)) or (s == 1 and k == len(fractions)-1):
                    p = pads[new]
                    key = graph.keyboard[graph.by_id[new_source].pitch]
                    hover = s == 0
                    target = key_surface(key, p[1], 0. if hover else graph.spec.target_depth)
                    target += hover_height if hover else 0.
                    out.append(pad_bounds(p, new_source, new,
                        target if hover else target-.00001, target+.00002 if hover else target+.00001,
                        key['black']))
        return np.concatenate(out)

    a0 = np.zeros_like(q0)
    _, d0, dd0, _ = quintic_controls(q0, v0, a0, ts)
    initial = max(float(np.max(abs(d0)/speed)), float(np.max(abs(dd0)/acc)))
    x0 = np.r_[(q0[:, ids]/scale).ravel(), (v0[1:3, ids]/speed[ids]).ravel(), np.zeros(2*n), initial]
    bounds = list(zip(lo[ids]/scale, hi[ids]/scale))*4+[(-1., 1.)]*(2*n)+[(-1., 1.)]*(2*n)+[(0., None)]
    result = minimize(lambda x: x[-1], x0, method='SLSQP', bounds=bounds,
        constraints=[dict(type='ineq', fun=margins)],
        options=dict(maxiter=max_iterations, ftol=1e-9, disp=False))
    q, v, a = unpack(result.x)
    minimum = float(np.min(margins(result.x)))
    b, d, dd, ddd = quintic_controls(q, v, a, ts)
    floors = []
    for pose in q[:2]:
        p = pads_at(pose)[new]
        key = graph.keyboard[graph.by_id[new_source].pitch]
        floors.append(float(p[2]-key_surface(key, p[1], 0.)-hover_height))
    feasible = bool(result.success and minimum >= -1e-7 and min(floors) >= -1e-10)
    sr, ar = float(np.max(abs(d)/speed)), float(np.max(abs(dd)/acc))
    wrs = float(np.max(np.linalg.norm(d[:, :, :3], axis=2))/graph.limits.root_speed)
    wra = float(np.max(np.linalg.norm(dd[:, :, :3], axis=2))/graph.limits.root_acceleration)
    return q, v, a, dict(schema='contact-c2-patch/v1', optimizer='SLSQP',
        optimizer_success=bool(result.success), proposal_constraints_feasible=feasible,
        message=str(result.message), iterations=int(result.nit), pad_kinematics_evaluations=calls,
        coordinated=coordinated, moving_coordinates=ids.tolist(), locked_coordinates=locked.tolist(),
        initial_control_utilization=initial, epigraph=float(result.x[-1]),
        minimum_scaled_constraint_margin=minimum, hover_margins=floors,
        control_speed_utilization=sr, control_acceleration_utilization=ar,
        control_position_margin=float(np.min(np.minimum(b-lo, hi-b))),
        joint_jerk_control_bound=float(np.max(abs(ddd[:, :, 3:]))),
        wrist_jerk_control_bound=float(np.max(abs(ddd[:, :, :3]))),
        c2_by_construction=True, jerk_limit_declared=False, collocation_fractions=fractions.tolist(),
        contact_inset=contact_inset, wrist_vector_speed_control_utilization=wrs,
        wrist_vector_acceleration_control_utilization=wra,
        conservative_dynamics_within_limits=bool(feasible and max(sr, ar, wrs, wra) <= 1. and np.all(b >= lo) and np.all(b <= hi)),
        global_optimum_proven=False, all_time_contact_certified=False, trajectory_admitted=False)

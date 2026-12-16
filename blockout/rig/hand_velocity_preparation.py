"""Opt-in shared-velocity cubic proposals; never native trajectory admission.

Four anchors represent early hover, late hover, attack and held recovery. Only
one digit varies. Bernstein convex hulls bound all-time joint position, speed
and acceleration on each segment. C1 velocity is shared, but acceleration may
jump at anchors: this is NOT a jerk, contact, collision or grace certificate.
"""
import math

import numpy as np


def cubic_controls(q, v, times):
    """Cubic Bezier positions and physical-time derivative controls, batched."""
    q, v, times = np.asarray(q, float), np.asarray(v, float), np.asarray(times, float)
    if (q.ndim != 2 or q.shape != v.shape or len(q) < 2 or times.shape != (len(q),)
            or not all(np.isfinite(a).all() for a in (q, v, times))
            or np.any(np.diff(times) <= 0.)):
        raise ValueError('Matching finite anchor/velocity matrices and increasing times required')
    h = np.diff(times)[:, None]
    with np.errstate(over='ignore', invalid='ignore', divide='ignore'):
        b = np.stack((q[:-1], q[:-1]+h*v[:-1]/3., q[1:]-h*v[1:]/3., q[1:]), axis=1)
        d = 3.*np.diff(b, axis=1)/h[:, None, :]
        a = 2.*np.diff(d, axis=1)/h[:, None, :]
    if not all(np.isfinite(x).all() for x in (b, d, a)):
        raise ValueError('Nonrepresentable cubic arithmetic')
    return b, d, a


def velocity_digit_patch(graph, hover, contact, *, digit, pitch, times,
                         hover_height, max_iterations=200):
    """Local minimax speed/acceleration proposal with conservative cubic hulls.

    First/last velocity is zero; two internal velocities are optimization
    variables shared across adjacent intervals. Early/late hover and attack/held
    recovery coordinates are optimized jointly, not copied. Nonmoving coordinates
    are bit-exact locks. There is deliberately no native continuous geometry
    constraint in this optimizer; callers MUST test original native gates.
    """
    from scipy.optimize import minimize
    from blockout.rig_qa import key_surface

    h, c, times = np.asarray(hover, float), np.asarray(contact, float), np.asarray(times, float)
    size = len(graph.limits.speed)
    if (h.shape != (size,) or c.shape != (size,) or not np.isfinite(h).all()
            or not np.isfinite(c).all() or type(digit) is not int or not 0 <= digit < 5
            or pitch not in graph.keyboard or times.shape != (4,) or not np.isfinite(times).all()
            or np.any(np.diff(times) <= 0.) or not math.isfinite(hover_height)
            or not 0. < hover_height <= .03 or type(max_iterations) is not int
            or not 1 <= max_iterations <= 500):
        raise ValueError('Finite native poses, digit/key, four increasing times and valid height/budget required')
    ids = np.arange(3+graph.rig.sl[digit], 3+graph.rig.sl[digit+1])
    locked = np.setdiff1d(np.arange(size), ids)
    if not np.array_equal(h[locked], c[locked]):
        raise ValueError('Nonmoving coordinates must be identical in both seeds')
    low, high = np.asarray(graph.limits.lower), np.asarray(graph.limits.upper)
    if np.any(h < low) or np.any(h > high) or np.any(c < low) or np.any(c > high):
        raise ValueError('Seeds must respect unchanged joint bounds')
    speed, acc = np.asarray(graph.limits.speed)[ids], np.asarray(graph.limits.acceleration)[ids]
    n = len(ids)
    key = graph.keyboard[pitch]
    ymin, ymax = graph.piano.hitpad(pitch, digit, key['black'])
    xroom = key['w']/2-key.get('gap', 0. if key['black'] else .0006)-.0001
    if xroom <= 0. or ymin >= ymax:
        raise ValueError('Nonempty interior key target required')

    def unpack(x):
        q = np.array([h, h, c, c])
        v = np.zeros_like(q)
        q[:, ids] = x[:4*n].reshape(4, n)
        v[1:3, ids] = x[4*n:6*n].reshape(2, n)*speed
        return q, v

    calls = 0
    def margins(x):
        nonlocal calls
        q, v = unpack(x)
        b, d, a = cubic_controls(q[:, ids], v[:, ids], times)
        out = [((b-low[ids])/(high[ids]-low[ids])).ravel(),
               ((high[ids]-b)/(high[ids]-low[ids])).ravel(),
               (x[-1]-d/speed).ravel(), (x[-1]+d/speed).ravel(),
               (x[-1]-a/acc).ravel(), (x[-1]+a/acc).ravel()]
        for i, pose in enumerate(q):
            calls += 1
            _, _, pads, _, _ = graph._geometry(pose)
            p = pads[digit]
            target = key_surface(key, p[1], 0. if i < 2 else graph.spec.target_depth)
            target += hover_height if i < 2 else 0.
            zlow, zhigh = (0., .00002) if i < 2 else (-.00001, .00001)
            out.append(np.array([xroom-(p[0]-key['x']), xroom+(p[0]-key['x']),
                                 p[1]-ymin, ymax-p[1], p[2]-target-zlow, target+zhigh-p[2]])/.01)
        return np.concatenate(out)

    seed_q = np.array([h, h, c, c])[:, ids]
    seed_v = np.zeros((4, n))
    _, d0, a0 = cubic_controls(seed_q, seed_v, times)
    initial = max(float(np.max(abs(d0)/speed)), float(np.max(abs(a0)/acc)))
    x0 = np.r_[seed_q.ravel(), np.zeros(2*n), initial]
    bounds = list(zip(low[ids], high[ids]))*4+[(-1., 1.)]*(2*n)+[(0., None)]
    result = minimize(lambda x: x[-1], x0, method='SLSQP', bounds=bounds,
                      constraints=[dict(type='ineq', fun=margins)],
                      options=dict(maxiter=max_iterations, ftol=1e-10, disp=False))
    q, v = unpack(result.x)
    minimum = float(np.min(margins(result.x)))
    # Individual hover floors are measured separately; scaled feasibility does
    # not purchase physical under-clearance with a numerical tolerance.
    hover_margins = []
    for pose in q[:2]:
        calls += 1
        _, _, pads, _, _ = graph._geometry(pose)
        p = pads[digit]
        hover_margins.append(float(p[2]-key_surface(key, p[1], 0.)-hover_height))
    b, d, a = cubic_controls(q[:, ids], v[:, ids], times)
    sr, ar = float(np.max(abs(d)/speed)), float(np.max(abs(a)/acc))
    feasible = bool(result.success and minimum >= -1e-7 and min(hover_margins) >= -1e-10)
    return q, v, dict(schema='velocity-digit-patch/v1', optimizer='SLSQP',
        optimizer_success=bool(result.success), feasible=feasible, message=str(result.message),
        iterations=int(result.nit), constraint_and_final_geometry_evaluations=calls,
        initial_control_utilization=initial, control_speed_utilization=sr,
        control_acceleration_utilization=ar, epigraph=float(result.x[-1]),
        minimum_scaled_constraint_margin=minimum, hover_margins=hover_margins,
        locked_coordinates=locked.tolist(), moving_coordinates=ids.tolist(),
        cubic_hull_position_margin=float(np.min(np.minimum(b-low[ids], high[ids]-b))),
        conservative_cubic_dynamics_within_limits=bool(feasible and max(sr, ar) <= 1.
            and np.all(b >= low[ids]) and np.all(b <= high[ids])),
        global_optimum_proven=False, native_continuous_geometry_checked=False,
        acceleration_continuous=False, trajectory_admitted=False)

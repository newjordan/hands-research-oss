"""Experimental simultaneous native-angle repair, not a production filter.

Unlike smoothing an additive offset or a single wrist, this convex problem acts
on every supplied angular channel. It retains physical timestamps, anatomical
bounds, a declared deviation budget, and exact pinned coordinates. Contact must
be independently re-audited; neither source assignments nor a small correction
are evidence of successful playing. Native finite differences do NOT certify C2
interpolation or comfort. No production controller imports this module.
"""
import numpy as np
from scipy.optimize import LinearConstraint, minimize


def difference_matrix(count, order):
    if type(count) is not int or type(order) is not int or not 0 < order < count:
        raise ValueError('An integer difference order smaller than the path is required')
    return np.diff(np.eye(count), n=order, axis=0)


def repair_native_angles(times, values, lower, upper, pinned, *,
                         deviation_rad, jerk_weight, speed_rad_s=12., iterations=300):
    """Solve separable strictly convex QPs with identical per-channel budgets.

    Minimize sum((q-q_source)^2) + jerk_weight*sum((D3 q)^2), where D3 uses
    original *frame* units. Report physical derivatives separately. All channels
    are processed, including active digits when not pinned. Exact pins are
    eliminated rather than enforced by approximate optimization tolerances.
    A failed QP is an error, never a silently relaxed or exported candidate.
    """
    times = np.asarray(times, float)
    values = np.asarray(values, float)
    lower, upper = np.asarray(lower, float), np.asarray(upper, float)
    pinned = np.asarray(pinned)
    if (times.ndim != 1 or len(times) < 4 or values.ndim != 2 or
            values.shape[0] != len(times) or not values.shape[1] or
            lower.shape != values.shape[1:] or upper.shape != lower.shape or
            pinned.shape != values.shape or pinned.dtype != np.bool_ or
            not all(np.isfinite(a).all() for a in (times, values, lower, upper)) or
            np.any(lower > upper) or np.any(values < lower-1e-9) or
            np.any(values > upper+1e-9)):
        raise ValueError('Finite bounded NxD angles and an exact Boolean pin mask are required')
    steps = np.diff(times)
    if np.any(steps <= 0) or not np.allclose(steps, steps[0], atol=1e-12, rtol=1e-9):
        raise ValueError('The immutable native clock must be uniform and increasing')
    for name, scalar, zero in (('deviation', deviation_rad, False),
                               ('jerk weight', jerk_weight, True),
                               ('speed', speed_rad_s, False)):
        if np.ndim(scalar) != 0 or not np.isfinite(scalar) or scalar < 0 or (not zero and scalar == 0):
            raise ValueError(f'A finite positive {name} is required (weight may be zero)')
    if type(iterations) is not int or iterations < 1:
        raise ValueError('A positive integer iteration budget is required')
    dt = float(steps[0])
    velocity = difference_matrix(len(times), 1)
    jerk = difference_matrix(len(times), 3)
    bound = float(speed_rad_s)*dt
    if np.max(abs(velocity@values)) > bound+1e-9:
        raise ValueError('Source exceeds the declared rate; it is not a feasible matched seed')
    repaired = values.copy()
    records = []
    for channel, source in enumerate(values.T):
        free = np.flatnonzero(~pinned[:, channel])
        if not len(free):
            records.append(dict(channel=channel, success=True, iterations=0, message='all coordinates pinned'))
            continue
        V, J = velocity[:, free], jerk[:, free]
        # Work in corrections, starting with an exactly feasible zero vector.
        rhs = jerk@source
        lo = np.maximum(lower[channel]-source[free], -deviation_rad)
        hi = np.minimum(upper[channel]-source[free], deviation_rad)
        v0 = velocity@source
        constraints = [LinearConstraint(V, -bound-v0, bound-v0)]
        hessian = np.eye(len(free))+jerk_weight*(J.T@J)
        gradient = jerk_weight*(J.T@rhs)
        scale = max(float(np.linalg.norm(hessian, 2)), 1.)
        def objective(delta):
            return float((delta@hessian@delta+2*gradient@delta)/scale)
        def jac(delta):
            return 2*(hessian@delta+gradient)/scale
        result = minimize(objective, np.zeros(len(free)), jac=jac, method='SLSQP',
            bounds=list(zip(lo, hi)), constraints=constraints,
            options=dict(maxiter=iterations, ftol=1e-12))
        q = source.copy(); q[free] += result.x
        slack = min(float(np.min(q-lower[channel])), float(np.min(upper[channel]-q)),
                    float(deviation_rad-np.max(abs(q-source))),
                    float(bound-np.max(abs(velocity@q))))
        before = float(jerk_weight*np.sum((jerk@source)**2))
        after = float(np.sum((q-source)**2)+jerk_weight*np.sum((jerk@q)**2))
        if not result.success or slack < -1e-8 or after > before+1e-9 or not np.isfinite(q).all():
            raise ValueError(f'Native angle QP rejected channel {channel}: {result.message}; slack={slack}')
        repaired[:, channel] = q
        records.append(dict(channel=channel, success=True, iterations=int(result.nit),
            message=str(result.message), minimum_slack_rad=slack,
            source_objective=before, candidate_objective=after,
            maximum_correction_rad=float(np.max(abs(q-source)))))
    if not np.array_equal(repaired[pinned], values[pinned]):
        raise AssertionError('Exact pins changed')
    return repaired, dict(dt_seconds=dt, channels=values.shape[1], frames=len(times), solves=records,
        pins_exact=True, maximum_correction_rad=float(np.max(abs(repaired-values))),
        source_jerk_energy_rad2_frame6=float(np.sum((jerk@values)**2)),
        candidate_jerk_energy_rad2_frame6=float(np.sum((jerk@repaired)**2)),
        discrete_native_only=True, continuous_time_certified=False, contact_certified=False)

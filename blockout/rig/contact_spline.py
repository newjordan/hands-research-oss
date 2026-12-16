"""Opt-in contact-constrained *total* joint path, not a production pose filter.

Interior native positions are optimization variables. Fixed-waypoint C2 smoothing
cannot beat the linear path's integrated speed; consequently a caller supplies a
small explicit trust region AND skin constraints, not just an additive pulse.
The cubic B-spline is the emitted evaluator. It is C2 inside the interval only;
source root/arm channels, external joins, collisions and human style need audits.
"""
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import Bounds, LinearConstraint, minimize


class ContactJointSpline:
    def __init__(self, knots, coefficients, degree=3):
        self.knots = np.array(knots, dtype=float, copy=True)
        self.coefficients = np.array(coefficients, dtype=float, copy=True)
        if (degree != 3 or self.knots.ndim != 1 or self.coefficients.ndim != 2
                or not self.coefficients.shape[1] or len(self.coefficients) < 4
                or len(self.knots) != len(self.coefficients) + degree + 1
                or not np.isfinite(self.knots).all() or not np.isfinite(self.coefficients).all()
                or np.any(np.diff(self.knots) < 0)):
            raise ValueError('Finite ordered cubic knots and NxD coefficients required')
        self.begin, self.end = float(self.knots[degree]), float(self.knots[-degree-1])
        if self.begin >= self.end:
            raise ValueError('A positive duration is required')
        inner = self.knots[(self.knots > self.begin) & (self.knots < self.end)]
        if len(np.unique(inner)) != len(inner):
            raise ValueError('Simple internal knots are required for C2')
        if not (np.all(self.knots[:4] == self.begin) and np.all(self.knots[-4:] == self.end)):
            raise ValueError('Clamped endpoint knots required')
        self.knots.setflags(write=False)
        self.coefficients.setflags(write=False)
        self.spline = BSpline(self.knots, self.coefficients, degree, extrapolate=False)

    def at(self, times, derivative=0):
        t = np.asarray(times, float)
        if (not np.isfinite(t).all() or np.any(t < self.begin) or np.any(t > self.end)
                or type(derivative) is not int or not 0 <= derivative <= 3):
            raise ValueError('Finite in-domain time and derivative order 0..3 required')
        return self.spline(t, nu=derivative)

    def descriptor(self):
        return dict(schema='contact-total-joint-cubic/v1', knots_seconds=self.knots.tolist(),
                    coefficients_rad=self.coefficients.tolist(), degree=3,
                    joint_C2_inside_interval=True, external_joins_C2=False,
                    full_material_motion_C2=False, continuous_clearance_certified=False,
                    performance_accepted=False)

    @classmethod
    def from_descriptor(cls, descriptor):
        if descriptor.get('schema') != 'contact-total-joint-cubic/v1':
            raise ValueError('Unknown path schema')
        return cls(descriptor['knots_seconds'], descriptor['coefficients_rad'], descriptor['degree'])


def fit_contact_spline(times, values, lower, upper, *, deviation_rad,
                       slacks=None, collocation_times=None, iterations=120,
                       speed_weight=1., acceleration_weight=.1, jerk_weight=.01,
                       initial_path=None, progress=None):
    """Optimize integrated derivative energies, keeping endpoint positions exact.

    A callback returns fixed-size, finite nonnegative feasible slacks at each
    (physical_time, joint_vector). Its numerical joint Jacobian is lifted through
    the spline basis, rather than differencing the whole path. Callback constraints
    are ONLY optimizer aids; independent whole-skin/actuation checks are required.
    Bounds on ALL coefficients give a conservative continuous anatomical bound.
    Trust constraints apply at supplied native times, not all continuous times.
    A rejected solver returns no usable path (raises), never a clamped success.
    """
    times, values = np.asarray(times, float), np.asarray(values, float)
    lower, upper = np.asarray(lower, float), np.asarray(upper, float)
    if (times.ndim != 1 or len(times) < 4 or values.ndim != 2 or values.shape[0] != len(times)
            or not values.shape[1] or lower.shape != values.shape[1:] or upper.shape != lower.shape
            or not all(np.isfinite(v).all() for v in (times, values, lower, upper))
            or np.any(np.diff(times) <= 0) or np.any(lower > upper)
            or np.any(values < lower-1e-10) or np.any(values > upper+1e-10)
            or not np.isfinite(deviation_rad) or deviation_rad <= 0
            or type(iterations) is not int or iterations < 1):
        raise ValueError('Finite increasing native times, bounded NxD angles and positive budget required')
    weights = np.asarray([speed_weight, acceleration_weight, jerk_weight], float)
    if not np.isfinite(weights).all() or np.any(weights < 0) or not np.any(weights):
        raise ValueError('Nonnegative nonzero derivative weights required')
    ct = times if collocation_times is None else np.asarray(collocation_times, float)
    if (ct.ndim != 1 or not len(ct) or not np.isfinite(ct).all()
            or np.any(ct < times[0]) or np.any(ct > times[-1]) or np.any(np.diff(ct) <= 0)):
        raise ValueError('Ordered in-domain collocation times required')
    # Normalize derivative weights to duration: user weights are dimensionless.
    duration = times[-1]-times[0]
    knots = np.r_[np.repeat(times[0], 4), times[1:-1], np.repeat(times[-1], 4)]
    n, d = len(knots)-4, values.shape[1]
    basis = BSpline(knots, np.eye(n), 3, extrapolate=False)
    B, A = basis(times), basis(ct)
    fixed = np.zeros((n, d)); fixed[0], fixed[-1] = values[0], values[-1]
    # Four-node Gauss quadrature integrates squared cubic derivatives exactly on
    # each knot span (up to floating-point arithmetic), independent of display fps.
    nodes, ww = np.polynomial.legendre.leggauss(4)
    grid = np.concatenate([a+(nodes+1)*(b-a)/2 for a,b in zip(times[:-1], times[1:])])
    quadrature = np.concatenate([ww*(b-a)/2 for a,b in zip(times[:-1], times[1:])])
    H = np.zeros((n,n))
    for order, weight in enumerate(weights, 1):
        D = basis(grid, nu=order)
        H += weight*duration**(2*order-1)*(D.T*quadrature)@D
    H /= max(float(np.linalg.norm(H, 2)), 1.)
    # Initial bounded coefficient fit is just a proposal, not a contact certificate.
    x0 = np.linalg.lstsq(B[:,1:-1], values-B@fixed, rcond=None)[0]
    x0 = np.clip(x0, lower, upper).ravel()
    if initial_path is not None:
        if (not isinstance(initial_path, ContactJointSpline)
                or not np.array_equal(initial_path.knots,knots)
                or initial_path.coefficients.shape != (n,d)
                or not np.array_equal(initial_path.coefficients[[0,-1]],values[[0,-1]])
                or np.any(initial_path.coefficients < lower-1e-10)
                or np.any(initial_path.coefficients > upper+1e-10)):
            raise ValueError('Initial path requires identical clock, exact endpoints and bounded coefficients')
        x0 = initial_path.coefficients[1:-1].ravel().copy()
    if progress is not None and not callable(progress):
        raise ValueError('Progress observer must be callable')
    def unpack(x):
        c = fixed.copy(); c[1:-1] = x.reshape(n-2,d); return c
    def objective(x):
        c = unpack(x); return float(np.sum(c*(H@c)))
    def jac(x):
        return (2*(H@unpack(x))[1:-1]).ravel()
    matrix = np.kron(B[:,1:-1], np.eye(d))
    rhs = values-B@fixed
    constraints = [LinearConstraint(matrix, (rhs-deviation_rad).ravel(), (rhs+deviation_rad).ravel())]
    cache = {}
    def contact(x, derivative=False):
        if 'x' not in cache or not np.array_equal(cache['x'], x):
            q = A@unpack(x)
            rows = [np.atleast_1d(np.asarray(slacks(float(t), v),float)) for t,v in zip(ct,q)]
            if (any(v.ndim != 1 or not len(v) for v in rows) or len({len(v) for v in rows}) != 1
                    or not all(np.isfinite(v).all() for v in rows)):
                raise ValueError('Contact callback must return fixed-size finite slacks')
            cache.clear(); cache.update(x=x.copy(), q=q, rows=np.array(rows))
        if not derivative:
            return cache['rows'].ravel()
        if 'jac' not in cache:
            eps = 1e-6
            local = np.empty((len(ct), cache['rows'].shape[1], d))
            for i,(t,q) in enumerate(zip(ct,cache['q'])):
                if callable(getattr(slacks,'jacobian',None)):
                    row_jac = np.asarray(slacks.jacobian(float(t),q),float)
                    if row_jac.shape != local[i].shape or not np.isfinite(row_jac).all():
                        raise ValueError('Contact Jacobian must have fixed finite MxD shape')
                    local[i] = row_jac
                    continue
                for j in range(d):
                    v = q.copy(); v[j] += eps
                    row = np.atleast_1d(np.asarray(slacks(float(t),v),float))
                    if row.shape != cache['rows'][i].shape or not np.isfinite(row).all():
                        raise ValueError('Contact Jacobian changed shape or became nonfinite')
                    local[i,:,j] = (row-cache['rows'][i])/eps
            cache['jac'] = np.einsum('ij,ikd->ikjd', A[:,1:-1], local).reshape(
                len(ct)*local.shape[1], (n-2)*d)
        return cache['jac']
    if slacks is not None:
        constraints.append(dict(type='ineq', fun=contact, jac=lambda x: contact(x,True)))
    result = minimize(objective, x0, jac=jac, method='SLSQP',
        bounds=Bounds(np.tile(lower,n-2),np.tile(upper,n-2)), constraints=constraints,
        options=dict(maxiter=iterations, ftol=1e-12),
        callback=(lambda x:progress(objective(x),float(np.min(contact(x))) if slacks is not None else None))
                 if progress is not None else None)
    coefficients = unpack(result.x)
    path = ContactJointSpline(knots,coefficients)
    trust_slack = float(deviation_rad-np.max(abs(path.at(times)-values)))
    contact_slack = float(np.min(contact(result.x))) if slacks is not None else None
    anatomy_slack = float(min(np.min(coefficients-lower),np.min(upper-coefficients)))
    if (not result.success or trust_slack < -1e-8 or anatomy_slack < -1e-10
            or contact_slack is not None and contact_slack < -1e-7):
        raise ValueError(f'Contact spline rejected: {result.message}; trust={trust_slack}, '
                         f'anatomy={anatomy_slack}, contact={contact_slack}')
    return path, dict(status='reported', optimizer_success=bool(result.success), iterations=int(result.nit),
                     objective=objective(result.x), trust_slack_rad=trust_slack,
                     coefficient_anatomy_slack_rad=anatomy_slack, collocation_minimum_slack=contact_slack,
                     endpoint_positions_exact=bool(np.array_equal(coefficients[[0,-1]],values[[0,-1]])),
                     native_deviation_rad=float(np.max(abs(path.at(times)-values))),
                     contact_certified=False, performance_accepted=False)

"""Experimental bounded minimum-jerk interpolation in original physical time.

All native anatomical knots are immutable. Shared knot velocity/acceleration
makes the TOTAL selected-hand path C2, rather than just a correction to a linear
path. Convex-hull Bezier bounds apply for all time, not only at sampled sites.
This is kinematic research: contact, collisions, source joins, force and comfort
are separate gates. No production controller imports this module.
"""
import copy
import math

import numpy as np
from scipy.linalg import null_space
from scipy.optimize import LinearConstraint, minimize
from scipy.spatial.transform import Rotation

from .contact_window import uniform_timestep
from .skin_contact import continuous_elbow, pose_vector
from ..performer import UPPER_ARM, FOREARM


def power_coefficients(y0, y1, v0, a0, v1, a1, h):
    """Power coefficients in interval fraction; v,a use the knot-time unit."""
    d = y1 - y0
    return np.array([y0, h*v0, .5*h*h*a0,
        10*d - 6*h*v0 - 4*h*v1 - 1.5*h*h*a0 + .5*h*h*a1,
        -15*d + 8*h*v0 + 7*h*v1 + 1.5*h*h*a0 - h*h*a1,
        6*d - 3*h*v0 - 3*h*v1 - .5*h*h*a0 + .5*h*h*a1])


def bezier_controls(y0, y1, v0, a0, v1, a1, h):
    return np.array([y0, y0+h*v0/5, y0+2*h*v0/5+h*h*a0/20,
        y1-2*h*v1/5+h*h*a1/20, y1-h*v1/5, y1])


def hull_distance_lower(controls):
    """Distance of each control hull's axis-aligned bounding box to zero."""
    lo, hi = controls.min(axis=1), controls.max(axis=1)
    nearest = np.where((lo <= 0.) & (hi >= 0.), 0., np.minimum(abs(lo), abs(hi)))
    return np.linalg.norm(nearest, axis=1)


class BoundedMinimumJerk:
    """Small convex QPs for shared knot tangents, with fixed knot positions.

    Coordinates are normalized before solving. Each segment's six Bezier
    controls are constrained to its endpoint hull, a conservative sufficient
    bound that forbids overshoot everywhere. Endpoint velocity/acceleration are
    zero (rest-boundary diagnostic); no safe join to the source is implied.
    """
    def __init__(self, times, values, clock_unit):
        self.times = np.asarray(times, float)
        self.values = np.asarray(values, float)
        if (self.times.ndim != 1 or len(self.times) < 2 or
                self.values.ndim != 2 or not self.values.shape[1] or len(self.values) != len(self.times) or
                not np.isfinite(self.times).all() or not np.isfinite(self.values).all() or
                np.any(np.diff(self.times) <= 0) or not np.isfinite(clock_unit) or clock_unit <= 0):
            raise ValueError('Finite increasing knot times, NxD coordinates and positive clock required')
        self.unit = float(clock_unit)
        h = np.diff(self.times)/self.unit
        n = len(self.times); width = 2*n
        zero = np.zeros(width)
        gram = 1./(np.arange(3)[:, None]+np.arange(3)[None, :]+1)
        whiten = np.linalg.cholesky(gram).T
        def power(y, z):
            z = z.reshape(n, 2)
            return np.array([power_coefficients(y[i], y[i+1], *z[i], *z[i+1], step)
                             for i, step in enumerate(h)])
        def residual(y, z):
            c = power(y, z)[:, 3:]*np.array([6., 24., 60.])
            return np.concatenate([whiten@row/step**2.5 for row, step in zip(c, h)])
        def controls(y, z):
            z = z.reshape(n, 2)
            return np.array([bezier_controls(y[i], y[i+1], *z[i], *z[i+1], step)
                             for i, step in enumerate(h)]).ravel()
        origin = np.zeros(n)
        eye = np.eye(width)
        J = np.array([residual(origin, col) for col in eye]).T
        B = np.array([controls(origin, col) for col in eye]).T
        scale_objective = max(float(np.linalg.norm(J, 2)**2), 1.)
        boundary = np.zeros((4, width))
        boundary[np.arange(4), [0, 1, width-2, width-1]] = 1.
        self.coefficients = []; self.controls = []; self.solves = []
        self.tangents = []
        for y in self.values.T:
            offset = float(y.min()); amplitude = float(np.ptp(y))
            if amplitude == 0.:
                coefficients = np.zeros((n-1, 6)); coefficients[:, 0] = y[:-1]
                self.coefficients.append(coefficients)
                self.controls.append(np.array([[y[i]]*6 for i in range(n-1)]))
                self.tangents.append(np.zeros((n, 2)))
                self.solves.append(dict(success=True, iterations=0, message='constant coordinate', minimum_slack=0.))
                continue
            yn = (y-offset)/amplitude
            rhs = residual(yn, zero); baseline = controls(yn, zero)
            lower = np.repeat(np.minimum(yn[:-1], yn[1:]), 6)-baseline
            upper = np.repeat(np.maximum(yn[:-1], yn[1:]), 6)-baseline
            # Flat segments imply repeated homogeneous tangent equalities.
            # Eliminate their full row space before SLSQP; duplicate equality
            # rows otherwise cause a singular constraint Jacobian.
            equality = lower == upper
            if np.any(lower[equality] != 0.):
                raise ValueError('Expected homogeneous fixed-knot tangent equalities')
            basis = null_space(np.vstack([boundary, B[equality]]))
            reduced_B = B[~equality]@basis
            varying = np.max(np.abs(reduced_B), axis=1, initial=0.) > 1e-12
            reduced_J = J@basis
            constraints = [LinearConstraint(reduced_B[varying], lower[~equality][varying],
                                             upper[~equality][varying])]
            def objective(u):
                r = reduced_J@u+rhs
                return float(r@r/scale_objective)
            def jac(u):
                return 2*reduced_J.T@(reduced_J@u+rhs)/scale_objective
            if basis.shape[1]:
                result = minimize(objective, np.zeros(basis.shape[1]), jac=jac,
                                  method='SLSQP', constraints=constraints,
                                  options=dict(maxiter=300, ftol=1e-12))
                z = basis@result.x
                success, iterations, message = bool(result.success), int(result.nit), str(result.message)
            else:
                z = zero
                success, iterations, message = True, 0, 'all tangents fixed by hull equalities'
            bound_slack = min(float(np.min(B@z-lower)), float(np.min(upper-B@z)))
            if not success or bound_slack < -1e-8 or np.max(np.abs(boundary@z)) > 1e-8:
                raise ValueError(f'Minimum-jerk tangent QP rejected: {message}; slack={bound_slack}')
            c = power(yn, z)*amplitude; c[:, 0] += offset
            ctl = controls(yn, z).reshape(n-1, 6)*amplitude+offset
            self.coefficients.append(c); self.controls.append(ctl)
            self.tangents.append(z.reshape(n, 2)*amplitude)
            self.solves.append(dict(success=success, iterations=iterations,
                                    message=message, minimum_slack=bound_slack))
        self.coefficients = np.stack(self.coefficients, axis=2)  # interval,power,coordinate
        self.controls = np.stack(self.controls, axis=2)
        self.tangents = np.stack(self.tangents, axis=2)  # knot, derivative, coordinate

    def segment(self, index, fraction, derivative=0):
        if (type(index) is not int or not 0 <= index < len(self.times)-1 or
                not np.isfinite(fraction) or not 0 <= fraction <= 1 or
                type(derivative) is not int or not 0 <= derivative <= 3):
            raise ValueError('Valid segment, fraction and derivative order 0..3 required')
        c = self.coefficients[index].copy()
        for _ in range(derivative):
            c = c[1:]*np.arange(1, len(c))[:, None]
        result = np.polynomial.polynomial.polyval(fraction, c)
        return result/(self.times[index+1]-self.times[index])**derivative

    def at(self, time, derivative=0):
        if not np.isfinite(time) or not self.times[0] <= time <= self.times[-1]:
            raise ValueError('Evaluation time outside immutable knot window')
        i = min(int(np.searchsorted(self.times, time, side='right')-1), len(self.times)-2)
        f = float((time-self.times[i])/(self.times[i+1]-self.times[i]))
        return self.segment(i, f, derivative)

    def join_residuals(self):
        return {str(order): float(max((np.max(np.abs(self.segment(i-1, 1., order)-
                         self.segment(i, 0., order))) for i in range(1, len(self.times)-1)), default=0.))
                for order in range(3)}


class C2HandPath:
    """Smooth selected hand plus its shoulder/elbow reference; native knots exact.

    Other hand and non-arm body motion are unchanged source context, NOT C2 or
    collision certified. Key depths are merely predictors for a separate complete
    skin inversion. This class makes no source-note or clearance decision.
    """
    def __init__(self, rig, native_frames, knots=None):
        self.rig = rig
        self.native = copy.deepcopy(native_frames)
        self.dt = uniform_timestep(native_frames)
        self.knots = copy.deepcopy(native_frames if knots is None else knots)
        self.side = rig.side
        times = [f['t'] for f in self.knots]
        if any(next((k for k in self.knots if k['t'] == f['t']), None) != f for f in self.native):
            raise ValueError('Every complete native pose/time must be an unchanged knot')
        # The source includes a fixed calibration basis that is near, but not
        # exactly, orthogonal. Projecting every absolute basis to SO(3) creates a
        # tiny emitted-FK jump at the exact-copy native knots. Keep the raw fixed
        # basis and fit only *relative* rigid rotations; never enlarge the hand.
        self.reference = np.asarray(self.knots[0]['hands'][self.side]['root']['rot'], float)
        if (self.reference.shape != (3, 3) or not np.isfinite(self.reference).all() or
                abs(np.linalg.det(self.reference)-1.) > 1e-5 or
                np.max(abs(self.reference.T@self.reference-np.eye(3))) > 1e-5):
            raise ValueError('Source fixed calibration basis is not near rigid')
        inverse_reference = np.linalg.inv(self.reference)
        self.relative_rotation_error = 0.
        coords = []
        for frame in self.knots:
            hand = frame['hands'][self.side]
            q = pose_vector(rig, hand)[6:]
            if np.any(q < rig.lo-1e-9) or np.any(q > rig.hi+1e-9):
                raise ValueError('Native/knot joints violate anatomical bounds')
            rotation = np.asarray(hand['root']['rot'], float)
            relative = rotation@inverse_reference
            error = max(float(np.max(abs(relative.T@relative-np.eye(3)))),
                        abs(float(np.linalg.det(relative))-1.))
            self.relative_rotation_error = max(self.relative_rotation_error, error)
            if error > 1e-10:
                raise ValueError('Knots do not share one fixed calibration basis and relative rigid motion')
            log = Rotation.from_matrix(relative).as_rotvec()
            if np.linalg.norm(log) >= .5:
                raise ValueError('Rotation leaves the small single reference chart (<.5 rad)')
            coords.append(np.r_[hand['root']['pos'], log, q,
                                frame['body']['shoulders'][self.side], hand['elbow'], hand['activation']])
            x = np.r_[hand['root']['pos'], np.zeros(3), q]
            _, _, points = rig.points(x, rotation)
            elbow = continuous_elbow(frame['body']['shoulders'][self.side], x[:3], hand['elbow'])
            for emitted, expected in [(points, hand['fingers']),
                    (rig.effectors(points, rig._rots), hand['pads']), (x[:3], hand['wrist']),
                    (elbow, hand['elbow'])]:
                if np.max(np.abs(np.asarray(emitted)-np.asarray(expected))) > 1e-9:
                    raise ValueError('Copied knot is inconsistent with emitted FK/arm coordinates')
        self.q_end = 6+len(rig.lo)
        self.curve = BoundedMinimumJerk(times, coords, self.dt)
        if any(error > tolerance for error, tolerance in zip(self.curve.join_residuals().values(),
                                                              (1e-9, 1e-7, 1e-5))):
            raise ValueError('Shared physical-time derivatives failed C2 join verification')
        # Coordinate hulls imply anatomical joint bounds continuously. The
        # rotation chart is also checked by a conservative hull-norm bound.
        ctl = self.curve.controls
        if np.any(ctl[:, :, 6:self.q_end] < rig.lo-1e-9) or np.any(ctl[:, :, 6:self.q_end] > rig.hi+1e-9):
            raise ValueError('Bezier certificate outside anatomy')
        log_bound = np.linalg.norm(np.max(np.abs(ctl[:, :, 3:6]), axis=(0, 1)))
        if log_bound >= .5:
            raise ValueError('Entire rotation curve is not in guarded chart')
        self.rotation_chart_norm_bound = float(log_bound)
        # Certify the nonlinear elbow projection is smooth everywhere, not just
        # at sampled times. d=wrist-shoulder and e=reference_elbow-shoulder are
        # quintic Bezier curves. Their cross product is a degree-10 Bezier curve.
        # Its control-hull AABB gives a conservative nonzero bend-plane bound.
        # If these sufficient bounds cannot prove regularity, reject the path;
        # do not clamp, lengthen limbs, or quietly rely on sampled reach tests.
        d = ctl[:, :, :3]-ctl[:, :, self.q_end:self.q_end+3]
        e = ctl[:, :, self.q_end+3:self.q_end+6]-ctl[:, :, self.q_end:self.q_end+3]
        reach_min = hull_distance_lower(d)
        reach_max = np.linalg.norm(d, axis=2).max(axis=1)
        cross = np.zeros((len(d), 11, 3))
        for i in range(6):
            for j in range(6):
                factor = math.comb(5, i)*math.comb(5, j)/math.comb(10, i+j)
                cross[:, i+j] += factor*np.cross(d[:, i], e[:, j])
        bend_min = hull_distance_lower(cross)/reach_max
        if (np.any(reach_min <= abs(UPPER_ARM-FOREARM)+1e-8) or
                np.any(reach_max >= UPPER_ARM+FOREARM-1e-8) or np.any(bend_min <= 1e-8)):
            raise ValueError('Continuous control hull cannot certify arm reach/bend-plane regularity')
        self.arm_regularity = dict(continuous_sufficient_hull_certificate=True,
            reach_lower_m=reach_min.tolist(), reach_upper_m=reach_max.tolist(),
            elbow_radial_lower_m=bend_min.tolist(), fixed_limb_lengths_m=[UPPER_ARM, FOREARM])

    def at(self, time):
        for native in self.native:
            if time == native['t']:
                return copy.deepcopy(native)
        y = self.curve.at(time)
        # A complete source frame supplies discrete assignments and other-hand
        # context. Never interpolate the identity of a finger's assigned key.
        idx = int(np.searchsorted([f['t'] for f in self.native], time, side='right')-1)
        idx = min(max(idx, 0), len(self.native)-2)
        first, second = self.native[idx:idx+2]
        fraction = (time-first['t'])/(second['t']-first['t'])
        from .motion import interpolate_frame
        frame = interpolate_frame(first, second, fraction, {self.side: self.rig})
        frame['t'] = float(time)
        root = y[:3]; log = y[3:6]; q = y[6:self.q_end]
        rotation = Rotation.from_rotvec(log).as_matrix()@self.reference
        shoulder = y[self.q_end:self.q_end+3]
        reference_elbow = y[self.q_end+3:self.q_end+6]
        distance = np.linalg.norm(root-shoulder)
        if not abs(UPPER_ARM-FOREARM)+1e-8 < distance < UPPER_ARM+FOREARM-1e-8:
            raise ValueError('C2 arm leaves exact two-bone reach')
        axis = (root-shoulder)/distance
        radial = reference_elbow-shoulder
        radial -= axis*(radial@axis)
        if np.linalg.norm(radial) <= 1e-8:
            raise ValueError('C2 elbow reference approaches bend-plane singularity')
        x = np.r_[root, np.zeros(3), q]
        _, _, points = self.rig.points(x, rotation)
        elbow = continuous_elbow(shoulder, root, reference_elbow)
        hand = frame['hands'][self.side]
        hand.update(wrist=root.tolist(), angles=self.rig.angles(x),
                    fingers=np.asarray(points).tolist(),
                    pads=np.asarray(self.rig.effectors(points, self.rig._rots)).tolist(),
                    elbow=elbow.tolist(), activation=y[self.q_end+6:].tolist())
        hand['root'].update(pos=root.tolist(), rot=rotation.tolist())
        frame['body']['shoulders'][self.side] = shoulder.tolist()
        frame['body']['elbows'][self.side] = elbow.tolist()
        return frame
